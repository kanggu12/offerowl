"""Answers to an application's own questions (a Korean application's 자기소개서 문항, or a form's "Why do you want to work
here?"), each within the question's own limit.

The person adds a job's questions with their limits. The agent writes each answer from the kept facts that speak to that
question (ranked by the rare words they share with it, BM25, so one long project cannot crowd out the fact that answers
it) and the posting, and names the facts it used. Every answer is then checked like every drafted sentence: each number,
name and tool against the facts it cites, the style pack's banned characters and patterns, and its length. One that
fails is written once more with the reasons; what still fails is kept with its problems shown, for the person to fix.
An edit by the person is checked the same way.

Kept in jobs/<job>/questions.json:
    {"questions": [{"id", "text", "limit", "unit": "chars"|"words", "answer", "cites": [fact ids], "state", "issues", "at"}]}
"""
import collections  # word counts
import math  # the rarity weight
import re  # words and sentences
import threading  # one writer of a job's questions at a time
import time  # when an answer was written

UNITS = ("chars", "words")  # a limit in characters (Korean forms count them with spaces) or in words
MAX_QUESTIONS = 12  # questions one job keeps: a form rarely has more
MAX_LIMIT = 5000  # the largest limit one question may set
ROOM = 7000  # characters of facts one answer is written from
SHORT = 0.6  # an answer under this share of its limit is said to be short: a form wants the room used


def lang_of(text: str) -> str:
    """The language of a question: Korean when it holds Hangul, else English. The answer is written in it."""
    return "ko" if re.search(r"[가-힣]", text or "") else "en"


def count(text: str, unit: str) -> int:
    """An answer's length as the form counts it: characters with spaces, or words."""
    text = (text or "").strip()  # as it would be pasted
    return len(text.split()) if unit == "words" else len(text)


def words(text: str) -> list[str]:
    """The words of a text for ranking: lower case, Korean words without their last particle, one-letter words left out."""
    out = []  # the words
    for w in re.findall(r"[A-Za-z][A-Za-z0-9+#.-]*|[가-힣]+|\d+", (text or "").lower()):  # Latin words, Hangul runs, numbers
        if re.fullmatch(r"[가-힣]+", w) and len(w) > 2:  # a Korean word: its particle goes (프로젝트를 -> 프로젝트)
            w = re.sub(r"(?:으로|에서|에게|까지|부터|이며|이고|하고|와|과|을|를|이|가|은|는|의|에|로|도)$", "", w)
        if len(w) > 1:  # one letter says nothing
            out.append(w)
    return out


def rank(facts: list[dict], query: str, room: int = ROOM) -> list[dict]:
    """The facts that speak to the query, best first, until the room is full. BM25: a word few facts use counts for much
    more than a word many use. A fact with no shared word still comes after the others, so the room is always used."""
    docs = [words(f["text"]) for f in facts]  # each fact's words
    df = collections.Counter(w for d in docs for w in set(d))  # how many facts use each word
    n, avg = len(docs) or 1, (sum(len(d) for d in docs) / len(docs)) if docs else 1.0  # how many, how long on average
    q = set(words(query))  # the question's words
    scored = []  # (score, order, fact)
    for i, (f, d) in enumerate(zip(facts, docs)):  # each fact
        tf = collections.Counter(d)  # its word counts
        s = sum(math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5)) * tf[w] * 2.2 / (tf[w] + 1.2 * (0.5 + 0.5 * len(d) / avg)) for w in q if tf[w])
        scored.append((-s, i, f))  # higher first, then in the profile's order
    out, used = [], 0  # chosen, characters taken
    for _, _, f in sorted(scored):  # best first
        if used + len(f["text"]) > room and out:  # full
            break
        out.append(f)  # taken
        used += len(f["text"])
    return out


PROMPT = """You write one answer to a job application's question, in {language}, from the person's facts below and nothing else.

Question:
<<<
{question}
>>>
Limit: {limit} {unit_words}. Aim for {low} to {limit}.

The posting, for what the company asks for:
<<<
{posting}
>>>

The person's facts, each after its id in brackets:
<<<
{facts}
>>>

Rules:
- Use only these facts. Never add a number, tool, product, client, name or result they do not hold.
- Answer what is asked, in the order it is asked when it asks several things.
- Write the person's own part as the facts state it: helping is not leading, a proposal is not a decision.
- Plain sentences in {language}. No headings, no lists, no quotation of the question, no greeting.
{rules}
Return JSON: {{"answer": "...", "cites": ["id", ...]}}"""


def prompt_for(q: dict, posting: str, facts: list[dict], style: dict, fix: list[str] | None = None) -> str:
    """The prompt for one question, and the reasons to fix when it is written a second time."""
    lang = lang_of(q["text"])  # the answer's language
    unit_words = ("characters including spaces" if lang == "ko" else "characters") if q["unit"] == "chars" else "words"  # how the form counts
    rules = [f"- {r}" for r in ((style.get("resume") or {}).get("rules") or {}).get(lang, [])]  # the person's own rules in words
    if (style.get("resume") or {}).get("numbers") == "forbid":  # a person who writes no figures
        rules.append("- Write no numbers at all; say the scale in words.")
    if fix:  # the second time: what was wrong
        rules.append("- The last answer had these problems; fix every one: " + "; ".join(fix))
    listing = "\n".join(f"[{f['id']}] {f['text']}" for f in facts)  # the facts with their ids
    return PROMPT.format(language="Korean" if lang == "ko" else "English", question=q["text"], limit=q["limit"],
                         unit_words=unit_words, low=int(q["limit"] * 0.85), posting=(posting or "(none)")[:3000],
                         facts=listing, rules="\n".join(rules))


LOCK = threading.Lock()  # questions.json is read, changed and written by the page and by the answering task: one at a time


def problems(q: dict, answer: str, cites: list[str], facts: dict, style: dict) -> list[str]:
    """What is wrong with one answer, in words (empty means it passes): its length, a number, name or tool its cited facts
    do not hold, and the style pack's banned characters and patterns."""
    import draft  # src/draft.py: the style pack's checks
    import factcheck as F  # src/factcheck.py: numbers, names and tools against the evidence
    out = []  # the problems
    n = count(answer, q["unit"])  # its length as the form counts it
    if not answer.strip():  # nothing written
        return ["empty"]
    if n > q["limit"]:  # over the limit
        out.append(f"too_long:{n}/{q['limit']}")
    elif n < q["limit"] * SHORT:  # far under it
        out.append(f"too_short:{n}/{q['limit']}")
    evidence = "\n".join(facts[c] for c in cites if c in facts) or "\n".join(facts.values())  # what it may say
    out += [f"unsupported:{x}" for x in F.unsupported(answer, evidence)]  # a number, name or tool the facts do not hold
    out += [f"style:{x}" for x in draft.style_issues(answer, style)]  # banned characters and patterns
    return out


def write(q: dict, posting: str, facts: list[dict], style: dict, ask) -> dict:
    """One answer: written, checked, written once more with the reasons when it fails. ask(prompt) is the model's
    answer as a dict. Returns the question with its answer, its cites, its state and its problems."""
    by_id = {f["id"]: f["text"] for f in facts}  # every kept fact, for the check
    chosen = rank(facts, q["text"] + "\n" + (posting or "")[:600])  # the facts that speak to it
    fix = None  # the reasons, the second time
    for _ in range(2):  # once, and once more
        got = ask(prompt_for(q, posting, chosen, style, fix)) or {}  # the model's answer
        answer = re.sub(r"\s+\n", "\n", str(got.get("answer") or "")).strip()  # its words
        cites = [str(c) for c in (got.get("cites") or []) if str(c) in by_id]  # only facts that exist
        issues = problems(q, answer, cites, by_id, style)  # what is wrong
        if not issues:  # it passes
            break
        fix = issues  # tell the second try
    return {**q, "answer": answer, "cites": cites, "state": "drafted", "issues": issues, "at": time.strftime("%Y-%m-%d %H:%M")}


def checked_edit(q: dict, answer: str, facts: list[dict], style: dict) -> dict:
    """The person's own words for an answer, checked as a drafted one is, against every kept fact: the person may bring in
    a true figure from a fact the draft did not cite, and has no way to change the cites."""
    by_id = {f["id"]: f["text"] for f in facts}  # every kept fact
    issues = problems(q, answer, [], by_id, style)  # no cites: the answer is checked against all the kept facts
    return {**q, "answer": answer.strip(), "state": "edited", "issues": issues, "at": time.strftime("%Y-%m-%d %H:%M")}


def clean_questions(rows, old: list[dict]) -> list[dict]:
    """The questions a page sent, checked and bounded; an unchanged question keeps its answer and its id. An id stays
    with its question across saves (a task writing answers matches on the id and the text), and a new question gets a
    number no other question has used here."""
    if not isinstance(rows, list):  # not a list
        raise ValueError("questions")
    olds = [o for o in old if isinstance(o, dict) and o.get("text")]  # the questions as kept
    kept = {o["text"]: o for o in olds}  # answers by their question
    used = {int(m.group(1)) for o in olds for m in [re.fullmatch(r"q(\d+)", str(o.get("id") or ""))] if m}  # numbers already taken
    nxt = max(used, default=0) + 1  # the next free number
    out, taken = [], set()  # the clean list, the ids given out in it
    for r in rows[:MAX_QUESTIONS]:  # in the page's order, bounded
        if not isinstance(r, dict):  # a broken row
            continue
        text = re.sub(r"\s+", " ", str(r.get("text") or "")).strip()[:600]  # the question as one line
        if not text:  # an empty row
            continue
        unit = r.get("unit") if r.get("unit") in UNITS else "chars"  # characters unless words
        try:
            raw = int(r.get("limit") or 0)  # what the page sent
        except (TypeError, ValueError):  # not a number
            raw = 0
        limit = max(20, min(MAX_LIMIT, raw)) if raw > 0 else (500 if unit == "chars" else 150)  # a sane limit, else the usual form's
        prev = kept.get(text, {})  # the same question before: its answer stays
        qid = prev.get("id") if prev.get("id") and prev.get("id") not in taken else None  # its old id, once
        if not qid:  # a new question
            while f"q{nxt}" in taken:  # never an id this list already holds
                nxt += 1
            qid, nxt = f"q{nxt}", nxt + 1  # a number nobody had
        taken.add(qid)
        same = prev and prev.get("limit") == limit and prev.get("unit") == unit  # the answer was checked against this very limit
        out.append({"id": qid, "text": text, "limit": limit, "unit": unit, "answer": prev.get("answer", ""),
                    "cites": prev.get("cites", []), "state": prev.get("state", "empty"),
                    "issues": prev.get("issues", []) if same else (["recheck"] if prev.get("answer") else []), "at": prev.get("at", "")})  # a new limit asks for a new check
    return out
