#!/usr/bin/env python3
"""Offerowl's panel: a small local web server and the page it serves, for people who never open a terminal.

    python3 apps/panel/server.py                      http://127.0.0.1:8797 with the workspace in the data folder
    python3 apps/panel/server.py --workspace DIR      another workspace folder (the "path setting" of docs/DESIGN.md)
    ./offerowl panel                                  the same through the launcher

The page shows the six steps (add material, confirm facts, add a job, make documents, prepare the interview, track
applications) beside a notebook with the documents. The server keeps everything in the workspace on this PC and calls
the existing engine in src/ for every real piece of work. Only the standard library is used, as in src/ui/server.py.

Safety, as the old review screen had it: the server listens on 127.0.0.1 only; it answers only requests whose Host
names this PC and its port (no DNS rebinding); writes need a JSON body (or a file upload, which needs a header of its
own) and an Origin of this page, so another site's page cannot write here.
"""
from __future__ import annotations  # hints like `Path | None` also load on older Pythons

import argparse  # the command line
import http.server  # the server
import json  # requests and answers
import logging  # the panel's log
import logging.handlers  # a capped log file
import mimetypes  # content types of the page's files
import os  # environment
import re  # routes and names
import sys  # paths
import threading  # the agent card refresh
import time  # timestamps
import urllib.parse  # upload names
from pathlib import Path  # paths

if __package__ in (None, ""):  # started as a file (python3 apps/panel/server.py): make the relative imports work
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the repository root, which holds apps/
    __package__ = "apps.panel"  # noqa: A001  the package this file belongs to
    __import__("apps.panel")  # the package itself, so its modules can be found

from .agent import BACKENDS, AgentCard  # noqa: E402  the agent card
from .facts import FACT_FILES, Facts, pick, problems, text_of  # noqa: E402  facts and the profile
from .work import INTERVIEW_URL, LANGS, THEMES, Tasks, desktop_dir, open_in_files  # noqa: E402  long tasks
from .workspace import STAGES, Workspace, read_json, today, write_json, write_text  # noqa: E402  files and undo

ROOT = Path(__file__).resolve().parents[2]  # the repository (or the app's bundle)
STATIC = Path(__file__).resolve().parent / "static"  # the page
PORT = 8797  # the panel's port (docs/APP.md)
MAX_JSON = 2_000_000  # bytes of a JSON request
MAX_UPLOAD = 60_000_000  # bytes of one uploaded file
log = logging.getLogger("offerowl.panel")  # the panel's log


def data_dir() -> Path:
    """The app's data folder (OFFEROWL_DATA_DIR overrides it): %LOCALAPPDATA%\\Offerowl, ~/Library/Application
    Support/Offerowl, or $XDG_DATA_HOME/offerowl (~/.local/share/offerowl). The same rule as apps/desktop/app.py."""
    if os.environ.get("OFFEROWL_DATA_DIR"):  # tests and portable setups
        return Path(os.environ["OFFEROWL_DATA_DIR"]).expanduser()  # a ~ in the setting means the home folder
    if sys.platform == "win32":  # Windows keeps app data per user, not roaming
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "Offerowl"  # its usual place when unset
    if sys.platform == "darwin":  # macOS has its own folder for app data
        return Path.home() / "Library" / "Application Support" / "Offerowl"  # where Mac apps keep their files
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "offerowl"  # Linux: the XDG rule


class Panel:
    """Everything one running panel holds: the settings, the workspace, the facts, the agent card and the tasks."""

    def __init__(self, data: Path, workspace: Path | None = None):  # workspace: --workspace, else the saved setting
        self.data = Path(data)  # settings and logs
        self.data.mkdir(parents=True, exist_ok=True)  # the first start has no folder yet
        self.settings_file = self.data / "settings.json"  # the app's settings
        ws_dir = workspace or Path(self.settings().get("workspace") or self.data / "workspace")  # the path setting
        self.ws = Workspace(ws_dir)  # the person's files
        self.facts = Facts(self.ws)  # facts and the profile
        self.card = AgentCard(self.settings)  # the agent card
        self.tasks = Tasks(self.ws, self.facts, self.card)  # long tasks
        threading.Thread(target=self.card.refresh, kwargs={"force": True}, daemon=True, name="agent").start()  # first look

    # ------------------------------------------------------------------ settings

    def settings(self) -> dict:
        """The app's settings: language, theme, backend and the local server's address."""
        s = read_json(self.settings_file, {})  # saved choices
        return {"lang": "auto", "theme": "auto", "backend": os.environ.get("OFFEROWL_PANEL_BACKEND", "auto"),  # tests preset the backend
                "llm_url": "", "llm_model": "", **s}  # defaults under them

    def set_settings(self, req: dict) -> dict:
        """Change the settings that were sent (each one checked)."""
        s = read_json(self.settings_file, {})  # saved choices
        if req.get("lang") in ("auto", "ko", "en"):  # only a language the page offers
            s["lang"] = req["lang"]  # kept for the next start
        if req.get("theme") in ("auto", "light", "dark"):  # only a theme the page draws
            s["theme"] = req["theme"]  # kept for the next start
        if req.get("backend") in BACKENDS:  # only a backend the menu offers
            s["backend"] = req["backend"]  # the agent the tasks will call
            self.card.at = 0.0  # look again with the new choice
        for k in ("llm_url", "llm_model"):  # the local model server's address and model
            if isinstance(req.get(k), str):  # a missing or odd value leaves it as it was
                s[k] = req[k].strip()[:300]  # trimmed and bounded
        write_json(self.settings_file, s)  # saved
        return self.settings()  # with the defaults filled in again

    # ------------------------------------------------------------------ the state the page draws

    def jobs_view(self) -> list[dict]:
        """Every job with its analysis and its last editions."""
        out = []  # one per job
        for st in self.ws.jobs():  # oldest first
            jd = self.ws.job_dir(st["id"])  # its folder
            plan = read_json(jd / "plan.json", {})  # the posting analysis
            builds = {}  # per language
            for lang in LANGS:  # each edition the panel can make
                b = read_json(jd / "resume" / lang / "build.json", None)  # the last edition
                if isinstance(b, dict):  # a missing or broken record shows no edition
                    b["stale"] = b.get("profile") != self._profile_hash()  # facts changed since
                    builds[lang] = b  # shown in step 4
            posting = (jd / "posting.md").read_text(encoding="utf-8") if (jd / "posting.md").is_file() else ""  # empty when it is gone
            # the job's status with only the plan fields the page shows, its editions and a glimpse of the posting
            out.append({**st, "plan": {k: plan.get(k) for k in ("skillsFocus", "competencyWeak", "projectOrder", "at")},
                        "builds": builds, "posting_chars": len(posting),
                        "posting_head": posting.strip().splitlines()[0][:120] if posting.strip() else ""})  # its first line, for the card
        return out  # in the board's order

    def _profile_hash(self) -> str:
        """The hash of the profile as it is now (an edition made from another one is stale)."""
        from .work import file_hash  # one rule for every hash
        return file_hash(self.ws.path("profile", "profile.json"))  # compared with the hash each edition recorded

    def state(self) -> dict:
        """Everything the page draws, in one answer."""
        prof = self.facts.profile()  # the profile
        prefs = self.ws.prefs()  # the job in view, the guide
        jobs = self.jobs_view()  # the jobs
        # the job in view, or the newest one when that job is gone
        current = prefs.get("job") if any(j["id"] == prefs.get("job") for j in jobs) else (jobs[-1]["id"] if jobs else None)
        roles = [{"org": r.get("org"), "title": r.get("title"), "start": r.get("start"), "end": r.get("end"),  # roles, trimmed
                  "projects": [{"id": p.get("id"), "title": p.get("title"), "period": p.get("period"),
                                "summary": p.get("summary")} for p in r.get("projects") or []]}
                 for r in prof.get("roles") or []]  # what the notebook's draft page shows
        # the draft page's other parts, each picked field by field so the page never sees the whole profile file
        draft = {"person": {k: (prof.get("person") or {}).get(k, "") for k in ("name", "name_en", "email", "phone", "tagline")},
                 "headline": (prof.get("summary") or {}).get("headline", ""), "roles": roles,
                 "education": [{k: e.get(k, "") for k in ("school", "major", "degree", "start", "end")} for e in prof.get("education") or []],
                 "skills": [{"category": s.get("category", ""), "items": s.get("items") or []} for s in prof.get("skills") or []],
                 "sections": [{"title": s.get("title", ""), "items": s.get("items") or []} for s in prof.get("sections") or []]}
        intro = (prof.get("summary") or {}).get("intro")  # plain or per language
        draft["intro"] = (intro.get("ko") or intro.get("en") or "") if isinstance(intro, dict) else (intro or "")  # Korean first, else English
        summ = prof.get("summary") if isinstance(prof.get("summary"), dict) else {}  # the summary texts
        rows = lambda v: [[text_of(x) for x in r] for r in (pick(v) or []) if isinstance(r, (list, tuple))]  # [[a, b], ...] as text
        draft["cards"], draft["layers"] = rows(summ.get("cards")), rows(summ.get("layers"))  # overview cards, stack layers
        draft["competencies"], draft["about"] = rows(prof.get("competencies")), rows(prof.get("about"))  # strengths, about me
        draft["highlights"] = [{"title": text_of(x.get("title")), "where": text_of(x.get("where")), "rows": rows(x.get("rows"))}
                               for x in (pick(summ.get("highlights")) or []) if isinstance(x, dict)]  # key project cards
        draft["motivation"] = text_of(pick(prof.get("motivation")))  # why this role
        return {  # one answer redraws the whole page
            "app": "offerowl", "settings": self.settings(), "agent": self.card.card(), "materials": self.ws.materials(),
            "facts": self.facts.view(), "details": self.facts.details(), "draft": draft, "problems": problems(prof),
            "jobs": jobs, "job": current, "tasks": self.tasks.state(), "guide_hidden": bool(prefs.get("guide_hidden")),
            "english": bool(self.tasks.english_profile()), "engine": self.tasks.engine_ready(),
            "features": {"cover": self.tasks.cover_available(), "interview": self.tasks.interview_available(),
                         "interview_url": INTERVIEW_URL, "interview_up": self._interview_up()},
            "undo": self.ws.undo_label(), "themes": list(THEMES), "stages": list(STAGES), "today": today(),
            "open": prefs.get("open")}  # the step an entry point asked to open first (src/ui opens step 2)

    _iv_cache = (0.0, False)  # (when, answer) of the interview kit's own server

    def _interview_up(self) -> bool:
        """Whether the interview kit answers, asked at most every ten seconds (a state is drawn often)."""
        at, up = Panel._iv_cache  # last answer
        if not self.tasks.interview_available():  # the kit is an optional part
            return False  # not in this copy
        if time.time() - at > 10:  # the last answer is too old
            Panel._iv_cache = (time.time(), self.tasks.interview_up())  # ask again
        return Panel._iv_cache[1]  # the cached answer otherwise

    # ------------------------------------------------------------------ actions

    def fact(self, req: dict) -> None:
        """Keep, drop, edit or put back one fact."""
        cid, act = str(req.get("cid") or ""), req.get("action")  # which and what
        known = {c["cid"]: c for c in self.facts.candidates()}  # every fact
        if cid not in known or act not in ("keep", "drop", "edit", "reset"):  # only a listed fact and a known action
            raise ValueError("fact")  # a stale page or a made-up request
        label = {"code": f"undo_{act}", "title": (known[cid].get("title") or known[cid].get("statement") or "")[:60]}  # the undo button's words
        with self.ws.change(label, FACT_FILES):  # one undo step
            if act == "edit":  # their own wording of the fact
                self.facts.set_edit(cid, req.get("fields") or {})  # their version
                self.facts.set_status(cid, "accepted")  # an edited fact is kept
            else:  # keep, drop or put back
                self.facts.set_status(cid, {"keep": "accepted", "drop": "rejected", "reset": None}[act])  # None: to confirm again
            self.facts.rebuild()  # the profile follows

    def keep_all(self) -> int:
        """Keep every fact still to confirm. Returns how many."""
        st = self.facts.status()  # states
        todo = [c["cid"] for c in self.facts.candidates() if c["cid"] not in st]  # still to confirm
        with self.ws.change({"code": "undo_keep_all", "n": len(todo)}, FACT_FILES):  # one undo takes them all back
            for cid in todo:  # each fact nobody decided on yet
                st[cid] = "accepted"  # kept
            write_json(self.ws.path("sources", "review.json"), st)  # one write for all of them
            self.facts.rebuild()  # the profile follows
        return len(todo)  # how many, beside the new state

    def add_fact(self, req: dict) -> str:
        """A fact typed by the person."""
        if not str(req.get("statement") or req.get("title") or "").strip():  # a fact needs some words
            raise ValueError("empty")  # nothing to keep
        with self.ws.change({"code": "undo_typed", "title": str(req.get("title") or "")[:60]}, FACT_FILES):  # one undo step
            cid = self.facts.add_typed(req)  # listed and kept
            self.facts.rebuild()  # the profile follows
        return cid  # its id; the new state lists it

    def details(self, req: dict) -> None:
        """The person's own fields (autosaved while typing: one undo step per field and pause)."""
        fields = {k: v for k, v in (req.get("fields") or {}).items() if isinstance(v, str)}  # text only
        key = "details:" + ",".join(sorted(fields))  # one step while typing in the same field
        with self.ws.change({"code": "undo_details", "fields": sorted(fields)}, FACT_FILES, coalesce=key):  # pauses merge
            self.facts.set_details(fields)  # saved as typed
            self.facts.rebuild()  # the profile follows

    def remove_material(self, mid: str) -> None:
        """Take a material and every fact read from it out (the file stays until the workspace is cleaned)."""
        with self.ws.change({"code": "undo_remove_material"}, FACT_FILES):  # one undo brings it all back
            self.ws.update_material(mid, removed=True)  # hidden
            kept = [c for c in self.facts.candidates() if (c.get("source") or {}).get("material") != mid]  # its facts go
            # was this material an imported profile file?
            if any((c.get("source") or {}).get("material") == mid and c.get("origin") == "profile" for c in self.facts.candidates()):
                self.ws.path("profile", "base.json").unlink(missing_ok=True)  # an imported profile takes its base with it
            write_json(self.ws.path("sources", "candidates.json"),  # the list without its facts
                       {"kept": kept, "dropped": read_json(self.ws.path("sources", "candidates.json"), {}).get("dropped", [])})  # the record stays
            self.facts.rebuild()  # the profile follows

    def add_job(self, req: dict) -> str:
        """A job from a pasted posting: its folder, the posting, its card on the board. Returns its id."""
        posting = str(req.get("posting") or "").strip()  # the posting
        company, role = str(req.get("company") or "").strip()[:80], str(req.get("role") or "").strip()[:80]  # both optional, bounded
        if len(posting) < 20:  # too short to be a posting
            raise ValueError("posting")  # nothing to analyze
        jid = self.ws.new_job_id(company, role or posting.splitlines()[0])  # its folder name
        n = len(self.ws.jobs(removed=True)) + 1  # a counter for the order of jobs made the same day
        with self.ws.change({"code": "undo_add_job", "company": company or role}, self.ws.job_files(jid)):  # undo takes the job away
            write_text(self.ws.job_dir(jid) / "posting.md", posting + "\n")  # the posting as pasted
            self.ws.save_job({"id": jid, "company": company, "role": role, "created": today(), "seq": n,  # its card, first column
                              "stage": "preparing", "dates": {"preparing": today()}, "next": "", "result": ""})
        self.ws.set_prefs(job=jid)  # in view
        return jid  # the route starts its analysis

    def board(self, req: dict) -> None:
        """Move a job on the board or change its date, next step or result."""
        jid = str(req.get("job") or "")  # which job
        st = self.ws.job(jid)  # its status
        if not st:  # no such job
            raise ValueError("job")  # answered as bad_request
        # one undo step per change of the card
        with self.ws.change({"code": "undo_board", "company": st.get("company") or st.get("role")}, self.ws.job_files(jid),
                            coalesce=f"board:{jid}:{','.join(sorted(k for k in req if k != 'job'))}"):  # typing in the same fields merges
            if req.get("stage") in STAGES and req["stage"] != st.get("stage"):  # a move
                st["stage"] = req["stage"]  # the new column
                st.setdefault("dates", {})[req["stage"]] = today()  # the day it moved
            if isinstance(req.get("date"), str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}|", req["date"]):  # a real date, or empty to clear
                st.setdefault("dates", {})[st["stage"]] = req["date"]  # the date of the stage it is in
            for k in ("next", "result", "company", "role"):  # the card's free text fields
                if isinstance(req.get(k), str):  # only the fields that were sent
                    st[k] = req[k].strip()[:200]  # trimmed and bounded
            if req.get("removed") is True:  # only an explicit true removes
                st["removed"] = True  # off the board (undo brings it back)
            self.ws.save_job(st)  # one write for every change

    def next_stage(self, jid: str) -> None:
        """Move a job one column to the right."""
        st = self.ws.job(jid)  # its status
        if not st:  # no such job
            raise ValueError("job")  # answered as bad_request
        i = STAGES.index(st.get("stage", "preparing")) if st.get("stage") in STAGES else 0  # an unknown stage counts as the first
        self.board({"job": jid, "stage": STAGES[min(i + 1, len(STAGES) - 1)]})  # through board(): undo and the date


class NotFound(Exception):
    """A write to a path the panel does not have (a KeyError from a bug must stay a 500)."""


class Handler(http.server.BaseHTTPRequestHandler):
    """The routes. Every answer is JSON except the page, its files and the documents' pictures."""

    panel: Panel = None  # set by serve()
    hosts: set = set()  # the Host headers accepted
    origins: set = set()  # the Origins accepted on writes
    server_version = "offerowl"  # no Python version in the headers
    sys_version = ""  # nor the Python build after it

    # ------------------------------------------------------------------ plumbing

    def send(self, code: int, body, ctype: str = "application/json; charset=utf-8", cache: bool = False) -> None:
        """Send one answer."""
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")  # bytes
        self.send_response(code)  # the status line
        self.send_header("Content-Type", ctype)  # JSON unless the route says otherwise
        self.send_header("Content-Length", str(len(data)))  # the browser knows where the answer ends
        self.send_header("Cache-Control", "max-age=86400" if cache else "no-store")  # fonts may be cached, nothing else
        self.send_header("X-Content-Type-Options", "nosniff")  # the browser keeps the type, never guesses one
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                         "script-src 'self'; frame-ancestors 'none'")  # nothing loads from elsewhere
        self.end_headers()  # the body follows
        self.wfile.write(data)  # the answer itself

    def log_message(self, fmt, *args):  # errors only, to the panel's log
        if args and str(args[1])[:1] in "45":  # only 4xx and 5xx answers are worth a line
            log.info("%s %s", self.address_string(), fmt % args)  # who asked, and what came back

    def host_ok(self) -> bool:
        """The Host header names this PC and port (a page of another site cannot read this one by DNS rebinding)."""
        if self.headers.get("Host") in self.hosts:  # 127.0.0.1 or localhost with this port
            return True  # the request may go on
        self.send(403, {"error": "host"})  # a rebound name gets nothing
        return False  # the caller stops here

    def read_json(self) -> dict:
        """A write's body: same origin, JSON, within the size limit."""
        origin = self.headers.get("Origin")  # browsers send it on writes
        if origin and origin not in self.origins:  # no Origin means a tool, not a page
            raise PermissionError("origin")  # another site's page
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):  # cross-site JSON needs a CORS preflight
            raise PermissionError("type")  # a form post from elsewhere cannot set this type
        n = int(self.headers.get("Content-Length") or 0)  # the body's size, as the client says
        if not 0 <= n <= MAX_JSON:  # a negative or oversized body
            raise PermissionError("length")  # refused before reading
        req = json.loads(self.rfile.read(n) or b"{}")  # the request
        if not isinstance(req, dict):  # a list or a number is not a request
            raise ValueError("shape")  # answered as bad_request
        return req  # checked

    # ------------------------------------------------------------------ GET

    def do_GET(self):  # noqa: N802  (http.server's names)
        if not self.host_ok():  # DNS rebinding is refused first
            return  # the 403 is already sent
        path = urllib.parse.urlsplit(self.path).path  # without the query
        try:  # every failure below is a JSON answer, never a traceback
            if path == "/health":  # the desktop app's check
                return self.send(200, {"ok": True, "app": "offerowl"})  # "app" tells Offerowl from another server on the port
            if path == "/api/state":  # everything the page draws
                return self.send(200, self.panel.state())  # read fresh on every call
            if path == "/api/agent":  # the card, read again now
                return self.send(200, self.panel.card.refresh(force="refresh" in self.path))  # ?refresh skips the cache
            if path == "/" or path == "/index.html":  # the page itself
                return self.send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")  # never cached
            m = re.fullmatch(r"/static/([\w.\-]+(?:/[\w.\-]+)?)", path)  # the page's files
            if m and ".." not in m.group(1) and (STATIC / m.group(1)).is_file():  # never a file outside static/
                ctype = mimetypes.guess_type(m.group(1))[0] or "application/octet-stream"  # by the file's extension
                ctype += "; charset=utf-8" if ctype.startswith(("text/", "application/javascript")) else ""  # Korean text decodes right
                return self.send(200, (STATIC / m.group(1)).read_bytes(), ctype)  # not cached: page and scripts stay in step
            m = re.fullmatch(r"/fonts/(Pretendard-(?:Regular|SemiBold|Bold)\.ttf)", path)  # the repository's own fonts
            if m and (ROOT / "fonts" / m.group(1)).is_file():  # a copy without the fonts answers 404
                return self.send(200, (ROOT / "fonts" / m.group(1)).read_bytes(), "font/ttf", cache=True)  # fonts never change
            m = re.fullmatch(r"/brand/(icon|logo-light|logo-dark)\.svg", path)  # the wordmark and the icon
            if m and (ROOT / "docs" / "assets" / f"{m.group(1)}.svg").is_file():  # a copy without docs answers 404
                # cached like the fonts: they never change
                return self.send(200, (ROOT / "docs" / "assets" / f"{m.group(1)}.svg").read_bytes(), "image/svg+xml", cache=True)
            # fixed file names only; the id itself is checked by job_dir() once decoded
            m = re.fullmatch(r"/doc/([0-9A-Za-z가-힣%-]+)/(ko|en)/(preview/[rdc]-\d+\.png|resume\.pdf|deck\.pdf|cover\.pdf)", path)
            if m:  # an edition's pages and PDFs
                jid = urllib.parse.unquote(m.group(1))  # the job id (Hangul is percent-encoded)
                f = self.panel.tasks.build_dir(jid, m.group(2)) / m.group(3)  # inside the job's folder
                if f.is_file():  # an edition not made yet answers 404
                    return self.send(200, f.read_bytes(), "image/png" if f.suffix == ".png" else "application/pdf")  # a page picture or a PDF
            return self.send(404, {"error": "not_found"})  # no route matched
        except ValueError:  # a made-up job id
            return self.send(404, {"error": "not_found"})  # the same answer as a missing file
        except Exception:  # a bug: logged, answered
            log.exception("GET %s", path)  # the traceback goes to the log, not the page
            return self.send(500, {"error": "unexpected"})  # the page shows a general error

    # ------------------------------------------------------------------ POST

    def do_POST(self):  # noqa: N802
        if not self.host_ok():  # DNS rebinding is refused first
            return  # the 403 is already sent
        path = urllib.parse.urlsplit(self.path).path  # without the query
        try:  # the body's checks: refusals become 403, bad bodies 400
            if path == "/api/material":  # a file upload: its own body type, which no other site's page can send
                return self.upload()  # it checks its own headers
            req = self.read_json()  # every other write is JSON
        except PermissionError as exc:  # origin, type or size refused
            return self.send(403, {"error": str(exc)})  # names the check that refused
        except ValueError:  # not JSON, not an object, or a bad length header
            return self.send(400, {"error": "bad_request"})  # nothing was done
        except Exception:  # an upload that failed on its own (a full disk): answered, not a dropped connection
            log.exception("POST %s", path)  # the traceback goes to the log, not the page
            return self.send(500, {"error": "unexpected"})  # the page shows a general error
        try:  # the action itself
            out = self.route(path, req)  # the action
            return self.send(200, {"ok": True, **(out or {}), "state": self.panel.state()})  # the new state with it
        except NotFound:  # route() knows no such path (a KeyError from a bug is a 500 below, not a 404)
            return self.send(404, {"error": "not_found"})  # an unknown write
        except ValueError as exc:  # an action refused the request
            return self.send(400, {"error": "bad_request", "what": str(exc)})  # "what" names the check
        except Exception:  # a bug: logged, answered
            log.exception("POST %s", path)  # the traceback goes to the log, not the page
            return self.send(500, {"error": "unexpected"})  # the page shows a general error

    def upload(self) -> None:
        """One file as the raw body, its name in X-File-Name. The type and the custom header make a browser ask first
        (a CORS preflight) before another site's page could send it, and this server never says yes to that."""
        origin = self.headers.get("Origin")  # browsers send it on writes
        if origin and origin not in self.origins:  # another site's page
            return self.send(403, {"error": "origin"})  # refused before reading the body
        # both the type and the header force a preflight, which this server never answers
        if (self.headers.get("Content-Type") or "") != "application/octet-stream" or not self.headers.get("X-File-Name"):
            return self.send(403, {"error": "type"})  # a plain form post stops here
        n = int(self.headers.get("Content-Length") or 0)  # the file's size, as the client says
        if n <= 0:  # an empty file has nothing to read
            return self.send(400, {"error": "empty"})  # the page says the file is empty
        if n > MAX_UPLOAD:  # over the cap
            return self.send(413, {"error": "too_large"})  # refused before reading
        name = urllib.parse.unquote(self.headers["X-File-Name"])[:200]  # the file's own name
        rec = self.panel.ws.add_material(name, self.rfile.read(n))  # kept in sources/
        return self.send(200, {"ok": True, "material": rec})  # the page then asks to read it

    def route(self, path: str, req: dict) -> dict | None:
        """The JSON writes. Each returns extra fields for the answer, or None."""
        p = self.panel  # the panel
        if path == "/api/ingest":  # read the listed materials
            ids = [str(x) for x in req.get("ids") or []]  # material ids, as text
            return {"started": p.tasks.ingest(ids)}  # False when a reading already runs
        if path == "/api/material/remove":  # step 1's remove button
            p.remove_material(str(req.get("id") or ""))  # with its facts, undoable
            return None  # the new state is the whole answer
        if path == "/api/fact":  # keep, drop, edit or put back one fact
            p.fact(req)  # one undo step
            return None  # the new state is the whole answer
        if path == "/api/facts/keep_all":  # step 2's keep-the-rest button
            return {"kept": p.keep_all()}  # how many were kept
        if path == "/api/fact/add":  # a fact the person typed
            return {"cid": p.add_fact(req)}  # its id
        if path == "/api/details":  # "Your details", autosaved while typing
            p.details(req)  # one undo step per field and pause
            return None  # the new state is the whole answer
        if path == "/api/undo":  # the undo button
            label = p.ws.undo()  # the files back
            if label is not None:  # something was undone
                p.facts.rebuild()  # the profile follows the restored facts
            return {"undone": label}  # the page says what came back
        if path == "/api/job":  # step 3: a pasted posting
            jid = p.add_job(req)  # its folder and card
            p.tasks.analyze(jid)  # the posting analysis starts at once
            return {"job": jid}  # the new job's id
        if path == "/api/job/select":  # another job in view
            jid = str(req.get("job") or "")  # which job
            if not p.ws.job(jid):  # no such job
                raise ValueError("job")  # answered as bad_request
            p.ws.set_prefs(job=jid)  # remembered with the workspace
            return None  # the new state is the whole answer
        if path == "/api/job/analyze":  # analyze the posting again
            jid = str(req.get("job") or "")  # which job
            if not p.ws.job(jid):  # no such job
                raise ValueError("job")  # answered as bad_request
            return {"started": p.tasks.analyze(jid)}  # False when one already runs
        if path == "/api/build":  # step 4: make the documents
            jid = str(req.get("job") or "")  # which job
            st = p.ws.job(jid)  # its status
            if not st:  # no such job
                raise ValueError("job")  # answered as bad_request
            if st.get("locked"):  # its submitted copies are frozen
                raise ValueError("locked")  # a submitted application is not made again
            lang = req.get("lang") if req.get("lang") in LANGS else "ko"  # an unknown language means Korean
            theme = req.get("theme") if req.get("theme") in THEMES else "navy"  # an unknown theme means the default
            pages = int(req.get("maxPages") or 3) if str(req.get("maxPages") or "3").isdigit() else 3  # digits only, else three
            return {"started": p.tasks.build(jid, lang, theme, max(1, min(pages, 6)), req.get("cover") is not False)}  # 1 to 6 pages
        if path == "/api/translate":  # the English profile for English editions
            return {"started": p.tasks.translate()}  # False when one already runs
        if path == "/api/engine/setup":  # install the typesetting libraries
            return {"started": p.tasks.setup_engine()}  # False when one already runs
        if path == "/api/export":  # copy the PDFs to the Desktop
            jid = str(req.get("job") or "")  # which job
            if not p.ws.job(jid):  # no such job
                raise ValueError("job")  # answered as bad_request
            names = p.tasks.export(jid, req.get("lang") if req.get("lang") in LANGS else "ko")  # an unknown language means Korean
            return {"exported": names}  # the names written, for the page's message
        if path == "/api/lock":  # freeze what was submitted
            jid = str(req.get("job") or "")  # which job
            if not p.ws.job(jid):  # no such job
                raise ValueError("job")  # answered as bad_request
            rec = p.tasks.lock(jid, req.get("lang") if req.get("lang") in LANGS else "ko")  # an unknown language means Korean
            if rec is None:  # that edition was never made
                raise ValueError("not_built")  # nothing to freeze
            return {"locked": rec}  # the frozen files and their hashes
        if path == "/api/board":  # a card moved or edited
            p.board(req)  # one undo step
            return None  # the new state is the whole answer
        if path == "/api/board/next":  # a card's move-on button
            p.next_stage(str(req.get("job") or ""))  # one column right
            return None  # the new state is the whole answer
        if path == "/api/settings":  # the settings menu
            p.set_settings(req)  # each value checked
            return None  # the new state is the whole answer
        if path == "/api/guide":  # the first-run guide band hidden or shown
            p.ws.set_prefs(guide_hidden=bool(req.get("hidden")))  # kept with the workspace
            return None  # the new state is the whole answer
        if path == "/api/agent/login":  # the agent card's sign-in button
            return {"started": p.card.start_login()}  # False when no CLI is on this PC
        if path == "/api/agent/refresh":  # the agent card's check-again
            p.card.refresh(force=True)  # the CLIs are asked now
            return None  # the new state is the whole answer
        if path == "/api/interview/start":  # step 5's start button
            jid = str(req.get("job") or "")  # which job
            return {"started": p.tasks.start_interview(jid) if p.ws.job(jid) else False}  # an unknown job starts nothing
        if path == "/api/open":  # show a folder in the file manager (the folder's path never reaches the page)
            where = {"workspace": p.ws.root, "desktop": desktop_dir()}.get(req.get("what"))  # only these two, named by a word
            if where is None:  # any other word
                raise ValueError("what")  # answered as bad_request
            return {"opened": open_in_files(where)}  # False when this system has no file manager
        raise NotFound(path)  # do_POST answers 404


def setup_log(data: Path) -> None:
    """The panel's log in the data folder, capped at 2 MB with one older file."""
    (data / "logs").mkdir(parents=True, exist_ok=True)  # the first start has no logs folder
    root = logging.getLogger("offerowl")  # this program's loggers only
    for old in [x for x in root.handlers if getattr(x, "offerowl_panel", False)]:  # a server started before in this process
        root.removeHandler(old)  # its file stops getting the new server's lines
        old.close()  # and is released
    # rotated at 2 MB, so the log can never fill the disk
    h = logging.handlers.RotatingFileHandler(data / "logs" / "panel.log", maxBytes=2_000_000, backupCount=1, encoding="utf-8")
    h.offerowl_panel = True  # marks the handler this function owns
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))  # a time and a level on every line
    root.addHandler(h)  # the panel's and the tasks' lines go to the file
    root.setLevel(logging.INFO)  # info and above, no debug noise


def serve(port: int = PORT, host: str = "127.0.0.1", data: Path | None = None, workspace: Path | None = None,
          ready=None) -> http.server.ThreadingHTTPServer:
    """Make the server (not started). `ready`, when given, is called with the server once it is bound."""
    data = Path(data or data_dir())  # the data folder
    setup_log(data)  # the log
    panel = Panel(data, workspace)  # the state
    srv = http.server.ThreadingHTTPServer((host, port), Handler)  # bound now (port 0 picks a free one)
    real = srv.server_address[1]  # the port it got
    Handler.panel = panel  # every request thread shares this one panel
    Handler.hosts = {f"127.0.0.1:{real}", f"localhost:{real}"}  # this PC only
    Handler.origins = {f"http://127.0.0.1:{real}", f"http://localhost:{real}"}  # the page's own origins, for writes
    srv.daemon_threads = True  # a stuck request never holds the exit
    log.info("panel on http://127.0.0.1:%s, workspace %s", real, panel.ws.root)  # where it runs, for the log
    if ready:  # the caller wants the bound server before serving starts
        ready(srv)  # it learns the port
    return srv  # the caller runs serve_forever()


def main(argv: list | None = None) -> int:  # the command line; argv lets a caller pass its own
    ap = argparse.ArgumentParser(prog="offerowl panel", description="Open Offerowl's local web panel.")  # named as the launcher calls it
    # the environment may set the port too, for a launcher or a container
    ap.add_argument("--port", type=int, default=int(os.environ.get("OFFEROWL_PANEL_PORT") or PORT), help=f"port on 127.0.0.1 (default {PORT})")
    ap.add_argument("--host", default="127.0.0.1", help=argparse.SUPPRESS)  # 0.0.0.0 only inside a container
    ap.add_argument("--workspace", type=Path, default=None, help="the workspace folder (default: the data folder's)")  # over the saved one
    ap.add_argument("--data", type=Path, default=None, help=argparse.SUPPRESS)  # tests
    ap.add_argument("--open", action="store_true", help="open the panel in the browser")  # no address to copy by hand
    a = ap.parse_args(argv)  # None reads the real command line
    srv = serve(a.port, a.host, a.data, a.workspace)  # bound
    url = f"http://127.0.0.1:{srv.server_address[1]}/"  # its address
    print(url, flush=True)  # for whoever started it
    if a.open:  # --open was given
        import webbrowser  # only when asked
        webbrowser.open(url)  # the system's default browser
    try:  # Ctrl+C ends it quietly
        srv.serve_forever()  # until stopped
    except KeyboardInterrupt:  # Ctrl+C in the terminal
        pass  # a normal stop, no traceback
    return 0  # a clean exit


if __name__ == "__main__":  # run as a script, not imported
    raise SystemExit(main())  # main's answer is the exit code
