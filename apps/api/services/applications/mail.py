"""Mail around an application: the plain text of a mail's body the person sends a recruiter or an interviewer, drafted from
the kept facts and the posting. Four kinds: the application itself, a follow-up on one sent, a thank-you after an
interview, and the answers to a recruiter's questions (the application's own questions as answered, set as a mail).

Each is short and keyword-led: the role and the strongest matches between the posting and the facts open it. It tells no
process (how the documents were made, the steps of the hiring), and names each one way only: the person by the one name
of the mail's language, the company by the posting's name. The agent writes it from the facts, which every name, number
and tool is checked against, with the person's own rules and the style pack's; with no agent, the frame of the kind
(greeting, the role, the attachments, the name and the ways to reach the person), which claims nothing. The answers are
set from what the Application questions tab holds, with no agent.

Kept in jobs/<job>/mail.json: {"mails": {kind: {subject, body, lang, at, by, issues, cites}}}; handed out as one text file
on the Desktop, <name>_<company>_메일_<YYYYMMDD>.txt (in English, _mail_).
"""
from __future__ import annotations

import re  # words, sentences and names
import time  # when a mail was drafted

from ...core.stamps import _cached  # the mails as kept, read once per version of their file
from ...core.workspace import read_json, write_json  # the mails' file

KINDS = ("application", "follow_up", "thank_you", "answers")  # what a mail is for, in the order the page offers them
LIMITS = {  # how long each may be: (Korean characters, English words); a mail is read in a minute
    "application": (500, 150), "follow_up": (250, 80), "thank_you": (300, 100), "answers": (6000, 1500)}
SUBJECT_MAX, BODY_MAX = 200, 12000  # characters of a subject and a body the person may keep
ROOM = 4000  # characters of facts a mail is written from
FRAME = {  # the frame of each kind with no agent: the role, the attachments and the sign-off, claiming nothing
    "en": {"application": ("Application: {role} - {name}", "Hello,\n\nI am applying for the {role} role at {company}. My resume is attached.\n\n{sign}"),
           "follow_up": ("Following up: {role} application - {name}", "Hello,\n\nI am writing about my application for the {role} role at {company}. I remain interested and would be glad to hear about the next step.\n\n{sign}"),
           "thank_you": ("Thank you: {role} interview - {name}", "Hello,\n\nThank you for your time in the interview for the {role} role at {company}. I enjoyed the conversation and remain interested in the role.\n\n{sign}"),
           "answers": ("Answers to your questions: {role} - {name}", "Hello,\n\nPlease find my answers below.\n\n{answers}\n\n{sign}")},
    "ko": {"application": ("[지원] {role} - {name}", "안녕하세요.\n\n{company} {role} 포지션에 지원합니다. 이력서를 첨부합니다.\n\n{sign}"),
           "follow_up": ("[문의] {role} 지원 건 - {name}", "안녕하세요.\n\n{company} {role} 포지션에 지원한 {name}입니다. 다음 절차가 궁금하여 연락드립니다.\n\n{sign}"),
           "thank_you": ("[감사] {role} 면접 - {name}", "안녕하세요.\n\n{company} {role} 면접에 시간을 내 주셔서 감사합니다. 이야기를 나눌 수 있어 좋았습니다.\n\n{sign}"),
           "answers": ("[답변] {role} 사전 질문 - {name}", "안녕하세요.\n\n보내 주신 질문에 답변드립니다.\n\n{answers}\n\n{sign}")},
}
WHAT = {  # what each kind is for, as the agent is told
    "application": "the person applies for the role; the resume (and a portfolio, when there is one) is attached",
    "follow_up": "the person asks about the application they sent, a week or more after, and says they remain interested",
    "thank_you": "the person thanks the interviewers after an interview, naming one thing from the role they look forward to",
}
TELLS = {  # the prose habits a mail never shows, said to the agent in the mail's language
    "en": "No em-dashes or arrows; no \"not just A but B\"; no sentence that opens with Moreover, Furthermore, Additionally, Thus, Hence or Overall; "
          "no \", ensuring\" or \", showcasing\" tails; no list of three for rhythm; no closing flourish.",
    "ko": "줄표(—)와 화살표를 쓰지 않는다. 'A가 아니라 B' 꼴을 쓰지 않는다. '저는'으로 시작하지 않는다. 또한, 따라서, 결과적으로, 이를 통해 같은 연결어로 문장을 열지 않는다. "
          "'~할 수 있었습니다', '~하게 되었습니다', '~라고 생각합니다'로 끝내지 않는다.",
}

PROMPT = """You write one email for a person's job application, in {language}, as the plain text of the mail's body, from the person's facts below and nothing else.
What it is for: {what}.
From {name}, to {company}, about the role {role}.

The posting, for what the company asks for:
<<<
{posting}
>>>

The person's facts, each after its id in brackets:
<<<
{facts}
>>>

Rules:
- Plain text for a mail's body: no Markdown, no bold, no headings, no bullets with symbols, no signature block beyond the name.
- Short: at most {limit} {unit}. Open with the role and the two or three strongest matches between the posting and the facts, as keywords a recruiter scans for.
- No process detail: never say how the documents were made, any tool that helped write them, or the steps of the hiring.
- One name per place: the person signs as {name} only, never in another script or spelling; the company is {company} only.
- Use only these facts. Never add a number, tool, product, client, name or result they do not hold. Write the person's own part as the facts state it.
- {tells}
{rules}
Return JSON: {{"subject": "...", "body": "...", "cites": ["id", ...]}}"""


def mail_file(ws, jid: str):
    """Where a job's mails are kept (job_dir checks the id first)."""
    return ws.job_dir(jid) / "mail.json"


def _read(f) -> dict:
    """mail.json's mails, or none."""
    rec = read_json(f, {})  # {"mails": {...}}
    return rec.get("mails") if isinstance(rec, dict) and isinstance(rec.get("mails"), dict) else {}


def mails_of(ws, jid: str) -> dict:
    """A job's mails as kept, {kind: mail}: read once per version of the file, so the state's poll reads none again."""
    return {k: dict(v) for k, v in _cached("mail", mail_file(ws, jid), _read).items() if k in KINDS and isinstance(v, dict)}  # copies: the memory's own is never changed by a caller


def keep(ws, jid: str, kind: str, rec: dict) -> None:
    """One mail kept, the others as they are."""
    f = mail_file(ws, jid)  # jobs/<job>/mail.json
    mails = _read(f)  # as kept now
    mails[kind] = rec  # this kind's, replaced
    write_json(f, {"mails": {k: mails[k] for k in KINDS if k in mails}})  # in the kinds' order


def lang_of(posting: str, asked: str | None) -> str:
    """The mail's language: the one asked, else the posting's (Korean when a fifth of its letters are Hangul)."""
    if asked in ("ko", "en"):  # the page's choice
        return asked
    letters = re.findall(r"[A-Za-z가-힣]", posting or "")  # the posting's letters
    return "ko" if letters and len(re.findall(r"[가-힣]", posting)) / len(letters) > 0.2 else "en"


def names(person: dict, lang: str) -> tuple[str, str]:
    """(the name the mail signs with, the person's other name): one name per place, the English name in English when there is one."""
    ko, en = str(person.get("name") or "").strip(), str(person.get("name_en") or "").strip()  # as kept
    if lang == "en" and en:  # an English mail signs in Latin letters
        return en, ko
    return (ko or en), (en if ko else "")


def sign_off(person: dict, lang: str) -> str:
    """The name and the ways to reach the person, one line each, as a mail ends."""
    name, _ = names(person, lang)  # the one name of this mail
    reach = " | ".join(str(person.get(k)).strip() for k in ("email", "phone") if str(person.get(k) or "").strip())  # how to answer
    return "\n".join(x for x in (name, reach) if x)


def frame(kind: str, lang: str, person: dict, company: str, role: str, answers: str = "") -> dict:
    """The kind's frame, with no agent: its subject and body name the role, the company and the person, and claim nothing."""
    name, _ = names(person, lang)  # the one name
    words = {"role": role or ("이 포지션" if lang == "ko" else "open"), "company": company or ("귀사" if lang == "ko" else "your company"),
             "name": name, "sign": sign_off(person, lang), "answers": answers}  # what fills it
    subject, body = FRAME[lang][kind]  # the kind's words
    for k, v in words.items():  # filled by hand: a person's words may hold braces
        subject, body = subject.replace("{" + k + "}", v), body.replace("{" + k + "}", v)
    subject = re.sub(r"\s+-\s*$", "", subject).strip()  # no dash left hanging when there is no name
    return {"subject": subject, "body": body.strip(), "lang": lang}


def answers_text(questions: list[dict], lang: str) -> str:
    """The application's questions with their answers, numbered, as a mail's body sets them: the answers as kept."""
    done = [q for q in questions if str(q.get("answer") or "").strip()]  # the answered ones
    return "\n\n".join(f"{i}. {q.get('text', '').strip()}\n{str(q['answer']).strip()}" for i, q in enumerate(done, 1))


def size(text: str, lang: str) -> int:
    """A mail's length as its limit counts it: characters in Korean, words in English."""
    text = (text or "").strip()
    return len(text) if lang == "ko" else len(text.split())


def problems(rec: dict, kind: str, person: dict, facts: dict, cites: list, style: dict, posting: str) -> list[str]:
    """What is wrong with a mail, in codes the page words (empty means it passes): empty, too_long:<n>/<limit>, a number, name
    or tool the facts do not hold (unsupported:<what>), the style pack's banned characters, words and patterns (style:<what>),
    Markdown's marks (markup), a slot left to fill (placeholder:<what>), and the person named a second way (name_twice:<name>)."""
    import draft  # src/draft.py: the style pack's checks
    import factcheck as F  # src/factcheck.py: numbers, names and tools against the evidence
    from .answers import placeholders  # a slot left in the words, as an answer's are found
    body, lang = str(rec.get("body") or ""), rec.get("lang") or "en"  # the words and their language
    if not body.strip():  # nothing written
        return ["empty"]
    out = []  # the problems
    limit = LIMITS[kind][0 if lang == "ko" else 1]  # its bound in its language's unit
    n = size(body, lang)
    if n > limit:  # a mail read in a minute
        out.append(f"too_long:{n}/{limit}")
    if kind != "answers" and facts:  # the answers were checked where they were written
        evidence = "\n".join(facts[c] for c in cites if c in facts) or "\n".join(facts.values())  # what it may say
        about = "\n".join(x for x in (posting, sign_off(person, lang), str(person.get("name") or ""), str(person.get("name_en") or "")) if x)  # the company's names and the person's own: never a claim
        out += [f"unsupported:{x}" for x in F.unsupported(rec.get("subject", "") + "\n" + body, evidence, check_latin=lang == "ko", names=about)]
    out += [f"style:{x}" for x in draft.style_issues(rec.get("subject", "") + "\n" + body, style)]  # banned characters, words and patterns
    if re.search(r"\*\*[^*\n]+\*\*|^#{1,6}\s|^\s*[*•]\s", body, re.M):  # a mail's body shows the marks as they are
        out.append("markup")
    out += placeholders(body)  # a slot left to fill
    _, other = names(person, lang)  # the person's name in the other script
    if other and len(other) >= 2 and other in rec.get("subject", "") + body:  # named twice: a recruiter abroad files the mail under two people
        out.append(f"name_twice:{other}")
    return out


def prompt_for(kind: str, lang: str, person: dict, company: str, role: str, posting: str, facts: list[dict], style: dict, fix: list[str] | None = None) -> str:
    """The prompt for one mail, and the reasons to fix when it is written a second time."""
    name, _ = names(person, lang)  # the one name it signs with
    limit = LIMITS[kind][0 if lang == "ko" else 1]  # its bound
    rules = [f"- {r}" for r in ((style.get("resume") or {}).get("rules") or {}).get(lang, [])]  # the person's own rules in words
    if (style.get("resume") or {}).get("numbers") == "forbid":  # a person who writes no figures
        rules.append("- Write no numbers at all; say the scale in words.")
    if fix:  # the second time: what was wrong
        rules.append("- The last mail had these problems; fix every one: " + "; ".join(fix))
    return PROMPT.format(language="Korean" if lang == "ko" else "English", what=WHAT[kind], name=name or "the person", company=company or ("귀사" if lang == "ko" else "the company"),
                         role=role or ("이 포지션" if lang == "ko" else "the role"), posting=(posting or "(none)")[:3000], facts="\n".join(f"[{f['id']}] {f['text']}" for f in facts),
                         limit=limit, unit="characters including spaces" if lang == "ko" else "words", tells=TELLS[lang], rules="\n".join(rules))


def write(kind: str, lang: str, person: dict, company: str, role: str, posting: str, facts: list[dict], style: dict, ask) -> dict:
    """One mail by the agent: written, checked, written once more with the reasons when it fails. ask(prompt) is the model's
    answer as a dict. Returns the mail with its cites, its state and its problems."""
    from .answers import rank  # the facts that speak to the posting, as an answer's are ranked
    by_id = {f["id"]: f["text"] for f in facts}  # every kept fact, for the check
    chosen = rank(facts, (posting or "")[:1200] + "\n" + role, ROOM)  # the facts the posting asks about
    fix, rec, issues = None, {}, ["empty"]  # the reasons, the second time; what was written
    for _ in range(2):  # once, and once more
        got = ask(prompt_for(kind, lang, person, company, role, posting, chosen, style, fix)) or {}  # the model's answer
        rec = {"subject": " ".join(str(got.get("subject") or "").split())[:SUBJECT_MAX],  # one line
               "body": re.sub(r"[ \t]+\n", "\n", str(got.get("body") or "")).strip()[:BODY_MAX], "lang": lang}  # its words
        cites = [str(c) for c in (got.get("cites") or []) if str(c) in by_id] if isinstance(got.get("cites"), list) else []  # only facts that exist
        issues = problems(rec, kind, person, by_id, cites, style, posting)  # what is wrong
        if not issues:  # it passes
            break
        fix = issues  # tell the second try
    return {**rec, "cites": cites, "by": "agent", "issues": issues, "at": time.strftime("%Y-%m-%d %H:%M")}


def file_words(rec: dict) -> str:
    """A mail as its text file holds it: the subject on its own line, then the body."""
    head = "제목" if rec.get("lang") == "ko" else "Subject"  # the subject's label in the mail's language
    return f"{head}: {rec.get('subject', '')}\n\n{rec.get('body', '')}".strip() + "\n"


def edit(api, req: dict) -> dict:
    """The person's own words for one mail (POST /api/v1/jobs/mail/edit {job, kind, subject, body}), checked as a drafted one
    is, against every kept fact. One undo step per mail and pause. Returns the mail as kept."""
    import draft  # src/draft.py: the style pack
    from ...core.routing import text_field  # a request's text, or refused
    kind = text_field(req, "kind")  # which mail
    if kind not in KINDS:  # a kind there is no mail for
        raise ValueError("mail_kind")
    subject, body = text_field(req, "subject").strip(), text_field(req, "body").strip()  # the words as typed
    if len(subject) > SUBJECT_MAX or len(body) > BODY_MAX:  # refused whole, never cut short
        raise ValueError("mail_long")
    jid = api.need_job(req)  # which job
    st = api.ws.job(jid) or {}  # its name, for the undo key
    rec = mails_of(api.ws, jid).get(kind)  # the mail as kept
    if not rec:  # no draft to change: one is made first
        raise ValueError("mail")
    style = draft.style_pack(api.tasks.style_spec())  # the person's rules
    facts = {f["id"]: f["text"] for f in api.tasks.answer_facts(notes=True)}  # every kept fact and the profile's notes
    person = api.facts.profile().get("person") or {}  # whose mail
    new = {**rec, "subject": " ".join(subject.split()), "body": body, "by": "edited", "at": time.strftime("%Y-%m-%d %H:%M")}  # the person's words
    new["issues"] = problems(new, kind, person, facts, [], style, api.tasks.posting_of(jid))  # checked against all the kept facts
    with api.ws.change({"code": "undo_mail", "company": st.get("company") or st.get("role")}, [f"jobs/{jid}/mail.json"], coalesce=f"mail:{jid}:{kind}"):  # one undo step per mail and pause
        keep(api.ws, jid, kind, new)
    return new
