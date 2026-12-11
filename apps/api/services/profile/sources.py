"""The person's sources: the files brought in for the profile, as the Library opens them and as the Trash lists them, puts
them back and deletes them for good (apps/api/services/library/removed.py asks here, never reading these files itself).

A source taken off (remove_material) waits with what it took along in sources/removed/<id>.json: its facts, the
imported profile it was, the example's details. Putting it back brings those back in one undo step; deleting it for good
leaves nothing of it in the profile's files nor in the undo steps' copies of them.
"""
from __future__ import annotations

import json  # the undo steps' copies of files, and the example's details
import re  # ids
from pathlib import Path  # paths

from ...core.workspace import drop_broken, dump_json, gone, now_minute, read_json, write_json  # files, their one spelling, a file deleted or refused, the minute
from .facts import FACT_FILES  # the files a fact change touches

SOURCE_ID = re.compile(r"m\d{1,9}")  # a source's id, as Workspace.add_material makes them
ROOT = Path(__file__).resolve().parents[4]  # the repository (or the app's bundle)
EXAMPLE = ROOT / "examples" / "sample_ko.json"  # the fictional engineer a request that names no person gets, as before people were offered
EXAMPLE_EN = ROOT / "examples" / "sample_full_en.json"  # the same person, written in English, for someone using the panel in English
PEOPLE = ROOT / "examples" / "people.json"  # the fictional people the first run offers: each one's profile files and a line on who they are
LANGS = ("ko", "en")  # the editions' languages
REBUILT = ("profile/profile.json", "profile/evidence.json")  # made again from the fact files after every undo (apps/api/routes.py): no step needs its copy


def materials_now(api) -> list[dict]:
    """The person's files, each read one with the facts it holds now: the count kept when it was read falls behind once a
    fact of it is merged or deleted, and the Make view showed one more than the profile."""
    from collections import Counter  # facts per file
    held = Counter((c.get("source") or {}).get("material") for c in api.facts.candidates())
    return [{**m, "facts": held.get(m["id"], 0)} if m.get("state") == "done" else m for m in api.ws.materials()]


def people() -> list[dict]:
    """The fictional people of examples/people.json, in its order: {id, lang, profiles: {lang: file}, about: {ko, en}}. A
    person's own language is the one they write in; `profiles` names a profile file per language they have one in."""
    if not PEOPLE.is_file():  # a trimmed copy of the repository: no one to offer, and the engineer still answers a request with no person
        return []
    doc = json.loads(PEOPLE.read_text(encoding="utf-8"))  # shipped with the repository and every package of it
    out = []  # the people whose files are all there
    for p in doc.get("people") or []:  # each person
        files = {k: ROOT / "examples" / v for k, v in (p.get("profiles") or {}).items() if k in LANGS and isinstance(v, str)}  # their profile files
        if p.get("id") and files and all(f.is_file() for f in files.values()):  # a person with every file in place
            out.append({**p, "profiles": files})
    return out


def example_files() -> list[Path]:
    """Every profile file a fictional person is added from: the people's, and the engineer's of earlier releases."""
    files = [EXAMPLE, EXAMPLE_EN] + [f for p in people() for f in p["profiles"].values()]  # every one of them
    return list(dict.fromkeys(files))  # each once


def closest_first(everyone: list[dict], wanted: list[str]) -> list[dict]:
    """The people ordered by how close each is to the editions the person makes (`wanted`, the setting `langs` or the page's
    language): those who write in one of those languages first, then those with a profile in every one of them (with no agent
    on, a profile in that language is the only way to see that edition), then the file's order."""
    def key(p):  # smaller is closer
        return (p.get("lang") not in wanted, not all(k in p["profiles"] for k in wanted))
    return sorted(everyone, key=key)  # stable: the file's order among equals


def examples(api, lang: str | None = None) -> dict:
    """GET /api/v1/examples: the people to try, closest to the person's setting first, each with the words the page shows.
    `lang` is the page's language, which stands for the setting while there is none."""
    page = lang if lang in LANGS else "ko"  # the page's language
    langs = api.settings().get("langs")  # the editions the person makes, once the setup asked
    wanted = [x for x in langs if x in LANGS] if isinstance(langs, list) and langs else [page]  # else the page's language
    out = []  # what the page lists
    for p in closest_first(people(), wanted):
        files = p["profiles"]  # a profile per language
        f = files.get(page) or files.get(p.get("lang")) or next(iter(files.values()))  # the one the page's language reads first
        who = json.loads(f.read_text(encoding="utf-8")).get("person") or {}  # the name the profile gives
        about = p.get("about") if isinstance(p.get("about"), dict) else {}  # who they are, in both languages
        out.append({"id": p["id"], "name": str(who.get("name") or ""), "name_en": str(who.get("name_en") or ""), "lang": p.get("lang"),
                    "langs": [k for k in LANGS if k in files], "about": str(about.get(page) or about.get("en") or "")})
    return {"people": out, "closest": out[0]["id"] if out else None}  # the first is the one offered


def example_file(lang: str | None = None, person: str | None = None) -> Path:
    """The profile file "Try an example" reads: the named person's in the page's language when they have one, else in their
    own; with no person named, the engineer as earlier releases added him."""
    if person is None:  # a request from before people were offered
        return EXAMPLE_EN if lang == "en" else EXAMPLE  # by the page's language
    p = next((x for x in people() if x["id"] == person), None)  # the person named
    if p is None:  # a name the list does not have
        raise ValueError("person")  # 400 bad_request, what names the field
    files = p["profiles"]  # a profile per language
    return files.get(lang) or files.get(p.get("lang")) or next(iter(files.values()))  # theirs in the page's language, else their own


def add_example(api, lang: str | None = None, person: str | None = None) -> dict:
    """A fictional person as material, read at once: the first run's "Try an example". In the page's language when the
    person has a profile in it, so the first resume someone sees is one they can read."""
    if person is not None and not isinstance(person, str):  # a number or a list
        raise ValueError("person")
    example = example_file(lang, person)  # the profile file to read
    made_up = {m["id"] for m in api.ws.materials() if m.get("example")}  # the example's own files, if it was added before
    st = api.facts.status()  # each fact's state
    if any(st.get(c["cid"]) == "accepted" and (c.get("source") or {}).get("material") not in made_up for c in api.facts.candidates()):
        raise ValueError("example_over_own")  # the person's own facts are kept: the made-up person would replace their profile
    name = f"{person}.json" if example.name == "profile.json" else example.name  # a person's folder holds a profile.json: the list shows who it is
    rec = api.ws.add_material(name, example.read_bytes())  # kept in sources/ like a picked file
    api.ws.update_material(rec["id"], example=True)  # marked: a run on the person's own files takes it out first
    rec = {**rec, "example": True}  # the answer says so too, as the list does
    api.tasks.ingest([rec["id"]])  # read as a profile file: no agent
    return rec  # its record


def example_person(person: dict) -> bool:
    """Is this the person an edition printed a fictional example person: an example's email, under either of its names?"""
    from .facts import details_from  # the fields a profile file fills in
    for doc in example_files():  # every fictional person, in either language
        ex = details_from(json.loads(doc.read_text(encoding="utf-8")))  # its name, its English name and its email
        if ex["email"] and str(person.get("email") or "").strip() == ex["email"] and str(person.get("name") or "").strip() in {ex["name"], ex["name_en"]}:
            return True
    return False


def drop_example(api) -> int:
    """Take the fictional example out before a person's own files are read: its file, its facts and the details it
    filled in (remove_material). Returns how many example files went."""
    gone = [m["id"] for m in api.ws.materials() if m.get("example")]  # the example's files still listed
    for mid in gone:  # each, with one undo step each
        remove_material(api, mid)
    return len(gone)


def remove_material(api, mid: str) -> None:
    """Take a source and every fact read from it out of the profile. One undo brings it all back. Its file stays in
    sources/ until it is deleted for good from the Removed list (the Library's removed.py), and what it takes along waits in
    sources/removed/<id>.json (its facts, the imported profile it was, the example's details), so the list can put it
    back after later changes too."""
    rec = next((m for m in api.ws.materials() if m.get("id") == mid), None)  # listed and not taken off already
    if not rec:  # a stale page, or a made-up id
        raise ValueError("material")
    stash = {"candidates": []}  # what it takes along, for the Removed list's put-back
    marks = []  # the example person's PDFs, set aside with it (documents.aside_marks)
    if rec.get("example"):  # the PDFs typeset from the example go with it, in this same undo step
        from .. import documents  # the editions are the documents'
        marks = documents.aside_marks(api, example_person)
    # one undo brings it all back, the stash included: undone, the stash goes
    with api.ws.change({"code": "undo_remove_material", "title": str(rec.get("name") or "")[:60]}, FACT_FILES + [f"sources/removed/{mid}.json"] + marks):
        if marks:  # set aside first: Make, Documents and the Library no longer count them, Undo shows them again
            stash["documents"] = documents.put_aside(api, marks, mid)
        api.ws.update_material(mid, removed=True, removed_at=now_minute())  # hidden, with the day and hour the list shows
        if rec.get("example"):  # its name, email and phone leave with it, unless the person changed them since
            from .facts import details_from  # the fields a profile file fills in
            det = api.facts.details()  # what "Your details" holds
            for doc in example_files():  # every fictional person, in either language
                for k, v in details_from(json.loads(doc.read_text(encoding="utf-8"))).items():  # each field it fills
                    if v and det.get(k) == v:  # still the example's
                        stash.setdefault("details", {})[k] = det.pop(k)  # empty again; a put-back fills it once more
                        if isinstance(det.get("_src"), dict) and k in det["_src"]:
                            stash.setdefault("src", {})[k] = det["_src"].pop(k)  # and where it came from
            write_json(api.ws.path("profile", "details.json"), det)  # saved
        cands = api.facts.candidates()  # every fact listed now
        stash["candidates"] = [c for c in cands if (c.get("source") or {}).get("material") == mid]  # its own, as they were
        if any(c.get("origin") == "profile" for c in stash["candidates"]):  # an imported profile file
            base = api.ws.path("profile", "base.json")  # the profile its facts point into
            stash["base"] = read_json(base, None)  # kept for a put-back
            base.unlink(missing_ok=True)  # it goes with them
        write_json(api.ws.path("sources", "candidates.json"),  # the list without its facts
                   {"kept": [c for c in cands if (c.get("source") or {}).get("material") != mid],
                    "dropped": read_json(api.ws.path("sources", "candidates.json"), {}).get("dropped", [])})  # the record stays
        write_json(api.ws.path("sources", "removed", f"{mid}.json"), stash)  # what a put-back takes from
        api.facts.rebuild()  # the profile follows


def source_file(ws, mid: str) -> tuple[Path, str] | None:
    """(file, name) of a file brought in for the profile, by its id, or None when it is not on the list."""
    rec = next((m for m in ws.materials() if m.get("id") == mid), None)  # listed, not removed
    if not rec:
        return None
    f = ws.path("sources", str(rec.get("file") or ""))  # kept under its safe name
    return (f, str(rec.get("name") or f.name)) if f.is_file() and f.parent == ws.path("sources") else None


def stash_file(ws, mid: str) -> Path:
    """What a source took along when it was taken off (remove_material): its facts, the imported profile it was, the
    example's details."""
    return ws.path("sources", "removed", f"{mid}.json")


def removed_source(ws, mid: str) -> dict | None:
    """A source's record when it is taken off and not deleted for good, else None."""
    return next((m for m in ws.all_materials() if isinstance(m, dict) and m.get("id") == mid and m.get("removed")), None)


def removed_sources(ws) -> list[tuple[dict, int]]:
    """Every source taken off and not deleted for good, as the Trash lists them: (its record, the facts a put-back brings).
    The example's record carries "pdfs", how many editions of the example person's PDFs were set aside with it."""
    out = []  # in the order they were brought in
    for m in ws.all_materials():  # brought in for the profile
        if not (isinstance(m, dict) and m.get("removed") and SOURCE_ID.fullmatch(str(m.get("id") or ""))):  # on the list, or no record
            continue
        stash = read_json(stash_file(ws, m["id"]), None)  # what it took along
        if isinstance(stash, dict) and stash.get("documents"):  # a copy of the record: the list's own is not changed
            m = {**m, "pdfs": len(stash["documents"]) if isinstance(stash["documents"], list) else 0}
        out.append((m, len(stash.get("candidates") or []) if isinstance(stash, dict) else int(m.get("facts") or 0)))  # the facts it gives back
    return out


def of(c, mid: str) -> bool:
    """Was this fact read from the source mid?"""
    return isinstance(c, dict) and isinstance(c.get("source"), dict) and c["source"].get("material") == mid


def from_steps(ws, mid: str) -> list[dict]:
    """A source's facts as the newest undo step that still holds them has them (a source taken off before its facts were
    kept aside), or []."""
    for snap in ws.snapshots("sources/candidates.json"):  # newest first
        got = [c for c in (snap.get("kept") or []) if of(c, mid)] if isinstance(snap, dict) else []
        if got:
            return got
    return []


def source_back(api, mid: str) -> dict:
    """A source back on the list with its facts as they were, and the details and the imported profile it took along. When
    they cannot come back whole (taken off before they were kept aside and no undo step holds them, or another imported
    profile is in its place now) it comes back unread, to be read again."""
    ws, facts = api.ws, api.facts
    with ws.lock:  # one writer
        rec = removed_source(ws, mid)
        if not rec:  # back already, deleted, or never there
            raise ValueError("removed")
        stash = read_json(stash_file(ws, mid), None)  # what it took along
        took = stash if isinstance(stash, dict) else {}  # {} for a source taken off by an older Offerowl, or an odd file
        if took:  # kept when it was taken off
            cands, whole = [c for c in took.get("candidates") or [] if isinstance(c, dict)], True
        else:  # the undo steps may still hold its facts
            cands = from_steps(ws, mid)
            whole = bool(cands) or not rec.get("facts")  # nothing to bring back is whole too
        if whole and not cands and rec.get("facts"):  # it gave facts, and none came along (another profile file had replaced them)
            whole = False  # read again, it gives them anew
        base = took.get("base")  # the imported profile it was
        if any(c.get("origin") == "profile" for c in cands) and not (isinstance(base, dict) and facts.base() is None):  # its profile is gone, or another one is in its place
            whole = False
        marks = [str(x) for x in took.get("documents") or [] if isinstance(x, str)]  # the example person's PDFs set aside with it
        # one undo takes it off again: the stash comes back with it
        with ws.change({"code": "undo_put_back", "title": str(rec.get("name") or "")[:60]}, FACT_FILES + [f"sources/removed/{mid}.json"] + marks):
            if marks:  # shown again, unless a later build of their edition took their place
                from .. import documents  # the editions are the documents'
                documents.bring_back(api, marks, mid)
            if whole:
                now = read_json(ws.path("sources", "candidates.json"), {})  # the list as it is
                kept = [c for c in now.get("kept") or [] if isinstance(c, dict)]
                have = {c.get("cid") for c in kept}  # a fact that is there already stays once
                write_json(ws.path("sources", "candidates.json"), {"kept": kept + [c for c in cands if c.get("cid") not in have],
                                                                    "dropped": now.get("dropped") or []})
                if isinstance(base, dict):  # an imported profile: its base comes back with its facts
                    write_json(ws.path("profile", "base.json"), base)
                det = facts.details()  # "Your details"
                src = det.get("_src") if isinstance(det.get("_src"), dict) else {}
                gave = took.get("details") if isinstance(took.get("details"), dict) else {}  # the example's fields
                where = took.get("src") if isinstance(took.get("src"), dict) else {}  # and where they came from
                for k, v in gave.items():  # back where the person left them empty
                    if v and not det.get(k):
                        det[k] = v
                        if k in where:
                            src[k] = where[k]
                if gave:
                    det["_src"] = src
                    write_json(ws.path("profile", "details.json"), det)
                ws.update_material(mid, removed=None, removed_at=None)  # on the list again, as it was read
            else:  # its facts are not there to bring back: read again, it gives them anew
                ws.update_material(mid, removed=None, removed_at=None, state="new", facts=0)
            stash_file(ws, mid).unlink(missing_ok=True)  # used
            facts.rebuild()  # the profile follows
    return {"source": mid, "read_again": not whole}


def held(cands: list) -> bool:
    """Do these facts include an imported profile's?"""
    return any(isinstance(c, dict) and c.get("origin") == "profile" for c in cands)


def clean_source_data(rel: str, data, mid: str, stored: str, cids: set) -> tuple[object, bool]:
    """One fact file's data without a source: its facts, its record of files dropped by the reading, what was decided and
    edited about its facts, and where "Your details" took a field from it (the field's value stays: the person kept it).
    Returns (data, changed)."""
    if rel == "sources/materials.json" and isinstance(data, list):  # its record
        new = [m for m in data if not (isinstance(m, dict) and m.get("id") == mid)]
    elif rel == "sources/candidates.json" and isinstance(data, dict):  # its facts, and the reading's note of its file
        dropped = [d for d in data.get("dropped") or [] if not of(d, mid) and not (isinstance(d, dict) and re.split(r"[\\/]", str(d.get("file") or ""))[-1] == stored)]
        new = {**data, "kept": [c for c in data.get("kept") or [] if not of(c, mid)], "dropped": dropped}
    elif rel in ("sources/review.json", "sources/edits.json") and isinstance(data, dict):  # kept, dropped or edited
        new = {k: v for k, v in data.items() if k not in cids}
    elif rel == "profile/details.json" and isinstance(data, dict) and isinstance(data.get("_src"), dict):  # where a field came from
        new = {**data, "_src": {k: v for k, v in data["_src"].items() if not (isinstance(v, dict) and v.get("material") == mid)}}
    else:  # nothing of it here
        return data, False
    return new, new != data


def purge_source(api, mid: str) -> tuple[set, object]:
    """Delete a source for good (the caller, the Trash, holds the locks): its file, its record, what it took along, its facts'
    states and edits, and where it filled a detail. Returns (the words undo labels name it by, the edit every undo step needs
    for its files: edit(step) says whether it changed the step; the Trash takes the words out of the labels)."""
    ws = api.ws
    items = ws.all_materials()  # every record
    rec = next((m for m in items if isinstance(m, dict) and m.get("id") == mid and m.get("removed")), None)
    if not rec:  # back on the list, deleted already, or never there
        raise ValueError("removed")
    stored = Path(str(rec.get("file") or "")).name  # its file's name in sources/
    stash = read_json(stash_file(ws, mid), None)  # what it took along
    marks = [str(x) for x in (stash.get("documents") or [] if isinstance(stash, dict) else []) if isinstance(x, str)]  # the example person's PDFs set aside with it
    mine = {c.get("cid"): c for c in (stash.get("candidates") or [] if isinstance(stash, dict) else []) if isinstance(c, dict)}  # its facts
    for snap in ws.snapshots("sources/candidates.json"):  # and every copy of them the undo steps hold
        for c in (snap.get("kept") or []) if isinstance(snap, dict) else []:
            if of(c, mid):
                mine.setdefault(c.get("cid"), c)
    live = api.facts.candidates()  # the facts listed now (another file may give the same fact: its state stays)
    cids = {cid for cid in mine if cid} - {c.get("cid") for c in live}
    words = {str(c.get("title") or c.get("statement") or "")[:60] for c in mine.values()} | {str(rec.get("name") or "")[:60]}  # how undo labels name them
    words -= {str(c.get("title") or c.get("statement") or "")[:60] for c in live}  # words another fact still has are not its own
    words.discard("")
    gone(ws.material_path(rec))  # the file itself, first: held open elsewhere, nothing else changes
    if marks:  # the editions still set aside for it go for good: their PDFs printed the example person
        from .. import documents  # the editions are the documents'
        documents.drop_aside(api, marks, mid)
    gone(stash_file(ws, mid))  # and what it took along (its facts' words), before any record changes
    for folder in ("sources", "profile"):  # a copy of a list that once did not parse may name it: it cannot be cleaned, so it goes
        drop_broken(ws.path(folder))
    write_json(ws.path("sources", "materials.json"), [m for m in items if not (isinstance(m, dict) and m.get("id") == mid)])  # its record
    high = ws.prefs().get("sources_high")  # its id is never given again (Workspace.add_material)
    ws.set_prefs(sources_high=max(int(mid[1:]), high if isinstance(high, int) else 0))
    for rel in ("sources/candidates.json", "sources/review.json", "sources/edits.json", "profile/details.json"):  # the fact files as they are now
        data = read_json(ws.root / rel, None)
        if data is not None:
            new, changed = clean_source_data(rel, data, mid, stored, cids)
            if changed:
                write_json(ws.root / rel, new)
    api.tasks.read_texts.pop(mid, None)  # the text its reading found, kept in memory for a run

    def edit(step: dict) -> bool:  # one undo step's files without it
        files, hit = step["files"], False
        for rel in list(files):
            if rel in REBUILT or rel == f"sources/removed/{mid}.json":  # made again after any undo, or its own stash
                del files[rel]
                hit = True
                continue
            text = files[rel]
            if rel in marks and text and f'"{mid}"' in text:  # its mark on an edition deleted with it: no undo writes it into an empty folder
                del files[rel]
                hit = True
                continue
            if not text or rel not in FACT_FILES:  # a file it never was in
                continue
            try:
                data = json.loads(text)
            except ValueError:  # a copy of a broken file: no undo writes it as data
                continue
            if rel == "sources/candidates.json" and isinstance(data, dict) and held([c for c in data.get("kept") or [] if of(c, mid)]) \
                    and files.get("profile/base.json") is not None:  # it was the imported profile then: that base is its own
                files["profile/base.json"] = None
                hit = True
            new, changed = clean_source_data(rel, data, mid, stored, cids)
            if changed:
                files[rel] = dump_json(new)
                hit = True
        made = step.get("made")
        if isinstance(made, dict):  # the records a step made
            for rel, ids in made.items():
                if isinstance(ids, list) and mid in ids:
                    made[rel] = [i for i in ids if i != mid]
                    hit = True
        return hit
    return words, edit


def stale_translation(api) -> None:
    """The English profile, when it was made from a profile that is no longer the one there is: it may hold the words of
    facts deleted for good, and no edition uses it (tasks.english_profile)."""
    t = api.tasks
    f = api.ws.path("profile", "profile.en.json")
    if f.is_file() and t.profile_lang() != "en" and t.english_profile() is None:  # a translation of another profile
        f.unlink(missing_ok=True)
