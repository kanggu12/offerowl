# -*- coding: utf-8 -*-
"""사실 후보를 프로필 초안에 합치고 빼는 규칙. 확인 화면(src/ui/server.py)이 부르고 시험(tests/)도 부른다.

후보(src/ingest.py 의 kept)를 사람이 받아들이면 그 종류에 맞는 프로필 칸(docs/profile.schema.md 의 일반 경로 칸)으로 옮긴다.
옮긴 것마다 후보 id(cid, 내용에서 만든 해시)를 적어 두어 되돌리면 그 후보가 넣은 것만 빠진다. 사람이 고친 칸과 항목은 남긴다.
후보 id 는 후보 목록 순서가 아니라 내용에서 나온다. 추출을 다시 돌려 순서가 바뀌어도 넣은 표시와 빼기가 엉뚱한 후보를 가리키지 않는다
(번호로 묶었을 때 다시 뽑은 뒤 '빼기' 가 다른 항목을 지웠다).
"""
import hashlib  # 후보 id
import re  # 기간 읽기, 회사 이름 묶기

SCHEMA = "resume-profile/0.1"  # 프로필 스키마
# 목록 절로 가는 종류와 절 이름(국문, 영문)
SECTION = {"paper": ("논문", "Publications"), "patent": ("특허", "Patents"), "award": ("수상", "Awards"),
           "certificate": ("자격증", "Certificates"), "other": ("기타", "Other")}
ROLE_FIELDS = ("title", "start", "end")  # 직무 후보가 채우는 칸


def empty() -> dict:
    """빈 초안"""
    return {"schema": SCHEMA, "person": {"name": "", "email": ""}, "summary": {"headline": "", "intro": {"ko": "", "en": ""}},
            "roles": [], "education": [], "skills": [], "sections": []}


def normalize(draft) -> dict:
    """사람이 고쳐 보낸 초안의 꼴을 맞춘다. 빠진 칸은 채우고 형이 틀린 칸은 거부한다(ValueError).
    꼴이 틀린 초안을 저장하면 그 뒤의 넣기와 빼기가 모두 막혔다"""
    if not isinstance(draft, dict) or draft.get("schema") != SCHEMA:
        raise ValueError("프로필 꼴이 다르다")
    base = empty()
    for k, v in base.items():  # 빠진 최상위 칸
        draft.setdefault(k, v)
    for k in ("person", "summary"):
        if not isinstance(draft[k], dict):
            raise ValueError(f"{k} 꼴이 다르다")
    draft["summary"].setdefault("intro", {"ko": "", "en": ""})
    for k in ("roles", "education", "skills", "sections"):
        if not isinstance(draft[k], list) or not all(isinstance(x, dict) for x in draft[k]):
            raise ValueError(f"{k} 꼴이 다르다")
    for r in draft["roles"]:
        r.setdefault("projects", [])
        if not isinstance(r["projects"], list) or not all(isinstance(p, dict) for p in r["projects"]):
            raise ValueError("과제 꼴이 다르다")
        for f in ("org", "title", "dept", "place", "start"):
            r.setdefault(f, "")
        r.setdefault("end", "")
    for s in draft["skills"]:
        s.setdefault("category", "")
        if not isinstance(s.setdefault("items", []), list):
            raise ValueError("기술 꼴이 다르다")
    for s in draft["sections"]:
        s.setdefault("title", "")
        if not isinstance(s.setdefault("items", []), list):
            raise ValueError("절 꼴이 다르다")
    return draft


def cid(cand: dict) -> str:
    """후보 id: 종류, 회사, 제목, 인용에서 만든 짧은 해시(목록 순서와 무관)"""
    raw = "\x1f".join(str(cand.get(k) or "") for k in ("kind", "org", "title", "quote"))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


def period(text: str) -> tuple:
    """'2022.03 ~ 2024.06', '2022년 3월 - 현재', '2019-2021' 같은 기간을 (시작, 끝). 끝이 '현재' 이거나 '2022.03 ~' 처럼 비었으면 None,
    날짜가 하나뿐이면 (그 날짜, 그 날짜), 못 읽으면 ("", "")"""
    t = text or ""
    # 연월. 월은 1~12 이고 뒤에 숫자가 이어지지 않아야 한다('2019-2021' 의 '20' 을 월로 읽지 않게)
    ym = [f"{y}.{int(m):02d}" for y, m in re.findall(r"((?:19|20)\d{2})\s*[.\-/년]\s*(0?[1-9]|1[0-2])(?!\d)", t)]
    if not ym:  # 연도만 있는 꼴
        ym = re.findall(r"(?:19|20)\d{2}", t)
    if not ym:
        return "", ""
    if re.search(r"현재|재직|present|now", t, re.I) or (len(ym) == 1 and re.search(r"[~\-–]\s*$", t.strip())):
        return ym[0], None  # 지금까지
    return ym[0], (ym[1] if len(ym) > 1 else ym[0])


def org_key(org: str) -> str:
    """회사 이름 묶기: '(주)', '주식회사', 괄호 안 영문, 공백을 뺀다(ingest.org_key 와 같은 규칙)"""
    s = re.sub(r"\(주\)|주식회사|\([^)]*\)", "", org or "")
    return re.sub(r"\s+", "", s).lower()


def _role(draft: dict, cand: dict, c: str) -> dict:
    """후보의 회사에 맞는 경력 항목. 없으면 만든다(같은 회사는 이름을 묶어 찾는다. 후보에 org_key 가 없던 옛 파일도)"""
    key = org_key(cand.get("org")) or "unknown"
    for r in draft["roles"]:
        if (r.get("key") or org_key(r.get("org"))) == key:
            return r
    # 끝(end)은 빈 글이면 '모름', null 이면 '재직 중'이다. 후보만으로는 재직 중인지 알 수 없어 빈 글로 둔다
    r = {"key": key, "org": cand.get("org") or "소속 미정", "title": "", "dept": "", "place": "", "start": "", "end": "",
         "projects": [], "cand": c}
    draft["roles"].append(r)
    return r


def accept(draft: dict, cand: dict, c: str = None) -> str:
    """후보 하나를 초안에 넣는다. 같은 후보를 두 번 넣지 않는다. 결과 한 줄(넣지 못한 칸이 있으면 그 사연)을 돌려준다"""
    c = cid(cand) if c is None else str(c)  # id 는 늘 글(숫자 0 을 '없음' 으로 읽지 않게)
    reject(draft, c)  # 먼저 빼고 다시 넣는다(두 번 눌러도 하나)
    kind = cand.get("kind")
    start, end = period(cand.get("period", ""))
    if kind == "role":  # 회사와 직무: 경력 항목의 빈 칸만 채운다
        r = _role(draft, cand, c)
        filled = {}
        for f, v in (("title", cand.get("title", "")), ("start", start), ("end", end)):
            if v not in ("", None) or (f == "end" and v is None and start):  # 값이 있는 것만(재직 중 null 포함)
                if r.get(f) in ("", None) and not (f == "end" and r.get("end") is None and r.get("start")):
                    r[f] = v
                    filled[f] = v
        r.setdefault("filled", {})[c] = filled  # 이 후보가 채운 칸과 값(빼면 사람이 안 바꾼 칸만 되돌린다)
        if not filled:
            return "이미 직무와 기간이 있어 바꾸지 않았다. 다르면 초안에서 고친다"
    elif kind == "project":  # 과제: 그 회사 아래 불릿
        r = _role(draft, cand, c)
        r["projects"].append({"id": "c" + c, "title": cand.get("title", ""), "period": cand.get("period", ""),
                              "summary": cand.get("statement", ""), "cand": c})
    elif kind == "education":  # 학력 표 한 줄
        draft["education"].append({"school": cand.get("org", ""), "major": cand.get("title", ""), "degree": "",
                                   "start": start, "end": end or "", "cand": c})
    elif kind == "skill":  # 보유기술: 후보 제목을 쉼표로 나눠 'Skills' 분류에 더한다(분류는 사람이 고친다)
        row = next((s for s in draft["skills"] if s.get("category") == "Skills"), None)
        if row is None:
            row = {"category": "Skills", "items": []}
            draft["skills"].append(row)
        for it in [x.strip() for x in (cand.get("title") or "").split(",") if x.strip()]:
            if it not in row["items"]:
                row["items"].append(it)
            owners = row.setdefault("cand_items", {}).setdefault(it, [])  # 같은 기술을 넣은 후보 모두
            if c not in owners:
                owners.append(c)
    else:  # 논문, 특허, 수상, 자격증, 기타: 목록 절
        ko, en = SECTION.get(kind, SECTION["other"])
        sec = next((s for s in draft["sections"] if s.get("title") == ko), None)
        if sec is None:
            sec = {"title": ko, "title_en": en, "items": []}
            draft["sections"].append(sec)
        text = cand.get("statement") or cand.get("title", "")
        sec["items"].append(text)
        sec.setdefault("cand_text", {})[c] = text  # 이 후보가 넣은 글(빼면 그 글 하나만 지운다)
    return ""


def reject(draft: dict, c: str) -> None:
    """후보 하나에서 온 것을 초안에서 뺀다. 사람이 고친 칸과 사람이 넣은 항목은 그대로 둔다"""
    c = str(c)
    keep_roles = []
    for r in draft["roles"]:
        r["projects"] = [p for p in r.get("projects", []) if p.get("cand") != c]
        filled = r.get("filled", {}).pop(c, None)
        if filled:  # 이 후보가 채운 칸 가운데 사람이 바꾸지 않은 칸만 되돌린다
            for f, v in filled.items():
                if r.get(f) == v:
                    r[f] = ""
        # 이 후보로 만든 회사 항목은, 과제도 남은 후보도 없고 사람이 채운 칸도 없으면 지운다
        human = any(r.get(f) for f in ("title", "dept", "place", "start")) or r.get("end") is None
        if r.get("cand") == c and not r["projects"] and not r.get("filled") and not human:
            continue
        keep_roles.append(r)
    draft["roles"] = keep_roles
    draft["education"] = [e for e in draft["education"] if e.get("cand") != c]
    for s in draft["skills"]:
        before = len(s.get("items", []))
        for it, owners in list(s.get("cand_items", {}).items()):
            if c in owners:
                owners.remove(c)
                if not owners:  # 그 기술을 넣은 후보가 더 없으면 지운다
                    s["items"] = [x for x in s["items"] if x != it]
                    del s["cand_items"][it]
        s["_emptied"] = before > 0 and not s["items"]  # 이번에 비게 된 분류만 지운다(사람이 만든 빈 분류는 남긴다)
    draft["skills"] = [s for s in draft["skills"] if not s.pop("_emptied")]
    for s in draft["sections"]:
        text = s.get("cand_text", {}).pop(c, None)
        if text is not None and text in s["items"]:
            s["items"].remove(text)  # 그 글 하나만
            s["_emptied"] = not s["items"]
    draft["sections"] = [s for s in draft["sections"] if not s.pop("_emptied", False)]


def merge_roles(draft: dict) -> None:
    """사람이 회사 이름을 다른 항목과 같게 고치면 두 항목을 합친다(고객사 이름으로 따로 생긴 과제를 원래 회사로 옮기는 길).
    앞 항목에 뒤 항목의 과제를 붙이고, 앞 항목의 빈 칸만 뒤 항목 값으로 채운다"""
    out, seen = [], {}
    for r in draft["roles"]:
        k = org_key(r.get("org", ""))
        if k and k in seen:  # 같은 회사가 이미 있다
            a = seen[k]
            a["projects"] += r.get("projects", [])
            for f in ("title", "dept", "place", "start"):
                a[f] = a.get(f) or r.get(f, "")
            if a.get("end") == "" and r.get("end", "") != "":  # 끝을 모르면 아는 쪽(재직 중 null 포함)
                a["end"] = r["end"]
            a.setdefault("filled", {}).update(r.get("filled", {}))
            continue
        r["key"] = k or r.get("key")
        seen[k] = r
        out.append(r)
    draft["roles"] = out


def problems(draft: dict) -> list:
    """이력서를 만들기 전에 막는 빈칸(사용자에게 그대로 보이는 말)"""
    out = []
    if draft.get("schema") != SCHEMA:
        out.append("프로필 꼴이 다르다")
    p = draft.get("person") or {}
    if not p.get("name"):
        out.append("이름을 채워 주세요")
    if not p.get("email"):
        out.append("이메일을 채워 주세요")
    if not draft.get("roles"):
        out.append("경력을 하나 넣어 주세요")
    return out
