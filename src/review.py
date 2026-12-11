# -*- coding: utf-8 -*-
"""Rules for merging fact candidates into the profile draft and taking them out again. The review screen
(apps/panel/review.py) and the tests (tests/) call it.

When a person accepts a candidate (the kept ones from src/ingest.py), it moves to the profile field that fits its kind
(the fields of docs/DOCUMENTS.md). Every moved item carries the candidate id (cid, a hash made from
the content), so undoing a candidate removes only what it added. Fields and items a person edited are kept.
The candidate id comes from the content, not from the position in the candidate list. When the extraction runs again
and the order changes, the added marks and the removals still point at the right candidates (ids tied to list
numbers let a removal after a re-extraction delete a different item).
"""
import hashlib  # candidate id
import re  # reading periods, grouping company names

import llm  # the message helper and the language setting
import record  # the record's rules: what makes one, the top-level projects

SCHEMA = "resume-profile/0.1"  # profile schema
# kinds that go to a list section, with the section names (Korean, English)
SECTION = {"paper": ("논문", "Publications"), "patent": ("특허", "Patents"), "award": ("수상", "Awards"),
           "certificate": ("자격증", "Certificates"), "licence": ("자격·면허", "Licenses & Certifications"),
           "language": ("어학", "Languages"), "activity": ("대외활동", "Activities"), "training": ("교육 이수", "Training"),
           "volunteer": ("봉사활동", "Volunteering"), "other": ("기타", "Other")}
DATED = ("licence", "language", "activity", "training", "volunteer")  # list kinds whose line names where and when, as a resume lists them
ROLE_FIELDS = ("title", "start", "end")  # fields a role candidate fills
# where a project was done, by the words of its organisation: a course or a school, a club or a society, the person's own
# client work. A project at an organisation these words do not name is work done at a job, as before
STUDY = re.compile(r"대학교|대학원|대학|학교|학원|아카데미|부트캠프|캠프|교육과정|과정|강좌|수업|캡스톤|university|college|school|academy|bootcamp|"
                   r"course|class|capstone|program(?:me)?\b", re.I)
CLUB = re.compile(r"동아리|학회|소모임|서포터즈|연합|공모전|해커톤|club|society|hackathon|competition|community", re.I)
FREELANCE = re.compile(r"프리랜서|외주|freelance|client", re.I)
# the shape of a link to the person's own page, and the name a resume prints beside it
LINK_NAMES = (("linkedin.com", "LinkedIn"), ("github.com", "GitHub"), ("behance.net", "Behance"), ("dribbble.com", "Dribbble"),
              ("gitlab.com", "GitLab"), ("medium.com", "Medium"), ("notion.site", "Portfolio"))
URL = re.compile(r"(?:https?://)?(?:www\.)?[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?:/[^\s)>\]\"']*)?")  # an address as written


MSG = {  # what this step says, in both languages with the same keys
    "en": {"bad_profile": "this is not a profile in the expected form", "bad_field": "{field} is not in the expected form",
           "no_org": "Company not set", "role_kept": "This role already has a title and dates, so they were left as they are. If they differ, change them in the draft",
           "project_gone": "The project this fact belongs to is not in the profile any more, so it was kept as evidence only and prints nowhere",
           "need_name": "Please fill in your name", "need_email": "Please fill in your email",
           "need_record": "Add a resume, a transcript, project or activity notes", "web": "Web"},
    "ko": {"bad_profile": "프로필 꼴이 다르다", "bad_field": "{field} 꼴이 다르다",
           "no_org": "소속 미정", "role_kept": "이미 직무와 기간이 있어 바꾸지 않았다. 다르면 초안에서 고친다",
           "project_gone": "이 사실이 속한 프로젝트가 프로필에 없어 근거로만 남기고 어디에도 인쇄하지 않았다",
           "need_name": "이름을 채워 주세요", "need_email": "이메일을 채워 주세요",
           "need_record": "이력서, 성적증명서, 프로젝트나 활동 메모를 넣어 주세요", "web": "웹"},
}


def t(key: str, **kw) -> str:
    """A message of this step in the person's language."""
    return llm.message(MSG, key, **kw)


def empty() -> dict:
    """An empty draft"""
    return {"schema": SCHEMA, "person": {"name": "", "email": ""}, "summary": {"headline": "", "intro": {"ko": "", "en": ""}},
            "roles": [], "education": [], "skills": [], "sections": []}


def normalize(draft) -> dict:
    """Bring a draft that a person edited and sent back into shape: fill the missing fields and reject wrong types
    (ValueError). Saving a malformed draft would block every later accept and reject, so it is refused here"""
    if not isinstance(draft, dict) or draft.get("schema") != SCHEMA:
        raise ValueError(t("bad_profile"))
    base = empty()
    for k, v in base.items():  # top-level fields that are missing
        draft.setdefault(k, v)
    for k in ("person", "summary"):
        if not isinstance(draft[k], dict):
            raise ValueError(t("bad_field", field=k))
    draft["summary"].setdefault("intro", {"ko": "", "en": ""})
    for k in ("roles", "education", "skills", "sections"):
        if not isinstance(draft[k], list) or not all(isinstance(x, dict) for x in draft[k]):
            raise ValueError(t("bad_field", field=k))
    if "projects" in draft and (not isinstance(draft["projects"], list) or not all(isinstance(x, dict) for x in draft["projects"])):  # work outside employment, when there is any
        raise ValueError(t("bad_field", field="projects"))
    for r in draft["roles"]:
        r.setdefault("projects", [])
        if not isinstance(r["projects"], list) or not all(isinstance(p, dict) for p in r["projects"]):
            raise ValueError(t("bad_field", field="projects"))
        for f in ("org", "title", "dept", "place", "start"):
            r.setdefault(f, "")
        r.setdefault("end", "")
    for s in draft["skills"]:
        s.setdefault("category", "")
        if not isinstance(s.setdefault("items", []), list):
            raise ValueError(t("bad_field", field="skills"))
    for s in draft["sections"]:
        s.setdefault("title", "")
        if not isinstance(s.setdefault("items", []), list):
            raise ValueError(t("bad_field", field="sections"))
    return draft


def cid(cand: dict) -> str:
    """Candidate id: a short hash of kind, company, title and quote (independent of the list order)"""
    raw = "\x1f".join(str(cand.get(k) or "") for k in ("kind", "org", "title", "quote"))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


def period(text: str) -> tuple:
    """A period such as '2022.03 ~ 2024.06', '2022.3 - present' (Korean year and month characters work too) or '2019-2021'
    as (start, end). The end is None when it says present (the Korean words for present or employed count) or is empty
    as in '2022.03 ~'. With a single date it is (that date, that date), and when nothing can be read it is ("", "")"""
    t = text or ""
    # year and month. The month is 1 to 12 and must not be followed by another digit (so the '20' of '2019-2021' is not read
    # as a month)
    ym = [f"{y}.{int(m):02d}" for y, m in re.findall(r"((?:19|20)\d{2})\s*[.\-/년]\s*(0?[1-9]|1[0-2])(?!\d)", t)]
    if not ym:  # only a year is given
        ym = re.findall(r"(?:19|20)\d{2}", t)
    if not ym:
        return "", ""
    if re.search(r"현재|재직|present|now", t, re.I) or (len(ym) == 1 and re.search(r"[~\-–]\s*$", t.strip())):
        return ym[0], None  # until now
    return ym[0], (ym[1] if len(ym) > 1 else ym[0])


def org_key(org: str) -> str:
    """Key for grouping company names: drops the Korean company-form markers (parenthesized or spelled out, both meaning
    'Co., Ltd.'), parenthesized text (usually the English name) and whitespace. Same rule as ingest.org_key"""
    s = re.sub(r"\(주\)|주식회사|\([^)]*\)", "", org or "")
    return re.sub(r"\s+", "", s).lower()


def _role(draft: dict, cand: dict, c: str) -> dict:
    """The career entry for the candidate's company, created when missing. The same company is found by its name key, also
    for older drafts whose entries carry no stored key"""
    key = org_key(cand.get("org")) or "unknown"
    for r in draft["roles"]:
        if (r.get("key") or org_key(r.get("org"))) == key:
            return r
    # end: an empty string means unknown, null means still employed. A candidate alone cannot tell, so it stays an empty string
    r = {"key": key, "org": cand.get("org") or t("no_org"), "title": "", "dept": "", "place": "", "start": "", "end": "",
         "projects": [], "cand": c}
    draft["roles"].append(r)
    return r


def _project(draft: dict, pid) -> dict | None:
    """The project of a draft with this id: its own id, else the place id the drafts give a project without one
    (role key and position, as src/write_resume.py project_id writes it)."""
    pid = str(pid or "")
    for ri, r in enumerate(record.work_roles(draft), 1):  # numbered from 1, as the drafts number roles; the top-level projects last
        rk = re.sub(r"\s+", " ", re.sub(r"==|\*\*", "", str(r.get("key") or r.get("org") or f"role{ri}"))).strip().replace(" ", "_")  # its key, as cover.units_of makes it
        for pi, p in enumerate(r.get("projects") or [], 1):  # its projects
            if isinstance(p, dict) and str(p.get("id") or f"{rk}-{pi}") == pid:  # the one named
                return p
    return None


def project_setting(draft: dict, cand: dict) -> str | None:
    """Where a project fact's work was done: None for work at a job (it goes under that company, as before), else the kind
    of a top-level project (record.PROJECT_KINDS): a course or school's is study, a club's an activity, one's own personal,
    a client's freelance. A company the draft already lists always holds its own projects."""
    org = str(cand.get("org") or "").strip()  # where it was done, as the fact says
    key = org_key(org)  # the name's key
    if key and any((r.get("key") or org_key(r.get("org"))) == key for r in draft["roles"]):  # a company already listed
        return None
    if not org:  # no organisation: the person's own work
        return "personal"
    if any(isinstance(e, dict) and key and org_key(text_of(e.get("school"))) == key for e in draft.get("education") or []) or STUDY.search(org):  # a school's
        return "study"
    if CLUB.search(org):  # a club's or a society's
        return "activity"
    if FREELANCE.search(org):  # a client's, as a freelancer
        return "freelance"
    return None  # a company: a job held


def text_of(v) -> str:
    """A field written once or per language, as one line (its Korean, else its English)."""
    if isinstance(v, dict):  # {ko, en}
        v = v.get("ko") or v.get("en")
    return str(v or "")


def dated(cand: dict) -> str:
    """A list line that says where and when, as a resume lists a licence or an activity: '간호사 면허 (보건복지부, 2019.02)'.
    The title, else the statement; the organisation and the period only when the words do not hold them already."""
    words = " ".join(str(cand.get("title") or cand.get("statement") or "").split())  # what it is
    more = [x for x in (" ".join(str(cand.get(k) or "").split()) for k in ("org", "period")) if x and x not in words]  # where, when
    return words + (f" ({', '.join(more)})" if more and words else ", ".join(more) if more else "")


def link_of(text: str) -> list | None:
    """[name, shown text, address] for a link to the person's own page, by its shape: LinkedIn, GitHub, Behance, Dribbble
    and the like by name, any other site as the person's web page. None when the words hold no address."""
    m = URL.search(str(text or ""))  # the first address
    if not m:
        return None
    url = m.group(0).rstrip(".,;")  # without a sentence's stop
    full = url if re.match(r"https?://", url, re.I) else "https://" + url  # an address a reader can open
    shown = re.sub(r"^https?://(www\.)?", "", full, flags=re.I).rstrip("/")  # as printed
    name = next((n for host, n in LINK_NAMES if host in shown.lower()), t("web"))  # by its site
    return [name, shown, full]


def section_for(draft: dict, kind: str) -> dict:
    """The list a kind of fact goes to, made when missing. A certificate joins a licence list already there, and a licence
    turns a certificate list into one for both, so a person keeps one list of what they are qualified for."""
    def found(k):  # a list of this kind: by its kind, or by the title review gives it
        ko = SECTION.get(k, SECTION["other"])[0]
        return next((s for s in draft["sections"] if s.get("kind") == k or (not s.get("kind") and s.get("title") == ko)), None)
    if kind == "certificate" and found("licence"):  # licences and certificates in one list
        return found("licence")
    if kind == "licence" and not found("licence") and found("certificate"):  # a certificate list becomes the qualifications list
        sec = found("certificate")
        sec.update(title=SECTION["licence"][0], title_en=SECTION["licence"][1], kind="licence")
        return sec
    sec = found(kind)  # its own list
    if sec is None:  # the first of its kind
        ko, en = SECTION.get(kind, SECTION["other"])
        sec = {"title": ko, "title_en": en, "kind": kind if kind in SECTION else "other", "items": []}
        draft["sections"].append(sec)
    return sec


def accept(draft: dict, cand: dict, c: str = None) -> str:
    """Put one candidate into the draft. The same candidate is never added twice. Returns one result line (the reason, when
    some field could not be filled)"""
    c = cid(cand) if c is None else str(c)  # the id is always a string (so a numeric 0 is not read as missing)
    reject(draft, c)  # remove first, then add again (pressing twice still gives one)
    kind = cand.get("kind")
    start, end = period(cand.get("period", ""))
    if kind in ("role", "internship"):  # company and role: only the empty fields of the career entry are filled
        r = _role(draft, cand, c)
        filled = {}
        for f, v in (("title", cand.get("title", "")), ("start", start), ("end", end)):
            if v not in ("", None) or (f == "end" and v is None and start):  # only values that are present (null for still employed counts)
                if r.get(f) in ("", None) and not (f == "end" and r.get("end") is None and r.get("start")):
                    r[f] = v
                    filled[f] = v
        if kind == "internship" and not r.get("type"):  # an internship prints under its own heading and never counts as a career
            r["type"] = filled["type"] = "intern"
        r.setdefault("filled", {})[c] = filled  # fields this candidate filled and their values (on removal only the fields nobody changed are reset)
        desc = " ".join(str(cand.get("statement") or "").split())  # what the person did there, in the fact's words
        if desc and desc != " ".join(str(cand.get("title") or "").split()) and not any(p.get("summary") == desc for p in r["projects"]):  # words of its own
            r["projects"].insert(0, {"id": "c" + c, "title": "", "period": "", "summary": desc, "cand": c})  # the role's first item: what the work was
            return ""
        if not filled:
            return t("role_kept")
    elif kind == "project":  # project: a bullet under that company
        target = _project(draft, cand.get("project")) if cand.get("project") else None  # an answer about a project already there
        if target is not None:  # one more line of that project's ledger: the next draft may cite it, the canvas counts it as its evidence
            line = "- " + " ".join(str(cand.get("statement") or cand.get("title") or "").split())  # the person's words as a ledger bullet
            body = target.get("body_md")  # the ledger text, one for both languages or one per language
            if isinstance(body, dict):  # a ledger written per language: the fact holds for both
                target["body_md"] = {k: (str(v or "").rstrip() + "\n" + line).strip() for k, v in body.items()}
            else:  # one text
                target["body_md"] = (str(body or "").rstrip() + "\n" + line).strip()
            target.setdefault("cand_lines", {})[c] = line  # what this fact added, for reject() and the evidence map
            return ""
        if cand.get("project"):  # it names a project that is not there (gone, or an id of another edition): an answer never prints by itself
            return t("project_gone")
        where = project_setting(draft, cand)  # a course's, a club's or one's own work: never a job held
        if where:  # a top-level project, printed as Projects and never in the career table
            draft.setdefault("projects", []).append({"id": "c" + c, "title": cand.get("title", ""), "context": str(cand.get("org") or ""), "kind": where,
                                                     "period": cand.get("period", ""), "start": start, "end": end or "",
                                                     "summary": cand.get("statement", ""), "cand": c})
            return ""
        r = _role(draft, cand, c)
        p = {"id": "c" + c, "title": cand.get("title", ""), "period": cand.get("period", ""), "summary": cand.get("statement", ""), "cand": c}
        if isinstance(cand.get("evidence"), list) and cand["evidence"]:  # the entries an edited item rests on
            p["evidence"] = list(cand["evidence"])
        r["projects"].append(p)
    elif kind == "education":  # education: one row of the table
        draft["education"].append({"school": cand.get("org", ""), "major": cand.get("title", ""), "degree": "",
                                   "start": start, "end": end or "", "cand": c})
    elif kind == "skill":  # skills: split the candidate title at commas and add to the 'Skills' category (a person fixes the category)
        row = next((s for s in draft["skills"] if s.get("category") == "Skills"), None)
        if row is None:
            row = {"category": "Skills", "items": []}
            draft["skills"].append(row)
        for it in [x.strip() for x in (cand.get("title") or "").split(",") if x.strip()]:
            if it not in row["items"]:
                row["items"].append(it)
            owners = row.setdefault("cand_items", {}).setdefault(it, [])  # every candidate that added the same skill
            if c not in owners:
                owners.append(c)
    elif kind == "service":  # military or alternative service: the record the Korean edition prints
        sv = draft.get("service") if isinstance(draft.get("service"), dict) else None  # one record a person has
        if sv and not sv.get("cand"):  # the person's own record stays
            return ""
        draft["service"] = {"label": " ".join(str(cand.get("title") or cand.get("statement") or "").split()), "start": start, "end": end or "", "cand": c}
    elif kind == "link":  # the person's own page: one more line of the header's links
        got = link_of(" ".join(str(cand.get(k) or "") for k in ("statement", "title", "quote")))  # by its shape
        if not got:  # no address in its words
            return ""
        person = draft.setdefault("person", {})
        links = person.setdefault("links", [])
        if not any(isinstance(x, list) and len(x) > 2 and x[2] == got[2] for x in links):  # once
            links.append(got)
            person.setdefault("cand_links", {})[c] = got[2]  # what this fact added (on removal only that one goes)
    else:  # papers, patents, awards, certificates, licences, languages, activities, training, other: list sections
        sec = section_for(draft, kind)  # its list, by kind
        text = dated(cand) if kind in DATED else cand.get("statement") or cand.get("title", "")  # a licence or an activity says where and when
        sec["items"].append(text)
        sec.setdefault("cand_text", {})[c] = text  # the text this candidate added (on removal only that one text is deleted)
    return ""


def reject(draft: dict, c: str) -> None:
    """Take what came from one candidate out of the draft. Fields a person edited and items a person added stay"""
    c = str(c)
    keep_roles = []
    for r in draft["roles"]:
        r["projects"] = [p for p in r.get("projects", []) if p.get("cand") != c]
        for p in r["projects"]:  # a line an answer added to a project's ledger
            line = (p.get("cand_lines") or {}).pop(c, None)  # what it added
            if line is not None:  # its line goes, the rest of the ledger stays
                body = p.get("body_md")
                drop = lambda text: "\n".join(x for x in str(text or "").split("\n") if x != line).strip()  # noqa: E731  that line only
                p["body_md"] = {k: drop(v) for k, v in body.items()} if isinstance(body, dict) else drop(body)
        filled = r.get("filled", {}).pop(c, None)
        if filled:  # of the fields this candidate filled, reset only those a person did not change
            for f, v in filled.items():
                if r.get(f) == v:
                    r[f] = ""
        # a company entry made for this candidate is deleted when it has no projects, no other candidates and no field filled by a person
        human = any(r.get(f) for f in ("title", "dept", "place", "start")) or r.get("end") is None
        if r.get("cand") == c and not r["projects"] and not r.get("filled") and not human:
            continue
        keep_roles.append(r)
    draft["roles"] = keep_roles
    if isinstance(draft.get("projects"), list):  # the work outside employment this fact added
        draft["projects"] = [p for p in draft["projects"] if p.get("cand") != c]
        for p in draft["projects"]:  # a line an answer added to one of their ledgers
            line = (p.get("cand_lines") or {}).pop(c, None)
            if line is not None:
                p["body_md"] = "\n".join(x for x in str(p.get("body_md") or "").split("\n") if x != line).strip()
    if isinstance(draft.get("service"), dict) and draft["service"].get("cand") == c:  # the service record this fact made
        draft.pop("service")
    person = draft.get("person") if isinstance(draft.get("person"), dict) else {}
    url = (person.get("cand_links") or {}).pop(c, None)  # the link this fact added
    if url is not None:
        person["links"] = [x for x in person.get("links") or [] if not (isinstance(x, list) and len(x) > 2 and x[2] == url)]
    draft["education"] = [e for e in draft["education"] if e.get("cand") != c]
    for s in draft["skills"]:
        before = len(s.get("items", []))
        for it, owners in list(s.get("cand_items", {}).items()):
            if c in owners:
                owners.remove(c)
                if not owners:  # nobody else added that skill, so remove it
                    s["items"] = [x for x in s["items"] if x != it]
                    del s["cand_items"][it]
        s["_emptied"] = before > 0 and not s["items"]  # only categories emptied right now are deleted (empty categories a person created stay)
    draft["skills"] = [s for s in draft["skills"] if not s.pop("_emptied")]
    for s in draft["sections"]:
        text = s.get("cand_text", {}).pop(c, None)
        if text is not None and text in s["items"]:
            s["items"].remove(text)  # only that text
            s["_emptied"] = not s["items"]
    draft["sections"] = [s for s in draft["sections"] if not s.pop("_emptied", False)]


def merge_roles(draft: dict) -> None:
    """When a person edits a company name to match another entry, merge the two entries (the way to move a project that was
    created under a customer name back to its real company). The later entry's projects are appended to the earlier one, and
    only the earlier entry's empty fields are filled from the later one"""
    out, seen = [], {}
    for r in draft["roles"]:
        k = org_key(r.get("org", ""))
        if k and k in seen:  # the same company is already there
            a = seen[k]
            a["projects"] += r.get("projects", [])
            for f in ("title", "dept", "place", "start"):
                a[f] = a.get(f) or r.get(f, "")
            if a.get("end") == "" and r.get("end", "") != "":  # if the end is unknown, take the known one (including null for still employed)
                a["end"] = r["end"]
            a.setdefault("filled", {}).update(r.get("filled", {}))
            continue
        r["key"] = k or r.get("key")
        seen[k] = r
        out.append(r)
    draft["roles"] = out


def problems(draft: dict) -> list:
    """Blanks that block building the resume (the wording is shown to the person as it is)"""
    out = []
    if draft.get("schema") != SCHEMA:
        out.append(t("bad_profile"))
    p = draft.get("person") or {}
    if not p.get("name"):
        out.append(t("need_name"))
    if not p.get("email"):
        out.append(t("need_email"))
    if not record.has_record(draft):  # a role, a school, a project or an activity
        out.append(t("need_record"))
    return out
