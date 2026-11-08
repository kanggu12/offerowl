"""The user's workspace on disk: where each file lives, safe writes, the undo history, the jobs and their board.

The layout is described in docs/ARCHITECTURE.md ("Your workspace"):

    profile/      profile.json (built from the confirmed facts), base.json (an imported profile), details.json
    sources/      the material added, materials.json, candidates.json, review.json, edits.json
    jobs/<job>/   posting.md, plan.json, status.json, resume/, cover/, interview/, submitted/, materials/ (materials.py)
    .history/     undo snapshots, newest last

Every change goes through Workspace.change(), which keeps the files it touches as they were, so one undo puts them
back. Nothing here talks to the agent or renders anything.
"""
from __future__ import annotations

import contextlib  # the change() context manager
import datetime  # dates on the board
import hashlib  # hashes of the frozen copies
import json  # every state file is JSON
import os  # atomic replace
import re  # job folder names
import shutil  # copies of submitted files
import sys  # Windows, where an open file stops a move for a moment
import threading  # one writer at a time
import time  # undo coalescing
from pathlib import Path  # paths

HISTORY_MAX = 50  # undo steps kept; the oldest goes first
COALESCE_S = 4.0  # typing in one field within this many seconds is one undo step
STAGES = ("preparing", "submitted", "interview", "result")  # the board's columns, in order


def today() -> str:
    """Today's date as the board shows it (YYYY-MM-DD, local time)."""
    return datetime.date.today().isoformat()  # local date; the board has no time of day


def read_json(path: Path, default):
    """A JSON file, or `default` when it is missing or unreadable (a half-written file must not stop the panel)."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))  # the file as data
    except (OSError, ValueError):
        return default  # missing or broken: start from the default


def tmp_name(path: Path) -> Path:
    """A temporary file beside the target, unique to this process and thread (two writers never share one)."""
    return path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")  # same disk, so the rename is atomic


def retried(op, *args):
    """op(*args), a move (os.replace, Path.rename), waited for on Windows: there a file someone has open, as the page's next
    read of the state or a virus scanner looking at a new file, refuses the move with PermissionError for a moment (pip waits
    the same way). Elsewhere the error stands at once; on Windows after about two seconds."""
    for _ in range(40):  # 40 tries, 50 ms apart
        try:
            return op(*args)  # moved
        except PermissionError:  # held open for the moment, or refused for good
            if sys.platform != "win32":  # nowhere else does an open file stop a move
                raise
            time.sleep(0.05)  # a read of the state is over in a moment
    return op(*args)  # the last try: its error goes to the caller


def write_json(path: Path, data) -> None:
    """Write JSON through a temporary file and a rename, so a crash never leaves half a file behind."""
    path.parent.mkdir(parents=True, exist_ok=True)  # the folder may be new
    tmp = tmp_name(path)  # beside the target, same disk, unique to this writer
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")  # readable on disk
    retried(os.replace, tmp, path)  # atomic on every system


def write_text(path: Path, text: str) -> None:
    """Write text the same safe way (postings)."""
    path.parent.mkdir(parents=True, exist_ok=True)  # the folder may be new
    tmp = tmp_name(path)  # beside the target, unique to this writer
    tmp.write_text(text, encoding="utf-8")  # the whole text
    retried(os.replace, tmp, path)  # atomic replace


def slug(text: str) -> str:
    """A folder name from a company or role: letters, digits and Hangul kept, the rest dashes, at most 32 characters."""
    s = re.sub(r"[^0-9a-z가-힣]+", "-", (text or "").lower()).strip("-")  # safe characters only
    return s[:32].strip("-") or "job"  # never empty


def sha256(path: Path) -> str:
    """The SHA-256 of a file, for the frozen copies of a submitted application."""
    h = hashlib.sha256()  # streaming hash
    with path.open("rb") as f:  # binary read
        for block in iter(lambda: f.read(1 << 20), b""):  # one MiB at a time
            h.update(block)  # add the block
    return h.hexdigest()  # hex string


class Workspace:
    """One person's workspace folder. All writes take the same lock, so two requests never interleave."""

    def __init__(self, root: Path):
        self.root = Path(root)  # the workspace folder
        self.lock = threading.RLock()  # re-entrant: change() calls write helpers that also lock
        for sub in ("profile", "sources", "jobs", "style", ".history"):  # the layout of docs/ARCHITECTURE.md
            (self.root / sub).mkdir(parents=True, exist_ok=True)  # created on first use

    # ---------------------------------------------------------------- paths

    def path(self, *parts: str) -> Path:
        """A path inside the workspace."""
        return self.root.joinpath(*parts)  # plain join; callers pass fixed names

    def job_dir(self, job_id: str) -> Path:
        """A job's folder. The id is checked against the folder-name rule so it can never leave jobs/."""
        if not re.fullmatch(r"[0-9a-z가-힣-]{1,40}", job_id or ""):  # same characters slug() makes
            raise ValueError("job id")  # a request with a made-up id
        return self.root / "jobs" / job_id  # inside jobs/

    # ---------------------------------------------------------------- undo

    def _snapshot_files(self, rels) -> dict:
        """The text of each file (relative path) as it is now; None for a file that does not exist."""
        out = {}  # relative path -> text or None
        for rel in rels:  # each file the change will touch
            p = self.root / rel  # absolute path
            out[rel] = p.read_text(encoding="utf-8") if p.is_file() else None  # None means 'did not exist'
        return out

    def _history(self) -> list[Path]:
        """The undo snapshots, oldest first."""
        return sorted(self.path(".history").glob("*.json"))  # names are zero-padded counters

    # Lists that also grow outside any undo step (a file added is listed at once, before it is read): an undo puts back the
    # records it had and drops the ones the step itself made, and keeps the records added since, whose files stay on disk.
    MERGED = ("sources/materials.json",)

    @staticmethod
    def _ids(text: str | None) -> list:
        """The ids of the records in a merged list's text."""
        try:
            return [m.get("id") for m in (json.loads(text) if text else []) if isinstance(m, dict)]  # each record's id
        except ValueError:  # a broken file has no records to keep apart
            return []

    @contextlib.contextmanager
    def change(self, label: dict, rels, coalesce: str | None = None):
        """Make a change that one undo can take back. `rels` names every file (relative to the workspace) the change
        may write. `label` says what it was, for the undo button. Changes with the same `coalesce` key made within a
        few seconds are one undo step (typing in a field saves on every pause)."""
        with self.lock:  # one change at a time
            before = self._snapshot_files(rels)  # the files as they were
            yield  # the caller writes
            after = self._snapshot_files(rels)  # the files as they are now
            if after == before:  # nothing changed: no undo step
                return
            made = {rel: self._ids(after[rel]) for rel in self.MERGED if rel in after}  # what each merged list held right after the step
            hist = self._history()  # existing steps
            if coalesce and hist:  # typing in the same field again
                last = read_json(hist[-1], {})  # newest step
                if last.get("coalesce") == coalesce and time.time() - float(last.get("t") or 0) < COALESCE_S:
                    last["t"] = time.time()  # extend the window; keep the older 'before'
                    for rel, ids in made.items():  # the records this longer step made
                        last.setdefault("made", {})[rel] = sorted(set((last.get("made") or {}).get(rel) or []) | set(ids), key=str)
                    write_json(hist[-1], last)  # the same step covers this edit too
                    return
            n = int(hist[-1].stem) + 1 if hist else 1  # next counter
            write_json(self.path(".history", f"{n:06d}.json"),
                       {"t": time.time(), "label": label, "coalesce": coalesce, "files": before, "made": made})  # the restore point
            for old in self._history()[:-HISTORY_MAX]:  # keep the newest HISTORY_MAX
                old.unlink(missing_ok=True)  # the oldest steps go

    def history(self) -> list[dict]:
        """The undo steps, newest first, as the History tab lists them: {n, t, label}."""
        out = []  # newest first
        for f in reversed(self._history()):  # every step
            rec = read_json(f, {})  # its record
            out.append({"n": int(f.stem), "t": rec.get("t"), "label": rec.get("label") or {}})  # its number, time and words
        return out  # the files themselves never leave this module

    def undo_label(self) -> dict | None:
        """What the next undo would take back, or None."""
        hist = self._history()  # all steps
        return read_json(hist[-1], {}).get("label") if hist else None  # newest step's label

    def undo(self) -> dict | None:
        """Put back the files of the newest step and forget it. Returns its label, or None when there is nothing."""
        with self.lock:  # no change may run meanwhile
            hist = self._history()  # all steps
            if not hist:  # nothing to undo
                return None
            step = read_json(hist[-1], {})  # newest step
            for rel, text in (step.get("files") or {}).items():  # each file as it was
                p = self.root / rel  # absolute path
                if not p.resolve().is_relative_to(self.root.resolve()):  # never write outside the workspace: a sibling folder shares its name's start
                    continue
                if rel in self.MERGED:  # the records it had, and those added since the step
                    known = set(self._ids(text)) | set((step.get("made") or {}).get(rel) or [])  # before the step, or made by it
                    since = [m for m in read_json(p, []) if isinstance(m, dict) and m.get("id") not in known]  # added after it
                    write_json(p, (json.loads(text) if text else []) + since)  # the step's own records go back as they were
                elif text is None:  # it did not exist before the change
                    p.unlink(missing_ok=True)  # so it goes
                    if p.parent.parent == self.path("jobs"):  # a job's folder the step made: gone with its last file, so its name is free again
                        try:
                            p.parent.rmdir()  # only when nothing else is in it
                        except OSError:  # files of later work stay, and the folder with them
                            pass
                else:
                    write_text(p, text)  # its old text back
            hist[-1].unlink(missing_ok=True)  # the step is used
            return step.get("label") or {}  # what was undone

    # ---------------------------------------------------------------- settings of this workspace

    def prefs(self) -> dict:
        """Small choices kept with the workspace (the job in view, the guide hidden)."""
        return read_json(self.path("prefs.json"), {})  # empty when new

    def set_prefs(self, **values) -> None:
        """Change some of those choices (not undoable: they are where you are, not what you made)."""
        with self.lock:  # one writer
            p = self.prefs()  # current
            p.update(values)  # changed keys
            write_json(self.path("prefs.json"), p)  # saved

    # ---------------------------------------------------------------- materials

    def materials(self) -> list[dict]:
        """The material added, in the order it came, without the removed ones."""
        return [m for m in read_json(self.path("sources", "materials.json"), []) if not m.get("removed")]  # visible ones

    def all_materials(self) -> list[dict]:
        """Every material record, the removed ones too (undo needs them)."""
        return read_json(self.path("sources", "materials.json"), [])  # the whole list

    def add_material(self, name: str, data: bytes) -> dict:
        """Keep one file in sources/ under a safe name and list it. Returns its record."""
        with self.lock:  # one writer
            items = self.all_materials()  # existing
            on_disk = [int(m.group(1)) for f in self.path("sources").glob("m*_*") if (m := re.match(r"m(\d+)_", f.name))]  # files kept, listed or not
            n = 1 + max([int(m["id"][1:]) for m in items if re.fullmatch(r"m\d+", m.get("id", ""))] + on_disk or [0])  # next id, never one a file already has
            mid = f"m{n}"  # material id
            base = re.sub(r"[^\w가-힣.() -]+", "_", Path(name).name).strip() or "file"  # safe file name, no folders
            stored = f"{mid}_{base}"[:120]  # unique by the id prefix
            (self.path("sources") / stored).write_bytes(data)  # the file itself
            rec = {"id": mid, "name": Path(name).name[:200], "file": stored, "size": len(data),
                   "kind": kind_of(base, data), "added": today(), "state": "new", "facts": 0}  # its record
            items.append(rec)  # listed
            write_json(self.path("sources", "materials.json"), items)  # saved
            return rec

    ARCHIVE_KINDS = {".pdf", ".docx", ".pptx", ".txt", ".md", ".json", ".csv", ".yaml", ".yml", ".png", ".jpg", ".jpeg"}  # what a zip may hold that the readers know
    LINKEDIN_CAREER = {"profile.csv", "positions.csv", "education.csv", "skills.csv", "certifications.csv", "projects.csv", "publications.csv",
                       "honors.csv", "languages.csv", "courses.csv", "patents.csv", "volunteering.csv"}  # a LinkedIn export's files about the person's own career
    ARCHIVE_FILES, ARCHIVE_BYTES = 300, 300_000_000  # a zip's files and their bytes once unpacked: past either, the rest stays packed

    def add_materials(self, name: str, data: bytes) -> list[dict]:
        """One upload as sources: a zip (a LinkedIn data export, a folder of old documents someone zipped) gives each file in it
        the readers know, under the zip's name; anything else is one file. Returns their records."""
        import io  # the zip in memory
        import zipfile  # its members
        if not (Path(name).suffix.lower() == ".zip" and zipfile.is_zipfile(io.BytesIO(data))):  # one ordinary file
            return [self.add_material(name, data)]
        out, total = [], 0  # the records, the bytes unpacked so far
        stem = Path(name).stem[:60]  # the zip's name, before each file's
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = {Path(i.filename).name.lower() for i in z.infolist()}  # what the zip holds
            linkedin = "positions.csv" in names  # a LinkedIn data export: its career files are named this way
            for info in z.infolist():
                if linkedin and Path(info.filename).name.lower() not in self.LINKEDIN_CAREER:  # connections, messages, invitations: other people's, never read
                    continue
                inner = Path(info.filename)  # the member's path inside the zip, never used as a path here
                if info.is_dir() or inner.suffix.lower() not in self.ARCHIVE_KINDS or any(part.startswith((".", "__MACOSX")) for part in inner.parts):
                    continue  # folders, kinds no reader knows, hidden files and a Mac's resource forks
                if len(out) >= self.ARCHIVE_FILES or total + info.file_size > self.ARCHIVE_BYTES:  # a zip far larger than a career
                    break
                body = z.read(info)  # its bytes
                total += len(body)
                if body:  # an empty member is nothing to read
                    out.append(self.add_material(f"{stem} - {inner.name}", body))
        return out

    def update_material(self, mid: str, **values) -> None:
        """Change a material's record (its reading state, its fact count)."""
        with self.lock:  # one writer
            items = self.all_materials()  # all records
            for m in items:  # find it
                if m.get("id") == mid:
                    m.update(values)  # new values
            write_json(self.path("sources", "materials.json"), items)  # saved

    def material_path(self, rec: dict) -> Path:
        """Where a material's file is kept."""
        return self.path("sources", Path(rec["file"]).name)  # inside sources/, whatever the record says

    # ---------------------------------------------------------------- jobs

    def jobs(self, removed: bool = False, kind: str = "job") -> list[dict]:
        """Every job's status, oldest first (the board's order). Removed jobs are left out unless asked for. kind "edition"
        lists the named general editions instead (no posting, never on the board)."""
        out = []  # status records
        for d in sorted(self.path("jobs").iterdir()) if self.path("jobs").is_dir() else []:  # each job folder
            st = read_json(d / "status.json", None)  # its status
            if isinstance(st, dict) and (removed or not st.get("removed")) and (st.get("kind") or "job") == kind:  # a real, visible one of that kind
                out.append(st)
        return sorted(out, key=lambda s: (s.get("created") or "", s.get("seq") or 0))  # oldest first

    @staticmethod
    def sniff_ok(ext: str, data: bytes) -> bool:
        """Do the first bytes match the type the name gives: a PDF starts with %PDF, a Word file or slides are a zip."""
        return data.startswith(b"%PDF") if ext == ".pdf" else data.startswith(b"PK\x03\x04") if ext in (".docx", ".pptx") else False

    def editions(self) -> list[dict]:
        """The named general editions, oldest first: editions with no posting, kept like a job's but off the board."""
        return self.jobs(kind="edition")

    def new_edition_id(self, name: str) -> str:
        """A new folder name for a named edition: a dash, then the name (no company name starts with one), made unique."""
        base = ("-" + slug(name or "edition"))[:40]  # readable name, apart from every job's
        taken = {d.name for d in self.path("jobs").iterdir()} if self.path("jobs").is_dir() else set()  # existing folders
        jid, n = base, 2  # first try the plain name
        while jid in taken or jid == "-general":  # already used, or the general edition's own folder
            jid, n = f"{base}-{n}"[:40], n + 1  # add a counter
        return jid

    def new_job_id(self, company: str, role: str) -> str:
        """A new folder name for a job: the company (else the role), made unique with -2, -3 ..."""
        base = slug(company or role or "job")  # readable name
        taken = {d.name for d in self.path("jobs").iterdir()} if self.path("jobs").is_dir() else set()  # existing folders
        jid, n = base, 2  # first try the plain name
        while jid in taken:  # already used
            jid, n = f"{base}-{n}"[:40], n + 1  # add a counter
        return jid

    def job(self, job_id: str) -> dict | None:
        """One job's status, or None."""
        st = read_json(self.job_dir(job_id) / "status.json", None)  # its record
        return st if isinstance(st, dict) else None

    def job_files(self, job_id: str) -> list[str]:
        """The files of a job a change may touch (relative to the workspace), for change()."""
        return [f"jobs/{job_id}/status.json", f"jobs/{job_id}/posting.md", f"jobs/{job_id}/plan.json"]

    def save_job(self, st: dict) -> None:
        """Write a job's status."""
        write_json(self.job_dir(st["id"]) / "status.json", st)  # into its folder

    def freeze(self, job_id: str, files: dict[str, Path]) -> dict:
        """Keep frozen copies of what was submitted, with their hashes: jobs/<job>/submitted/<time>/. Returns the record."""
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")  # one folder per lock
        dest = self.job_dir(job_id) / "submitted" / stamp  # frozen copies
        dest.mkdir(parents=True, exist_ok=True)  # new folder
        hashes = {}  # file name -> sha256
        for name, src in files.items():  # each document
            shutil.copy2(src, dest / name)  # an exact copy
            hashes[name] = sha256(dest / name)  # what it was
        write_json(dest / "hashes.json", hashes)  # kept beside the copies
        return {"at": today(), "folder": stamp, "files": hashes}  # the lock record


def kind_of(name: str, data: bytes) -> str:
    """What kind of material a file is, by its name and first bytes: profile, pdf, word, slides, image, text or other."""
    low = name.lower()  # extension test
    if low.endswith(".json"):  # maybe an Offerowl profile
        try:
            doc = json.loads(data.decode("utf-8"))  # parse it
            if isinstance(doc, dict) and str(doc.get("schema", "")).startswith("resume-profile/"):  # our schema
                return "profile"
        except (UnicodeDecodeError, ValueError):
            pass  # not JSON after all
        return "text"  # other JSON is read as text
    if low.endswith(".pdf"):
        return "pdf"
    if low.endswith(".docx"):
        return "word"
    if low.endswith(".pptx"):
        return "slides"
    if low.endswith((".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp")):
        return "image"
    if low.endswith((".md", ".txt", ".csv", ".yaml", ".yml")):
        return "text"
    return "other"  # read as nothing; the panel says so
