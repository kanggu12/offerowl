"""How well the profile fits a posting, line by line, with the evidence that covers each line and the gaps
(core/schema/job.schema.json $defs/fit).

The posting is read and matched by src/cover.py's own plan with words only (no model): its duties, requirements and
preferred lines in the posting's order, each rated strong, weak or none, with the profile's evidence units behind it
and the tools the line names that the profile never shows. The same plan grounds the cover letter, so the fit the page
shows and the letter the agent writes agree. The score is 100 x (strong + half of weak) / lines.

Without an agent the same rating orders the resume for the job (plan_by_words): the skill groups the covered lines
cite lead, and the projects that cover the most lines come first.
"""
from __future__ import annotations

import hashlib  # the rules a fit was made by
import logging  # a fit that failed, for the log
import sys  # the engine on the import path
import threading  # one plan at a time, and the fits made again in the background
import time  # the fits made between requests
from pathlib import Path  # paths

ROOT = Path(__file__).resolve().parents[4]  # the repository (or the app's bundle)
sys.path.insert(0, str(ROOT / "src"))  # the engine's flat modules

from ...core.workspace import read_json, retried, write_json  # noqa: E402  each job's fit kept in a file of its own
from ..profile import text_of  # noqa: E402  plain text (the profile's)
from .postings import kept_lines, posting_key  # noqa: E402  the agent's lines of a posting the parser cannot read, and the key a posting's fit is kept under

WEIGHT = {"strong": 1.0, "weak": 0.5, "none": 0.0}  # what each rating adds to the score
PLAN_LOCK = threading.Lock()  # src/cover.py's plan is not written for threads: one at a time (each takes milliseconds)
PREPARED = {}  # (profile key, language) -> (units, index): see prepared()
# The rules a fit is made by: the posting parser and matcher, the word packs and this file. A kept fit names them with its
# profile, so a release that reads postings differently makes the fits again (the lists show the last ones meanwhile).
RULES = hashlib.sha256(b"".join(f.read_bytes() for f in [ROOT / "src" / "cover.py", Path(__file__), *sorted((ROOT / "src" / "words").glob("*.json"))])).hexdigest()[:8]


def files_of_projects(prof: dict, evmap: dict, by_cid: dict) -> dict:
    """Project id -> the name of the file its fact was read from, so a fit line can say where its evidence lives."""
    out = {}  # project id -> file name
    places = [(f"roles.{ri}.projects.{pi}", p) for ri, r in enumerate(prof.get("roles") or []) if isinstance(r, dict) for pi, p in enumerate(r.get("projects") or [])]  # employers' projects
    places += [(f"projects.{pi}", p) for pi, p in enumerate(prof.get("projects") or [])]  # and the work outside employment
    for place, p in places:  # each project
        if isinstance(p, dict):  # a real entry
            for c in evmap.get(place) or []:  # the facts behind the project
                f = by_cid.get(c)  # the fact
                if f and (f.get("source") or {}).get("name"):  # read from a named file
                    out[str(p.get("id") or "")] = text_of(f["source"]["name"])  # its file's name
                    break  # one name is enough
    return out  # for the evidence entries


def prepared(cover, prof: dict, lang: str, profile_key: str | None):
    """(units, index) of a profile in a language, worked out once per profile (named by profile_key, the hash of the
    profile's file) and shared by every job's fit: after a profile change every job is planned again, and these two were
    most of that work. None without a key (nothing is kept). The caller holds PLAN_LOCK."""
    if not profile_key:  # a caller that cannot name the profile
        return None
    key = (profile_key, lang)
    if key not in PREPARED:  # this profile, in this language, for the first time
        if len(PREPARED) >= 4:  # older profiles go: a change leaves its predecessors behind
            PREPARED.clear()
        U = cover.units_of(prof, lang)  # the evidence units
        PREPARED[key] = (U, cover.Lex(U) if U["units"] else None)  # and their index (none for a profile with nothing to cite)
    return PREPARED[key]


def duty_part(posting: str) -> str:
    """A posting without the part a form's questions take: everything from a short heading over the questions
    ("지원서 문항", "자기소개서", "Application questions", answers.SECTION_RE) to the end, and any numbered line with a
    character limit of its own ("1. 지원 동기 (500자)", answers.limit_of) wherever it stands. The fit rates duties and
    requirements; the questions are answered in the Applications view."""
    from .answers import ASKS_RE, NUMBERED_RE, SECTION_RE, limit_of  # how the questions are read there
    out = []  # the lines kept
    for raw in str(posting or "").splitlines():
        line = raw.strip()
        body = NUMBERED_RE.sub("", line).strip()  # without its number
        heading = line and len(line) <= 24 and len(line.split()) <= 4 and not line[:1] in "-•*·▪◦–"  # a short line, never a bullet ("- Answer customer questions" is a duty)
        if heading and SECTION_RE.search(line) and not ASKS_RE.search(body) and not limit_of(line):  # a heading over the questions
            break  # the rest is the form's
        if NUMBERED_RE.match(line) and limit_of(line):  # a question with its own limit, on its own
            continue
        out.append(raw)
    return "\n".join(out)


def compute(prof: dict, posting: str, *, lang: str | None = None, evmap: dict | None = None, cands: list | None = None,
            profile_key: str | None = None, lines: list | None = None) -> dict:
    """The fit of a profile to a posting. Never calls a model. A posting without duty lines gives no lines and a
    score of 0, with `reason` saying so. `profile_key` names the profile (its file's hash) so that its units and their
    index are worked out once for every job. `lines` are the posting's lines as the agent read them once (posting_lines):
    a posting the parser finds fewer than two lines in is rated on them."""
    import cover  # src/cover.py: the posting parser, the evidence units and the word matching
    posting = duty_part(posting)  # the form's questions are not requirements ("지원 동기 (500자)" was rated, the heading glued to a duty)
    try:
        with PLAN_LOCK:  # one plan at a time
            lang = lang or cover.guess_lang(posting)  # the plan's language, as plan() would guess it
            ready = prepared(cover, prof, lang, profile_key)  # the profile's units and index, shared by every job
            plan = cover.plan(prof, posting, lang=lang, backend="none", motivation=False, max_lines=60,  # words only: instant, and the same plan the letter uses
                              prepared=ready if ready and ready[1] is not None else None, items=lines or None)
    except cover.NoLines:  # no duty or requirement line in the posting: the Fit tab offers to paste them
        return {"score": 0, "by": "words", "counts": {"strong": 0, "weak": 0, "none": 0}, "lines": [], "gaps": [], "reason": "no_lines"}
    except SystemExit:  # a profile without citable text
        return {"score": 0, "by": "words", "counts": {"strong": 0, "weak": 0, "none": 0}, "lines": [], "gaps": [], "reason": "no_evidence"}
    with PLAN_LOCK:  # the same module, one caller at a time
        ready = prepared(cover, prof, plan["lang"], profile_key)  # the units the plan cited, already worked out
        U = ready[0] if ready else cover.units_of(prof, plan["lang"])  # the evidence units the plan cites
    files = files_of_projects(prof, evmap or {}, {c["cid"]: c for c in cands or []})  # project id -> file name
    lines = []  # one per posting line
    for ln in plan["lines"]:  # in the posting's order
        ev = []  # the evidence entries of this line
        for uid in ln.get("ev") or []:  # each cited id: a project or one unit
            if uid in U["proj"]:  # a whole project: its first block (the resume line) speaks for it
                first = U["index"][U["proj"][uid][0]]  # the project's summary block
                meta = (U.get("meta") or {}).get(uid) or {}  # its company and title
                where = " · ".join(x for x in (meta.get("org"), meta.get("title")) if x) or U["heads"].get(uid, "")  # company and title, else the head line
                ev.append({"unit": uid, "quote": first["text"].replace("==", ""), "where": where,  # the project's words and where they belong
                           "file": files.get(uid, "")})  # where it was read from
            elif uid in U["index"]:  # one unit: a skills row, a summary card
                u = U["index"][uid]  # the unit
                where = {"skills": "skills", "summary": "summary", "competency": "strengths", "education": "education", "section": "lists"}.get(u.get("kind"), "")  # which part of the profile
                ev.append({"unit": uid, "quote": u["text"].replace("==", ""), "where": where, "file": ""})  # its words
        lines.append({"id": ln["id"], "kind": ln.get("kind", ""), "section": ln.get("section", ""), "text": ln["text"],  # the line itself
                      "rating": ln.get("strength", "none"), "missing": list(ln.get("missing") or []), "evidence": ev})  # its rating and evidence
    counts = {k: sum(1 for x in lines if x["rating"] == k) for k in ("strong", "weak", "none")}  # per rating
    score = round(100 * sum(WEIGHT[x["rating"]] for x in lines) / len(lines)) if lines else 0  # strong counts whole, weak half
    gaps = [x["text"] for x in lines if x["rating"] == "none"] + [t for t in plan.get("gap_terms") or [] if t]  # uncovered lines, then tools never shown
    return {"score": int(score), "by": "words", "counts": counts, "lines": lines, "gaps": gaps,  # the fit
            "company": text_of(plan["posting"].get("company")), "role": text_of(plan["posting"].get("role")), "lang": plan["lang"]}  # what the posting names


def plan_by_words(prof: dict, fit: dict) -> dict:
    """The resume's order for a job without an agent: the skill groups that covered lines cite (in posting order), and
    the projects by how many lines they cover. The same keys as src/draft.py task_jd writes."""
    focus, order = [], {}  # skill groups in order; project id -> lines covered
    cats = {str(s.get("category")): s for s in prof.get("skills") or [] if isinstance(s, dict)}  # the profile's groups
    projects = {str(p.get("id")) for r in prof.get("roles") or [] if isinstance(r, dict) for p in r.get("projects") or [] if isinstance(p, dict)}  # its project ids
    for ln in fit.get("lines") or []:  # in the posting's order
        if ln["rating"] == "none":  # an uncovered line orders nothing
            continue  # next line
        for e in ln["evidence"]:  # what covers it
            uid = e.get("unit", "")  # the unit or project id
            if uid.startswith("skills#"):  # a skills row
                name = next((c for c in cats if c.replace(" ", "_") == uid[len("skills#"):]), None)  # the group it names
                if name and name not in focus:  # each group once
                    focus.append(name)  # in the order the posting needs them
            elif uid in projects:  # a project
                order[uid] = order.get(uid, 0) + WEIGHT[ln["rating"]]  # strong lines weigh more
    ranked = [p for p, _ in sorted(order.items(), key=lambda x: -x[1])]  # most covering first (stable for ties)
    return {"skillsFocus": focus[:4], "competencyWeak": [], "projectOrder": ranked, "by": "words"}  # the plan's keys


log = logging.getLogger("offerowl.panel")  # the panel's log
YIELD_WAIT_S = 2.0  # seconds the background fits wait for the requests being answered before they make one more anyway


def summary_of(fit: dict | None) -> dict | None:
    """What the lists show of a fit (the cards, the board, the list): its score, its counts and how many gaps."""
    if not isinstance(fit, dict):
        return None
    return {"score": fit.get("score", 0), "counts": fit.get("counts") or {"strong": 0, "weak": 0, "none": 0}, "gaps": len(fit.get("gaps") or [])}


class Fits:
    """The fit of the profile to each job's posting (compute), one per panel. A fit is made once per posting and profile
    (their hashes are its key) and kept: in memory, and on disk in out/fits/<job>.json, so a start or a restore makes none
    it made before (with 178 applications the first state took 8 to 33 s while every fit was made in it, the page a bare
    desk meanwhile). The fits still to make are made by one thread of their own, after a start and after each change of the
    profile, one at a time and only while no request is being answered: a fit is pure Python, and made beside a poll it
    held the GIL so the poll took 5 to 10 s. Meanwhile the lists show a job's last fit of the same posting (an older
    profile's), or none yet; the Fit tab and Insights ask fit(), which makes the one they need at once."""

    def __init__(self, ws, facts, quiet=None):
        self.ws, self.facts = ws, facts  # the workspace (the postings), the profile's facts
        self.quiet = quiet or (lambda: True)  # True while no request is being answered (the composition root counts them)
        self._lock = threading.Lock()  # the page's polls, a write and the thread ask for the same fit at once
        self._fits: dict = {}  # job -> (posting key, profile key, fit): the last fit made or read for each job
        self._read: set = set()  # the jobs whose kept file was read already (missing or not)
        self._making: dict = {}  # job -> Event: a fit being made now, which another asker waits for instead of making it twice
        self._todo: dict = {}  # job -> posting key: the fits the thread makes next
        self._all = False  # every job's, asked for by warm()
        self._worker = None  # the one thread that makes them

    # ---------------------------------------------------------------- reading

    def profile_key(self) -> str:
        """What a fit depends on besides its posting: the profile as it is now, and the rules it is made by."""
        return f"{self.facts.profile_hash()}~{RULES}"  # either changed: the fit is made again

    def posting_key_of(self, job_id: str, pkey: str) -> str:
        """The key a job's fit is kept under: its posting's, with the version of the agent's lines of it once they were read
        (postings.lines_file), so the fit made before them is made again on them. Asked at every poll: a stat when there is
        no such file, its hash remembered while it is unchanged."""
        from ...core.stamps import file_hash  # remembered while the file is unchanged
        from .postings import lines_file  # where the lines are kept
        try:
            got = file_hash(lines_file(self.ws, job_id))  # "" with none
        except ValueError:  # an id that names no job folder: its posting's key alone
            return pkey
        return f"{pkey}+{got}" if got else pkey

    def _file(self, job_id: str):
        """Where a job's fit is kept (its id is checked as every job's is)."""
        self.ws.job_dir(job_id)  # refused for a made-up id: the file's name is the id
        return self.ws.path("out", "fits", f"{job_id}.json")  # each job's fit as last made: kept so a start makes none it made before

    def _kept(self, job_id: str):
        """(posting key, profile key, fit) as last made for a job, from memory or once from its file; None when none was."""
        if job_id not in self._read:  # its file, once per panel (forget_fits reads it again)
            self._read.add(job_id)
            rec = read_json(self._file(job_id), None)  # {posting, profile, fit}
            if isinstance(rec, dict) and isinstance(rec.get("fit"), dict) and isinstance(rec.get("posting"), str) and job_id not in self._fits:
                self._fits[job_id] = (rec["posting"], str(rec.get("profile") or ""), rec["fit"])
        return self._fits.get(job_id)

    def fit(self, job_id: str, posting: str | None = None) -> dict:
        """The fit of the profile to a job's posting (compute), made now when the one kept is for another posting or profile.
        A caller that read the posting already passes it. The Fit tab, the analysis and Insights ask this."""
        posting = self.ws.posting(job_id) if posting is None else posting  # the posting, read now unless given
        key = (self.posting_key_of(job_id, posting_key(posting)), self.profile_key())  # what the fit depends on
        while True:
            with self._lock:
                kept = self._kept(job_id)
                if kept and kept[:2] == key:  # made for this posting and this profile
                    return kept[2]
                busy = self._making.get(job_id)  # the thread, or another request, makes it now
                if busy is None:  # nobody: made here
                    self._making[job_id] = busy = threading.Event()
                    break
            busy.wait(60)  # then read what it made (or make it, when it was for another profile)
        try:
            made = self._make(posting, key[1], job_id)  # the slow part, unlocked
            if key[1] == self.profile_key():  # the profile did not change meanwhile: a fit of the profile before never stays
                self._keep(job_id, key, made)  # in memory and on disk
            return made
        finally:
            with self._lock:
                self._making.pop(job_id, None)
            busy.set()  # whoever waited reads it now

    def fit_summary(self, job_id: str, pkey: str, ended: bool = False) -> dict | None:
        """The fit the lists show: the one kept for this posting and profile; else the one kept for this posting with an older
        profile while the thread makes the new one (an application that ended keeps it); else None while the thread makes
        the first. Never makes a fit itself, so a poll answers at once, however many applications there are."""
        prof = self.profile_key()  # the profile now, with the rules
        pkey = self.posting_key_of(job_id, pkey)  # with the agent's lines of it, when they were read
        with self._lock:
            kept = self._kept(job_id)
            if kept and kept[0] == pkey and (kept[1] == prof or ended):  # this posting's, and this profile's or an ended one's
                return summary_of(kept[2])
            if job_id not in self._making:  # not on its way already
                self._todo[job_id] = pkey  # made by the thread
                self._start()
            return summary_of(kept[2]) if kept and kept[0] == pkey else None  # the same posting's last fit, else none yet

    def warm(self) -> None:
        """After a start (and a restore): every job's fit kept for this profile is read, and the thread makes the others. The
        thread lists the jobs itself, so the start never waits for it."""
        with self._lock:
            self._all = True  # every job, listed by the thread
            self._start()

    # ---------------------------------------------------------------- the thread

    def _start(self) -> None:
        """The thread, when it is not running (the caller holds the lock)."""
        if self._worker is None and (self._todo or self._all):
            self._worker = threading.Thread(target=self._run, name="task-fits", daemon=True)  # named as a task's thread is: what waits for the background work waits for it too
            self._worker.start()

    def _wait_quiet(self) -> None:
        """Until no request is being answered, or YIELD_WAIT_S at most: a steady stream of requests still lets one fit through."""
        end = time.monotonic() + YIELD_WAIT_S
        while not self.quiet() and time.monotonic() < end:
            time.sleep(0.02)  # a request is answered in tens of milliseconds

    def _run(self) -> None:
        """Make the fits asked for, one at a time, each between requests, then stop."""
        while True:
            with self._lock:
                every, self._all = self._all, False  # after a start or a restore: every job on the board
            if every:
                try:
                    ids = [st["id"] for st in self.ws.jobs() if isinstance(st, dict) and st.get("id")]  # the oldest first: popitem takes the newest first; a job file half restored has no id yet
                except OSError:  # a workspace that cannot be listed now: the polls ask for each job again
                    ids = []
                with self._lock:
                    for jid in ids:
                        self._todo.setdefault(jid, None)  # its posting's key is read when its turn comes
            self._wait_quiet()  # the requests first
            with self._lock:
                if self._all:  # asked again meanwhile (a restore): listed again first
                    continue
                if not self._todo:  # all made
                    self._worker = None
                    return
                job_id, _ = self._todo.popitem()
                if job_id in self._making:  # a request makes it now
                    continue
                self._making[job_id] = busy = threading.Event()
            try:
                self._make_for(job_id)
            except Exception:  # noqa: BLE001  one job's fit failing never stops the others; fit() says it when asked
                log.exception("fit for %s", job_id)
            finally:
                with self._lock:
                    self._making.pop(job_id, None)
                busy.set()
            time.sleep(0)  # the GIL to any thread that waits for it

    def _make_for(self, job_id: str) -> None:
        """One job's fit, made when the one kept is not for its posting and the profile as they are now."""
        try:
            if not self.ws.job_dir(job_id).is_dir():  # renamed meanwhile
                return
        except ValueError:  # deleted for good meanwhile: no folder, no fit
            return
        posting = self.ws.posting(job_id)  # read once, now
        key = (self.posting_key_of(job_id, posting_key(posting)), self.profile_key())  # what the fit depends on
        with self._lock:
            kept = self._kept(job_id)
        if kept and kept[:2] == key:  # kept already: read, nothing to make
            return
        made = self._make(posting, key[1], job_id)
        if key[1] == self.profile_key():  # the profile did not change meanwhile (then the next poll asks for the newer one)
            self._keep(job_id, key, made)

    # ---------------------------------------------------------------- making and keeping

    def _make(self, posting: str, prof_key: str, job_id: str | None = None) -> dict:
        """A fit made now: on the agent's lines of the posting when the parser cannot read it and the agent read it once."""
        prof = self.facts.profile()  # the profile now
        import record  # src/record.py: a school, a project or an activity make a record as a job does
        lines = kept_lines(self.ws, job_id, posting) if job_id else None  # the agent's lines of this very posting, if any
        return compute(prof, posting, evmap=self.facts.evidence(), cands=self.facts.candidates(), profile_key=prof_key, lines=lines) if posting.strip() and record.has_record(prof) else \
            {"score": 0, "by": "words", "counts": {"strong": 0, "weak": 0, "none": 0}, "lines": [], "gaps": [], "reason": "no_profile" if posting.strip() else "no_posting"}

    def _keep(self, job_id: str, key: tuple, made: dict) -> None:
        """A fit made, in memory and in its file. Never into a workspace that is gone (a test's folder removed, a restore
        that moved it): the write would make its folders again."""
        with self._lock:
            self._fits[job_id] = (key[0], key[1], made)
            self._read.add(job_id)
        if not self.ws.root.is_dir() or job_id in self.ws.gone:  # no workspace to keep it in, or deleted for good meanwhile
            return
        try:
            write_json(self._file(job_id), {"posting": key[0], "profile": key[1], "fit": made}, sync=False)  # made again from the posting and the profile when lost
        except (OSError, ValueError) as exc:  # a disk that refuses: kept in memory for this panel's life
            log.info("fit of %s not kept: %s", job_id, exc)

    def forget_stale(self) -> None:
        """Every fit kept for a profile other than the profile as it is now, on disk and in memory: a source deleted for good
        leaves none of its words behind, and a fit made while its facts were in the profile quotes them as evidence (the
        thread makes such a fit again only when it gets to it, and a stop before that kept the words on disk). The thread
        makes every job's fit again for the profile as it is."""
        now = self.profile_key()  # the profile as it is now, with the rules
        folder = self.ws.path("out", "fits")
        with self._lock:  # no fit is read or kept meanwhile
            for f in sorted(folder.glob("*.json")) if folder.is_dir() else []:
                rec = read_json(f, None)  # {posting, profile, fit}
                if not (isinstance(rec, dict) and rec.get("profile") == now):  # made for another profile, or unreadable
                    try:
                        retried(lambda f=f: f.unlink(missing_ok=True), tries=20)  # the evidence it quoted goes with it
                    except OSError as exc:  # held open (Windows): said in the log; the thread writes over it next
                        log.info("kept fit %s stays: %s", f.name, exc)
            for jid in [j for j, v in self._fits.items() if v[1] != now]:  # the same fits in memory
                self._fits.pop(jid, None)
            self._read.clear()  # the files that stay are read again
            self._all = True  # and every job's missing fit is made
            self._start()

    def forget_fits(self, jid: str | None = None) -> None:
        """The fits kept for one job (deleted for good: its file goes, and the files of the ids it had before a rename), or
        for every job (a backup restored in the workspace's place: its own files are read again)."""
        with self._lock:
            if jid is None:  # every job's: the restored workspace's own files are read again, and its missing fits made
                self._fits.clear()
                self._read.clear()
                self._todo.clear()
                self._all = True
                self._start()
                return
            self._fits.pop(jid, None)
            self._todo.pop(jid, None)
        olds = [k for k, v in (self.ws.prefs().get("job_aliases") or {}).items() if v == jid]  # the ids it had: their files name it too
        for name in [jid, *olds]:
            try:
                retried(lambda name=name: self.ws.path("out", "fits", f"{name}.json").unlink(missing_ok=True), tries=20)  # the posting's lines and the evidence it quoted go with it
            except OSError as exc:  # held open (Windows): said in the log; the next start reads it for no job
                log.info("kept fit of %s stays: %s", name, exc)
