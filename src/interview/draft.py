"""New scenes for planned questions, written by the model and checked before anyone reads them.

For each chosen entry of the question map (plan.json), the evidence is collected without the model: the planned line
itself, the profile's projects and the stories that share its words, and the matching lines of the posting, the
submitted resume and portfolio and the research notes. The writing rules (prompts/draft_scene.md, with the style
pack's banned and forbidden wording filled in) and the evidence go to the model through src/llm.py run(); the answer
comes back as JSON and is written in the kit's scene format.

Each scene is checked in strict mode (check.py: grounding in the materials only, form, wording). Passing scenes go to
a new file drafts/drafts-<n>.md in the output folder, failing ones to drafts-<n>.rejected.md with their reasons.
Nothing is ever overwritten: the files are new, and new ids continue after the highest id of their section letter.
By default only questions that no scene covers (coverage "none") are drafted; --ids picks entries by hand.
"""
import pathlib  # paths
import re  # ids
import tempfile  # one scene at a time for the check

from interview import check, corpus, i18n  # the checker, items, messages
from interview import plan as planmod  # the question map
from interview import text as T  # words
from interview.job import read_json, read_text  # files

HERE = pathlib.Path(__file__).resolve().parent  # src/interview
PROMPT = (HERE / "prompts" / "draft_scene.md").read_text(encoding="utf-8")  # the writing rules
SYSTEM = "You write interview practice scenes from given evidence only. Return only JSON."  # evidence only, so nothing is made up
LETTERS = {"posting": "P", "resume": "R", "portfolio": "F", "term": "Q", "behavioral": "D", "company": "C", "opening": "O"}  # default sections
# Names of the kinds, for the heading of a section the kit does not have yet
KIND_NAMES = {"ko": {"posting": "공고 줄마다", "resume": "이력서 줄마다", "portfolio": "포트폴리오 장마다", "term": "용어",
                     "behavioral": "인성", "company": "회사", "opening": "첫 인사"},
              "en": {"posting": "Posting lines", "resume": "Resume lines", "portfolio": "Portfolio pages", "term": "Terms",
                     "behavioral": "Behavioral", "company": "Company", "opening": "Opening"}}  # headings of new sections
# The JSON shape of one drafted scene: two titles, the key line, the caution, and the dialogue as [label, text] pairs
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["title_ko", "title_en", "key", "lines", "caution"],
          "properties": {"title_ko": {"type": "string"}, "title_en": {"type": "string"}, "key": {"type": "string"},
                         "caution": {"type": "string"},
                         "lines": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}}}}  # for backends that take one


SYN = T.synonyms()  # built-in synonym groups (Korean and English words of one meaning)


def overlap(a, b):
    """How many content words two texts share, counting a synonym (자동화 for automation) as the same word."""
    wa, wb = set(T.words(a)), set(T.words(b))  # both sides' words
    return sum(1 for w in wa if w in wb or SYN.get(w, set()) & wb)  # a word counts when the other side has it or a synonym


def evidence(job, entry, posting_lines, resume_lines, pages, stories):
    """The evidence for one entry, as numbered text blocks with their sources (no model)."""
    q = entry["text"] + " " + " ".join(entry["ask"]["en"])  # what the question is about
    blocks = [f"[question source] {entry['source']}: {entry['text']}"]  # the planned line itself
    prof = read_json(job.profile_path, {}) if job.profile_path else {}  # confirmed facts
    projects = []  # (score, text)
    for r in (prof or {}).get("roles") or []:  # every role of the profile
        for p in r.get("projects") or []:  # and every project in it
            # one text of the project: title, period, summary, points and body, with empty parts left out
            body = " ".join(str(x) for x in [p.get("title", ""), p.get("period", ""), p.get("summary", ""), " ".join(map(str, p.get("points") or [])),
                                              p.get("body_md", "")] if x)
            # the role line: organization or heading, job title and period
            head = f"{r.get('org') or r.get('heading', '')} {r.get('title', '')} ({r.get('start', '')} - {r.get('end') or ''})".strip()
            # scored by the words it shares with the question, labeled with the project id
            projects.append((overlap(q, body + " " + head), f"[profile {p.get('id', '')}] {head}: {body}"))
    projects.sort(key=lambda x: -x[0])  # the closest projects first
    blocks += [t for s, t in projects[:2] if s > 0] or [t for _, t in projects[:1]]  # the closest projects (one at least)
    # the two closest stories, only when they share a word with the question
    blocks += [f"[story {it['id']}] {it['tko']}: {it['text']}" for s, it in sorted(((overlap(q, s_["text"]), s_) for s_ in stories), key=lambda x: -x[0])[:2] if s > 0]
    # the three closest resume lines that share a word
    blocks += [f"[resume] {ln}" for s, ln in sorted(((overlap(q, ln), ln) for ln in resume_lines), key=lambda x: -x[0])[:3] if s > 0]
    # the closest portfolio page that shares a word
    blocks += [f"[portfolio page] {pg}" for s, pg in sorted(((overlap(q, pg), pg) for pg in pages), key=lambda x: -x[0])[:1] if s > 0]
    if entry["kind"] in ("posting", "company"):  # the posting and the research matter for these
        # the three closest posting lines that share a word
        blocks += [f"[posting] {ln}" for s, ln in sorted(((overlap(q, ln), ln) for ln in posting_lines), key=lambda x: -x[0])[:3] if s > 0]
    summary = (prof or {}).get("summary") or {}  # the person's own summary helps behavioral answers
    intro = summary.get("intro") if isinstance(summary, dict) else None  # its intro, when the summary has that shape
    if entry["kind"] in ("behavioral", "company", "opening") and intro:  # general questions, not line-by-line ones
        # the English intro, else the Korean one, else the intro as plain text
        blocks.append("[profile summary] " + (intro.get("en") or intro.get("ko") if isinstance(intro, dict) else str(intro)))
    names = job.in_job(job.kit["names"]) if job.kit.get("names") else None  # the English spellings of names, when the kit has them
    if names and names.is_file():  # the spellings the resume uses
        pairs = [ln.strip("- ").strip() for ln in names.read_text(encoding="utf-8").splitlines() if " = " in ln]  # "Korean = English"
        if pairs:  # at least one
            blocks.append("[English names] " + "; ".join(pairs[:40]))  # a short line, the same for every scene
    text = "\n".join(blocks)  # one block per line
    return text[:6000]  # small prompts: the evidence is a few blocks, not the whole profile


def next_ids(items):
    """{letter: next free number} from the kit's ids (D7 -> D8)."""
    top = {}  # letter -> highest number used
    for it in items:  # every item of the kit
        m = re.fullmatch(r"([A-Z])(\d+)[a-z]?(?:-\d+)?", it["id"])  # a letter, a number and an optional suffix (D7, D7a, D7-2)
        if m:  # ids of other shapes take no part
            top[m.group(1)] = max(top.get(m.group(1), 0), int(m.group(2)))  # keep the highest number per letter
    return {k: v + 1 for k, v in top.items()}  # one past the highest, so no id is reused


def categories(items):
    """{letter: the section heading the kit already uses for it} ("Q" -> "Q. 꼬리 질문: 줄임말과 용어")."""
    out = {}  # letter -> heading
    for it in items:  # every item of the kit
        m = re.match(r"^([A-Z])\.\s", it["cat"])  # a section heading that starts with its letter, as in "Q. ..."
        if m and m.group(1) not in out:  # the first heading seen for a letter wins
            out[m.group(1)] = it["cat"]  # new scenes of that letter join this heading
    return out


def scene_md(sid, res):
    """A drafted scene in the kit's format (heading, key line, dialogue, caution, hidden evidence note)."""
    title_ko = re.sub(r"\s*/\s*", ", ", str(res.get("title_ko", "")).strip()) or sid  # the separator " / " belongs to the heading
    title_en = re.sub(r"\s+/\s+", ", ", str(res.get("title_en", "")).strip())  # the same for the English title, which may be empty
    out = [f"### {sid}. {title_ko}" + (f" / {title_en}" if title_en else ""), ""]  # the heading, the English title only when given
    if res.get("key"):  # the key line is optional
        out += [f"**핵심** {str(res['key']).strip()}", ""]  # the 핵심 line under the heading
    for pair in res.get("lines") or []:  # the dialogue, one [label, text] pair per line
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:  # a malformed line is left out (the check then sees the gap)
            continue
        who, txt = pair  # the speaker label and what is said
        if who in ("면접관", "나", "해석"):  # only the three labels of the format
            line = " ".join(str(txt).split())  # one line: newlines and runs of spaces collapse
            out.append(f"**{who}** {line}")  # the label in bold, as the scene format writes it
    out.append("")  # a blank line closes the dialogue
    if str(res.get("caution", "")).strip():  # the caution is optional too
        out += [f"**주의** {str(res['caution']).strip()}", ""]  # the 주의 line after the dialogue
    return "\n".join(out)  # the scene as one markdown text


def model_ask(backend):
    """The real model: one llm.run() call per scene through src/llm.py."""
    import llm  # the one door to a model

    def ask(prompt, entry):  # the same signature as a test stand-in; the entry is not needed here
        # one JSON scene; a missing required key makes llm.run ask again
        return llm.run("interview-draft", prompt, system=SYSTEM, want_json=True, required=("title_ko", "title_en", "key", "lines"),
                       backend=backend, timeout=300, schema=SCHEMA)  # a whole scene takes longer than a short call
    return ask  # main() calls it once per scene


def free_path(d, stem):
    """The first drafts-<n>.md in a folder that does not exist yet (never overwrite)."""
    n = 1  # the first number to try
    while (d / f"{stem}-{n}.md").exists() or (d / f"{stem}-{n}.rejected.md").exists():  # taken when either file exists
        n += 1  # try the next number
    return d / f"{stem}-{n}.md", d / f"{stem}-{n}.rejected.md"  # the drafts file and its rejected twin share the number


def main(job, out=None, ids=None, limit=0, backend=None, plan_file=None, ask=None):
    """Draft scenes; print one line per skipped or rejected entry and the summary. Exit 1 when the model stopped."""
    import llm  # LLMUnavailable
    d = job.out_dir(out)  # the output folder
    pf = pathlib.Path(plan_file) if plan_file else d / "plan.json"  # the question map
    rows = (read_json(pf, {}) or {}).get("questions") if pf.is_file() else planmod.build(job)  # build it when it is missing
    items, _ = corpus.load(job)  # the kit's items
    want = [x.strip() for x in ids.split(",")] if ids else None  # entries picked by hand
    chosen = [r for r in rows if (r["id"] in want if want else r["coverage"] == "none")]  # by default, what no scene covers
    if limit:  # --limit keeps only the first few
        chosen = chosen[:limit]
    if not chosen:  # nothing to draft
        print(i18n.t("draft_nothing"))  # say so
        return 0  # not an error
    ask = ask or model_ask(backend)  # the model, or a stand-in from a test
    pack = check.style_pack(job)  # the wording rules go into the prompt
    # the banned words as plain words: the regex endings are cut so the model can read them
    banned = ", ".join(w.replace("\\w*", "").replace("(?:e|es|ed|ing)", "e") for w in pack["interview"].get("banned_words", []))
    # the forbidden patterns with their reasons, or "none"
    forbidden = "; ".join(f'{f["pattern"]} ({f.get("why", "")})' for f in pack["interview"].get("forbidden", [])) or "none"
    posting_path = job.in_job(job.kit["posting"])  # the posting file of the job
    # the posting's lines, read the same way the map reads them
    posting_lines = [ln for _, _, ln in planmod.posting_lines(read_text(posting_path))] if posting_path and posting_path.is_file() else []
    rp, pp = job.submitted("resume"), job.submitted("portfolio")  # the documents that were sent
    resume_lines = [ln for _, ln in planmod.resume_lines(read_text(rp))] if rp else []  # the resume's lines, as the map reads them
    pages = [f"{t}: {b}" for _, t, b in planmod.portfolio_pages(read_text(pp))] if pp else []  # each page as "title: text"
    stories = [it for it in items if it.get("role") == "reference"]  # stories and notes
    nxt, cats = next_ids(items), categories(items)  # new ids and the headings they join
    kit_letters = {**LETTERS, **(job.kit.get("draft_sections") or {})}  # the kit may move kinds to other letters
    lang = i18n.lang()  # headings of new sections in the message language
    accepted, rejected, skipped = {}, [], 0  # letter -> [md]; [(md, reasons)]; count
    stopped = ""  # why the model stopped, if it did
    for entry in chosen:  # one scene per chosen entry
        if entry["coverage"] == "strong" and not want:  # a scene already answers it (only when picked by rule)
            print(i18n.t("draft_skip_exists", id=entry["id"], where=", ".join(i for i, _ in entry["covered_by"])))  # name those scenes
            skipped += 1  # counted in the summary
            continue
        letter = kit_letters.get(entry["kind"], "X")  # the section the scene joins
        sid = f"{letter}{nxt.get(letter, 1)}"  # the next free id there
        nxt[letter] = nxt.get(letter, 1) + 1  # the next scene of this letter takes the following number
        # the writing rules with this entry's question, source, evidence and wording rules filled in
        ev_text = evidence(job, entry, posting_lines, resume_lines, pages, stories)  # computed once: the prompt and the claim check both use it
        prompt = PROMPT.format(kind=entry["kind"], question=entry["ask"]["en"][0], source=entry["source"],
                               evidence=ev_text,
                               banned=banned or "none", forbidden=forbidden)  # "none" so no slot is left empty
        try:
            res = ask(prompt, entry)  # one model call for this scene
        except llm.LLMUnavailable as e:  # no model or it stopped: keep what was written
            stopped = str(e)  # reported after the loop
            break  # no point asking again
        except ValueError as e:  # the answer never had the right form
            rejected.append((f"### {sid}. (no scene)\n", [str(e)]))  # a placeholder heading with the reason
            continue  # the next entry still gets its call
        md = scene_md(sid, res) + f"- **근거**: {entry['id']} ({entry['source']})\n"  # the source of the question, hidden on the page
        with tempfile.TemporaryDirectory() as tmp:  # check this one scene on its own, strictly
            f = pathlib.Path(tmp) / "scene.md"  # a scratch file for the checker
            f.write_text(f"## {letter}. check\n\n" + md, encoding="utf-8")  # under a section heading, as the checker expects
            scenes, bad = check.check_path(job, f, strict=True)  # the parsed scenes and the problems found
        # every problem as a readable reason; no parsed scene at all means the dialogue was missing
        reasons = [i18n.reason(c, **s) for _, probs in bad for c, s in probs] if scenes else ["no dialogue"]
        if scenes:  # a parsed scene: also hold my lines to the strength of the evidence ("led" against "helped")
            import factcheck  # the shared claim-strength check, the one resume and cover letter drafts use
            mine = " ".join(str(txt) for who, txt in (res.get("lines") or []) if who == "나")  # only what I would say
            reasons += [factcheck.claim_text(c) for c in factcheck.claim_issues(mine, ev_text.splitlines())]  # one reason per overclaim
        if reasons:  # it failed the check
            rejected.append((md, reasons))  # kept with its reasons for the rejected file
            print(i18n.t("draft_reject", id=sid, why="; ".join(reasons)))  # one line per rejected scene
        else:
            accepted.setdefault(letter, []).append(md)  # grouped by section for the drafts file
    dd = d / "drafts"  # drafts live in the output folder until the user moves them into a scene file
    dd.mkdir(parents=True, exist_ok=True)  # made on the first run
    path, rpath = free_path(dd, "drafts")  # new files only
    parts = []  # the drafts file
    for letter, mds in accepted.items():  # one section per letter
        # the kit's own heading for the letter, else a new one named after the kind that maps to it
        head = cats.get(letter) or f"{letter}. {KIND_NAMES[lang].get(next((k for k, v in kit_letters.items() if v == letter), ''), letter)}"
        parts.append(f"## {head}\n\n" + "\n".join(mds))  # the heading and its scenes
    written = sum(len(v) for v in accepted.values())  # scenes that passed
    problems = 0  # the final check of the written file
    if written:  # a drafts file only when something passed
        path.write_text("# drafts\n\n" + "\n".join(parts), encoding="utf-8")  # all passing scenes in one new file
        _, bad = check.check_path(job, path, strict=True)  # the whole file checked once more, as it will be read
        problems = len(bad)  # scenes with problems in the combined file
    if rejected:  # a rejected file only when something failed
        # each rejected scene with its reasons in an HTML comment above it
        rpath.write_text("# rejected drafts\n\n" + "\n".join(f"<!-- {'; '.join(r)} -->\n{md}" for md, r in rejected), encoding="utf-8")
    if stopped:  # the model stopped part way
        print(i18n.t("draft_stopped", why=stopped))  # say why
    # the summary: scenes written and where, skipped or rejected entries, and problems in the final check
    print(i18n.t("draft_summary", written=written, out=path if written else dd, skipped=skipped + len(rejected), problems=problems))
    return 1 if stopped else 0  # a stopped model is a failure for scripts
