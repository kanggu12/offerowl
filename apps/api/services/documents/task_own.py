"""Tasks' part for an application's own edition (apps/api/tasks.py inherits it)."""
from __future__ import annotations

from pathlib import Path  # paths
import hashlib  # hashes
import re  # names and patterns
import shutil  # copies and tool lookup

from ..profile import Facts  # noqa: E402  the profile's facts, and an own edition's
from ...core.stamps import _cached, file_hash  # noqa: E402  a small file read again only when it changed; a file's short hash
from ...core.workspace import Workspace, read_json, sha256, write_json  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]  # the repository (or the app's bundle)
# The layout choices an application's own edition may carry (editions.own_edition, resume_form.js reads them under these names);
# blind: the edition is made as a blind edition (Tasks.blind_choice), so one brought in blind stays blind;
# competencyWeak, competencyDrop: the competencies it sends to the back or leaves out, which a job drafted from the profile takes from
# its posting analysis (tasks.edition_cfg reads no plan.json for an own edition, so without them it printed the profile's order only)
OWN_FORM_KEYS = ("competencyFigure", "footerLabel", "skillsFocus", "skillsStrong", "skillsHighlight", "photo", "plain", "titleView", "blind",
                 "competencyWeak", "competencyDrop", "tenure", "about")  # tenure: false prints no "N년 N개월" per company and no total
# The parts of the resume any edition can leave out, by language: the about-me ("about": false) and the time at each company
# with its total ("tenure": false). An own edition
# keeps them in own/form.json with its other layout choices; any other edition (a job drafted from the profile, the general
# edition, a named edition) in form.json beside its posting. No file, or no key: printed (a new workspace has none)
EDITION_SWITCHES = ("about", "tenure")


OWN_FILE = re.compile(r"(resume|cover|deck)_(ko|en)(?:~(\d{1,6}))?(\.pdf|\.docx)")  # <kind>_<lang>.<ext>, then the ones that replaced it ~2, ~3


def own_versions(folder: Path, kind: str, lang: str) -> list:
    """The documents brought in for an edition in one kind and language, the one in force last: <kind>_<lang>.<ext> first,
    then each that replaced it (<kind>_<lang>~2.<ext>, ~3 ...). An upload never writes over an earlier one, so its undo step
    takes the newest away and the one before stands again (editions.keep_own_file)."""
    found = []  # (number, file)
    for f in folder.glob(f"{kind}_{lang}*") if folder.is_dir() else []:  # a write in progress (.tmp) never matches the pattern
        m = OWN_FILE.fullmatch(f.name)
        if m and m.group(1) == kind and m.group(2) == lang and f.is_file():
            found.append((int(m.group(3) or 1), f))
    return [f for _, f in sorted(found)]


class OwnEdition:
    """An application's own edition: a resume or deck the person brought in for one job, kept beside it, typeset from its own
    profile or handed back as it came, and the cover letter's pages as they were sent."""

    def __init__(self):
        super().__init__()  # the other parts' own
        self._own_facts: dict[str, Facts] = {}  # each job's own edition, read once (own_dir)

    def own_dir(self, job_id: str | None) -> Path | None:
        """The folder of a job's own edition (a resume the person already wrote for it, brought in whole: editions.own_edition),
        or None when the job is drafted from the profile."""
        if not job_id or job_id == "-general":  # no job, or the general edition (the profile itself)
            return None
        d = self.ws.job_dir(job_id) / "own"  # beside the job's other files
        return d if (d / "profile" / "profile.json").is_file() else None

    def own_meta(self, job_id: str | None) -> dict:
        """What a job's own edition says of itself (own/own.json, written by editions.own_edition and editions.copy): its languages,
        the name it came in as, the day, and the edition it was started from. {} when the job has none. The state asks this
        for every job at every poll: the file is read again only when it changed."""
        d = self.own_dir(job_id)  # the edition, if any
        if d is None:  # drafted from the profile
            return {}
        got = _cached("own", d / "own.json", lambda f: read_json(f, {}) or {})  # remembered while the file is unchanged
        return dict(got) if isinstance(got, dict) else {}  # a copy: the memory's own is never changed by a caller

    def own_langs(self, job_id: str | None) -> list:
        """The languages a job's own edition was written in: its documents in another language need a translation."""
        return list(self.own_meta(job_id).get("langs") or [])  # [] when the job has no own edition

    def own_files(self, job_id: str | None) -> list:
        """The documents the person brought in as files for this edition (editions.keep_own_file), as "<kind>_<lang>" (resume_ko,
        cover_en): each stands for what Offerowl would typeset in that language."""
        if not job_id or job_id == "-general":  # the general edition keeps its files in the profile
            return []
        d = self.ws.job_dir(job_id) / "own" / "files"  # where they are kept
        return [f"{k}_{lang}" for k in ("cover", "deck", "resume") for lang in ("en", "ko") if own_versions(d, k, lang)]  # one per kind and language, in name order

    def own_info(self, job_id: str | None) -> dict | None:
        """What the panel says of a job's own things before its edition is replaced or started from: the day its own edition's
        words came (or were started), the edition they were started from, how many of its facts the person rewrote and how many
        sentences they locked, and the files brought in for it. None when it has neither words nor files of its own."""
        files = self.own_files(job_id)  # documents that stand for the typeset ones
        meta = self.own_meta(job_id)  # its words' record
        if not meta and not files:  # nothing of its own: it prints the general resume
            return None
        d = self.own_dir(job_id)  # its words' folder, if any
        count = lambda name: _cached("count", d / "sources" / name, lambda f: len(read_json(f, {}) or {})) if d else 0  # noqa: E731  entries of a small file, read again only when it changed
        src = meta.get("from") if isinstance(meta.get("from"), dict) else None  # where it was started from, when it was
        return {"at": str(meta.get("at") or ""), "from": {"job": str(src.get("job") or ""), "name": str(src.get("name") or "")} if src else None,
                "edited": count("edits.json"), "locked": count("locks.json"), "files": files}  # the facts rewritten, the sentences locked

    def own_form(self, job_id: str | None, lang: str) -> dict:
        """The layout choices a job's own edition was made with, in this language (own/form.json, editions.own_edition)."""
        d = self.own_dir(job_id)  # the edition, if any
        form = (read_json(d / "form.json", {}) or {}).get(lang) if d else None  # its choices for this language
        return {k: v for k, v in (form or {}).items() if k in OWN_FORM_KEYS}  # only what the form reads

    def edition_form_file(self, job_id: str | None) -> Path:
        """The file an edition keeps its switches in (EDITION_SWITCHES): own/form.json for a job's own edition, else form.json
        in the job's folder (the general edition's when no job is named)."""
        jid = job_id or "-general"  # no job: the general edition
        own = self.own_dir(jid)  # the job's own edition, if any
        return own / "form.json" if own is not None else self.ws.job_dir(jid) / "form.json"  # with its layout choices, or beside its posting

    def edition_switches(self, job_id: str | None, lang: str) -> dict:
        """The parts this edition leaves out in this language, {switch: False}; {} prints every part. False turns a part off,
        true turns it on; a switch the edition never set follows the edition's look (src/market.py: an English edition has
        no about-me unless the person turns it on)."""
        form = read_json(self.edition_form_file(job_id), {})  # its switches, by language
        mine = form.get(lang) if isinstance(form, dict) else None  # this language's
        mine = mine if isinstance(mine, dict) else {}  # none set
        look = self.edition_look(job_id, lang)  # the edition's defaults
        return {k: False for k in EDITION_SWITCHES if mine.get(k) is False or (mine.get(k) is not True and look.get(k) is False)}  # the parts it leaves out

    def own_src(self, job_id: str | None, lang: str) -> Path | str | None:
        """The profile a job's own edition prints in this language, "own_lang" when it was brought in without that language,
        or None when the job has no own edition."""
        own = self.own_dir(job_id)  # the edition, if any
        if own is None:
            return None
        return own / "profile" / "profile.json" if lang in self.own_langs(job_id) else "own_lang"

    def own_file(self, job_id: str | None, kind: str, lang: str) -> Path | None:
        """The document the person made for this edition (editions.keep_own_file): resume, cover or deck, in this language, or None."""
        if not job_id:  # the general edition keeps its files in the profile (deck.pdf)
            return None
        found = own_versions(self.ws.job_dir(job_id) / "own" / "files", kind, lang)  # every one brought in, the one in force last
        return found[-1] if found else None

    def _own_pdf(self, job_id: str | None, kind: str, lang: str, out_dir: Path) -> Path | None:
        """The PDF of the person's own document for this edition: copied, or made from the Word file by LibreOffice (the
        renderer's toolchain). None when there is none. Raises SystemExit like the typesetting when the conversion fails."""
        import resume  # the toolchain
        f = self.own_file(job_id, kind, lang)  # the file, if any
        if f is None:
            return None
        pdf = out_dir / f"own_{kind}.pdf"  # where the edition's PDF of it goes
        if f.suffix == ".pdf":  # already a PDF: as it is
            shutil.copyfile(f, pdf)
        else:
            made = None  # the PDF LibreOffice writes into the engine's folder
            try:
                made = resume.docx_to_pdf(f)  # the Word file through LibreOffice, in the container when it is the renderer
                shutil.copyfile(made, pdf)  # beside the edition
                shutil.copyfile(f, out_dir / f"own_{kind}.docx")  # and the Word file it came from
            finally:  # the person's file does not stay in the engine's folder, made or not: its staged copy and the PDF go
                if made is not None:
                    made.unlink(missing_ok=True)
                (ROOT / "output" / "_inputs" / (hashlib.sha1(str(f.resolve()).encode()).hexdigest()[:8] + "_" + re.sub(r"[^\w가-힣.-]", "_", f.name))).unlink(missing_ok=True)  # named as resume.rel names it
        import pdfmeta  # src/pdfmeta.py: the title and the author a reader shows
        try:
            meta = pdfmeta.read(pdf)  # what the file says of itself
        except Exception:  # noqa: BLE001  a file this cannot read keeps what it has
            meta = {"title": "-", "author": "-"}
        if not meta.get("title") or not meta.get("author"):  # a Word file's PDF often has neither: a recruiter's window would show none
            resume.stamp_meta(pdf, str(out_dir / "profile.json"), str(out_dir / "job.json"), kind)  # the person's name and the document's kind, as Offerowl's own PDFs carry
        return pdf

    def own_stamp(self, job_id: str | None) -> str:
        """What a job's own edition and own files are now (a short hash), "" when it has neither: an edition made from them is
        stale when they change, and never because the profile changed."""
        if not job_id or job_id == "-general":  # the general edition is the profile itself
            return ""
        d = self.ws.job_dir(job_id) / "own"  # the job's own things
        files = [own_versions(d / "files", *name.split("_"))[-1] for name in self.own_files(job_id)]  # its own documents in force (the ones they replaced wait for an undo)
        prof = d / "profile" / "profile.json"  # its own edition's words
        if not files and not prof.is_file():  # neither
            return ""
        return hashlib.sha256("|".join(file_hash(f) for f in [prof, *files]).encode()).hexdigest()[:16]

    def facts_for(self, job_id: str | None) -> Facts:
        """The facts a job's documents are made from: the job's own edition when it has one, else the profile's."""
        d = self.own_dir(job_id)  # the edition, if any
        if d is None:  # drafted from the profile
            return self.facts
        key = str(d)  # one reader per edition
        if key not in self._own_facts:  # read once
            from ..profile import OwnFacts  # the job's own facts
            self._own_facts[key] = OwnFacts(Workspace(d), self.facts)
        return self._own_facts[key]

    def forget_own(self, job_id: str) -> None:
        """A job's own edition was brought in again or taken away: the next read starts fresh."""
        self._own_facts.pop(str(self.ws.job_dir(job_id) / "own"), None)

    def sent_letter(self, job_id: str, lang: str) -> tuple[Path, str] | None:
        """The cover letter that went out with this application in this language, with its SHA-256, when the lock holds one
        whose bytes are still what was frozen; else None."""
        st = self.ws.job(job_id) or {}  # the job's record
        lock = st.get("locked") if isinstance(st.get("locked"), dict) else None  # what was submitted, if it was
        want = ((lock or {}).get("files") or {}).get("cover.pdf") if (lock or {}).get("lang") == lang else None  # the letter's frozen hash
        if not want or not re.fullmatch(r"[\w-]{1,80}", str(lock.get("folder") or "")):  # no letter went out in this language, or a folder name that is not one
            return None
        f = self.ws.job_dir(job_id) / "submitted" / lock["folder"] / "cover.pdf"  # the frozen copy
        return (f, want) if f.is_file() and sha256(f) == want else None  # only the bytes that were sent

    def letter_pages(self, job_id: str, lang: str) -> int | None:
        """The page pictures of a letter the person made, for an edition made before the build drew them (the Cover letter
        tab shows such a letter only as pictures, so it said "No PDF yet" though the PDF was there). A job submitted with a
        letter shows the copy that went out, byte for byte. Returns the pages drawn, or None when there was nothing to do:
        no edition, a letter Offerowl drafted (its build draws its own pages), or pictures already there."""
        out_dir = self.build_dir(job_id, lang)  # the edition
        b = read_json(out_dir / "build.json", None)  # its record
        if not isinstance(b, dict) or b.get("blind"):  # never made, or a blind edition (it has no letter)
            return None
        cover = b.get("cover") if isinstance(b.get("cover"), dict) else None  # what the build said of its letter
        sent = self.sent_letter(job_id, lang)  # the letter that went out, if one did
        if sent is None and not (cover and cover.get("own")):  # no letter of the person's own
            return None
        if cover and "pages" in cover and (sent is None or cover.get("sent") == sent[1]):  # drawn already, from the right bytes
            return None
        pdf = out_dir / "cover.pdf"  # the edition's letter
        if sent is not None and (not pdf.is_file() or sha256(pdf) != sent[1]):  # submitted: the edition's letter is the copy that went out
            shutil.copyfile(sent[0], pdf)
            (out_dir / "cover.docx").unlink(missing_ok=True)  # a Word file made from another source is not that copy
        if not pdf.is_file():  # nothing to draw
            return None
        n = self._previews(pdf, out_dir / "preview", "c", 110)  # its pages, as a build draws them
        cover = {**(cover or {"state": "done", "issues": [], "notes": ["own_file"]}), "own": True, "pages": n}  # shown as its pages
        if sent is not None:  # which bytes they are
            cover["sent"] = sent[1]
        b["cover"] = cover  # the record says so
        b.setdefault("hashes", {})["cover.pdf"] = file_hash(pdf)  # what an export checks against
        write_json(out_dir / "build.json", b)  # kept with the edition
        return n
