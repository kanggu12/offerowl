"""The API's long tasks, each in a thread of its own: reading material (src/ingest.py), the posting analysis
(src/draft.py task_jd, or the fit by words without an agent), the English profile (src/draft.py task_translate), making
the typeset documents (src/resume.py's build, build_deck and the document checks), the cover letter (src/cover.py, called
in this process), the interview kit (src/interview, in this process), tailoring all three for a job at once, and
regenerating one sentence from its evidence.

A task's state is kept in memory for the panel to show: running with its current step, done with its result, or an
error with a code the panel words in either language and one fix. Long engine output goes to the panel's log, never
to the screen (no file paths or commands on screen).
"""
from __future__ import annotations

import contextlib  # one read of the state, its stamps worked out once (Tasks.one_read)
import json  # files
import logging  # the panel's log
import os  # environment for the engine
import re  # parsing engine output
import sys  # the engine on the import path
import threading  # one thread per task
import time  # task times
from pathlib import Path  # paths

ROOT = Path(__file__).resolve().parents[2]  # the repository (or the app's bundle)
sys.path.insert(0, str(ROOT / "src"))  # the engine's flat modules

from .facts import FACT_FILES, Facts  # noqa: E402  facts and the profile
from .core.workspace import Workspace, read_json, write_json  # noqa: E402  files
from .core.stamps import content_hash, file_hash, file_stamp  # noqa: E402  the stamps and hashes (apps/api/core/stamps.py)
from .services.applications import Analyses, AnswerTasks  # noqa: E402  the applications' parts: the posting analysis, the answers
from .services.documents import Builds, Comparisons, Drafting, Exports, OwnEdition  # noqa: E402  the documents' parts: builds, checks across documents, drafts, export, own editions
from .services.interview import Kits  # noqa: E402  the interview's part: the kits and the talk

log = logging.getLogger("offerowl.panel")  # the panel's log


class Tasks(OwnEdition, Kits, Exports, AnswerTasks, Analyses, Comparisons, Builds, Drafting):
    """Every long task of one panel. state() is what the panel shows. Each service's part adds its tasks and the state they
    keep (its own __init__, run in turn by the super() call below)."""

    def __init__(self, ws: Workspace, facts: Facts, card):
        self.ws, self.facts, self.card = ws, facts, card  # the workspace, its facts, the agent card
        self.state_lock = threading.Lock()  # guards self.tasks (lock() is the submitted-copy action)
        self.tasks: dict[str, dict] = {}  # key -> {"state", "step", "error", "result", "t"}
        self.model_lock = threading.Lock()  # one model task at a time: the backend is set in the environment
        self.read_texts = {}  # material id -> the text its last reading found (the run's contact step looks for the name in it)
        self.standin = None  # the stand-in server, started when the stand-in backend is used
        # what the person's environment said at the start: a local model's address and name are set here while one is in use,
        # and these come back when another backend is chosen (codex takes OFFEROWL_LLM_MODEL as its -m)
        self.env0 = {k: os.environ.get(k) for k in ("OFFEROWL_LLM_URL", "OFFEROWL_LLM_MODEL")}
        self.unstick()  # a file left "reading" by a reading that never ended (the app was closed, or it broke)
        self._one = threading.local()  # per request thread: the stamps one read of the state already worked out (one_read)
        self._lang = (None, "")  # (the profile file's stamp, its language): profile_lang reads the profile again only when it changed
        self.autopilot_stop = threading.Event()  # the person asked a run of apps/api/autopilot.py to stop
        self.autopilot_next = None  # a run asked for while one ran: it starts when that one ends (autopilot.chain)
        self.run_no = 0  # counts the tasks started, so a finished thread never ends the next run of its key
        super().__init__()  # each service's part: its locks, its memories, the stand-ins a test sets

    # ------------------------------------------------------------------ bookkeeping

    def state(self) -> dict:
        """A copy of every task's state."""
        with self.state_lock:  # a copy taken under the lock
            return json.loads(json.dumps(self.tasks))  # deep copy, JSON-safe

    def _set(self, key: str, **values) -> None:
        """Change one task's state."""
        with self.state_lock:  # one writer at a time
            self.tasks.setdefault(key, {}).update(values, t=time.time())  # merged, stamped

    def busy(self, key: str) -> bool:
        """The task is running now."""
        with self.state_lock:  # read under the lock
            return (self.tasks.get(key) or {}).get("state") == "running"  # running, not done or failed

    def start(self, key: str, fn, *args) -> bool:
        """Run fn(*args) in a thread as task `key`. False when it is already running."""
        with self.state_lock:  # check and mark in one step
            if (self.tasks.get(key) or {}).get("state") == "running":  # a second click must not start a twin
                return False  # one at a time per key
            self.run_no += 1  # this task's number
            no = self.run_no  # kept in its record
            self.tasks[key] = {"state": "running", "step": "queued", "t": time.time(), "run": no}  # shown at once

        threading.Thread(target=self._run, args=(key, no, fn, args), name=f"task-{key}", daemon=True).start()  # in the background
        return True  # started

    def _run(self, key: str, no: int, fn, args) -> None:
        """Task `key`'s body, run number `no`: fn sets done or error itself; one that returns without saying is done, and
        one that raises is an error with a retry, its trace in the log."""
        try:
            fn(*args)  # the task sets done or error itself
            with self.state_lock:  # read and written in one step
                rec = self.tasks.get(key) or {}  # the record now
                if rec.get("state") == "running" and rec.get("run") == no:  # still this task, and it returned without saying
                    rec.update(state="done", t=time.time())  # a task that set nothing counts as done
        except (Exception, SystemExit) as exc:  # a bug, or a tool that stopped with a message: shown as an error with a retry, logged in full
            log.exception("task %s failed", key)  # the trace goes to the log, not the page
            self._set(key, state="error", error={"code": "unexpected", "detail": type(exc).__name__})  # the page gets a code and a retry

    def forget_tasks_of(self, job_id: str) -> None:
        """A job deleted for good (the Trash): what its tasks said goes from the records, so no record names it."""
        with self.state_lock:  # the records change under their lock
            for k in [k for k in self.tasks if k.endswith(":" + job_id)]:  # analyze:<job>, build:<job> and the rest
                self.tasks.pop(k, None)

    def run_here(self, key: str, fn, *args, wait_s: float = 900) -> bool:
        """Run fn(*args) in this thread as task `key`, the way start() runs it in a thread of its own: the page sees it
        running, and a start of the same key meanwhile is refused (a build the page asks for while tailoring typesets the
        same edition would write its folder twice at once). A run of the key already going (a build the page started) is
        waited for, up to wait_s. False when it never got its turn."""
        deadline = time.time() + wait_s  # how long a running twin is waited for
        while True:
            with self.state_lock:  # check and mark in one step, as start() does
                if (self.tasks.get(key) or {}).get("state") != "running":  # its turn
                    self.run_no += 1  # this run's number
                    no = self.run_no
                    self.tasks[key] = {"state": "running", "step": "queued", "t": time.time(), "run": no}  # shown at once
                    break
            if time.time() > deadline:  # the other run never ended
                return False
            time.sleep(0.5)  # the other run is still going
        self._run(key, no, fn, args)  # here, not in a thread: the caller goes on once it is done
        return True

    @contextlib.contextmanager
    def turn(self, key: str, *locks):
        """The locks, taken in order. One model task and one rendering run at a time, so a task started meanwhile waits;
        while it does, the page says so (step "waiting_turn") instead of seeming stuck at its start, and its own step comes
        back once the locks are its."""
        held, waited, before = [], False, None  # the locks taken, whether it had to wait, and the step it showed then
        try:
            for lock in locks:
                if not lock.acquire(blocking=False):  # another task has it now
                    if not waited:  # said once, however many locks it waits for
                        with self.state_lock:  # read under the lock
                            before = (self.tasks.get(key) or {}).get("step")  # what the page showed
                        self._set(key, step="waiting_turn")  # the page says it waits its turn
                        waited = True
                    lock.acquire()  # its turn
                held.append(lock)
            if waited:  # the page shows its own step again
                self._set(key, step=before)
            yield
        finally:
            for lock in reversed(held):  # given back, last taken first
                lock.release()

    # ------------------------------------------------------------------ the agent

    def backend(self) -> str:
        """Point src/llm.py at the backend in use and return the name its run() takes ('none' when off)."""
        name = self.card.chosen()  # from the settings
        s = self.card.settings_fn()  # the settings
        if name == "standin":  # tests and the app's check: the stand-in as an OpenAI-compatible server
            if self.standin is None:  # started once, reused after
                from .services.agent import serve_standin  # only now
                self.standin = serve_standin(0)  # a free port
            os.environ["OFFEROWL_LLM_URL"] = f"http://127.0.0.1:{self.standin.server_address[1]}"  # llm.py reads it per call
            os.environ["OFFEROWL_LLM_MODEL"] = "standin"  # the model name the stand-in ignores
            name = "openai-compat"  # llm.py reaches the stand-in this way
        elif name == "openai-compat":  # a local model server
            os.environ["OFFEROWL_LLM_URL"] = s.get("llm_url", "")  # the address from the menu
            os.environ["OFFEROWL_LLM_MODEL"] = s.get("llm_model", "") or "default"  # a name is required by the request
        else:  # an agent CLI, or none: the local model's values go, and what the start was given comes back
            for k, v in self.env0.items():
                if v is None:
                    os.environ.pop(k, None)  # not set at the start
                else:
                    os.environ[k] = v  # set at the start, by the person
        os.environ["OFFEROWL_LLM"] = name  # draft.py's calls take no backend argument; the OFFEROWL_ name wins in llm.py
        return name  # what ingest.extract takes

    # ------------------------------------------------------------------ 1. reading material

    def ingest(self, mids: list[str]) -> bool:
        """Read the listed materials and add the facts found (task "ingest")."""
        return self.start("ingest", self._ingest, list(mids))  # a copy of the ids: the caller's list may change

    def unstick(self, mids=None) -> None:
        """Files still marked "reading" go back to "new" (all of them, or those named): no reading is running for them, and
        the row would otherwise turn forever. They can be read again."""
        for m in self.ws.all_materials():  # every record, removed ones too
            if m.get("state") == "reading" and (mids is None or m.get("id") in mids):
                self.ws.update_material(m["id"], state="new")  # not read

    def _ingest(self, mids: list[str], stop=None) -> None:
        try:
            self._read(mids, stop)  # the reading itself
        except BaseException:  # it broke or was stopped hard: no file of it stays "reading"
            self.unstick(mids)
            raise  # the task records the error as before

    def _read(self, mids: list[str], stop=None) -> None:
        import ingest  # src/ingest.py
        recs = {m["id"]: m for m in self.ws.materials() if m["id"] in mids}  # the materials asked for
        fresh = {mid for mid, m in recs.items() if m.get("state") == "new" and "removed" not in m}  # added for this reading (never read, never put back): its undo takes them off the list
        profiles = [m for m in recs.values() if m["kind"] == "profile"]  # Offerowl profile files
        files = [m for m in recs.values() if m["kind"] != "profile"]  # everything else goes to the agent
        for m in recs.values():  # every file shows that it is being read
            self.ws.update_material(m["id"], state="reading", error="")  # shown at once
        by_mid, errors = {}, []  # imported profiles per material, problems
        for m in profiles:  # read as they are: no agent
            try:
                doc = json.loads(self.ws.material_path(m).read_text(encoding="utf-8"))  # the profile
                import review  # the profile's shape rules
                review.normalize(json.loads(json.dumps(doc)))  # a broken profile stops here, not at the build
                by_mid[m["id"]] = ("profile", doc)  # imported below, inside the undo step
            except (OSError, ValueError) as exc:  # unreadable or not the profile shape
                log.warning("profile %s unreadable: %s", m["id"], exc)  # the reason for the log
                self.ws.update_material(m["id"], state="error", error="profile_invalid")  # the page names the problem and offers removal
        texts, paths = {}, []  # converted text per file, files that have text
        self._set("ingest", step="reading_files")  # the step the page shows
        for m in files:  # turn each file into text first: empty ones need no agent
            p = self.ws.material_path(m)  # its file
            try:
                texts[str(p)] = ingest.to_text(p)  # PDF, Word, slides, text; images and scans through OCR
            except Exception as exc:  # a broken file
                log.warning("material %s unreadable: %s", m["id"], exc)  # the reason for the log
                texts[str(p)] = ""  # treated as a file without text
            self.read_texts[m["id"]] = texts[str(p)]  # kept for the run's contact step
            if texts[str(p)].strip():  # only files with text go to the agent
                paths.append(p)  # to the agent
            else:
                self.ws.update_material(m["id"], state="no_text")  # nothing to read in it
        asked_stop = stop  # the person's stop, from a run (autopilot.py)
        kept, dropped, stop = [], [], None  # facts found, facts without a quote, why the agent stopped
        if paths:  # no file with text: no model call
            self._set("ingest", step="asking_agent", files=len(paths))  # the pill says the agent is reading
            with self.model_lock:  # one model task at a time
                backend = self.backend()  # which agent
                try:
                    kept, dropped = ingest.extract(paths, backend=backend, texts=texts, stop=asked_stop)  # quotes checked against the text
                except ingest.Partial as exc:  # the agent stopped part way, or was never there, or the person stopped it
                    kept, dropped = exc.kept, exc.dropped  # what was read so far stays
                    stop = "stopped" if str(exc) == "stopped" else ("agent_unavailable" if not exc.asked else "agent_stopped")  # none asked: no agent; some asked: it stopped
                    log.info("ingest stopped: %s", exc)  # the reason for the log
        name_of = {str(self.ws.material_path(m)): (m["id"], m["name"]) for m in files}  # file -> material
        new = self.facts.ingest_candidates(kept, lambda f: name_of.get(f, ("", "")))  # panel candidates
        with self.ws.change({"code": "undo_add_material", "n": len(recs)}, FACT_FILES, adopt={"sources/materials.json": fresh}):  # one undo takes it all back, the new files' rows too
            alive = {m["id"] for m in self.ws.materials()}  # a source taken off while it was read brings nothing in
            by_mid = {mid: v for mid, v in by_mid.items() if mid in alive}
            new = [c for c in new if c["source"]["material"] in alive]
            dropped = [d for d in dropped if name_of.get(str((d.get("source") or {}).get("file", "")), ("", ""))[0] in alive | {""}]  # one of no known source stays
            files = [m for m in files if m["id"] in alive]
            count = 0  # facts added
            for mid, (_, doc) in by_mid.items():  # the profile files read earlier
                n = self.facts.import_profile(doc, mid, recs[mid]["name"])  # its items as facts to confirm
                self.ws.update_material(mid, state="done", facts=n)  # its count shows on its row
                count += n  # for the task's total
            count += self.facts.add_candidates(new, dropped)  # facts found by the agent
            for m in files:  # each file's own count and state
                if str(self.ws.material_path(m)) not in [str(p) for p in paths]:  # a file without text was marked already
                    continue  # no text: already marked
                n = sum(1 for c in new if c["source"]["material"] == m["id"])  # its facts
                state = "done" if not stop or n else ("needs_agent" if stop == "agent_unavailable" else "stopped")  # the file's own outcome
                self.ws.update_material(m["id"], state=state, facts=n)  # shown on its row
            self.facts.rebuild()  # the profile follows the facts
        if stop and stop != "stopped":  # an agent problem is the task's error; a stop the person asked for is not
            errors.append(stop)  # kept for the error band
        self._set("ingest", state="error" if errors else "done", step="", added=count,  # the task's end and how many facts came in
                  error={"code": errors[0]} if errors else None)  # the error band's code

    # ------------------------------------------------------------------ 3. the posting analysis


    # ------------------------------------------------------------------ the English profile

    def translate(self, job_id: str | None = None) -> bool:
        """Write the English profile for English editions (task "translate"). When the job's resume draft holds English, only
        what the draft does not hold is translated."""
        return self.start("translate", self._translate, job_id)  # one translation at a time


    def _translate(self, job_id: str | None = None) -> None:
        import draft  # src/draft.py
        src = self.ws.path("profile", "profile.json")  # the Korean profile
        prof = self.facts.profile()  # as it is now
        partial = self.drafted_english(job_id)  # the draft writes most of the words already
        self._set("translate", step="asking_agent")  # the step the page shows
        with self.model_lock:  # one model task at a time
            if self.backend() == "none":  # no agent: say so without calling
                self._set("translate", state="error", error={"code": "agent_unavailable"})  # the band offers to turn the agent on
                return  # nothing else to do
            try:
                new, steps = draft.task_translate(prof, draft.style_pack(self.style_spec()), skip_drafted=partial)  # every field that passes the checks
            except draft.Stopped as exc:  # stopped part way: what was done is kept
                new, steps = exc.result, exc.log  # what was translated before it stopped
                if not steps:  # nothing at all came back
                    self._set("translate", state="error", error={"code": "agent_unavailable"})  # the same band as with no agent
                    return  # nothing else to do
        new["_from"] = content_hash(src)  # which Korean profile it was made from: its content, so writing it again the same changes nothing
        if partial:  # the draft's parts were not asked for
            new["_partial"] = True  # an edition without such a draft asks for the rest
        write_json(self.ws.path("profile", "profile.en.json"), new)  # beside the Korean one
        kept = sum(1 for s in steps if s.get("kept"))  # fields translated
        self._set("translate", state="done", step="", result={"fields": kept, "skipped": len(steps) - kept})  # how many fields made it through the checks

    def profile_lang(self) -> str:
        """The language the profile itself is written in: Korean when Hangul makes up a fair share of its text. Remembered while
        the profile file is unchanged: the state asks several times a poll, and counting the letters is most of its time."""
        stamp = file_stamp(self.ws.path("profile", "profile.json"))  # None: missing (built now) or written just now
        lang = self._lang  # one read of the pair: another thread may replace it meanwhile
        if stamp is not None and lang[0] == stamp:  # the same file as last time
            return lang[1]
        text = json.dumps(self.facts.profile(), ensure_ascii=False)  # every word of it
        han = sum(1 for ch in text if "\uac00" <= ch <= "\ud7a3")  # Hangul syllables
        latin = sum(1 for ch in text if ch.isascii() and ch.isalpha())  # Latin letters
        out = "ko" if han * 3 >= latin * 0.5 and han > 20 else "en"  # a syllable carries more than a letter
        if stamp is not None:  # a version that can be told again: remembered
            self._lang = (stamp, out)
        return out

    @contextlib.contextmanager
    def one_read(self):
        """One read of the state (App.state): what does not change within it (the deck source's stamp) is worked out once
        instead of once per edition. Per thread, so another request's read never sees this one's memo; nested reads share it."""
        outer = getattr(self._one, "memo", None)  # a read already open in this thread
        if outer is None:  # the first: a fresh memo
            self._one.memo = {}
        try:
            yield
        finally:
            if outer is None:  # the read that opened it closes it: the next poll looks at the files again
                self._one.memo = None

    def english_profile(self) -> Path | None:
        """The English profile when it was made from the profile as it is now, else None. A profile written in English
        is its own English profile."""
        if self.profile_lang() == "en":  # nothing to translate
            return self.ws.path("profile", "profile.json")  # the profile itself
        p = self.ws.path("profile", "profile.en.json")  # the translation
        if not p.is_file():  # never translated
            return None  # the English edition must ask for it
        src, made = self.ws.path("profile", "profile.json"), read_json(p, {}).get("_from")  # the profile, and the one it was made from
        return p if made and made in (content_hash(src), file_hash(src)) else None  # only a translation of this very profile (an older one names its bytes)

    # ------------------------------------------------------------------ 4. the documents


    # ------------------------------------------------------------------ the blind edition

    def blind_path(self) -> Path:
        """Where the person's own mask table is kept (the workspace's blind.json), whether or not there is one: a build's
        clean-up names its staged copy by it."""
        return self.ws.path("blind.json")  # beside the profile and the jobs, never in the repository

    def blind_file(self) -> Path | None:
        """The person's own mask table (the workspace's blind.json, app.set_blind), or None: then src/blind.json, which covers
        nothing."""
        f = self.blind_path()  # beside the profile and the jobs, never in the repository
        return f if f.is_file() else None

    def blind_table(self) -> dict:
        """The table a blind edition is made and checked with now: the person's own over the shipped one (src/blind.py)."""
        import blind  # src/blind.py: the merge and the patterns
        f = self.blind_file()  # their table, if any
        mine = read_json(f, {}) if f else {}  # as kept
        return blind.merged(mine if isinstance(mine, dict) else {})

    # ------------------------------------------------------------------ the person's own deck source


    def blind_stamp(self) -> str:
        """What the person's table is now (a short hash of its content, "" for none): a blind edition made with another table is
        stale."""
        f = self.blind_file()  # their table, if any
        return content_hash(f) if f else ""


    def photo_paths(self) -> tuple:
        """Where the resume's photo may be kept: profile/photo.jpg and profile/photo.png, there or not (a build's clean-up names
        their staged copies by them)."""
        return self.ws.path("profile", "photo.jpg"), self.ws.path("profile", "photo.png")

    def photo_for_build(self):
        """The resume's photo (the workspace's profile/photo.jpg or .png) when the setting puts it on the resume, else None."""
        if self.card.settings_fn().get("photo", True) is False:  # taken off the resume
            return None
        return next((f for f in self.photo_paths() if f.is_file()), None)

    def style_spec(self) -> str:
        """The style pack every draft and check uses: "default", or the path of the person's own pack in the workspace's
        style/ folder, chosen in the panel (the inspector's Style tab). A pack that has gone counts as the default."""
        name = str(self.card.settings_fn().get("style") or "default")  # the choice
        f = self.ws.path("style", f"{name}.json")  # where a person's pack lives
        return str(f) if name != "default" and re.fullmatch(r"[\w가-힣.-]{1,60}", name) and f.is_file() else "default"  # only a pack that is there


    def _place_pictures(self, prof: dict) -> dict:
        """A profile's pictures named relative to the workspace's profile/ folder (a company's, a school's or a project's logo,
        the portfolio PDF), made absolute in the edition's copy: the typesetting finds them wherever the edition's folder is, and
        the workspace stays whole when it is moved (its pictures live inside it). A path that is absolute, or names no file
        there, is left as it is."""
        base = self.ws.path("profile")  # where a relative picture path starts
        place = lambda p: str((base / p).resolve()) if isinstance(p, str) and p and not Path(p).is_absolute() and (base / p).is_file() else p  # noqa: E731
        holders = list(prof.get("roles") or []) + list(prof.get("education") or [])  # companies and schools
        holders += [x for r in prof.get("roles") or [] if isinstance(r, dict) for x in r.get("projects") or []]  # and projects
        for h in holders:
            if isinstance(h, dict) and isinstance(h.get("logo"), str):
                h["logo"] = place(h["logo"])
        deck = prof.get("deck")  # the portfolio the person made, one for both languages or one each
        if isinstance(deck, dict) and deck.get("pdf"):
            deck["pdf"] = {k: place(v) for k, v in deck["pdf"].items()} if isinstance(deck["pdf"], dict) else place(deck["pdf"])
        return prof


    # ------------------------------------------------------------------ the cover letter and the interview kit


    # ------------------------------------------------------------------ tailoring, the interview kit, regeneration


    # ------------------------------------------------------------------ export and lock
