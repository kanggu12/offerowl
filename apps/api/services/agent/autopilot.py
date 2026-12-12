"""One action from the person's files to finished documents, with nothing to click in between.

The person drops files or folders, or pastes their paths, and may add a posting. The run then reads every file through
the agent, keeps the facts whose quotes are found in their files, writes the resume, makes the English edition, draws
the deck's figures, typesets both languages, and for a posting tailors the resume and writes the cover letter and the
first interview scripts. The PDFs land on the Desktop. Each step is one of the panel's own tasks, run in turn, so what
the run makes is what the buttons would have made, with every check they have.

A posting alone, once a career is kept, starts the same run without reading anything again: the documents for that
posting come from the facts already kept.

A step that fails does not stop the ones that do not need it: the figures may fail and the PDFs still come out.
Without an agent only a profile file can be read, and the run says so before it starts. A posting is the agent's to read
(its application, the letter, the scripts): with no agent ready it is refused before anything is made of it.
"""
import contextlib  # a copy held open
import logging  # the panel's log
import os  # the home folder
import re  # paths written the Windows way
import sys  # the platform
import time  # the clock of each step
import urllib.parse  # a path written as a file:// address
import urllib.request  # and back as this system writes it
from collections import Counter  # the address a person's files write most
from pathlib import Path  # paths

from .. import applications, documents, profile  # a job added, a build's record, the facts kept and the details filled in, as the panel's keys do
from ...core.routing import text_field  # a request's text, or refused
import intake  # noqa: E402  src/intake.py: a Mac's folders that are one document
import market  # noqa: E402  src/market.py (on the path the services set): the editions a run makes, their defaults and colour
import record  # noqa: E402  src/record.py: a role, a school, a project or an activity make a record

log = logging.getLogger("offerowl.panel")  # the panel's log
GENERAL_EDITION = "-general"  # the edition with no job (the documents' drafts.GENERAL has the same name)

# Files the readers turn into text: documents, slides, notes, a profile, and pictures of documents (through OCR)
READABLE = {".pdf", ".docx", ".pptx", ".txt", ".md", ".json", ".csv", ".yaml", ".yml", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".zip"}  # a zip is opened into its files
# Folders that hold no one's career: code dependencies, version control, caches, build output
SKIP_DIRS = {"node_modules", "__pycache__", "venv", "site-packages", "dist", "build", "target", "out", "tmp", "temp", "cache", "caches",
             # and the folders a system keeps for its programs: a home folder pasted whole must not send their settings to the agent
             "appdata", "application data", "local settings", "library", "programdata", "program files", "program files (x86)",
             "windows", "$recycle.bin", "system volume information"}
ICLOUD = re.compile(r"\.(.+)\.icloud")  # what macOS up to 13 leaves in place of a file it moved to iCloud: .<name>.icloud
MAX_FILES = 80  # files one run reads: a career's documents fit, a whole drive does not
MAX_SEEN = 4000  # files looked at under the paths of one run: a career's folders hold far fewer, and a whole drive stops here
RANK = {".pdf": 0, ".docx": 0, ".pptx": 0, ".md": 1, ".txt": 1, ".json": 1, ".yaml": 2, ".yml": 2, ".csv": 2}  # documents first, then notes; pictures last
MAX_FILE_BYTES = 60_000_000  # bytes of one file, the same cap as an upload
SCRIPTS = 10  # interview scripts one run writes for a posting: the likeliest questions
EMAIL = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")  # an address as written
NOT_A_PERSON = re.compile(r"^(?:git|noreply|no-reply|donotreply|do-not-reply)@|@(?:[\w-]+\.)*(?:github\.com|gitlab\.com|bitbucket\.org)$"
                          r"|\.(?:png|jpe?g|gif|svg|webp|pdf|md|txt|json)$", re.I)  # a clone address, a robot's, or a picture's name (logo@2x.png)
HEAD = 1500  # characters at the start of a file: where a resume writes its owner's name and contact
PHONE = re.compile(r"(?<![\d+])(?:\+82[-.\s]?1[016789]|01[016789])[-.\s]?\d{3,4}[-.\s]?\d{4}(?!\d)")  # a mobile number as Korean resumes write it
NAME_PROMPT = """The text below is the start of each of a person's career documents (a resume, notes, a portfolio).

<<<
{text}
>>>

Whose documents are these? Give the person's own name exactly as the text writes it, and its Latin spelling only when
the text writes one too. Never guess, and never give a company's or another person's name: give "" when the text does
not write the person's name.

Return JSON: {{"name": "...", "name_en": "..."}}"""  # one small question of its own: a new form inside the reading prompt would make the reading worse


def local_path(text: str) -> Path:
    """A path as the person pasted it, in this machine's form. Under WSL a Windows path (C:\\Users\\...) and a path into
    the Linux side (\\\\wsl.localhost\\<distro>\\root\\...) are turned into the paths this server sees."""
    s = text.strip().strip('"').strip("'")  # quotes from a copied path
    if re.match(r"^file://(?:localhost)?/", s, re.I):  # a file's address, as a Mac's browser and some editors copy it
        return Path(urllib.request.url2pathname(urllib.parse.urlsplit(s).path))  # its path, spaces and Hangul decoded
    m = re.match(r"^\\\\(?:wsl\$|wsl\.localhost)\\[^\\]+\\(.*)$", s, re.I)  # \\wsl.localhost\Ubuntu\root\x
    if m:  # a path into this Linux system, seen from Windows
        return Path("/" + m.group(1).replace("\\", "/"))  # /root/x
    m = re.match(r"^([A-Za-z]):[\\/](.*)$", s)  # C:\Users\x or C:/Users/x
    if m and sys.platform != "win32" and Path("/mnt", m.group(1).lower()).is_dir():  # a Windows drive, seen from WSL
        return Path("/mnt", m.group(1).lower(), m.group(2).replace("\\", "/"))  # /mnt/c/Users/x
    p = Path(os.path.expanduser(s))  # a path of this machine; ~ is the home folder
    if os.sep == "/" and "\\" in s and not p.exists():  # a path a terminal wrote, with a backslash before each space (a file dragged into it)
        p = Path(os.path.expanduser(re.sub(r"\\(.)", r"\1", s)))
    return p


def collect(texts: list[str]) -> tuple[list[Path], list[dict]]:
    """The readable files under the paths the person gave, in a stable order, and what was left out and why. A folder
    is walked with its subfolders, past hidden folders, the folders that hold code or caches, and the ones that are one document
    on a Mac (a Pages file, a photo library). What the system would not open and what is still in iCloud alone is said."""
    files, skipped, seen = [], [], set()  # results, notes, files already taken

    looked = [0]  # files looked at: the walk stops at MAX_SEEN
    kinds = READABLE | set(intake.HEIC if intake.heic_here() else ())  # an iPhone's pictures too, where this computer can turn them into JPEGs

    def take(p: Path, named: bool = False) -> None:  # one file, if it is readable and not too large; named: the person pointed at it itself
        looked[0] += 1  # one more looked at
        if p.suffix.lower() not in kinds:  # not a kind the readers know
            if named and p.suffix.lower() in intake.HEIC:  # a picture that could be read after all: what to do is said
                skipped.append({"path": str(p), "why": "heic"})
            return
        try:
            size = p.stat().st_size  # its size
            with p.open("rb"):  # macOS shows a folder's names and sizes before it lets a program open what is in it
                pass
        except OSError as exc:  # gone, or not to be opened
            skipped.append({"path": str(p), "why": "refused" if isinstance(exc, PermissionError) else "unreadable"})
            return
        if size == 0 or size > MAX_FILE_BYTES:  # empty, or larger than an upload may be
            skipped.append({"path": str(p), "why": "empty" if size == 0 else "too_large"})
            return
        key = p.resolve()  # one file under two paths is read once
        if key not in seen:  # new
            seen.add(key)
            files.append(p)

    def shut(exc: OSError) -> None:  # a folder the system keeps shut: macOS after "Don't Allow" (it asks once), or its own rights
        skipped.append({"path": str(exc.filename or ""), "why": "refused" if isinstance(exc, PermissionError) else "unreadable"})

    for text in texts:  # each path the person gave
        if not str(text).strip():  # an empty line
            continue
        p = local_path(str(text))  # in this machine's form
        if p.is_file() or (p.is_dir() and intake.packaged(p.name)):  # one file, or a folder that is one document to the person (a Pages file)
            take(p, named=True)
        elif p.is_dir():  # a folder: everything under it
            for root, dirs, names in os.walk(p, onerror=shut):  # top down, so folders can be pruned
                dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d.lower() not in SKIP_DIRS and not intake.packaged(d))  # past hidden, code and system folders, and a Mac's documents that are folders
                for n in sorted(names):  # files in name order
                    if looked[0] >= MAX_SEEN:  # a whole drive: what was found so far is enough
                        break
                    if not n.startswith(("~$", ".")):  # Office lock files and hidden files
                        take(Path(root) / n)
                    elif (m := ICLOUD.fullmatch(n)) and Path(m.group(1)).suffix.lower() in kinds:  # a file that is in iCloud and not on this Mac
                        skipped.append({"path": str(Path(root) / m.group(1)), "why": "in_icloud"})
                if looked[0] >= MAX_SEEN:  # and no other folder either
                    dirs[:] = []  # no deeper
                    break  # and no further
        else:  # nothing there
            skipped.append({"path": str(text).strip(), "why": "not_found"})
        if looked[0] >= MAX_SEEN:  # the paths after this one are not walked either
            skipped.append({"path": str(text).strip(), "why": "too_many"})
            break
    if len(files) > MAX_FILES:  # more than a run reads: documents before notes before pictures, each kind in walk order
        best = sorted(range(len(files)), key=lambda i: (RANK.get(files[i].suffix.lower(), 3), i))[:MAX_FILES]  # the ones to read
        skipped.append({"path": f"{len(files) - MAX_FILES} more", "why": "too_many"})
        files = [files[i] for i in sorted(best)]  # back in walk order
    return files, skipped


def pick_contact(texts: list[str], rx: re.Pattern, key: str) -> str:
    """The email or the phone a person's files write most, read from the start of each file (where a resume writes its
    owner's) and, when no start has one, from the whole text. A clone address, a robot's address or a picture's name is
    never taken. Ties go to the one written first. Returns it as first written, or ""."""
    def found(parts):  # the values in these texts, in order
        out = []
        for x in parts:  # each text
            for m in rx.finditer(re.sub(r"\s+", " ", x)):  # each match, however the line was wrapped
                v = m.group(0).strip()  # as written
                if key == "email" and NOT_A_PERSON.search(v):  # git@github.com, noreply@..., logo@2x.png
                    continue
                out.append(v)
        return out
    got = found([x[:HEAD] for x in texts]) or found(texts)  # the starts first
    if not got:
        return ""
    norm = (lambda v: re.sub(r"\D", "", v)) if key == "phone" else str.lower  # 010-1234-5678 and 01012345678 are one number
    counts = Counter(norm(v) for v in got)  # how often each is written
    best = max(counts.values())  # the most
    return next(v for v in got if counts[norm(v)] == best)  # the first of the most written, as written


def pick_links(texts: list[str]) -> list[str]:
    """The person's own pages from the start of each file, by their shape: a profile site (LinkedIn, GitHub, Behance,
    Dribbble and the like: src/review.py LINK_NAMES) anywhere in a file's start, any other address only on a line that also
    holds an email or a phone (a resume's contact line) and written as an address (a scheme, www or a path). Four at most,
    each once, as first written."""
    import review  # src/review.py: the sites a person's pages are on, and an address's shape
    out, seen = [], set()  # the links, and their addresses without the scheme
    for x in texts:  # each file
        for line in x[:HEAD].splitlines():  # its start, a line at a time
            contact = EMAIL.search(line) or PHONE.search(line)  # a contact line
            for m in review.URL.finditer(EMAIL.sub(" ", line)):  # each address on it, an email's domain left out
                url = m.group(0).rstrip(".,;:")  # without a sentence's stop
                bare = url.lower().split("://")[-1].removeprefix("www.").rstrip("/")  # one address however written
                known = any(host in bare.split("/")[0] for host, _ in review.LINK_NAMES)  # a profile site
                shaped = "://" in url or url.lower().startswith("www.") or "/" in url  # written as an address, not a file name or a version
                if bare in seen or not (known or (contact and shaped)):
                    continue
                seen.add(bare)
                out.append(url)
    return out[:4]


def read_questions(api, jid: str) -> list[dict]:
    """A job's application questions as kept, none when it has none: the applications service's own reading."""
    from ..applications import kept_questions  # the owner of questions.json
    return kept_questions(api.ws, jid)


def estimate(n_files: int, with_job: bool, agent: bool = True) -> dict:
    """About how many agent calls and minutes a run takes, for the page to say before it starts. With no agent nothing is
    written by a model: the run is the typesetting, a minute or two, and saying seven minutes for it read as a wrong clock."""
    if not agent:  # profile files read as they are, then the PDFs
        return {"calls": 0, "minutes": 2}
    calls = n_files + 6 + 3 + 7 + (1 + 3 + 1 + 2 * SCRIPTS if with_job else 0)  # reading, writing, English, figures, then the posting's analysis, letter, map and scripts
    return {"calls": calls, "minutes": max(5, round(calls * 0.45))}  # about half a minute a call, seen on real runs


RUNS_KEPT = 12  # finished runs the page lists, newest first


def runs(ws) -> list[dict]:
    """The runs that finished, newest first: when, the job, the files on the Desktop, or why it stopped."""
    from ...core.workspace import read_json  # waited for while Windows refuses it, and a broken list kept aside
    got = read_json(ws.path("out", "runs.json"), [])  # kept with the workspace; none yet: an empty list
    return [r for r in got if isinstance(r, dict)][:RUNS_KEPT] if isinstance(got, list) else []  # the list, bounded


def keep_run(ws, end: dict) -> None:
    """One finished run at the head of the list (out/runs.json), so the page shows what was made after a restart too."""
    rec = {"at": round(time.time()), "state": end.get("state"), **(end.get("result") or {}), "error": (end.get("error") or {}).get("code")}  # one line of the list
    f = ws.path("out", "runs.json")  # beside the interview kit's outputs
    f.parent.mkdir(parents=True, exist_ok=True)  # a new workspace has no out/ yet
    from ...core.workspace import write_json  # atomic: a run killed half way never leaves a list cut short
    write_json(f, [rec] + runs(ws)[: RUNS_KEPT - 1])  # newest first


def forget_job(ws, jid: str) -> None:
    """A job deleted for good (the Trash): the finished runs that made its documents leave the list, so none names it."""
    from ...core.workspace import drop_broken, read_json, write_json  # the list as kept, and written whole again
    f = ws.path("out", "runs.json")  # the autopilot's finished runs
    with contextlib.suppress(ValueError):  # a copy of a list that once did not parse may name it too (one held open stays)
        drop_broken(f.parent)
    kept = [r for r in read_json(f, []) if isinstance(r, dict) and r.get("job") != jid] if f.is_file() else None
    if kept is not None:  # a list to write again
        write_json(f, kept)


def chain(api, mids: list[str], paths: list[str], posting: str, url: str, again: str = "", theme: str = "mono", max_pages: int | None = None, job: str = "") -> None:
    """The task: one run, then the one asked for while it ran (a posting pasted during the reading, say). The ending and
    the start of the next run are written in one step under the tasks' lock, so a request that arrives meanwhile is
    either queued here or starts a task of its own, never both and never lost."""
    t = api.tasks  # the panel's tasks
    args = (mids, paths, posting, url, again, theme, max_pages, job)  # this run
    while True:
        end = Run(api).go(*args)  # the steps as it goes; how it ended
        keep_run(api.ws, end)  # listed on the page
        with t.state_lock:  # the end and the next start together
            nxt, t.autopilot_next = t.autopilot_next, None  # what was asked meanwhile
            rec = t.tasks.setdefault("autopilot", {})  # this task's record
            if not nxt:  # nothing waiting (a stop empties what waited: see routes.py)
                rec.update(end, step="", t=time.time())  # done or error, for the page
                return
            t.autopilot_stop.clear()  # asked after the stop, so it runs
            rec.update(state="running", step="queued", result=None, error=None, problems=[], steps=[], job=None, t=time.time())  # the next run on the same card, its job not known yet
        args = nxt  # and on


def agent_ready(api) -> bool:
    """An agent that would answer now: the card says ready (its first look after the start is waited for, once)."""
    card = api.card.card()  # never waits for a CLI
    if card.get("state") == "checking":  # the panel has just started and has not looked yet: a refusal now would be a guess
        card = api.card.refresh()  # the first look, ended
    return card.get("state") == "ready"  # off, not installed or signed out: nothing would be written


def merge_requests(old: tuple | None, new: tuple) -> tuple:
    """Two requests that wait for the same run: the files of both, in order, and the newer posting and choices (the older
    posting when the newer has none). Fields: mids, paths, posting, url, again, theme, pages, job."""
    if not old:  # nothing waited
        return new
    mids = list(old[0]) + [m for m in new[0] if m not in old[0]]  # the files the page sent, both times
    paths = list(old[1]) + [p for p in new[1] if p not in old[1]]  # the files under the paths, both times
    posting, url = (new[2], new[3]) if (new[2].strip() or new[3].strip()) else (old[2], old[3])  # the newer posting, else the older
    return (mids, paths, posting, url, new[4] or old[4], new[5], new[6], new[7] or old[7])  # the newer choices


def nothing_there(skipped: list[dict]) -> str:
    """Why the paths gave no file, as the refusal says it: the system would not open what is there, it is in iCloud alone, it is
    an iPhone's picture on a computer that cannot turn it, or nothing readable is there."""
    why = {s["why"] for s in skipped}  # every reason met
    return "paths_refused" if "refused" in why else "paths_in_icloud" if "in_icloud" in why else "heic" if "heic" in why else "no_files_at_paths"


def paths_check(api, paths: list[str]) -> dict:
    """What a run would find at the paths a person typed, read and started nothing (GET /api/v1/paths): how many files it
    would read, what it would leave out and why, and the refusal POST /api/v1/autopilot answers for these paths alone
    ("no_files_at_paths": nothing readable there, "paths_refused": the system would not open it, "paths_in_icloud": it is in
    iCloud and not on this Mac, "heic": an iPhone's picture this computer cannot turn into a JPEG; "needs_agent_files": files only the agent reads, with none chosen; ""
    when a run would start). The panel asks it first, so a path that holds nothing is said under its box in words, never a
    refused request (the 400 was a console error on a first try)."""
    paths = [x for x in paths if x.strip()][:50]  # as start() takes them
    files, skipped = collect(paths)  # what is there (the walk stops at MAX_SEEN files, as a run's does)
    why = ""  # a run would start
    if paths and not files:  # nothing readable where the person pointed
        why = nothing_there(skipped)
    elif (api.card.chosen() or "none") == "none" and any(not Path(str(f)).name.lower().endswith(".json") for f in files):  # only a profile file reads with no agent
        why = "needs_agent_files"
    return {"files": len(files), "skipped": skipped[:20], "why": why}  # the count, the first of what is left out, and the refusal


def start(api, req: dict) -> dict:
    """Start one run from the person's files to finished documents (POST /api/v1/autopilot, task "autopilot"): the files
    the page uploaded and those under the paths pasted, a posting, or one edition made again. A run asked for while one runs
    waits for it, merged with anything already waiting (merge_requests)."""
    for k in ("ids", "paths"):  # lists of words: a number was a 500, a word was read letter by letter
        if req.get(k) is not None and (not isinstance(req[k], list) or not all(isinstance(x, str) for x in req[k])):
            raise ValueError(k)
    mids = [x for x in req.get("ids") or [] if any(m["id"] == x for m in api.ws.materials())]  # files the page uploaded
    paths = [x for x in req.get("paths") or [] if x.strip()][:50]  # paths the person pasted
    posting, url = text_field(req, "posting")[:20000], text_field(req, "url")[:2000]  # the posting, if any: text, or refused
    with_job = bool(posting.strip() or url.strip())  # a posting turns on the job's steps
    again = api.need_job({"job": req["again"]}) if req.get("again") else ""  # one edition's PDFs once more
    job = api.need_job({"job": req["job"]}) if req.get("job") else ""  # a job already added: its documents from the facts kept
    if job and not record.has_record(api.facts.profile()):  # nothing to tailor yet
        raise ValueError("no_files")
    theme = req.get("theme") if req.get("theme") in documents.THEMES else market.doc_theme(api.settings())  # the colour the person picked on the canvas, else in the settings, else mono
    pages = max(1, min(7, int(req["max_pages"]))) if str(req.get("max_pages") or "").isdigit() else None  # the page limit, 1 to 7 as /jobs/build takes it (routes.pages_of); none asked for, each edition's own
    if not again and not job and not mids and not paths and not (with_job and record.has_record(api.facts.profile())):  # nothing to read, and no record kept to tailor
        raise ValueError("no_files")
    files, skipped = collect(paths)  # what the paths hold (walked once: the run reads this list)
    if paths and not files and not mids and not again and not job and not (with_job and record.has_record(api.facts.profile())):
        raise ValueError(nothing_there(skipped))  # nothing readable where the person pointed: said now, not by a run that stops at once
    if (api.card.chosen() or "none") == "none":  # no agent: only Offerowl's own profile files can be read
        names = [Path(str(f)).name for f in files] + [m.get("name") or "" for m in api.ws.materials() if m["id"] in mids]
        if any(not n.lower().endswith(".json") for n in names):
            raise ValueError("needs_agent_files")  # the run would stop at reading them: said now, with the one fix
    if with_job and not agent_ready(api):  # a posting is the agent's to read: with none ready the run made an application of nothing
        raise ValueError("needs_agent_posting")  # (a card with no company, its id for a name, and no document): refused before any is made
    paths = [str(f) for f in files] or paths  # the files themselves, so the run does not walk the folders again (none found: the run says why)
    est = estimate(len(mids) + len(files), with_job, agent=(api.card.chosen() or "none") != "none")  # calls and minutes; with no agent, the typesetting's few
    said = {"task": "autopilot", "files": len(mids) + len(files), "skipped": skipped[:20], "estimate": est}  # the answer's facts
    req_now = (mids, paths, posting, url, again, theme, pages, job)  # this request
    for _ in range(3):  # a run that ends between the look and the start: look again
        with api.tasks.state_lock:  # read together with the chain's ending (autopilot.chain)
            if (api.tasks.tasks.get("autopilot") or {}).get("state") == "running":  # a run in progress: this one follows it
                api.tasks.autopilot_next = merge_requests(api.tasks.autopilot_next, req_now)  # with anything already waiting
                return {"started": False, "queued": True, **said}
        api.tasks.autopilot_stop.clear()  # a new run
        if api.tasks.start("autopilot", chain, api, *req_now):  # in the background
            return {"started": True, "queued": False, **said}
    return {"started": False, "queued": False, **said}  # never seen: the page says it did not start


class Run:
    """One run: its steps in order, its state for the page, and a stop the person can ask for."""

    def __init__(self, api, key: str = "autopilot"):
        self.api, self.t, self.key = api, api.tasks, key  # the panel, its tasks, this task's key
        self.steps = []  # [{id, state, detail}] in order
        self.problems = []  # steps that failed, with their reason

    def plan(self, with_job: bool, fresh: bool = True, again: bool = False, analyze: bool = True, answers: bool = False) -> None:
        """The steps this run will take. Without new files (fresh False) a posting is tailored from the facts already kept;
        again makes one edition's PDFs once more (after the person filled in a missing name, say); a job already added and
        read (analyze False) goes straight to the writing."""
        made = (["english"] if "en" in market.edition_langs(self.api.settings()) else []) + (["figures"] if self.deck() else [])  # a step for an edition or a deck the person turned off is not listed
        ids = ["typeset", "export"] if again else (["collect", "read", "keep", "contact"] if fresh else []) + (["analyze"] if with_job and analyze else []) + \
            ["write"] + made + (["answers"] if answers else []) + ["typeset"] + (["interview"] if with_job else []) + ["export"]
        self.steps = [{"id": s, "state": "waiting", "detail": ""} for s in ids]  # all waiting
        self.show(started=time.time())  # the page's clock counts from here

    def show(self, **values) -> None:
        """The task's state for the page: the steps and anything else."""
        self.t._set(self.key, steps=[dict(s) for s in self.steps], problems=list(self.problems), **values)

    def step(self, sid: str, state: str, detail: str = "") -> None:
        """One step's state: running, done, failed or skipped."""
        for s in self.steps:  # find it
            if s["id"] == sid:
                s.update(state=state, detail=detail)
        if state == "failed":  # kept for the summary
            self.problems.append({"step": sid, "why": detail})
        self.show(step=sid if state == "running" else "")

    def task_result(self, key: str, fn) -> dict:
        """Run a step that reports through its own task record, and read how it ended: {state: done} or {state: <error code>}."""
        for _ in range(1800):  # the same task started from the page (its own button): this step waits for it, up to 15 minutes
            if (self.t.state().get(key) or {}).get("state") != "running":  # free
                break
            time.sleep(0.5)  # and again
        self.t._set(key, state="running", error=None)  # an earlier run's ending must not be read as this one's
        try:
            fn()  # the step
        except (Exception, SystemExit) as exc:  # a bug, or the engine stopping with a message (resume.py exits so): its key must not stay running, or its button refuses until a restart
            self.t._set(key, state="error", error={"code": "unexpected", "detail": type(exc).__name__})
            raise  # the caller says which step failed
        got = self.t.state().get(key) or {}  # how it ended
        if got.get("state") in ("done", "running"):  # running: it set nothing, which counts as done
            return {"state": "done"}
        err = got.get("error") or {}  # the task's own reason: its code, and the cleaned detail some codes carry
        return {"state": err.get("code") or "failed", "detail": str(err.get("detail") or "")[:200]}

    def stopped(self) -> bool:
        """The person asked the run to stop."""
        return self.t.autopilot_stop.is_set()

    def find_contact(self, mids: list[str]) -> list[str]:
        """Step 4: the person's name, email, phone and links from the files just read, for the fields "Your details" does
        not have yet. The email, the phone and the links are found by their shape; the name is asked of the agent in a
        question of its own and kept only when the files write it. Returns the fields filled in."""
        import llm  # src/llm.py: the one door to a model
        api, t = self.api, self.t  # short names
        person, det = api.facts.profile().get("person") or {}, api.facts.details()  # what the profile has now
        have = lambda k: str(det.get(k) or person.get(k) or "").strip()  # noqa: E731  a field already filled
        texts = [t.read_texts.get(m, "") for m in mids if t.read_texts.get(m, "").strip()]  # the text of each file read
        flat = re.sub(r"\s+", " ", "\n".join(texts))  # one line, to find a name however it was wrapped
        found = {}  # field -> value
        for key, rx in (("email", EMAIL), ("phone", PHONE)):  # by their shape
            if not have(key):  # only what the person left empty
                got = pick_contact(texts, rx, key)  # the one a person's own files write most
                if got:
                    found[key] = got
        if not have("links") and not person.get("links"):  # the person's pages, by their shape, one a line as Your details keeps them
            links = pick_links(texts)
            if links:
                found["links"] = "\n".join(links)
        if not have("name") and texts and t.backend() != "none":  # the name needs a reader
            head = "\n\n".join(x.strip()[:1500] for x in texts)[:6000]  # the start of each file: where a name is written
            try:
                with t.model_lock:  # one model task at a time
                    out = llm.run("panel-name", NAME_PROMPT.format(text=head), want_json=True, required=("name",), backend=t.backend(), timeout=120)  # one small call
            except (llm.LLMUnavailable, ValueError):  # no answer, or never the right form
                out = {}  # the person fills it in later
            for key in ("name", "name_en"):  # each, only as the files write it
                v = re.sub(r"\s+", " ", str((out or {}).get(key) or "")).strip()  # the answer
                if v and len(v) <= 40 and v in flat and not have(key):  # written in the files, and not set by the person
                    found[key] = v
        if found:  # into "Your details" (one undo step), with the file and the words each value was found in
            names = {m.get("id"): m.get("name") for m in api.ws.materials()}  # material id -> its file name
            src = {}
            for key, v in found.items():
                for m in mids:  # the first file that writes it
                    text = t.read_texts.get(m, "")
                    at = text.find(v)
                    if at >= 0:
                        src[key] = {"file": names.get(m) or "", "material": m, "quote": re.sub(r"\s+", " ", text[max(0, at - 40):at + len(v) + 40]).strip()}   # the words around it
                        break
                else:  # written in another shape (a phone's spaces): found in these files, the place not kept
                    src[key] = {"file": names.get(mids[0]) or "", "material": mids[0], "quote": ""}
            profile.details(api, {"fields": found, "src": src})
        return sorted(found)  # the fields filled

    def read_files(self, mids: list[str], paths: list[str]) -> dict | None:
        """Steps 1 to 3: the files into the workspace, read by the agent, and every fact whose quote checked out kept.
        How the run ends when it cannot go on (nothing to read, no agent, no job held in what was read), else None."""
        api, t = self.api, self.t  # short names
        # 1. the files: the ones the page uploaded, and the ones under the paths
        self.step("collect", "running")
        profile.drop_example(api)  # the fictional example leaves first: its facts and details must not mix with the person's own
        files, skipped = collect(paths)  # the files under the paths
        for f in files:  # each into the workspace's sources, as an upload would be
            try:
                mids.extend(m["id"] for m in api.ws.add_materials(f.name, f.read_bytes()))  # its id; a zip gives one per file in it
            except (OSError, ValueError) as exc:  # unreadable after all, or not what its name says (a Word file with a password): the others are read
                skipped.append({"path": str(f), "why": str(exc) if isinstance(exc, ValueError) else "unreadable"})
                log.info("autopilot: %s unreadable: %s", f, exc)
        if not mids:  # nothing to read
            self.step("collect", "failed", "no_files")
            return {"state": "error", "error": {"code": "no_files"}, "skipped": skipped}
        self.step("collect", "done", str(len(mids)))
        self.show(skipped=skipped)
        if self.stopped():  # the person stopped it: the files stay listed, unread
            return None
        # 2. reading: the agent finds fact candidates, each with a quote that must be in its file
        self.step("read", "running", str(len(mids)))
        self.task_result("ingest", lambda: t._ingest(mids, stop=self.stopped))  # the panel's own reading, shown as reading on every view
        got = t.state().get("ingest") or {}  # how it ended
        if (got.get("error") or {}).get("code") == "agent_unavailable":  # no agent: nothing more can be written
            self.step("read", "failed", "agent_unavailable")
            return {"state": "error", "error": {"code": "agent_unavailable"}}
        self.step("read", "done" if got.get("state") == "done" else "failed", str(got.get("added", 0)) if got.get("state") == "done" else (got.get("error") or {}).get("code", ""))
        if self.stopped():  # stopped while it read: what was read waits in the profile to be confirmed by hand
            return None
        # 3. keeping: every fact whose quote checked out
        self.step("keep", "running")
        kept = profile.keep_all(api)  # the panel's own "keep all"
        if not record.has_record(api.facts.profile()):  # no role, school, project or activity in what was read: nothing to tell
            self.step("keep", "failed", "no_record")
            return {"state": "error", "error": {"code": "no_record"}}
        self.step("keep", "done", str(kept))
        return None

    def go(self, mids: list[str], paths: list[str], posting: str, url: str, again: str = "", theme: str = "mono", max_pages: int | None = None, job: str = "") -> dict:
        """The whole run. Each step's own task keeps its details; this one keeps the order and the summary. Returns how
        it ended ({state, result} or {state, error}); the caller writes it, together with the next run's start."""
        api, t = self.api, self.t  # short names
        if again:  # one edition's PDFs once more
            return self.again(again, theme, max_pages)
        with_job = bool(job or posting.strip() or url.strip())  # a posting, or a job already added, turns on the job's steps
        fresh = bool(mids or paths)  # new files to read; without them the facts already kept are tailored to the posting
        asks = bool(job) and any(q.get("text") for q in read_questions(api, job))  # a job added earlier may carry the application's own questions
        self.plan(with_job, fresh, analyze=not job, answers=asks)
        t0 = time.time()  # the run's clock
        if fresh:  # 1 to 3: the files read and their facts kept
            end = self.read_files(mids, paths)  # how the run ends early, if it does
            if end:  # nothing can be written
                return end
            if not self.stopped():  # 4. the name, email and phone
                self.step("contact", "running")
                try:
                    got = self.find_contact(mids)  # the fields filled
                    self.step("contact", "done", str(len(got)))
                except Exception as exc:  # noqa: BLE001  a missing name is said at the PDFs, with a field to fill
                    log.exception("autopilot contact failed")
                    self.step("contact", "failed", type(exc).__name__)
        elif not record.has_record(api.facts.profile()):  # a posting alone, and no record kept yet to tailor
            return {"state": "error", "error": {"code": "no_record"}}
        jid = job or GENERAL_EDITION  # the job asked for, else the edition with no job, unless a posting came
        if with_job and not job and not self.stopped():  # 4. the posting: its card, then the agent's reading of it
            self.step("analyze", "running")
            try:
                jid = applications.add_job(api, {"posting": posting, "url": url}, select=False)  # its folder and card; the job in view stays, so an edit in progress lands where it began
                t._analyze(jid)  # what the posting asks for, by the agent
                self.step("analyze", "done")
            except ValueError as exc:  # a link that did not open, or an empty posting
                self.step("analyze", "failed", str(exc))
                jid = GENERAL_EDITION  # the general documents still come out
        self.show(job=jid)  # the application this run makes: its Documents tab says so while it runs
        langs, deck = self.langs(), self.deck()  # the editions this run makes, and whether it draws the deck
        for sid, fn in (("write", lambda: t._write(jid, "ko")), ("english", lambda: self.task_result("translate", lambda: t._translate(None if jid == GENERAL_EDITION else jid))),
                        ("figures", lambda: t._figures(jid, "ko"))):  # 5 to 7: the words, the English, the figures
            if self.stopped():  # the person asked to stop
                break
            if not any(s["id"] == sid for s in self.steps):  # a step this run does not take (no deck: no figures for it)
                continue
            if (sid == "english" and ("en" not in langs or t.profile_lang() == "en")) or (sid == "figures" and not deck):  # no English edition to translate for, or no deck to draw for
                self.step(sid, "skipped")
                continue
            self.step(sid, "running")
            try:
                res = fn() or {}  # the panel's own step: {state, ...}
                ok = res.get("state") == "done"  # anything else is a reason
                self.step(sid, "done" if ok else "failed", "" if ok else str(res.get("state") or ""))
            except Exception as exc:  # noqa: BLE001  one step's failure leaves the others to run
                log.exception("autopilot step %s failed", sid)
                self.step(sid, "failed", type(exc).__name__)
        if asks and not self.stopped():  # the application's own questions, answered within their limits
            self.step("answers", "running")
            try:
                res = self.task_result(f"answers:{jid}", lambda: t._answers(jid))  # the panel's own task
                bad = sum(1 for q in read_questions(api, jid) if q.get("issues"))  # answers still to fix
                self.step("answers", "done" if res.get("state") == "done" and not bad else "failed",
                          str(len(read_questions(api, jid))) if res.get("state") == "done" and not bad else ("answers_need_attention" if bad else res.get("state", "")))
            except Exception as exc:  # noqa: BLE001  the documents still come out
                log.exception("autopilot answers failed")
                self.step("answers", "failed", type(exc).__name__)
        made = self.typeset(jid, with_job, theme, max_pages) if not self.stopped() else []  # 8. typesetting, both languages; the letter with them when there is a posting
        if with_job and jid != GENERAL_EDITION and not self.stopped():  # 9. the interview kit: its question map and the first scripts
            self.step("interview", "running")
            try:
                t.ensure_kit(jid, "ko")  # the question map
                n, stopped = t._draft_scenes(jid, SCRIPTS, cancel=self.stopped)  # the likeliest questions first; a stop ends it after the scripts in progress
                t.ensure_kit(jid, "ko")  # the map sees the drafts
                self.step("interview", "done" if n and not stopped else "failed", str(n))
            except Exception as exc:  # noqa: BLE001
                log.exception("autopilot interview failed")
                self.step("interview", "failed", type(exc).__name__)
        written = self.export(jid, made) if not self.stopped() else []  # 10. the Desktop
        return self.ending(jid, written, t0, made)

    def langs(self) -> list[str]:
        """The editions a run makes: the ones the person picked (settings "langs", both when none was picked). A profile
        written in English makes the English one only: a Korean edition is made from Korean words."""
        langs = market.edition_langs(self.api.settings())  # Korean, English or both, in that order
        return ["en"] if self.t.profile_lang() == "en" else langs

    def deck(self) -> bool:
        """Whether a run draws the portfolio (settings "deck", on when the person never said)."""
        return self.api.settings().get("deck") is not False

    def typeset(self, jid: str, with_cover: bool, theme: str, max_pages: int | None) -> list[str]:
        """Step 8: the editions the person picked, typeset by the panel's own build; a reason per language that failed.
        Returns the languages made by this run: only those are copied and shown, never an older edition left in the folder."""
        self.step("typeset", "running")
        made = []  # the languages made
        deck = self.deck()  # the portfolio, unless the person turned it off
        for lang in self.langs():  # Korean, then English, as picked
            try:
                res = self.task_result(f"build:{jid}", lambda: self.t._build(jid, lang, theme, max_pages, with_cover=with_cover, write_cover=with_cover, deck=deck))  # the panel's own build
                if res.get("state") == "done":  # typeset and checked
                    made.append(lang)
                else:  # the build's own reason, such as a missing name or translation, with its detail for the result's sentence
                    self.problems.append({"step": "typeset", "why": res.get("state"), "lang": lang, **({"detail": res["detail"]} if res.get("detail") else {})})
            except (Exception, SystemExit) as exc:  # noqa: BLE001  one language may fail alone, also when the engine exits with a message
                log.exception("autopilot typeset %s failed", lang)
                self.problems.append({"step": "typeset", "why": type(exc).__name__, "lang": lang})
        if with_cover:  # a posting's run writes its letter with the build: one that did not come out is said on the result, not left for the person to find missing
            for lang in made:  # each edition made
                letter = documents.build_record(self.t, jid, lang).get("cover") or None  # the build's record of its letter (None: no letter step on this PC)
                if letter and letter.get("state") not in ("done", "drafted"):  # written and typeset, or written with no typesetting here: anything else was not written
                    self.problems.append({"step": "cover", "why": letter.get("error") or letter.get("state") or "failed", "lang": lang})
        self.step("typeset", "done" if made else "failed", ", ".join(made) if made else next((p["why"] for p in self.problems if p["step"] == "typeset"), ""))
        return made  # for the copies and the tiles

    def export(self, jid: str, langs: list[str]) -> list[str]:
        """Step 10: the editions this run made, copied to the Desktop under readable names."""
        self.step("export", "running")
        written = []  # the names
        for lang in langs:  # each edition made by this run
            refused = []  # a Word or PowerPoint file kept home by its own check
            try:
                written += self.t.export(jid, lang, refused)  # readable names, never overwriting
            except ValueError as exc:  # it failed its checks, changed after them, or its copy did not read back: said on the result
                self.problems.append({"step": "export", "why": str(exc), "lang": lang})
            except Exception as exc:  # noqa: BLE001  an edition that was not made has nothing to copy
                log.info("autopilot export %s: %s", lang, exc)
                if documents.desktop_refused(exc):  # it was made, and the system keeps the Desktop shut: said on the result
                    self.problems.append({"step": "export", "why": "desktop_refused", "lang": lang})
            self.problems += [{"step": "export", "why": r["why"], "lang": lang} for r in refused]  # said on the result too, with why
        if jid != GENERAL_EDITION:  # a job's answers, as one text file beside its documents
            try:
                written += self.t.export_answers(jid)  # none when there are no questions
            except ValueError as exc:  # an answer still to fix: said on the result
                self.problems.append({"step": "export", "why": str(exc)})
            except PermissionError as exc:  # the Desktop again: the run still ends with what it made
                if not documents.desktop_refused(exc):
                    raise
                self.problems.append({"step": "export", "why": "desktop_refused"})
        self.step("export", "done" if written else "failed", str(len(written)))
        return written

    def ending(self, jid: str, written: list[str], t0: float, made: list[str] | None = None) -> dict:
        """How the run ended, for the chain to write: the job, the editions it made, the files, the time and what went wrong."""
        for s in self.steps:  # what never ran because the person stopped it
            if s["state"] == "waiting":
                s["state"] = "skipped"
        self.show(step="")  # the steps as they ended
        return {"state": "done", "result": {"job": jid, "langs": list(made or []), "files": written, "seconds": round(time.time() - t0), "stopped": self.stopped(),
                                            "problems": self.problems[:12]}}

    def again(self, jid: str, theme: str, max_pages: int | None) -> dict:
        """One edition's PDFs once more, and their copies on the Desktop (the person filled in what was missing)."""
        self.plan(False, again=True)
        t0 = time.time()  # the run's clock
        made = self.typeset(jid, jid != GENERAL_EDITION, theme, max_pages)  # the letter too, for a job
        written = self.export(jid, made) if not self.stopped() else []
        return self.ending(jid, written, t0, made)
