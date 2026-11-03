#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI drafts: every resume part, posting fit, translation and portfolio figures.

  python3 src/draft.py write <profile.json> [--job posting.md] [--style pack] [--langs ko,en] [--parts ...]
        every part the resume prints (headline, introduction, cards, selected projects, competencies, items, about,
        motivation) in Korean and English, each sentence with its evidence ids -> <profile>.draft.json (src/write_resume.py)
  python3 src/draft.py check <profile.draft.json> [--style pack]
        hold every drafted sentence against its evidence again (facts, claim strength, style, text without evidence)

The notes below describe the older tasks (jd, translate, figures), which are unchanged.

LLM 제안 단계: 문장 쓰기, JD 분석, 번역, 포트폴리오 그림 제안.

일반 경로(다른 사람의 프로필)에만 쓴다. 내 문장 표(items_latest_*.js)와 기본 판은 읽지도 쓰지도 않는다.
- 입력 프로필은 덮지 않는다. 제안을 적용한 새 프로필(<이름>.<작업>.json)과 제안 기록(output/_draft/<이름>.<작업>.json)을 낸다
- 모든 제안은 src/factcheck.py 규칙으로 거른다: 근거에 없는 숫자(단위 포함)와 숫자 낱말, 영문 낱말(도구, 제품 이름), 회사·기관 이름,
  문체 묶음의 금지 글자와 꼴, 길이, 노란 강조. 걸린 제안은 버리고 사연을 기록에 남긴다(지어낸 사실이 들어가지 않게)
- 근거는 프로필의 글과, 추출 후보 가운데 원문에 그대로 있는 인용(quote)만 쓴다. 확인 화면에서 뺀 후보는 쓰지 않는다
- 작업마다 따로 묻는다(한 프롬프트에 형식을 여럿 넣으면 나머지 읽기가 나빠졌다, 2026-10 추출 실험)
- LLM 이 중간에 멈추면(한도, 시간 초과) 그때까지의 제안과 기록은 남긴다

  python3 src/draft.py write <프로필.json> [--cands output/_ingest/candidates.json] [--style 이름]   과제 요약, 머리 문장, 소개 초안
  python3 src/draft.py jd <프로필.json> <JD.txt>                                                     앞 층 기술 분류, 뒤로 보낼 역량, 과제 순서
  python3 src/draft.py translate <프로필.json>                                                       영문 프로필(<이름>.en.json)
  python3 src/draft.py figures <프로필.json> [--cands ...]                                           과제마다 포트폴리오 그림 데이터
LLM 은 RESUME_LLM(claude-code, codex, openai-compat)로 고른다(src/llm.py). 호스트에서 돈다.
"""
import copy  # 프로필 사본
import json  # 입출력
import pathlib  # 경로
import re  # 규칙
import sys  # 인자

import factcheck as F  # 사실 대조 규칙 한 곳
import llm  # LLM 연결부

ROOT = pathlib.Path(__file__).resolve().parent.parent  # 저장소 뿌리
OUT = ROOT / "output" / "_draft"  # 제안 기록
REVIEW = ROOT / "output" / "_profile" / "review.json"  # 확인 화면의 넣음, 뺌 상태(src/ui/server.py)


class Stopped(Exception):
    """LLM 이 중간에 멈췄다. 그때까지의 결과를 들고 나온다"""

    def __init__(self, why, result, log):
        super().__init__(why)
        self.result, self.log = result, log


# ───────── 규칙 ─────────

def style_pack(name: str = "default") -> dict:
    """문체 묶음(src/style/<이름>.json). 없는 이름이면 멈춘다(오타로 금지 글자 검사가 조용히 꺼지지 않게)"""
    f = ROOT / "src" / "style" / f"{name}.json"
    if not f.exists():
        raise SystemExit(f"문체 묶음이 없다: src/style/{name}.json")
    return json.loads(f.read_text(encoding="utf-8"))


def style_issues(text: str, style: dict) -> list:
    """문체 묶음의 금지 글자와 금지 꼴"""
    bad = [f"금지 글자 '{c}'" for c in style.get("banned_chars", "") if c in text]
    for pat, why in style.get("banned_patterns", []):
        if re.search(pat, text):
            bad.append(why)
    return bad


def check_text(text, evidence: str, *, style: dict, max_len: int, highlight: tuple = (0, 1), lang: str = "ko") -> list:
    """제안 글 하나의 문제 목록(비면 통과)"""
    if not isinstance(text, str) or not text.strip():
        return ["빈 글이거나 글이 아니다"]
    bad = [f"길이 {len(text)} > {max_len}"] if len(text) > max_len else []
    bad += F.unsupported(text.replace("==", ""), evidence)
    bad += F.highlight_ok(text, lang, highlight)
    return bad + style_issues(text, style)


# ───────── 근거 ─────────

def load_cands(path: str | None) -> list:
    """추출 후보(src/ingest.py 의 kept). 확인 화면에서 뺀 후보는 뺀다. 없으면 빈 목록"""
    if not path:
        return []
    kept = json.loads(pathlib.Path(path).read_text(encoding="utf-8")).get("kept", [])
    if REVIEW.exists():
        import review  # 후보 id 규칙(확인 화면과 같은 해시)
        st = json.loads(REVIEW.read_text(encoding="utf-8"))
        kept = [c for c in kept if st.get(review.cid(c)) != "rejected"]
    return kept


def org_key(org: str) -> str:
    """회사 이름 묶기(review.org_key 와 같은 규칙)"""
    s = re.sub(r"\(주\)|주식회사|\([^)]*\)", "", org or "")
    return re.sub(r"\s+", "", s).lower()


def as_list(v) -> list:
    """None 이나 글 하나를 목록으로"""
    return [] if v is None else (v if isinstance(v, list) else [v])


def project_evidence(role: dict, proj: dict, cands: list) -> str:
    """과제 하나의 근거 글: 과제의 제목, 기간, 요약, 불릿, 메모(notes)와 같은 회사 후보의 원문 인용(원문에 그대로 있는 것만)"""
    parts = [proj.get("title", ""), proj.get("period", ""), proj.get("summary", ""), " ".join(map(str, as_list(proj.get("points")))),
             proj.get("notes", ""), role.get("org", ""), role.get("title", "")]
    k = org_key(role.get("org", ""))
    parts += [c.get("quote", "") for c in cands if org_key(c.get("org", "")) == k]
    return "\n".join(str(p) for p in parts if p)


def profile_evidence(prof: dict, cands: list) -> str:
    """프로필 전체의 근거 글(머리 문장, 소개용)"""
    parts = []
    for r in as_list(prof.get("roles")):
        parts.append(f"{r.get('org', '')} {r.get('title', '')} {r.get('start', '')} {r.get('end') or ''}")
        for p in as_list(r.get("projects")):
            parts.append(project_evidence(r, p, []))
    parts += [f"{s.get('category', '')}: {', '.join(map(str, as_list(s.get('items'))))}" for s in as_list(prof.get("skills")) if isinstance(s, dict)]
    parts += [c.get("quote", "") for c in cands]
    return "\n".join(parts)


def pick(v, lang="ko"):
    """{ko, en} 꼴이면 그 언어 것(없으면 ko), 아니면 그대로"""
    return (v.get(lang) or v.get("ko")) if isinstance(v, dict) and ("ko" in v or "en" in v) else v


# ───────── 작업 ─────────

def obj_schema(**props) -> dict:
    """엄격 모드 JSON Schema(모든 칸 required, additionalProperties false). 출력 스키마를 받는 백엔드(codex)에만 간다"""
    return {"type": "object", "additionalProperties": False, "required": list(props), "properties": props}


STR, STRS = {"type": "string"}, {"type": "array", "items": {"type": "string"}}

SYSTEM = ("You help write a resume from facts the person gave. Use only facts in the evidence. Never add numbers, tools, products, "
          "clients or results that are not in the evidence. Return only JSON.")


def ask(task, prompt, required, schema, result, log):
    """LLM 한 번. 형식이 끝내 틀리면 None(기록에 남김), LLM 이 멈추면 Stopped 로 그때까지의 결과를 들고 나간다"""
    try:
        return llm.run(task, prompt, system=SYSTEM, want_json=True, required=required, schema=schema)
    except llm.LLMUnavailable as e:
        raise Stopped(str(e), result, log)
    except ValueError as e:
        log.append({"where": task, "kept": False, "why": [f"응답 형식: {e}"]})
        return None


def task_write(prof: dict, cands: list, style: dict, lang: str = "ko") -> tuple:
    """Every resume part from the evidence, through src/write_resume.py (the drafting step that replaced the per-project
    summaries below). Returns (new profile, the record's texts). The command line reaches write_resume.main() directly."""
    import write_resume as W  # imported here: write_resume imports cover.py, which imports this module
    try:
        new, rec = W.draft(prof, style=W.load_style(style.get("_name") if isinstance(style, dict) else None))  # the named pack, else the default
    except W.Stopped as e:  # the model never answered: the caller sees the same exception as before
        raise Stopped(str(e), copy.deepcopy(prof), [])
    return new, rec["texts"]  # the new profile and every drafted text with its checks


def task_write_v1(prof: dict, cands: list, style: dict, lang: str = "ko") -> tuple:
    """(Older, kept for reference) 과제 요약(한두 문장, 결과 한 구절에 ==강조==)과 머리 문장, 소개 초안. (새 프로필, 기록)"""
    new, log = copy.deepcopy(prof), []
    for ri, r in enumerate(as_list(new.get("roles"))):
        for pi, p in enumerate(as_list(r.get("projects"))):
            ev = project_evidence(r, p, cands)
            prompt = (f"Evidence about one project at {r.get('org', '')}:\n<<<\n{ev}\n>>>\n\n"
                      "Write the resume line for this project in Korean: one or two sentences, under 150 characters, plain past tense "
                      "('~했다' style), what was done and what changed. Wrap exactly one short result phrase (4 to 30 Korean characters) "
                      "in ==double equals==. Use only facts from the evidence.\n"
                      'Return JSON: {"summary": "..."}')
            out = ask("draft-write", prompt, ("summary",), obj_schema(summary=STR), new, log)
            if out is None:
                continue
            text = out.get("summary")
            why = check_text(text, ev, style=style, max_len=160, highlight=(1, 1))
            log.append({"where": f"roles[{ri}].projects[{pi}]", "title": p.get("title"), "before": p.get("summary", ""),
                        "proposal": text, "kept": not why, "why": why})
            if not why:
                p["summary"] = text.strip()
    ev_all = profile_evidence(prof, cands)
    prompt = (f"Evidence about one person's career:\n<<<\n{ev_all}\n>>>\n\n"
              "Write in Korean: (1) headline: one line under 40 characters naming what they build and run; "
              "(2) intro: two or three sentences under 220 characters. No ==marks==. Use only facts from the evidence.\n"
              'Return JSON: {"headline": "...", "intro": "..."}')
    out = ask("draft-summary", prompt, ("headline", "intro"), obj_schema(headline=STR, intro=STR), new, log)
    if out is not None:
        for key, limit in (("headline", 45), ("intro", 240)):
            text = out.get(key)
            why = check_text(text, ev_all, style=style, max_len=limit, highlight=(0, 0))
            log.append({"where": f"summary.{key}", "proposal": text, "kept": not why, "why": why})
            if not why:
                if not isinstance(new.get("summary"), dict):
                    new["summary"] = {}
                summ = new["summary"]
                if key == "intro":
                    if not isinstance(summ.get("intro"), dict):
                        summ["intro"] = {"ko": summ["intro"]} if isinstance(summ.get("intro"), str) else {}
                    summ["intro"]["ko"] = text.strip()
                else:
                    summ[key] = text.strip()
    return new, log


def task_jd(prof: dict, jd: str) -> tuple:
    """JD 에 맞춘 앞 층 기술 분류(skillsFocus), 뒤로 보낼 역량(competencyWeak), 과제 순서(projectOrder). 프로필에 있는 이름만 받는다. (설정 제안, 기록)"""
    cats = [s.get("category") for s in as_list(prof.get("skills")) if isinstance(s, dict) and s.get("category")]
    comps = [c[0] for c in as_list(pick(prof.get("competencies"))) if isinstance(c, (list, tuple)) and c]
    projs = [p["id"] for r in as_list(prof.get("roles")) for p in as_list(r.get("projects")) if p.get("id")]
    plist = "\n".join(f"- {p['id']}: {p.get('title', '')}" for r in as_list(prof.get("roles")) for p in as_list(r.get("projects")) if p.get("id"))
    prompt = (f"Job description:\n<<<\n{jd[:8000]}\n>>>\n\nSkill categories: {json.dumps(cats, ensure_ascii=False)}\n"
              f"Competencies: {json.dumps(comps, ensure_ascii=False)}\nProjects:\n{plist}\n\n"
              "Pick what this job needs. skillsFocus: categories the job asks for, most important first. competencyWeak: competencies the "
              "job does not ask for. projectOrder: project ids, most relevant first. Use only the names and ids listed above.\n"
              'Return JSON: {"skillsFocus": [...], "competencyWeak": [...], "projectOrder": [...]}')
    log, cfg = [], {}
    out = ask("draft-jd", prompt, ("skillsFocus", "competencyWeak", "projectOrder"),
              obj_schema(skillsFocus=STRS, competencyWeak=STRS, projectOrder=STRS), cfg, log)
    if out is None:
        return cfg, log
    for key, allowed in (("skillsFocus", cats), ("competencyWeak", comps), ("projectOrder", projs)):
        got = [x for x in as_list(out.get(key)) if isinstance(x, str)]
        unknown = [x for x in got if x not in allowed]
        good = list(dict.fromkeys(x for x in got if x in allowed))  # 겹침 없이, 순서 유지
        # 빈 목록(뒤로 보낼 역량이 없다)은 버림이 아니다. 없는 이름이 섞였을 때만 걸린 것으로 센다
        log.append({"where": key, "proposal": got, "kept": good if good else not unknown, "why": [f"없는 이름: {', '.join(unknown)}"] if unknown else []})
        if good:
            cfg[key] = good
    if comps and set(cfg.get("competencyWeak", [])) == set(comps):  # 다 약하면 층이 없다
        log.append({"where": "competencyWeak", "kept": False, "why": ["모든 역량을 뒤로 보내 버림"]})
        cfg.pop("competencyWeak")
    return cfg, log


def _strings(prof: dict) -> list:
    """번역할 글 칸: (경로, 국문 글, 이름 칸인가). 이름 칸(회사, 학교, 근무지, 부서, 직함, 제목)은 소리 나는 대로 옮겨도 되고,
    문장 칸은 새 고유명사를 받지 않는다. 언어별 꼴({ko, en})은 ko 글을 en 경로로 옮기고, 소개는 intro.en 에 쓴다(국문은 그대로)"""
    out = []

    def add(path, text, name=False):
        if isinstance(text, str) and text.strip():
            out.append((path, text, name))

    P = prof.get("person") or {}
    add(("person", "tagline"), P.get("tagline"), True)
    S = prof.get("summary") or {}
    add(("summary", "headline"), S.get("headline"))
    intro = S.get("intro")
    add(("summary", "intro", "en"), intro.get("ko") if isinstance(intro, dict) else intro)
    for ri, r in enumerate(as_list(prof.get("roles"))):
        for k in ("org", "title", "dept", "place"):
            add(("roles", ri, k), r.get(k), True)
        for pi, p in enumerate(as_list(r.get("projects"))):
            add(("roles", ri, "projects", pi, "title"), p.get("title"), True)
            add(("roles", ri, "projects", pi, "summary"), p.get("summary"))
            for qi, q in enumerate(as_list(p.get("points"))):
                add(("roles", ri, "projects", pi, "points", qi), q)
            fig = p.get("figure")
            if isinstance(fig, dict):  # 그림 글(설명, 단계, 행)
                add(("roles", ri, "projects", pi, "figure", "caption"), fig.get("caption"), True)  # 그림 설명은 제목 꼴(대문자 낱말이 흔하다)
                key = "steps" if isinstance(fig.get("steps"), list) else "rows"
                for si, st in enumerate(as_list(fig.get(key))):
                    for j, v in enumerate(st if isinstance(st, list) else []):
                        add(("roles", ri, "projects", pi, "figure", key, si, j), v, j == 0)
    for ei, e in enumerate(as_list(prof.get("education"))):
        for k in ("school", "major", "degree"):
            add(("education", ei, k), e.get(k), True)
    for si, s in enumerate(as_list(prof.get("sections"))):
        add(("sections", si, "title"), s.get("title"), True)
        for ii, it in enumerate(as_list(s.get("items"))):
            add(("sections", si, "items", ii), it, True)  # 자격증, 수상, 논문 같은 이름(정보처리기사 -> Information Processing Engineer)
    for key in ("competencies", "about", "motivation"):  # 언어별 꼴이 될 수 있는 칸
        v = prof.get(key)
        src, dst = (v.get("ko"), (key, "en")) if isinstance(v, dict) else (v, (key,))
        if key == "motivation":
            if isinstance(src, list):
                for bi, b in enumerate(src):
                    add(dst + (bi,), b)
            else:
                add(dst, src)
            continue
        for ci, c in enumerate(as_list(src)):
            if not isinstance(c, (list, tuple)):
                continue
            if c:
                add(dst + (ci, 0), c[0], True)
            if len(c) > 1:
                if isinstance(c[1], str):
                    add(dst + (ci, 1), c[1])
                else:
                    for bi, b in enumerate(as_list(c[1])):
                        add(dst + (ci, 1, bi), b)
    for key in ("cards", "highlights", "layers"):
        v = S.get(key)
        src, dst = (v.get("ko"), ("summary", key, "en")) if isinstance(v, dict) else (v, ("summary", key))
        for ci, c in enumerate(as_list(src)):
            if key == "highlights" and isinstance(c, dict):
                add(dst + (ci, "title"), c.get("title"), True)
                add(dst + (ci, "where"), c.get("where"), True)
                for ri, row in enumerate(as_list(c.get("rows"))):
                    for j, val in enumerate(row if isinstance(row, list) else []):
                        add(dst + (ci, "rows", ri, j), val, j == 0)
            elif isinstance(c, (list, tuple)):
                for j, val in enumerate(c):
                    add(dst + (ci, j), val, j == 0)
    return out


def _set(prof, path, value):
    """경로에 값을 넣는다. 언어별 꼴의 en 쪽이 아직 없으면 ko 를 본떠 만든다. 소개가 글 하나면 {ko: 글} 로 바꾼 뒤 en 을 더한다"""
    if path[:3] == ("summary", "intro", "en") and not isinstance((prof.get("summary") or {}).get("intro"), dict):
        prof.setdefault("summary", {})["intro"] = {"ko": prof["summary"].get("intro")}
    obj = prof
    for i, k in enumerate(path[:-1]):
        if k == "en" and isinstance(obj, dict) and "en" not in obj:
            obj["en"] = copy.deepcopy(obj.get("ko"))
        obj = obj[k]
    obj[path[-1]] = value


def _english_issues(ko: str, en: str, name: bool, allowed: set, style: dict) -> list:
    """번역 하나의 문제: 숫자, 숫자 낱말, 원문 영문 낱말 유지, 강조 개수, 금지 글자. 문장 칸은 새 고유명사(문장 첫 낱말이 아닌 대문자 낱말)를 받지 않는다"""
    why = []
    kn, en_n = {v for v, _ in F.number_tokens(ko)}, {v for v, _ in F.number_tokens(en)}
    if kn - en_n:
        why.append("빠진 숫자")
    if en_n - kn:
        why.append("새 숫자")
    if F.number_words(en) and not re.search(r"배|절반|반|수십|수백|수천|수만|여러", ko):
        why.append("새 숫자 낱말: " + ", ".join(sorted(F.number_words(en))))
    lost = sorted(w for w in F.latin_tokens(ko) if w not in en.lower())
    if lost:
        why.append("빠진 영문 낱말: " + ", ".join(lost[:5]))
    if not name:
        caps = set()
        for sent in re.split(r"(?<=[.!?:;])\s+", en):
            words = re.findall(r"[A-Za-z][A-Za-z0-9+#.\-]*", sent)
            caps |= {w.lower().strip(".") for w in words[1:] if w[0].isupper()}
        joined = {w.replace(" ", "") for w in allowed}
        new = sorted(w for w in caps if not F.plural_ok(w, allowed) and w not in joined and w not in F.COMMON_EN and w not in {"i", "a"})
        if new:
            why.append("새 고유명사: " + ", ".join(new[:5]))
    if ko.count("==") != en.count("=="):
        why.append("강조 개수가 다르다")
    return why + style_issues(en, style)


def task_translate(prof: dict, style: dict) -> tuple:
    """국문 프로필을 영문으로. 통과하지 못한 칸은 국문 그대로 두고 기록. (새 프로필, 기록)"""
    new, log = copy.deepcopy(prof), []
    items = _strings(prof)
    done = []  # (경로, 국문, 이름 칸, 영문)
    for i in range(0, len(items), 25):  # 한 번에 25칸
        chunk = items[i:i + 25]
        src = {str(j): t for j, (_, t, _) in enumerate(chunk)}
        prompt = ("Translate each Korean resume field to natural, concise English for a resume. Keep numbers, product and tool names, "
                  "and URLs exactly. Keep ==marks== around the same phrase, and never add ==marks== to a field that has none. "
                  "Company and school names: romanize if they have no English name.\n"
                  f"Fields (JSON object id -> Korean):\n{json.dumps(src, ensure_ascii=False)}\n"
                  'Return JSON: {"t": {"<id>": "<English>", ...}} with every id.')
        try:
            out = ask("draft-translate", prompt, ("t",), None, new, log)
        except Stopped:  # 멈추면 지금까지 번역한 칸만 적용해 들고 나간다
            _apply_translations(new, log, prof, done, style)
            raise Stopped("LLM 이 멈췄다", new, log)
        got = out.get("t") if isinstance(out, dict) and isinstance(out.get("t"), dict) else {}
        for j, (path, ko, name) in enumerate(chunk):
            en = got.get(str(j))
            done.append((path, ko, name, en if isinstance(en, str) else None))
    _apply_translations(new, log, prof, done, style)
    return new, log


def _apply_translations(new, log, prof, done, style):
    """번역을 검사해 통과한 칸만 넣는다. 문장 칸의 고유명사는 이름 칸 번역(회사, 학교 등), 원문의 영문 낱말, 영문 이름에 있는 것만 받는다"""
    allowed = F.latin_tokens(json.dumps(prof, ensure_ascii=False))
    for path, ko, name, en in done:
        if name and en:  # 이름 칸 번역의 낱말과, 띄어 쓴 이름을 붙인 꼴(Beta Commerce -> betacommerce)
            words = re.findall(r"[A-Za-z][A-Za-z0-9+#.\-]*", en)
            allowed |= {w.lower() for w in words} | {"".join(words).lower()}
    allowed |= {w.lower() for w in re.findall(r"[A-Za-z]+", str((prof.get("person") or {}).get("name_en", "")))}
    for path, ko, name, en in done:
        if en is None:
            log.append({"where": ".".join(map(str, path)), "before": ko, "proposal": None, "kept": False, "why": ["번역 없음이거나 글이 아니다"]})
            continue
        en = en.strip()
        if "==" not in ko and "==" in en:  # 원문에 없는 강조 표시는 서식일 뿐이라 떼고 받는다
            en = en.replace("==", "")
        why = ["빈 번역"] if not en else _english_issues(ko, en, name, allowed, style)
        log.append({"where": ".".join(map(str, path)), "before": ko, "proposal": en, "kept": not why, "why": why})
        if not why:
            _set(new, path, en)
    done.clear()


FIG_PROMPT = ("Evidence about one project:\n<<<\n{ev}\n>>>\n\n"
              "Propose one figure for a portfolio slide about this project, using only facts in the evidence. Choose the type that fits:\n"
              '- flow: a process in 3 to 6 steps -> {{"type": "flow", "caption": "...", "steps": [["step name", "short description"], ...]}}\n'
              '- compare: before and after numbers that appear in the evidence -> {{"type": "compare", "unit": "...", "caption": "...", '
              '"rows": [["metric", before, after], ...]}}\n'
              '- layers: a system in 2 to 5 layers, top to bottom -> {{"type": "layers", "caption": "...", "rows": [["layer", "what it holds"], ...]}}\n'
              "Write the text in Korean. If the evidence has no before/after numbers, do not use compare.\n"
              'Return JSON: {{"figure": {{...}}}}')


def check_figure(f, ev: str, style: dict | None = None) -> list:
    """그림 데이터 검사(generic_deck.js checkFigure 와 같은 꼴 규칙에, 모든 글과 값의 근거 대조를 더함)"""
    if not isinstance(f, dict) or f.get("type") not in ("flow", "compare", "layers"):
        return ["모르는 그림 종류"]
    rows = f.get("steps") if f["type"] == "flow" else f.get("rows")
    if not isinstance(rows, list) or not 2 <= len(rows) <= 8:
        return ["항목은 둘에서 여덟"]
    bad, texts = [], [str(f.get("caption") or ""), str(f.get("unit") or "")]
    ev_vals = {v for v, _ in F.number_tokens(ev)}
    for r in rows:
        if f["type"] == "compare":
            if not (isinstance(r, list) and len(r) == 3 and r[0] and all(isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 for v in r[1:])):
                bad.append("비교 행은 [이름, 전, 후], 값은 0 이상의 수")
                continue
            missing = [v for v in r[1:] if float(v) not in ev_vals]
            if missing:
                bad.append(f"근거에 없는 값: {missing}")
            texts.append(str(r[0]))
        elif not (isinstance(r, list) and r and isinstance(r[0], str) and r[0].strip()):
            bad.append("이름이 빈 항목")
        else:
            texts += [str(x) for x in r if isinstance(x, str)]
    text = " ".join(texts)
    bad += F.unsupported(text, ev)
    return bad + (style_issues(text, style) if style else [])


def task_figures(prof: dict, cands: list, style: dict | None = None) -> tuple:
    """그림이 없는 과제마다 그림 데이터 제안. (새 프로필, 기록)"""
    new, log = copy.deepcopy(prof), []
    for ri, r in enumerate(as_list(new.get("roles"))):
        for pi, p in enumerate(as_list(r.get("projects"))):
            if p.get("figure"):
                continue
            ev = project_evidence(r, p, cands)
            out = ask("draft-figure", FIG_PROMPT.format(ev=ev), ("figure",), None, new, log)
            if out is None:
                continue
            fig = out.get("figure")
            why = check_figure(fig, ev, style)
            log.append({"where": f"roles[{ri}].projects[{pi}]", "title": p.get("title"), "proposal": fig, "kept": not why, "why": why})
            if not why:
                p["figure"] = fig
    return new, log


def main() -> int:
    a = sys.argv[1:]
    if a and a[0] in ("write", "check"):  # the drafting step of every resume part and its check (src/write_resume.py)
        import write_resume  # imported here: it imports cover.py, which imports this module
        return write_resume.main(a)  # its own parser reads the options
    if len(a) < 2 or a[0] not in ("write", "jd", "translate", "figures") or (a[0] == "jd" and (len(a) < 3 or a[2].startswith("--"))):
        print(__doc__)
        return 1
    task, src = a[0], pathlib.Path(a[1])
    prof = json.loads(src.read_text(encoding="utf-8"))
    cands = load_cands(a[a.index("--cands") + 1] if "--cands" in a else None)
    style = style_pack(a[a.index("--style") + 1] if "--style" in a else "default")
    stopped = None
    try:
        if task == "write":
            result, log = task_write(prof, cands, style)
        elif task == "jd":
            result, log = task_jd(prof, pathlib.Path(a[2]).read_text(encoding="utf-8"))
        elif task == "translate":
            result, log = task_translate(prof, style)
        else:
            result, log = task_figures(prof, cands, style)
    except Stopped as e:  # LLM 이 중간에 멈췄다: 그때까지의 결과는 남긴다
        stopped, result, log = str(e), e.result, e.log
        if not log:
            print(f"LLM 을 부르지 못했다({stopped}). RESUME_LLM 을 확인한다(python3 src/llm.py --list)")
            return 2
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{src.stem}.{task}.json").write_text(json.dumps(log, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    suffix = {"write": "draft", "jd": "jd", "translate": "en", "figures": "figs"}[task]
    dst = src.with_name(f"{src.stem}.{suffix}.json")  # 입력 옆 새 파일(입력은 덮지 않는다)
    dst.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    proposals = [x for x in log if "proposal" in x]
    kept = sum(1 for x in proposals if x.get("kept"))
    print(f"{task}: 제안 {len(proposals)}개 가운데 {kept}개 받음, {len(proposals) - kept}개 규칙에 걸려 버림"
          + (f", 형식 실패 {len(log) - len(proposals)}건" if len(log) > len(proposals) else "") + f" -> {dst}  (기록 {OUT / (src.stem + '.' + task + '.json')})")
    for x in [x for x in log if not x.get("kept")][:8]:
        print(f"  - {x['where']}: {'; '.join(x.get('why', []))}")
    if stopped:
        print(f"  LLM 이 중간에 멈췄다({stopped[:120]}). 그때까지의 제안만 담았다")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
