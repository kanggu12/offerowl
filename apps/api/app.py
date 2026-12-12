"""Offerowl's composition root: the API object of one running panel. It builds the core (the workspace) and what the
services keep for the panel's life (the profile's facts, the agent's card, the applications' fits, the task runner made
of every service's task part), keeps the pieces they all share (the settings, the job a request names, the state the
panel polls, composed of every service's part of it) and hands itself to the services, which take it as `api`. It does
no work of its own: every action is a service's (apps/api/services), and the gateway (routes.py) maps the paths to them;
nothing here knows about HTTP.

Every change goes through Workspace.change(), so one undo takes it back and the history lists it.
"""
from __future__ import annotations

import contextlib  # a job read that a deletion may overtake
import json  # settings.json read as it is, a damaged one included
import logging  # the panel's log
import os  # environment
import re  # the local model server's address
import sys  # paths
import threading  # the agent card's first look
import time  # how old the last state made for a poll is
from pathlib import Path  # paths

from .core.routing import text_field  # a request's text, or refused
from .core.workspace import STAGES, Workspace, read_words, today, write_json  # files, undo, the board's columns, the day
from .services import applications, documents, library, profile  # the services the state is made of
from .services.agent import BACKENDS, AgentCard, finished_runs  # the agent card, and the finished runs the page lists
from .services.documents import DECK_STYLES, FORMS, THEMES  # the choices a document offers
from .services.profile import Facts, problems  # facts and the profile
from .tasks import Tasks  # long tasks
import market  # noqa: E402  src/market.py (on the path the services set): what each edition prints, the documents' colour packs

log = logging.getLogger("offerowl.api")  # the panel's log
ROOT = Path(__file__).resolve().parents[2]  # the repository (or the app's bundle)
API_VERSION = 1  # the /api/v1 paths
GENERAL = "-general"  # the folder of the edition with no job; a company name never makes a leading dash
# What the person named when starting Offerowl (a compose file, a Helm value, a shell). Read once, here, since
# Tasks.backend later writes these names for src/llm.py. It keeps a local model from being replaced by an agent found on the PC.
START = {"backend": os.environ.get("OFFEROWL_LLM", "").strip(), "llm_url": os.environ.get("OFFEROWL_LLM_URL", "").strip(),
         "llm_model": os.environ.get("OFFEROWL_LLM_MODEL", "").strip()}
SETTING_KEYS = ("lang", "theme", "backend", "agent", "form", "deck_style", "style", "llm_url", "llm_model", "export_extras", "export_pptx",
                "desk_portfolio", "photo", "corners", "deck_max_mb", "motion",
                "langs", "deck", "doc_theme", "editions")  # what POST /api/v1/settings changes: a request names one at least
EDITION_LANGS = ("ko", "en")  # the languages an edition is made in, in the order a run makes them


def data_dir() -> Path:
    """The app's data folder (OFFEROWL_DATA_DIR overrides it): %LOCALAPPDATA%\\Offerowl, ~/Library/Application
    Support/Offerowl, or $XDG_DATA_HOME/offerowl (~/.local/share/offerowl). The same rule as apps/desktop/app.py."""
    if os.environ.get("OFFEROWL_DATA_DIR"):  # tests and portable setups
        return Path(os.environ["OFFEROWL_DATA_DIR"]).expanduser().resolve()  # a ~ means the home folder; a relative path stays where it was given
    if sys.platform == "win32":  # Windows keeps app data per user, not roaming
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "Offerowl"  # its usual place when unset
    if sys.platform == "darwin":  # macOS has its own folder for app data
        return Path.home() / "Library" / "Application Support" / "Offerowl"  # where Mac apps keep their files
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "offerowl"  # Linux: the XDG rule


class Api:
    """Everything one running Offerowl holds: the settings, the workspace, the facts, the agent card, the fits, the tasks,
    and the state the panel polls. The services take it as `api` and do the work."""

    def __init__(self, data: Path, workspace: Path | None = None):  # workspace: --workspace, else the saved setting
        self.data = Path(data)  # settings and logs
        self.data.mkdir(parents=True, exist_ok=True)  # the first start has no folder yet
        self.settings_file = self.data / "settings.json"  # the app's settings
        self.start = {k: v for k, v in START.items() if v and (k != "backend" or v in BACKENDS)}  # a change in the menu takes a value out
        ws_dir = workspace or Path(self.settings().get("workspace") or self.data / "workspace")  # the path setting
        try:  # a restore stopped between its two renames left no workspace: finished (or undone) before an empty one is made
            library.backup.recover(Path(ws_dir))
        except OSError:  # a folder another program holds (Windows): the folders stay as they are for the next start
            log.exception("a restore stopped half way was not put back")
        self.ws = Workspace(ws_dir)  # the person's files
        try:  # a workspace from before 0.15.0 names jobs in Hangul, so its addresses did too: renamed once, the old names kept as aliases
            moved = self.ws.ascii_job_ids()
            if moved:
                log.info("job ids made ASCII: %s", moved)
        except (OSError, ValueError):  # a folder another program holds open (Windows): tried again at the next start
            log.exception("job ids not made ASCII yet")
        try:  # a restore or a backup download killed partway leaves files beside the workspace: gone at the start
            library.backup.sweep_leftovers(self.ws)  # the library's backup writes them
        except OSError:  # a folder another program holds (Windows): tried again at the next start
            log.exception("leftovers of a killed restore not swept")
        self.facts = Facts(self.ws)  # facts and the profile
        self.card = AgentCard(self.settings)  # the agent card
        self.tasks = Tasks(self.ws, self.facts, self.card)  # long tasks
        self._in_flight = 0  # requests being answered now (Router.handle counts them): the fits are made between them
        self._in_flight_lock = threading.Lock()  # request threads begin and end at the same time
        self.fits = applications.Fits(self.ws, self.facts, quiet=self.quiet)  # the applications' fits, kept per posting and profile
        self._state_gen = 0  # bumped by every write: a read made before it is never answered after it
        self._state_cv = threading.Condition()  # one read of each kind made at a time: the ones that come meanwhile take its answer
        self._making: set = set()  # the shared reads being made now ("state", "tracker", ...)
        self._last: dict = {}  # name -> (writes seen when it began, answer, when it began, the tasks then): the last one made
        self._settings_lock = threading.Lock()  # two changes of the settings at once (two quick switches) never lose one
        self.restoring = threading.Lock()  # one restore at a time (the Library's backup, and the Trash's folders kept aside)
        threading.Thread(target=self.card.refresh, kwargs={"force": True}, daemon=True, name="agent").start()  # first look
        threading.Thread(target=self.tasks.letter_pages_all, daemon=True, name="letters").start()  # the pages of letters brought in before the build drew them
        self.fits.warm()  # every job's fit kept for this profile read, the others made, in the background between requests
        threading.Thread(target=self.tasks.sweep_engine, daemon=True, name="task-engine-sweep").start()  # what a build stopped half way left in the engine's folder (a task's name: what waits for the background waits for it)

    def saved_settings(self) -> dict:
        """settings.json as an object: {} when it is missing, does not parse, or holds anything but an object. A list or a word
        there stopped the panel at every start (TypeError in settings()); the file itself is left as it is until a change of
        the settings, which keeps it beside as settings.json.bad first (keep_bad_settings)."""
        try:
            s = json.loads(read_words(self.settings_file))  # the saved choices (a moment's refusal on Windows read as none, and the next change wrote the defaults over them)
        except (OSError, ValueError, RecursionError):  # missing, unreadable, not JSON, not UTF-8
            return {}
        return s if isinstance(s, dict) else {}  # [1, 2], "text", null: no choices

    def keep_bad_settings(self) -> None:
        """Before a write replaces settings.json: a file there that does not read as settings is copied beside it as
        settings.json.bad (or .bad-2 and on, when an earlier damaged one holds that name), and the log says so. The write put
        the defaults over every other choice the person had, and the damaged file was gone with them."""
        f = self.settings_file  # the settings
        try:
            raw = f.read_bytes()  # as it is on disk
        except OSError:  # not there, or not readable at all: nothing to keep
            return
        try:
            if isinstance(json.loads(raw.decode("utf-8")), dict):  # settings, as written: nothing to keep aside
                return
        except (ValueError, RecursionError):  # not JSON, not UTF-8, nested past reading
            pass  # read below as no settings: kept
        if not raw.strip():  # an empty file holds nothing to keep
            return
        bad, n = f.with_name(f.name + ".bad"), 2  # beside it
        while bad.exists() and bad.read_bytes() != raw:  # an earlier damaged file of other bytes keeps its name
            bad, n = f.with_name(f"{f.name}.bad-{n}"), n + 1  # the next name free
        if not bad.exists():  # the same bytes kept already: once is enough
            bad.write_bytes(raw)  # a copy: settings.json stays until the write replaces it whole
        log.warning("settings.json did not read as settings; kept as %s", bad.name)  # where to look for the choices it held

    def settings(self) -> dict:
        """The app's settings: language, theme, backend and the local server's address. The language and the theme are there
        once the person picked one (in any browser): every browser of the panel follows them then, and keeps its own until
        then (apps/panel/static/app.js followLook), so a default here would undo a choice a browser kept on its own before 0.16.3."""
        s = self.saved_settings()  # saved choices
        return {"backend": os.environ.get("OFFEROWL_PANEL_BACKEND", "auto"),  # tests preset the backend
                "llm_url": "", "llm_model": "", **s, **self.start}  # defaults under the saved choices, what was named at the start over both

    def _set_settings_locked(self, req: dict) -> bool:
        """set_settings' reading, checking and writing of settings.json, under its lock. True when the portfolio kept on the
        Desktop was just turned on, or its size changed while it is on."""
        if not any(k in req for k in SETTING_KEYS):  # a request that names no setting changed nothing and was answered ok
            raise ValueError("settings")
        s = self.saved_settings()  # saved choices
        # each setting's type: a value of the wrong type is refused with the setting's name; a string the page no longer
        # offers (a stale page's form) is left as before, ignored, so the rest of that request still applies
        text = ("lang", "theme", "backend", "agent", "form", "deck_style", "style", "llm_url", "llm_model", "motion", "doc_theme")  # strings
        flags = ("export_extras", "export_pptx", "desk_portfolio", "photo", "deck")  # booleans
        editions = self._editions_of(req) if "editions" in req else None  # the editions' own choices, checked whole before anything is kept
        if "langs" in req and (not isinstance(req["langs"], list) or not req["langs"] or any(x not in ("ko", "en") for x in req["langs"])):  # one edition at least, of the two there are
            raise ValueError("langs")
        for k in text:
            if k in req and not isinstance(req[k], str):
                raise ValueError(k)  # 400 bad_request, what names the setting
        for k in flags:
            if k in req and not isinstance(req[k], bool):
                raise ValueError(k)
        if "corners" in req and req["corners"] is not None and not isinstance(req["corners"], str):  # a string, or null to clear
            raise ValueError("corners")
        if "deck_max_mb" in req and req["deck_max_mb"] is not None and (isinstance(req["deck_max_mb"], bool) or not isinstance(req["deck_max_mb"], (int, float))
                                                                   or not 0 < req["deck_max_mb"] <= 1000):  # a size a file can be held to, or null to clear: -5, 0 and 99999 were answered ok and kept nothing
            raise ValueError("deck_max_mb")
        if isinstance(req.get("llm_url"), str) and req["llm_url"].strip() and not re.fullmatch(r"https?://[^\s/?#]+[^\s]*", req["llm_url"].strip(), re.I):  # a local model server is reached over HTTP:
            raise ValueError("llm_url")  # file:///etc/passwd and "x" were kept and shown; empty clears it
        if req.get("lang") in ("auto", "ko", "en"):  # only a language the page offers
            s["lang"] = req["lang"]  # kept for the next start
        if req.get("theme") in ("auto", "light", "dark"):  # only a theme the page draws
            s["theme"] = req["theme"]  # kept for the next start
        if req.get("motion") in ("auto", "on", "off"):  # the page's motion, the person's as the theme is (every browser follows it)
            s["motion"] = req["motion"]
        choice = req.get("backend") if req.get("backend") in BACKENDS else None  # only a backend the menu offers
        if choice == "none" and self.settings()["backend"] != "none":  # "No agent" picked from the list: remembered as the switch does,
            s["backend_on"] = self.settings()["backend"]  # so "on" brings back the agent just used, not "auto"
        if req.get("agent") == "off":  # the switch: off, and it remembers what it switched off
            now = self.settings()["backend"]  # the choice in force
            if now != "none":  # switching off twice keeps the first choice
                s["backend_on"] = now  # what the switch brings back
            choice = "none"  # no agent
        elif req.get("agent") == "on":  # the switch: back to what it was, so a local model is not lost on the way
            choice = s.get("backend_on") or "auto"  # never switched off: look for one
        if choice:  # the menu or the switch chose
            s["backend"] = choice  # the agent the tasks will call
            self.start.pop("backend", None)  # from here on the choice wins over what was named at the start
            self.card.look_again()  # look again with the new choice
        if req.get("form") in FORMS:  # only a form the resume has
            s["form"] = req["form"]  # kept for the next build
        if req.get("deck_style") in DECK_STYLES:  # only a look the deck has
            s["deck_style"] = req["deck_style"]  # kept for the next build
        if isinstance(req.get("export_extras"), bool):  # Word and text files on the Desktop too, or the PDFs alone
            s["export_extras"] = req["export_extras"]
        if isinstance(req.get("export_pptx"), bool):  # the portfolio as a PowerPoint file too: a setting of its own, since it is
            s["export_pptx"] = req["export_pptx"]  # a picture of each page that the person asks for, not a file the typesetting already wrote
        turned_on = req.get("desk_portfolio") is True and s.get("desk_portfolio") is not True  # the portfolio kept on the Desktop, just asked for
        if isinstance(req.get("desk_portfolio"), bool):  # the general edition's portfolio kept on the Desktop after every build that passes
            s["desk_portfolio"] = req["desk_portfolio"]
        size = s.get("deck_max_mb")  # the size that portfolio was held to (apps/api/services/documents/delivery.py), to see a change
        if "deck_max_mb" in req and req["deck_max_mb"] is None:  # cleared: the deck goes as it was made
            s.pop("deck_max_mb", None)
        elif isinstance(req.get("deck_max_mb"), (int, float)) and not isinstance(req["deck_max_mb"], bool) and 0 < req["deck_max_mb"] <= 1000:  # a size in MB a file can be held to
            s["deck_max_mb"] = req["deck_max_mb"]
        turned_on = turned_on or (s.get("desk_portfolio") is True and s.get("deck_max_mb") != size)  # a new size: the copy kept is made again now
        if "corners" in req and req["corners"] is None:  # cleared: rounded corners, as the documents always had them
            s.pop("corners", None)
        elif req.get("corners") in ("round", "square"):  # the corners of the figures, the logo tiles and the built-in deck (Tasks.corners)
            s["corners"] = req["corners"]
        if isinstance(req.get("photo"), bool):  # the photo on the resume, or not
            s["photo"] = req["photo"]  # kept for the next build
        if "langs" in req:  # the editions a run makes: Korean, English or both (missing: both, as every workspace had them)
            langs = req["langs"]  # a list of language codes
            if not isinstance(langs, list) or not langs or any(x not in EDITION_LANGS for x in langs):  # "ko", [], ["fr"] and ["ko", 1] keep nothing
                raise ValueError("langs")  # 400 bad_request, what names the setting
            s["langs"] = [x for x in EDITION_LANGS if x in langs]  # in the run's order, each once
        if isinstance(req.get("deck"), bool):  # a portfolio deck with the documents, or the resume alone (missing: a deck)
            s["deck"] = req["deck"]  # every build reads it (task_build.py), the run's figures step too
        if isinstance(req.get("doc_theme"), str) and req["doc_theme"] in market.themes():  # the documents' colour pack, the person's as the theme is
            s["doc_theme"] = req["doc_theme"]
        if editions is not None:  # each edition's own choices, laid over the ones kept
            kept = s.get("editions") if isinstance(s.get("editions"), dict) else {}  # what was chosen before
            for lang, mine in editions.items():  # each edition named
                now = dict(kept.get(lang) or {}) if isinstance(kept.get(lang), dict) else {}
                for k, v in mine.items():  # each key named: a value sets it, null goes back to the edition's default
                    if v is None:
                        now.pop(k, None)
                    else:
                        now[k] = v
                kept[lang] = now
            s["editions"] = {lang: v for lang, v in kept.items() if v}  # an edition with nothing chosen says nothing
        if isinstance(req.get("style"), str) and (req["style"] == "default" or req["style"] in profile.style_names(self)):  # the writing rules: the shipped pack, or one of the workspace's own
            s["style"] = req["style"]  # every draft and check uses it from now on (Tasks.style_spec)
        for k in ("llm_url", "llm_model"):  # the local model server's address and model
            if isinstance(req.get(k), str):  # a missing or odd value leaves it as it was
                s[k] = req[k].strip()[:300]  # trimmed and bounded
                self.start.pop(k, None)  # the menu wins from here on
                self.card.look_again()  # whether the new address answers is said now, not at the next minute's look
        self.keep_bad_settings()  # a damaged file is kept beside before the write replaces it
        write_json(self.settings_file, s)  # saved
        return turned_on

    @staticmethod
    def _editions_of(req: dict) -> dict:
        """The editions' own choices of a request ({"ko": {key: value or null}, "en": {...}}), every key and value one an
        edition takes (src/market.py KEYS and valid), else refused "editions" whole."""
        eds = req.get("editions")  # as sent
        if not isinstance(eds, dict) or not eds or any(lang not in market.LANGS or not isinstance(mine, dict) for lang, mine in eds.items()):
            raise ValueError("editions")
        for mine in eds.values():  # each edition's keys
            if any(k not in market.KEYS or (v is not None and not market.valid(k, v)) for k, v in mine.items()):  # a key no edition has, or a value it does not take
                raise ValueError("editions")
        return eds

    def set_settings(self, req: dict) -> dict:
        """Change the settings that were sent (each one checked)."""
        with self._settings_lock:  # read, changed and written as one: a second change waits for the first
            turned_on = self._set_settings_locked(req)
        if turned_on:  # an edition that passed already goes there now, not at the next build: as a task, so the request answers at once (shrinking a deck took 5 to 11 s inside it)
            desk = documents.desktop_dir()  # the Desktop of this moment: the task runs later, when the environment may name another (a test's
            # own Desktop is gone by then and the person's real one would be written: 0.16.1 left twelve test PDFs on a real Desktop)
            self.tasks.start("portfolio:desk", self._keep_portfolios, desk)  # a second change while it runs is covered by that run's own look at the settings
        return self.settings()  # with the defaults filled in again

    def _keep_portfolios(self, desk=None) -> None:
        """The task of set_settings: the general edition's portfolio kept on the Desktop of the request, in each language made."""
        for lang in ("ko", "en"):  # each language made
            try:
                documents.keep_portfolio(self.tasks, lang, desk)  # nothing when that edition was never made or did not pass
            except OSError as exc:  # a Desktop that cannot be written: the next build tries again
                log.warning("portfolio not kept on the Desktop: %s", exc)  # for the log only

    def job_in(self, req: dict) -> str | None:
        """The job a request names, or None when it names none (the general edition)."""
        return self.need_job(req) if req.get("job") else None  # checked like any job

    def need_job(self, req: dict) -> str:
        """The job a request names, checked. A job or an edition in the Trash is refused like one that is not there: nothing
        is made, changed or started for it until it is put back (the Library's Trash), so no task writes into a folder on its way out."""
        jid = text_field(req, "job")  # which job: an id, never a number or a list made into one
        if jid == GENERAL:  # the edition with no job: a folder with no card on the board
            return jid
        jid = self.ws.resolve_job(jid)  # an id from before a rename (an old address) finds the job
        st = self.ws.job(jid) if jid else None  # its card (a made-up id is refused by job_dir)
        if not st or st.get("removed"):  # no such job, or one in the Trash
            raise ValueError("job")  # answered as bad_request
        return jid  # it exists

    @contextlib.contextmanager
    def gone_meanwhile(self, jid: str):
        """Read one job, and leave it out when it was deleted for good while it was read (removed.py takes its folder away
        under the workspace's lock, which a read of the state does not take). Any other error is a bug and says so."""
        try:
            yield
        except (ValueError, OSError):  # its id refused by job_dir, or a file of it gone between a look and a read
            if jid not in self.ws.gone:  # not a deletion: as it was
                raise

    def state(self) -> dict:
        """Everything the page draws, in one answer. The tasks are read first: a task writes its files before it says it has
        ended, so what is read after them is at least as new, and one answer never says a task is done beside what was there
        before it ran (read last, an analysis that ended while the rest was read came back "done" with the words' old plan).
        The facts come as their counts and a stamp: the rows are most of the bytes and only the profile view draws them, from
        /api/v1/facts when the stamp changes."""
        with self.tasks.one_read():  # the deck source's stamp worked out once for every edition, not once per edition
            return self._state()

    POLL_REUSE_S = 1.0  # seconds a read made for a poll answers the next ones, while nothing is written and no task runs

    def state_for_poll(self) -> dict:
        """The state for a page's poll (GET /api/v1/state), as shared() makes it: five tabs polling at once made five states,
        and every tab's poll made a whole state, 70 ms each with 177 applications, though nothing had changed."""
        return self.shared("state", self.state)

    def shared(self, name: str, make):
        """A read that many ask for at once and that is the same for all of them (the state, the board, the jobs, the Library,
        Insights): one is made at a time, and requests that come while it is made wait for it and take its answer, unless
        something was written since it began; one that comes within POLL_REUSE_S of the last one made takes that very answer
        when nothing was written since, no task runs and none changed. 60 requests for the board at once took 45 s and 60 for
        the Library 93 s, each made anew beside the others; one Library left 64 abandoned requests holding every slot. Never
        older than the request by more than a second and one making. The answer is shared: a caller never changes it."""
        with self._state_cv:
            last = self._last.get(name)  # the last one made
            if last is not None and last[0] == self._state_gen and time.monotonic() - last[2] < self.POLL_REUSE_S and self._tasks_still(last[3]):  # nothing moved since
                return last[1]
            while name in self._making:  # one is being made: wait for it
                self._state_cv.wait(timeout=30)
                last = self._last.get(name)
                if last is not None and last[0] == self._state_gen:  # made from what is there now
                    return last[1]
            self._making.add(name)
            gen, began = self._state_gen, time.monotonic()
        out, tasks = None, None
        try:
            tasks = self.tasks.state()  # first: a task writes its files before it says it ended, so what is read after is as new
            out = make()
            return out
        finally:  # the next one goes on, with this one's answer or making its own
            with self._state_cv:
                self._making.discard(name)
                self._last[name] = (gen, out, began, tasks) if out is not None else None
                self._state_cv.notify_all()

    def _tasks_still(self, then: dict | None) -> bool:
        """No task runs, and the tasks are as they were then: one that ran or ended since wrote files no write counted."""
        now = self.tasks.state()  # every task's record, a copy
        return now == then and not any((v or {}).get("state") == "running" for v in now.values())

    def request_began(self) -> None:
        """A request is being answered (Router.handle): the fits made in the background wait for it."""
        with self._in_flight_lock:
            self._in_flight += 1

    def request_ended(self) -> None:
        """That request was answered."""
        with self._in_flight_lock:
            self._in_flight = max(0, self._in_flight - 1)

    def quiet(self) -> bool:
        """No request is being answered now."""
        return self._in_flight == 0

    def state_dirty(self) -> None:
        """A write happened: the next state is made anew (never one from before it)."""
        self._state_gen += 1

    def _state(self) -> dict:
        """state, inside one read."""
        tasks = self.tasks.state()  # first, as the docstring says
        prof = self.facts.profile()  # the profile
        prefs = self.ws.prefs()  # the job in view, the guide
        jobs = applications.jobs_view(self)  # the jobs
        pick = prefs.get("job")  # the job chosen to be in view, or the general edition
        editions = documents.editions_view(self)  # the named general editions
        current = applications.job_in_view(pick, jobs, editions)  # that job, the general edition when it was chosen, or the newest job when the chosen one is gone
        undo_id, undo_label = self.ws.newest()  # what the undo key takes back, and its name: a toast's Undo sends the name, so it never takes back a later change
        return {  # one answer redraws the whole page
            "app": "offerowl", "api": API_VERSION, "version": app_version(), "system": "win" if sys.platform == "win32" else "mac" if sys.platform == "darwin" else "linux",  # what the page calls this computer
            "settings": self.settings(), "styles": profile.style_names(self), "blind": profile.blind_view(self), "desk": documents.desk_view(self), "photo": profile.photo_state(self), "agent": self.card.card(), "agent_calls": self.card.calls(), "materials": profile.materials_now(self),
            "facts": profile.facts_summary(self), "details": self.facts.details(), "draft": profile.draft_view(prof), "problems": problems(prof),
            "jobs": jobs, "job": current, "general": documents.general_view(self), "editions": editions, "tasks": tasks, "runs": finished_runs(self.ws), "onboarding": profile.onboarding(self),
            "english": bool(self.tasks.english_for(current)), "profile_lang": self.tasks.profile_lang(), "engine": self.tasks.engine_ready(),
            "engine_needs": list(self.tasks.engine_needs),  # what the browser renderer lacks, when "engine" says so
            "renderer": self.tasks.renderer_in_use(),  # "html" (this PC's browser) or "container", for the guide's words
            "features": {"cover": self.tasks.cover_available(), "interview": self.tasks.interview_available()},
            "undo": undo_label, "undo_id": undo_id, "history": self.ws.history_count(),  # the steps counted by their files' names, not read
            "removed": library.removed_counts(self),  # what the Trash holds, by kind: put back or deleted for good there
            "themes": list(THEMES), "stages": list(STAGES),
            "looks": {lang: market.edition_defaults(lang, prof, self.settings()) for lang in market.LANGS},  # what each edition prints now (src/market.py): the Settings' Editions block shows it
            "today": today(), "due": applications.due(jobs), "open": prefs.get("open")}  # the step an entry point asked to open first (apps/panel/review.py opens the facts)

_VERSION = None  # read once: it changes only with a new copy of Offerowl


def app_version() -> str:
    """Offerowl's version for the bar beside the wordmark, from the one place it is written (src/version.py read_version,
    which the MCP server reads too): the API never imports the MCP server, which sits above it."""
    global _VERSION
    if _VERSION is None:
        if str(ROOT / "src") not in sys.path:  # the engine's flat modules (the services put them on the path; said here too)
            sys.path.insert(0, str(ROOT / "src"))
        from version import read_version  # noqa: E402  src/version.py
        _VERSION = read_version()
    return _VERSION
