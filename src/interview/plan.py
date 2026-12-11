"""The question map: every question the interview is likely to bring, from the job's own text files.

Deterministic extraction (no model):
  - the questions asked in the earlier rounds, as the person wrote them down after each one (the panel's rounds, kept in
    the job's status.json), first: the next round may ask them again or go deeper;
  - one entry per line of the posting (its list items, or its sentences when it has no lists);
  - "tell me about this line" for each line of the submitted resume;
  - follow-ups for each page of the submitted portfolio (pages split by form feeds, as pdftotext writes them, or by
    markdown headings);
  - every abbreviation in the person's own documents (resume, portfolio, profile) and every skill in the profile;
  - behavioral and company questions (questions.json), one more per heading of the company research files;
  - the opening logistics (greeting, sound check, camera, sharing the portfolio).
Every entry gets rule-made questions in English and Korean and the scenes that already cover it (cover.py).
The model is optional: --phrase asks it to phrase the questions naturally, one small call per kind, and --anticipate
asks it once for the scenario and technical questions that no line of a document shows; those are kept in
anticipated.json and join every later map. Writes plan.json and plan.md to the output folder.
"""
import collections  # the coverage of the kits used last, in the order they were used
import glob  # research files
import hashlib  # an asked question's id, from its words
import json  # the map
import pathlib  # paths
import re  # line rules
import threading  # one coverage build at a time

from interview import check, corpus, cover, i18n, lang, logistics  # the kit's languages, items, coverage, messages, the person's path, the practical questions
from interview import text as T  # lines, words, abbreviations
from interview.job import read_json, read_text  # files

HERE = pathlib.Path(__file__).resolve().parent  # src/interview
STD = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))  # standard questions and templates
KINDS = ("asked", "posting", "resume", "portfolio", "term", "behavioral", "company", "logistics", "offer", "scenario", "case", "technical", "opening")  # the kinds of the map, in its order
FORMATS = ("video", "phone", "in_person")  # how a round is held (the board's round "format"); a round without one is a video call
LICENCE_HEAD = re.compile(r"certif|licen|자격|면허", re.I)  # a profile section or group of licences and certificates, by its title
LICENCE_ASK = re.compile(r"licen|certif|registered|면허|자격증|자격\s*(?:소지|보유)", re.I)  # a posting that asks for a licence ("자격 요건" is only the requirements' heading)
LICENCE_WORDS = re.compile(r"\s*(?:인증|자격증|자격|면허(?:증)?|certificate|certification|certified|licen[cs]e)\s*", re.I)  # the generic part of a licence's name
META = re.compile(r"^[\w ./-]{1,24}:\s")  # "Location: ..." style metadata lines of a posting
# Words that name a duty or requirement section, in English and Korean; a posting without lists is read only there
DUTY = re.compile(r"responsib|qualif|requir|prefer|what you|you will|you'll|duties|skills|about the role|자격|우대|업무|담당|요건|역할|필수", re.I)
# A Korean posting's section headings, written without a colon and with no upper case ("주요 업무", "자격 요건", "우대 사항"):
# the whole line is the heading, so a requirement that names a duty ("MLOps 업무 경험") is never taken for one
KO_HEAD = re.compile(r"^(?:[■□▶▷●○◆◇※#\-]\s*)?(?:\[\s*)?(?:주요\s*|담당\s*|핵심\s*)?(?:업무(?:\s*내용)?|하는\s*일|자격\s*요건|지원\s*자격|필수\s*(?:요건|역량|조건|사항)|"
                     r"우대\s*(?:사항|조건|역량|요건)|역할(?:과\s*책임)?|이런\s*분을\s*찾(?:아요|습니다)|이런\s*분이면\s*더\s*좋아요|팀\s*소개|회사\s*소개|"
                     r"채용\s*절차|전형\s*절차|근무\s*(?:조건|환경|지)|복지(?:\s*및\s*혜택)?|혜택|기술\s*스택|사용\s*기술)(?:\s*\])?\s*[:：]?$")
# Mail, links and phone numbers: resume lines that hold contact details, not claims to ask about
CONTACT = re.compile(r"@|https?://|www\.|linkedin|github\.com|\+\d{2}\s?\d|\b\d{2,4}-\d{3,4}-\d{4}\b", re.I)


def posting_lines(text):
    """[(line number, section, line)] of a posting: its list items, or the sentences of its duty sections."""
    rows, section = [], ""  # results; the heading above the current line
    lines = T.doc_lines(text)  # content lines with marks stripped
    has_bullets = any(b for _, _, b, _ in lines)  # list items decide when there are any
    for n, s, is_bullet, is_head in lines:  # walk the posting in order, so each line knows its section
        caps = s.isupper() and not re.search(r"[가-힣]", s)  # an English heading in capitals ("RESPONSIBILITIES"); a Korean line with "API" in it is no heading (isupper ignores Hangul)
        if is_head or (not is_bullet and len(s.split()) <= 6 and (s.endswith(":") or caps or KO_HEAD.match(s))):  # a section heading (a Korean one by its words)
            section = s.rstrip(":").strip()  # remembered as the section of the lines below it
            continue
        if META.match(s) and not is_bullet:  # Location:, Date Posted: and the like
            continue
        if has_bullets:  # the posting has lists, so only list items become questions
            if is_bullet and len(s.split()) >= 3:  # shorter items are labels, not duties
                rows.append((n, section, s))  # the item with its line number and section
        elif DUTY.search(section):  # no lists: the sentences under duty and requirement sections
            for sent in re.split(r"(?<=[.!?])\s+", s):  # one paragraph line can hold several sentences
                if len(sent.split()) >= 4:  # very short fragments do not make a question
                    rows.append((n, section, sent.strip()))  # one entry per sentence, all on the same line number
    return rows


def resume_lines(text):
    """[(line number, line)] of a resume: list items and full sentences, without contact lines and headings."""
    rows = []  # results
    for n, s, is_bullet, is_head in T.doc_lines(text):  # content lines of the resume, with their line numbers
        if is_head or CONTACT.search(s):  # headings and contact details are not claims
            continue
        s = re.sub(r"\s{3,}", "  ", s).strip()  # two-column PDF text keeps wide gaps
        if (is_bullet and len(s.split()) >= 3) or len(s.split()) >= 8:  # a list item, or a line long enough to be a sentence
            rows.append((n, s))  # a line the interviewer may ask about
    return rows


def person_names(prof):
    """The words of the person's own names, lower case: "홍길동", and "gildong" and "hong" from "Hong, Gildong" or "Gildong Hong"."""
    person = (prof or {}).get("person") if isinstance((prof or {}).get("person"), dict) else {}  # the person's block
    english = person.get("en") if isinstance(person.get("en"), dict) else {}  # some profiles keep the English name apart
    names = (person.get("name"), person.get("name_en"), english.get("name"))  # every place a name may be
    return {w.lower() for n in names for w in re.findall(r"[A-Za-z]+|[가-힣]+", str(n or "")) if len(w) >= 2}  # its words, one letter is no name


def employer_names(prof):
    """The person's own employers, folded: the whole names and every Latin word of them ("KT", "Gamma Labs" and "gamma")."""
    out = set()  # folded names
    for role in (prof or {}).get("roles") or []:  # every company
        if not isinstance(role, dict):  # a malformed role is skipped
            continue
        career = role.get("career") if isinstance(role.get("career"), dict) else {}  # the ledger form
        names = [role.get(k) for k in ("org", "heading")]  # the plain form
        for block in (career.get("en"), career.get("ko")):  # both languages of its names
            if isinstance(block, dict):  # written
                names += [block.get(k) for k in ("name", "short")]  # the full and the short name
        for n in names:  # one name
            n = str(n or "").strip()  # as written
            if not n:  # empty
                continue
            out.add(n.lower())  # the whole name
            out.update(w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9&.]*", n))  # each Latin word
    return out


def is_cover(title, lines, k, names):
    """A page that only names the person (the deck's cover): its title is made of the name's words alone, or it is a short
    first page with the name in its first lines."""
    words = lambda x: [w.lower() for w in re.findall(r"[A-Za-z]+|[가-힣]+", str(x))]  # a text's words
    title_words = words(title)  # the title's
    if title_words and all(w in names for w in title_words):  # nothing but the name
        return True
    head = set(words(" ".join(lines[:4])))  # the first lines of the page
    # a short first page holding the name: its Hangul name whole, or two of its Latin words
    return k == 1 and len(" ".join(lines).split()) < 60 and (any(w in head and re.match("[가-힣]", w) and len(w) >= 3 for w in names) or len(names & head) >= 2)


def portfolio_pages(text, names=()):
    """[(page number, title, text)]: pages split at form feeds, else at markdown headings of level one or two. names: the
    person's folded names, so that a cover which only carries them is no page to ask about."""
    if "\f" in text:  # pdftotext output
        chunks = text.split("\f")  # one chunk per PDF page
    else:  # a markdown or plain export
        chunks = re.split(r"(?m)^(?=#{1,2} )", text)  # one chunk per top heading, the heading kept at its start
    pages = []  # results
    for k, c in enumerate(chunks, 1):  # pages counted from one, as a reader counts them
        body = [s for _, s, _, _ in T.doc_lines(c)]  # content lines
        if len(" ".join(body).split()) < 12:  # a cover, a divider or an empty page
            continue
        physical = [re.sub(r"^#+\s*", "", x).strip() for x in c.splitlines() if x.strip()]  # the page's own lines
        # its first line that reads as words: a running head in capitals with its page count and spaced-out dates is not a title
        title = next((x for x in physical if len(x.split()) >= 2 and re.search(r"[a-z가-힣]{2}", x)), None) or next((x for x in physical if len(x.split()) >= 2), physical[0])
        if names and is_cover(title, physical, k, names):  # the cover that carries the person's name
            continue
        pages.append((k, re.sub(r"\s{2,}", " ", title)[:120], "\n".join(body)))  # the title squeezed and capped for tables
    return pages


def licences(prof):
    """The names of the person's licences and certificates: the profile's sections of kind licence or certificate, or titled
    so ("자격", "Licenses & Certifications"), their items and their groups' first cells, each once, in order."""
    out = []  # names in order
    def name(x):  # an item as a name: a string, the first cell of a row, a named object
        if isinstance(x, (list, tuple)):
            x = x[0] if x else ""
        elif isinstance(x, dict):
            x = x.get("name") or x.get("title") or ""
        return re.sub(r"\s*\((?:19|20)\d\d[^)]*\)\s*$", "", str(x or "")).strip()  # "BLS Provider (2024)" is BLS Provider
    for sec in (prof or {}).get("sections") or []:  # every section of lists
        if not isinstance(sec, dict):
            continue
        whole = sec.get("kind") in ("licence", "certificate") or bool(LICENCE_HEAD.search(str(sec.get("title") or "") + " " + str(sec.get("title_en") or "")))  # the whole section is licences
        if whole:
            out += [name(x) for x in sec.get("items") or []]
        for g in sec.get("groups") or []:  # a credentials section in groups: licences, languages, talks
            if isinstance(g, dict) and (whole or LICENCE_HEAD.search(str(g.get("title") or ""))):
                out += [name(x) for x in (g.get("lines") or []) + (g.get("items") or [])]
    seen = []  # each once
    for n in out:
        if n and n not in seen:
            seen.append(n)
    return seen


def own_terms(job, resume, portfolio):
    """[(term, count)] of abbreviations in the documents the interviewer has (the submitted resume and portfolio) and the
    profile's skills, in order of first use. The rest of the profile is evidence, not something the interviewer reads. A
    licence is asked about as a licence, never as a term to explain ("What is BLS?")."""
    prof = read_json(job.profile_path, {}) if job.profile_path else {}  # the confirmed facts
    texts = [resume or "", portfolio or ""]  # what was sent
    seen = dict(T.abbreviations("\n".join(texts)))  # term -> count, first use first (one text, so the capitals rule sees every document)
    for s in (prof or {}).get("skills") or []:  # every listed skill is a term the interviewer may ask about
        for item in (s.get("items") if isinstance(s, dict) else []) or []:  # a skill group lists its items; other shapes are skipped
            name = str(item).strip()  # the skill as the profile writes it
            if name and name not in seen and 1 <= len(name.split()) <= 3:  # new and short; long phrases are not terms
                seen[name] = 1  # counted once, after the abbreviations
    initials = name_initials(prof)  # the person's own initials, printed on a deck's every page, are not a term
    employers = employer_names(prof)  # nobody is asked what their own employer is
    heads = heading_words("\n".join(texts))  # capitals that only head a section of the resume ("ROLE", "FOCUS")
    held = [x.lower() for x in licences(prof)]  # the person's licences, asked about as such
    lower = {}  # one entry per spelling, ignoring case (K8S and K8s)
    for a, k in seen.items():  # merge spellings that differ only in case
        if a in initials or a.lower() in employers or a in heads:  # initials, an own employer and a section head are no terms
            continue
        if any(re.search(rf"(?<![a-z0-9]){re.escape(a.lower())}(?![a-z0-9])", x) for x in held):  # a licence's name or its letters ("BLS" of "BLS Provider")
            continue
        lower.setdefault(a.lower(), (a, 0))  # the first spelling seen is the one shown
        lower[a.lower()] = (lower[a.lower()][0], lower[a.lower()][1] + k)  # add this spelling's count to it
    return list(lower.values())  # (term, count) pairs in order of first use


def heading_words(text):
    """Capitalised words of 4 letters or more that only ever start a line ("ROLE  Platform lead", "FOCUS"): labels of a
    layout, never an abbreviation the person uses inside a sentence."""
    starts, inside = set(), set()  # where each capitalised word was seen
    for ln in str(text or "").splitlines():  # line by line
        ln = ln.strip()  # no margin
        for m in re.finditer(r"(?<![A-Za-z0-9])[A-Z]{4,}(?![A-Za-z0-9])", ln):  # an all-capital word
            (starts if m.start() == 0 else inside).add(m.group(0))  # at the head of its line, or inside it
    return starts - inside  # only ever at a line's head


def name_initials(prof):
    """The initials of the person's name, from the Latin part of the name in the profile: {"GDH"} for Gil-Dong Hong."""
    person = (prof or {}).get("person") if isinstance((prof or {}).get("person"), dict) else {}  # the person's block
    english = person.get("en") if isinstance(person.get("en"), dict) else {}  # some profiles keep the English name apart
    out = set()  # initials
    for name in (person.get("name"), person.get("name_en"), english.get("name")):  # every place a name may be
        words = re.findall(r"[A-Za-z]+", str(name or ""))  # its Latin words ("Jin", "Gu", "Kang")
        if len(words) >= 2:  # a name of two words or more
            out.add("".join(w[0].upper() for w in words))  # "GDH"
    return out


def research_headings(job):
    """[(file, line, heading)] of the company research files (kit "research", default research/*.md)."""
    out = []  # results
    for pat in job.kit.get("research") or ["research/*.md"]:  # the kit's file patterns, or the default folder
        for f in sorted(glob.glob(str(job.dir / pat))):  # sorted, so the ids stay the same from run to run
            # every line with its number, for the source column of the map
            for n, ln in enumerate(pathlib.Path(f).read_text(encoding="utf-8").splitlines(), 1):
                m = re.match(r"^#{2,3}\s+(.+)$", ln)  # second and third level headings name the topics
                if m:  # a heading line
                    # the file name, the line, and the heading without its "1." numbering
                    out.append((pathlib.Path(f).name, n, re.sub(r"^\d+\.\s*", "", m.group(1)).strip()))
    return out


# "- ", "1. ", "Q3: " (or "- Q3: ") in front of a question written down: a space after the mark, so "2.0 버전" and "1.5배"
# keep their numbers (a bullet character needs none)
LIST_MARK = re.compile(r"^\s*(?:(?:[\u2022\u00b7]|[-*](?=\s)|\d{1,2}[.)](?=\s)|Q\d{0,2}[.):](?=\s))\s*)+", re.I)


def asked_lines(job):
    """[{id, text, source, rounds}] from the job's interview rounds (status.json beside the kit, as the panel keeps it): each
    round in the order it happened, one question a line, list marks dropped. A question asked again is one entry, its source
    the first round ("YYYY-MM-DD kind") and its rounds every round that asked it. The id comes from the question's words
    (a1b2c3), so a draft written for it stays its draft when lines are added above it or a later round asks it again."""
    st = read_json(job.dir / "status.json", {}) or {}  # the panel's record of the job; a kit outside the panel has none
    out, by = [], {}  # the questions in the order first asked; their words, folded -> the entry
    for r in sorted((r for r in st.get("rounds") or [] if isinstance(r, dict)), key=lambda r: str(r.get("at") or "")):  # in the order they happened
        label = f'{str(r.get("at") or "")[:10]} {r.get("kind") or ""}'.strip()  # its day and kind, as the source column says it
        for line in str(r.get("asked") or "").splitlines():  # one question a line
            q = LIST_MARK.sub("", line).strip()  # the words without a list mark
            key = re.sub(r"\W+", " ", q).strip().lower()  # the same question with other spacing or marks is one question
            if len(key) < 2:  # a stray mark, not a question ("CI?" and "왜요?" are questions)
                continue
            if key not in by:  # first asked here
                by[key] = {"id": "a" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:6], "text": q, "source": label, "rounds": []}
                out.append(by[key])
            if str(r.get("id") or "") not in by[key]["rounds"]:  # this round asked it too
                by[key]["rounds"].append(str(r.get("id") or ""))
    return out


_COVERAGE = collections.OrderedDict()  # (job folder, its files' stamp) -> cover.Coverage: 1.5 s to build for a kit of 600 scripts, so built once per change; the least recently used first
_COVERAGE_LOCK = threading.Lock()  # two requests at once build it once


def coverage(job, items, alts):
    """The kit's coverage rules (cover.Coverage) for rating questions, kept while the kit's files (drafts among them) stay as
    they are: the board, the deck and practice rate the rounds' questions with it."""
    key = (str(job.dir), repr(corpus.stamp(job)))  # a file changed, a draft written: another key
    with _COVERAGE_LOCK:
        for old in [k for k in _COVERAGE if k[0] == key[0] and k != key]:  # this kit's coverage before its files changed: never asked again
            del _COVERAGE[old]  # gone
        if key not in _COVERAGE:
            while len(_COVERAGE) >= 4:  # four kits at most: the one used longest ago goes (it went in the order made)
                _COVERAGE.popitem(last=False)  # the least recently used
            _COVERAGE[key] = cover.Coverage(items, alts, job.kit)
        _COVERAGE.move_to_end(key)  # used now
        return _COVERAGE[key]


def with_asked(job, rows, items=None, alts=None):
    """A map's entries with what the earlier rounds asked read now from the rounds (a map written before a round was kept
    has none of them, or old ones): the map's own asked entries go, the rounds' come first."""
    lines = asked_lines(job)
    if not lines and not any(r.get("kind") == "asked" for r in rows):  # nothing asked, then or now
        return rows
    if items is None:
        items, alts = corpus.load(job)  # the scenes, drafts among them
    asked = asked_rows(job, coverage(job, items, alts), lines, items) if lines else []
    return asked + [r for r in rows if r.get("kind") != "asked"]


RAW_WORD = re.compile(r"[a-z0-9]+(?:[./+\-][a-z0-9]+)*|[가-힣]+")  # Latin words (with p/d) or Hangul runs, as the page splits them
# the shell of a request, which says nothing about what is asked ("말해 보세요", "tell me about")
TITLE_SHELL = {"말해", "보세요", "주세요", "설명해", "알려", "해", "봐", "요", "것", "대해", "에", "please", "tell", "me", "about", "can", "you",
               "could", "would", "the", "a", "an", "is", "are", "do", "does", "your", "to", "of", "and", "on", "for", "in", "it", "s"}
TITLE_MATCH = 0.5  # a title sharing half of the words of the question and the title together is the question's own script


def title_words(text):
    """The words a question and a script's title are matched by: every word but a request's shell (question words count:
    "Why this role?" is all stop words to the coverage rules), Korean particles and English endings stripped."""
    out = set()
    for w in RAW_WORD.findall(str(text or "").lower()):
        w = T.stem_ko(w) if "가" <= w[0] <= "힣" else T.stem_en(w)
        if w not in TITLE_SHELL:
            out.add(w)
    return out


def by_title(question, items):
    """(share, item) of the script whose title is closest to a question (the words both have, of all the words of either),
    a written script before an agent's draft when two are as close; (0, None) when no title shares a word."""
    qs, best = title_words(question), (0.0, None)
    if not qs:
        return best
    for it in items:
        if it.get("role") not in ("scenes", "deep"):  # notes, terms and stories answer no question as a script does
            continue
        for title in (it.get("tko"), it.get("ten")):
            for part in str(title or "").split(" / "):  # "1분 자기소개 / Tell me about yourself"
                ts = title_words(part)
                share = len(qs & ts) / len(qs | ts) if ts else 0.0
                if share > best[0] + 1e-9 or (best[1] is not None and abs(share - best[0]) < 1e-9 and best[1].get("draft") and not it.get("draft")):
                    best = (share, it)
    return best


def asked_rows(job, cov, lines=None, items=None):
    """The map's entries for what the earlier rounds asked (asked_lines, or the lines given), each with the script that
    answers it: the script whose title is the question's (by_title), else the coverage rules' best (cover.Coverage), which
    words in common make at most "in part": a question really asked deserves a script of its own. One an agent drafted
    says so ("draft")."""
    rows = []  # in the order they were first asked
    for a in asked_lines(job) if lines is None else lines:
        share, it = by_title(a["text"], items or [])
        if it is not None and share >= TITLE_MATCH:  # its own script, by its title
            rating, by = ("draft" if it.get("draft") else "strong"), [[it["id"], round(share, 2)]]
        else:  # the words in common
            rating, found, _ = cov.rate(a["text"])
            rating, by = ("weak" if rating == "strong" else rating), [[i, s] for i, s in found]
        rows.append({"id": a["id"], "kind": "asked", "source": a["source"], "section": "", "text": a["text"], "ask": {"en": [a["text"]], "ko": [a["text"]]},  # in the words written down, either language
                     "coverage": rating, "covered_by": by, "rounds": a["rounds"]})  # and the rounds that asked it
    return rows


def fill(template, **kw):
    """A template from questions.json with its slots filled."""
    # a list template gives several questions, a single string gives one; both come back as a list
    return [t.format(**kw) for t in template] if isinstance(template, list) else [template.format(**kw)]


def rounds(job):
    """The job's interview rounds as the board keeps them (status.json beside the kit), in the order they happen. job: a
    kit, or the job's folder."""
    st = read_json(pathlib.Path(getattr(job, "dir", job)) / "status.json", {}) or {}  # the panel's record; a kit outside the panel has none
    rs = [r for r in st.get("rounds") or [] if isinstance(r, dict)] if isinstance(st, dict) else []
    return sorted(rs, key=lambda r: str(r.get("at") or ""))


def next_round(job, today=None):
    """The round the person prepares for: the first one on or after today, else None (every round recorded is behind)."""
    import datetime  # today
    day = today or datetime.date.today().isoformat()  # YYYY-MM-DD, as a round's day starts
    return next((r for r in rounds(job) if str(r.get("at") or "")[:10] >= day), None)


# What each kind of round is about (the board's round kinds, tracker.ROUND_KINDS): the deck's scripts per part (the parts it
# names grow, the others it sets to 0 drop out) and the kinds whose scripts the agent writes first
FOCUS = {"call": {"logistics": 6, "behavioral": 4, "company": 3, "posting": 3, "resume": 2, "portfolio": 0, "scenario": 0, "case": 0, "technical": 0},
         "culture": {"behavioral": 10, "company": 3, "posting": 2, "resume": 2, "scenario": 2, "case": 0, "technical": 0},
         "coding": {"technical": 10, "scenario": 6, "behavioral": 2, "company": 1, "logistics": 0},
         "assignment": {"portfolio": 6, "technical": 6, "scenario": 4, "behavioral": 2, "logistics": 0},
         "portfolio": {"portfolio": 10, "behavioral": 4, "resume": 3, "posting": 4, "technical": 2, "logistics": 0},
         "case": {"case": 8, "scenario": 5, "behavioral": 3, "technical": 2, "logistics": 0},
         "group": {"behavioral": 10, "company": 3, "scenario": 4, "technical": 0, "logistics": 0},
         "presentation": {"behavioral": 4, "posting": 6, "portfolio": 6, "logistics": 0},
         "final": {"behavioral": 8, "company": 4, "logistics": 4, "technical": 3}}
FIRST = {"call": ("logistics", "behavioral", "company"), "culture": ("behavioral",), "coding": ("technical", "scenario"),
         "assignment": ("technical", "scenario"), "portfolio": ("portfolio",), "case": ("case", "scenario"), "group": ("behavioral",),
         "final": ("behavioral", "company", "logistics")}


def within_day(r, now=None):
    """True when a round (as the board keeps it: "at" a day, or a day and a time) is less than a day away, or under way."""
    import datetime  # the times
    at = str((r or {}).get("at") or "")
    try:
        when = datetime.datetime.fromisoformat(at if "T" in at else at + "T09:00") if at else None  # a day alone: a morning round
    except ValueError:  # unreadable
        return False
    now = now or datetime.datetime.now()  # local time, as the person set it
    return bool(when) and now - datetime.timedelta(hours=3) <= when <= now + datetime.timedelta(hours=24)  # an hour or three into it still counts


def round_format(job):
    """How the next round is held: its "format" (video, phone, in_person), else a video call."""
    r = next_round(job) or {}
    return r.get("format") if r.get("format") in FORMATS else "video"


def people(posting):
    """(English, Korean with its particle) for the people the job serves, as the posting names them most: patients, clients,
    students, stakeholders, guests; customers when it names none."""
    pairs = STD["people"]["pairs"]  # [English, Korean, pattern]
    counts = [len(re.findall(rx, posting or "", re.I)) for _, _, rx in pairs]  # how often the posting names each
    best = max(range(len(pairs)), key=lambda i: (counts[i], -i))  # the most named; on a tie the earlier one
    return pairs[best][0], pairs[best][1]


def fits(q, langs, fmt, has_portfolio):
    """True when a standard question belongs in this interview: the person's path, the interview's language (its market),
    the round's format and the documents sent."""
    return ((not q.get("stages") or langs["stage"] in q["stages"]) and (not q.get("markets") or langs["speak"] in q["markets"])
            and (not q.get("formats") or fmt in q["formats"]) and (q.get("needs") != "portfolio" or has_portfolio))


def build(job, out=None):
    """The question map as a list of entries (no model). out: the folder that may hold anticipated.json."""
    items, alts = corpus.load(job)  # the scenes, for coverage
    cov = cover.Coverage(items, alts, job.kit)  # coverage rules
    company = job.kit.get("company") or STD["company_default"]  # the company's name for the templates
    company = company if isinstance(company, dict) else {"en": company, "ko": company}  # one name serves both languages
    posting_path = job.in_job(job.kit["posting"])  # posting.md
    posting = read_text(posting_path) if posting_path and posting_path.is_file() else ""  # empty when the file is missing
    rp, pp = job.submitted("resume"), job.submitted("portfolio")  # the documents that were sent
    resume = read_text(rp) if rp else ""  # no resume sent, no resume questions
    portfolio = read_text(pp) if pp else ""  # the same for the portfolio
    prof = (read_json(job.profile_path, {}) or {}) if job.profile_path else {}  # the confirmed facts: the name for the cover
    langs = check.languages(job)  # the interview's language (its market), the person's path
    fmt = round_format(job)  # video, phone or in person
    who_en, who_ko = people(posting)  # the people the job serves, in the posting's words
    said = lambda en, ko: ko if langs["speak"] == "ko" else en  # noqa: E731  a standard question as the interviewer asks it, its coverage read on it
    rows = []  # the map

    def add(kind, pid, source, txt, ask, section=""):  # one map entry, rated for coverage on its own text
        rating, by, _ = cov.rate(txt)  # does a scene already answer it?
        # the entry: its id, where it came from, the line, the questions, and the scenes that cover it
        rows.append({"id": pid, "kind": kind, "source": source, "section": section, "text": txt, "ask": ask,
                     "coverage": rating, "covered_by": [[i, s] for i, s in by]})  # (id, share) pairs as plain lists

    rows += asked_rows(job, cov, items=items)  # what the earlier rounds asked, first
    for k, (n, sec, line) in enumerate(posting_lines(posting), 1):  # one entry per posting line, ids p1, p2, ...
        add("posting", f"p{k}", f"{posting_path.name}:{n}", line,  # the source is the posting file and line number
            {"en": fill(STD["posting"]["en"], text=line), "ko": fill(STD["posting"]["ko"], text=line)}, sec)  # with its section
    for k, (n, line) in enumerate(resume_lines(resume), 1):  # one entry per resume line, ids r1, r2, ...
        # the source is the resume file and line; the questions ask the person to explain the line
        add("resume", f"r{k}", f"{rp.name}:{n}", line, {"en": fill(STD["resume"]["en"], text=line), "ko": fill(STD["resume"]["ko"], text=line)})
    for k, (page, title, body) in enumerate(portfolio_pages(portfolio, person_names(prof)), 1):  # one entry per portfolio page, ids f1, f2, ...
        rating_text = title + "\n" + body  # a page is covered by what it shows, not only its title
        rating, by, _ = cov.rate(rating_text)  # rated on the whole page, which is why add() is not used here
        # the entry shows only the page title, with the file and page number as its source
        rows.append({"id": f"f{k}", "kind": "portfolio", "source": f"{pp.name}:page {page}", "section": "", "text": title,
                     # follow-up questions about the page, named by its title
                     "ask": {"en": fill(STD["portfolio"]["en"], title=title), "ko": fill(STD["portfolio"]["ko"], title=title)},
                     "coverage": rating, "covered_by": [[i, s] for i, s in by]})  # the same shape add() writes
    for k, (term, count) in enumerate(own_terms(job, resume, portfolio), 1):  # one entry per term, ids t1, t2, ...
        # the source column shows how often the term appears in the documents
        add("term", f"t{k}", f"{count}x", term, {"en": fill(STD["term"]["en"], term=term), "ko": fill(STD["term"]["ko"], term=term)})
    # a licence the posting asks for, or names ("Google Analytics" for a Google Analytics certificate), is asked about, ids lic1, lic2, ...
    held = [n for n in licences(prof) if LICENCE_ASK.search(posting) or (LICENCE_WORDS.sub(" ", n).strip() and LICENCE_WORDS.sub(" ", n).strip().lower() in posting.lower())]
    for k, name in enumerate(held[:4], 1):
        en, ko = fill(STD["licence"]["en"], name=name), fill(STD["licence"]["ko"], name=name)  # the questions about it
        add("resume", f"lic{k}", "profile", said(name, name), {"en": en, "ko": ko}, "licence")
    k = 0  # the standard behavioral questions that fit, ids b1, b2, ...
    for q in STD["behavioral"]:
        if not fits(q, langs, fmt, bool(portfolio)):  # another path's, another market's
            continue
        k += 1
        en, ko = q["en"].format(people=who_en), q["ko"].format(people=who_ko)  # the people the posting names
        # already written in both languages; the topic goes in the section column
        add("behavioral", f"b{k}", "questions.json", said(en, ko), {"en": [en], "ko": [ko]}, q["topic"])
    k = 0  # pay, the start, notice, the right to work, the place, other applications, ids g1, g2, ...
    for q in STD["logistics"]:
        if fits(q, langs, fmt, bool(portfolio)):
            k += 1
            add("logistics", f"g{k}", "questions.json", said(q["en"], q["ko"]), {"en": [q["en"]], "ko": [q["ko"]]}, q["topic"])
    if logistics.has_offer(job):  # after an offer: its terms, ids j1, j2
        for k, q in enumerate(STD["offer"], 1):
            add("offer", f"j{k}", "questions.json", said(q["en"], q["ko"]), {"en": [q["en"]], "ko": [q["ko"]]}, q["topic"])
    k = 0  # company questions: the standard ones, then one per research heading
    for q in STD["company"]:  # the standard company questions
        k += 1  # one id counter across both groups
        en, ko = q["en"].format(company=company["en"]), q["ko"].format(company=company["ko"])  # the name in each language
        add("company", f"c{k}", "questions.json", said(en, ko), {"en": [en], "ko": [ko]}, q["topic"])  # the topic as the section
    for f, n, head in research_headings(job):  # one more company question per research heading
        k += 1  # the next company id
        # the questions ask about the heading's topic; the source is the research file and line
        add("company", f"c{k}", f"{f}:{n}", head, {"en": fill(STD["research"]["en"], title=head), "ko": fill(STD["research"]["ko"], title=head)})
    counts = {"scenario": 0, "technical": 0, "case": 0}  # ids count per kind
    for q in (read_json(job.out_path(out) / ANTICIPATED, {}) or {}).get("questions") or []:  # what the model expected to be asked, once written
        if q.get("kind") not in counts:  # a kind this map does not know
            continue
        counts[q["kind"]] += 1  # the next id of this kind
        # ids s1, s2, ... for scenarios, k1, k2, ... for job knowledge and x1, x2, ... for cases
        add(q["kind"], f"{ {'scenario': 's', 'technical': 'k', 'case': 'x'}[q['kind']] }{counts[q['kind']]}", ANTICIPATED, said(q["en"], q["ko"]), {"en": [q["en"]], "ko": [q["ko"]]})
    k = 0  # greeting, sound check and the other opening steps that fit the round's format, ids o1, o2, ...
    for q in STD["opening"]:
        if fits(q, langs, fmt, bool(portfolio)):
            k += 1
            # already written in both languages; the topic goes in the section column
            add("opening", f"o{k}", "questions.json", said(q["en"], q["ko"]), {"en": [q["en"]], "ko": [q["ko"]]}, q["topic"])
    return rows


ANTICIPATED = "anticipated.json"  # the model's expected questions, kept beside the map so that remaking the map costs no call
ANTICIPATE_PROMPT = (HERE / "prompts" / "anticipate.md").read_text(encoding="utf-8")  # the request
ANTICIPATE_SYSTEM = ("You are an experienced interviewer who has done the job you hire for. You list the questions you would really ask. "
                     "Return only JSON.")  # short, as the request holds the rules
# Said only when the rounds include a case interview: a third of the questions become case questions
ANTICIPATE_CASE = ("- The rounds include a case interview, so about a third of the questions are \"case\" instead: a business or\n"
                   "  practice problem to reason through aloud (\"Waiting times at our clinic doubled this quarter. How would you\n"
                   "  find out why?\").\n")


def anticipate(job, out=None, backend=None, count=24, ask=None):
    """Ask the model once for the scenario and technical questions of this job, and keep them in the output folder.
    Returns (how many questions the folder now holds, why the model could not answer or ''). A second call asks nothing."""
    path = job.out_dir(out) / ANTICIPATED  # beside the map
    kept = read_json(path, {}) or {}  # an earlier answer
    if kept.get("questions"):  # one call per job: the same questions serve every later map
        return len(kept["questions"]), ""
    posting_path = job.in_job(job.kit["posting"])  # the posting
    posting = read_text(posting_path) if posting_path and posting_path.is_file() else ""  # empty when the file is missing
    rp = job.submitted("resume")  # the resume that was sent
    if not posting.strip():  # nothing to draw duties from
        return 0, ""
    speak = check.speaks(job)  # the interview's language
    case = any(r.get("kind") == "case" for r in rounds(job))  # a case interview is on the record
    prompt = ANTICIPATE_PROMPT.format(posting=posting[:8000], resume=(read_text(rp) if rp else "")[:6000], count=count, speak=lang.NAMES[speak],  # small enough for any backend
                                      other=lang.NAMES["ko" if speak == "en" else "en"], case=ANTICIPATE_CASE if case else "")
    import llm  # src/llm.py, the one door to a model
    try:
        answer = (ask or llm.run)("interview-anticipate", prompt, system=ANTICIPATE_SYSTEM, want_json=True, required=("questions",), backend=backend, timeout=300)  # one JSON answer
    except (llm.LLMUnavailable, ValueError) as e:  # no model, or an answer that never had the right form: the map goes on without them
        return 0, str(e)
    rows, seen = [], set()  # the questions that have the right form, each once
    for q in answer.get("questions") or []:  # as answered
        en, ko, kind = str(q.get("en", "")).strip(), str(q.get("ko", "")).strip(), q.get("kind")  # its parts
        if en and ko and kind in ("scenario", "technical", "case") and en.lower() not in seen:  # both languages, a known kind, not seen before
            seen.add(en.lower())  # each question once
            rows.append({"kind": kind, "en": en, "ko": ko})  # kept
    path.write_text(json.dumps({"questions": rows}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")  # kept for every later map
    return len(rows), ""


# The system prompt of --phrase: keep the meaning and every name, short spoken English, natural Korean, JSON only
PHRASE_SYSTEM = ("You phrase interview questions. Keep each question's meaning and every name in it. Plain spoken English, short; "
                 "natural Korean. Return only JSON.")


def phrase_questions(rows, backend=None):
    """Let the model phrase the questions of each kind in one call; (count phrased, why it stopped or '')."""
    import llm  # src/llm.py, the one door to a model
    done = 0  # entries phrased
    for kind in ("posting", "resume", "portfolio", "term"):  # the kinds made from templates; the others are already phrased
        group = [r for r in rows if r["kind"] == kind]  # one call per kind keeps calls few and small
        if not group:  # nothing of this kind, so no call
            continue
        lines = "\n".join(f'{r["id"]}\t{r["text"]}' for r in group[:60])  # the first 60 of a kind at most
        # the task: one question per id in both languages, returned as JSON keyed by id
        prompt = (f"Each line is an id, a tab, and a line from a candidate's {kind}. Write the question an interviewer would ask "
                  "about it, in English and in Korean. Return {\"<id>\": {\"en\": \"...\", \"ko\": \"...\"}, ...} for every id.\n\n" + lines)
        try:
            # one JSON answer for the whole kind; the task name says which kind it was
            out = llm.run(f"interview-plan-{kind}", prompt, system=PHRASE_SYSTEM, want_json=True, backend=backend, timeout=240)
        except llm.LLMUnavailable as e:  # no model: the rule-made questions stay
            return done, str(e)
        except ValueError as e:  # the answer never had the right form
            return done, str(e)
        for r in group:  # merge the answer back into each entry
            q = out.get(r["id"]) if isinstance(out, dict) else None  # this entry's phrasing, if the model gave one
            if isinstance(q, dict) and q.get("en") and q.get("ko"):  # only when both languages came back
                r["ask_rule"] = r["ask"]  # keep the rule-made questions next to the phrased ones
                # the phrased question goes first; the other rule-made questions stay after it
                r["ask"] = {"en": [str(q["en"])] + r["ask"]["en"][1:], "ko": [str(q["ko"])] + r["ask"]["ko"][1:]}
                done += 1  # one more entry phrased
    return done, ""  # every kind went through


def write_md(rows, path):
    """A readable table of the map, grouped by kind."""
    out = ["# Question map", ""]  # markdown lines
    for kind in KINDS:  # the order the map is built in
        group = [r for r in rows if r["kind"] == kind]  # the entries of this kind
        if not group:  # no table for an empty kind
            continue
        # a heading with the count, then the table header
        out += [f"## {kind} ({len(group)})", "", "| id | coverage | covered by | question |", "|---|---|---|---|"]
        for r in group:  # one table row per entry
            by = ", ".join(i for i, _ in r["covered_by"]) or "-"  # the covering scene ids, or a dash for none
            # the first question, with pipes swapped so they do not break the table
            out.append(f'| {r["id"]} | {r["coverage"]} | {by} | {r["ask"]["en"][0].replace("|", "/")} |')
        out.append("")  # a blank line after each table
    path.write_text("\n".join(out), encoding="utf-8")  # the whole report in one write


def main(job, out=None, phrase=False, backend=None, expect=False):
    """Build the map, optionally phrase it, write plan.json and plan.md, and print the summary line. expect: first ask the
    model once for the scenario and technical questions."""
    if expect:  # the optional call that adds questions
        n, why = anticipate(job, out, backend)  # how many, and why not
        print(i18n.t("plan_expected", n=n) if not why else i18n.t("plan_unphrased", why=why))  # say which
    rows = build(job, out)  # the rule-made map
    if phrase:  # the optional model step
        n, why = phrase_questions(rows, backend)  # how many were phrased, and why it stopped if it did
        # how many were phrased, or why the model step stopped
        print(i18n.t("plan_phrased", n=n, backend=backend or "default") if not why else i18n.t("plan_unphrased", why=why))
    d = job.out_dir(out)  # the output folder
    # the whole map with the job name, as readable UTF-8 JSON for draft.py and for people
    (d / "plan.json").write_text(json.dumps({"job": job.name, "questions": rows}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    write_md(rows, d / "plan.md")  # the same map as tables for reading
    # entries per kind, for the summary line
    count = {k: sum(1 for r in rows if r["kind"] == k) for k in KINDS}
    # the summary line; behavioral and company questions are reported together as general ones
    if count["asked"]:  # what the earlier rounds asked, said first
        print(i18n.t("plan_asked", n=count["asked"]))
    print(i18n.t("plan_summary", posting=count["posting"], resume=count["resume"], portfolio=count["portfolio"], terms=count["term"],
                 general=count["behavioral"] + count["company"] + count["logistics"] + count["offer"], expected=count["scenario"] + count["technical"] + count["case"],
                 opening=count["opening"], out=d / "plan.json"))
    return 0
