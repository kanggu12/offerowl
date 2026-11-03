"""Audits of a job's interview kit.

Coverage (no model): every line of the posting is rated strong, weak or none by cover.py, with the items that cover it.

Consistency (--consistency, model-assisted): each scene's English is compared with the submitted resume and
portfolio. The documents are split into lines and pages, the closest ones go with each scene (shared words, no
model), and the model lists disagreements with an exact quote from the scene and an exact quote from the document.
A flag is kept only when both quotes are found in the texts (marks and spacing aside); the others are dropped and
counted. Scenes go in small batches, so a run over a few scenes is a call or two.

Writes audit.json and audit.md to the output folder.
"""
import json  # the record
import pathlib  # paths
import re  # quote matching

from interview import check, corpus, cover, i18n  # scenes, items, coverage, messages
from interview import plan as planmod  # document lines
from interview import text as T  # words
from interview.job import read_text  # files

HERE = pathlib.Path(__file__).resolve().parent  # src/interview
PROMPT = (HERE / "prompts" / "consistency.md").read_text(encoding="utf-8")  # the consistency rules
SYSTEM = "You check interview scripts against submitted documents. Quote exactly. Return only JSON."  # exact quotes can be verified
BATCH = 4  # scenes per model call
# The JSON shape of the answer: a list of flags, each with the scene id, both quotes, the document, the kind and the reason
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["flags"],
          "properties": {"flags": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                                                             "required": ["id", "scene_quote", "doc", "doc_quote", "kind", "why"],
                                                             "properties": {k: {"type": "string"} for k in ("id", "scene_quote", "doc", "doc_quote", "kind", "why")}}}}}


def norm(s):
    """Text for quote matching: no speech marks, one space, lowercase, plain quotes and hyphens."""
    s = re.sub(r"\*\*|==|`", "", s or "")  # stress, key phrase and code marks
    s = re.sub(r"\s/{1,2}\s", " ", s)  # breath and sentence marks
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-")  # typographic quotes and dashes
    return re.sub(r"\s+", " ", s).strip().lower()  # one space and lowercase, so spacing and case never decide a match


def coverage(job, items, alts):
    """[(posting line number, section, line, rating, [(id, share)])]."""
    cov = cover.Coverage(items, alts, job.kit)  # the rules
    p = job.in_job(job.kit["posting"])  # the posting
    rows = []  # results
    for n, sec, line in planmod.posting_lines(read_text(p)) if p and p.is_file() else []:  # no rows when the posting is missing
        rating, by, _ = cov.rate(line)  # strong, weak or none, with the covering items
        rows.append((n, sec, line, rating, by))  # one row per posting line
    return rows


def docs(job):
    """{"resume": (text, [chunks]), "portfolio": (text, [chunks])} of the submitted documents that exist."""
    out = {}  # only the documents that exist
    rp, pp = job.submitted("resume"), job.submitted("portfolio")  # the documents that were sent
    if rp:  # a resume was sent
        t = read_text(rp)  # its text
        out["resume"] = (t, [ln for _, ln in planmod.resume_lines(t)])  # the whole text for quotes, its lines for matching
    if pp:  # a portfolio was sent
        t = read_text(pp)  # its text
        # the whole text for quotes, each page as "title: text" for matching
        out["portfolio"] = (t, [f"{title}: {body}" for _, title, body in planmod.portfolio_pages(t)])
    return out


def related(scene_en, documents, k_lines=5, k_pages=2):
    """The document chunks that share the most words with a scene, as (doc, chunk)."""
    words = set(T.words(scene_en))  # the scene's content words
    out = []  # results
    for name, (_, chunks) in documents.items():  # each document's lines or pages
        # each chunk scored by the words it shares with the scene, the best first
        scored = sorted(((len(words & set(T.words(c))), c) for c in chunks), key=lambda x: -x[0])
        take = k_pages if name == "portfolio" else k_lines  # pages are long, so fewer of them
        out += [(name, c) for s, c in scored[:take] if s >= 2]  # two shared words at least
    return out


def consistency_flags(job, scenes, documents, ask, batch=BATCH):
    """(kept flags, dropped flags, scenes sent, why it stopped or '')."""
    import llm  # LLMUnavailable
    work = []  # (item, english, chunks) for scenes that touch the documents
    for it, dialogue, _ in scenes:  # every scene to compare
        en = " ".join(t for w, t, _ in dialogue if w == "나")  # my lines only: the interviewer asks, I claim
        chunks = related(en, documents)  # the document text closest to what I say
        if chunks:  # a scene that touches no document needs no call
            work.append((it, en, chunks))  # queued for a batch
    kept, dropped, sent, why = [], [], 0, ""  # results
    for i in range(0, len(work), batch):  # one model call per batch of scenes
        part = work[i:i + batch]  # a few scenes per call
        blocks = []  # one prompt block per scene
        for it, en, chunks in part:  # each scene of the batch
            ctx = "\n".join(f"  [{d}] {c}" for d, c in chunks)  # the closest document text
            said = re.sub(r"\s/{1,2}\s", " ", en).replace("**", "").replace("==", "")  # the answer without speech marks
            blocks.append(f"### Scene {it['id']}\nAnswer: {said}\nDocuments:\n{ctx}")  # the scene id, its answer and its documents
        try:
            res = ask(PROMPT.format(scenes="\n\n".join(blocks)), [it["id"] for it, _, _ in part])  # the batch's ids go along too
        except llm.LLMUnavailable as e:  # no model: stop, keep what was found
            why = str(e)  # reported by main()
            break  # no point asking again
        except ValueError as e:  # the answer never had the right form: count the batch as unchecked
            why = str(e)  # remembered; the next batch still runs
            continue
        sent += len(part)  # scenes that really got an answer
        by_id = {it["id"]: en for it, en, _ in part}  # the scenes of this batch
        for f in (res or {}).get("flags", []) if isinstance(res, dict) else []:  # each flag raised; none when the answer is not a dict
            sid, doc = str(f.get("id", "")), str(f.get("doc", ""))  # which scene and which document the flag names
            en = by_id.get(sid, "")  # the scene's answer; empty when the id is not in this batch
            src = documents.get(doc, ("", []))[0]  # the document's whole text; empty for an unknown name
            # kept only when the scene is known and both quotes are found in the normalized texts
            ok = bool(en) and norm(f.get("scene_quote")) and norm(f.get("scene_quote")) in norm(en) \
                and norm(f.get("doc_quote")) and norm(f.get("doc_quote")) in norm(src)  # both quotes are really there
            (kept if ok else dropped).append(f)  # verified flags kept, the others counted as dropped
    return kept, dropped, sent, why


def model_ask(backend):
    """The real model through src/llm.py run()."""
    import llm  # the one door to a model

    def ask(prompt, ids):  # the same signature as a test stand-in; the ids are not needed here
        # the flags as JSON; a missing "flags" key makes llm.run ask again
        return llm.run("interview-consistency", prompt, system=SYSTEM, want_json=True, required=("flags",), backend=backend,
                       timeout=300, schema=SCHEMA)  # a batch of scenes takes longer than a short call
    return ask  # consistency_flags() calls it once per batch


def write_md(rows, kept, dropped, path):
    """A readable audit report."""
    # the title, then the header of the coverage table
    out = ["# Interview kit audit", "", "## Posting coverage", "", "| line | rating | covered by | posting line |", "|---|---|---|---|"]
    for n, sec, line, rating, by in rows:  # one table row per posting line
        # the covering items with their shares, or a dash; pipes in the line swapped so the table holds
        out.append(f"| {n} | {rating} | {', '.join(f'{i} ({s})' for i, s in by) or '-'} | {line.replace('|', '/')} |")
    out += ["", "## Consistency with the submitted documents", ""]  # the second section
    if kept:  # a table only when some flags were verified
        out += ["| scene | kind | scene says | document says | why |", "|---|---|---|---|---|"]  # the table header
        # one row per kept flag: both quotes side by side, with the reason
        out += [f"| {f.get('id')} | {f.get('kind')} | {f.get('scene_quote')} | [{f.get('doc')}] {f.get('doc_quote')} | {f.get('why')} |" for f in kept]
    else:
        out.append("No verified flags.")  # a plain line in place of an empty table
    if dropped:  # say how many flags were thrown away
        # the count only; the dropped flags themselves stay in audit.json
        out += ["", f"{len(dropped)} flags were dropped because a quote was not found in the texts."]
    path.write_text("\n".join(out) + "\n", encoding="utf-8")  # the report ends with a newline


def main(job, out=None, consistency=False, backend=None, ids=None, limit=0, ask=None):
    """Run the audits, print the coverage table and summaries, write audit.json and audit.md."""
    items, alts = corpus.load(job)  # the kit
    rows = coverage(job, items, alts)  # the posting coverage, no model
    for n, sec, line, rating, by in rows:  # print the coverage table line by line
        # the rating, the line, and the covering items or a dash
        print(i18n.t("audit_cover_line", rating=rating, line=line, items=", ".join(f"{i} {s}" for i, s in by) or "-"))
    count = {k: sum(1 for r in rows if r[3] == k) for k in ("strong", "weak", "none")}  # how many lines got each rating
    print(i18n.t("audit_cover_summary", n=len(rows), **count))  # the coverage summary line
    kept, dropped, sent = [], [], 0  # consistency results
    if consistency:  # the model-assisted part
        documents = docs(job)  # what was sent
        if not documents:  # nothing to compare against
            print(i18n.t("audit_consist_skipped", why="no submitted resume or portfolio text"))  # say why it was skipped
        else:
            _, scenes = check.load_scenes(job, ids=ids)  # the scenes to compare
            if limit:  # --limit keeps only the first few scenes
                scenes = scenes[:limit]
            # the model compares; a test may pass its own ask
            kept, dropped, sent, why = consistency_flags(job, scenes, documents, ask or model_ask(backend))
            if why and not sent:  # the model never answered, so there is nothing to report
                print(i18n.t("audit_consist_skipped", why=why))  # say why
            else:
                for f in kept:  # each verified flag
                    # the scene quote against the document quote, with the reason
                    print(f"  {f.get('id')} [{f.get('kind')}] \"{f.get('scene_quote')}\" <> [{f.get('doc')}] \"{f.get('doc_quote')}\": {f.get('why')}")
                # how many scenes were sent, and how many flags were raised, kept and dropped
                print(i18n.t("audit_consist_summary", scenes=sent, flags=len(kept) + len(dropped), kept=len(kept), dropped=len(dropped)))
    d = job.out_dir(out)  # the output folder
    # the full record as readable UTF-8 JSON: coverage rows, then the consistency results
    (d / "audit.json").write_text(json.dumps({
        "coverage": [{"line": n, "section": s, "text": ln, "rating": r, "covered_by": [[i, x] for i, x in by]} for n, s, ln, r, by in rows],
        "consistency": {"scenes": sent, "kept": kept, "dropped": dropped}}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    write_md(rows, kept, dropped, d / "audit.md")  # the same as a readable report
    print(i18n.t("audit_written", out=d / "audit.md"))  # where the report went
    return 0
