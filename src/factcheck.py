# -*- coding: utf-8 -*-
"""사실 대조 규칙 한 곳. 추출(src/ingest.py)과 LLM 제안(src/draft.py)이 같은 규칙으로, 근거에 없는 것을 버린다.

빈틈을 막는다: 쉼표나 단위가 붙은 숫자('1,200대', '30%', '3x', '1억 건')와 숫자 낱말('세 배', '절반', '수백만'),
근거 낱말의 일부이기만 하면 통과하던 영문 낱말('Java' ⊂ 'JavaScript', '.NET' ⊂ 'Kubernetes'), 대조하지 않던 한글 고유명사('국민은행', '카카오페이').

  unsupported(text, evidence) -> 문제 목록(비면 통과)
"""
import re  # 낱말 뽑기

# 숫자: 쉼표 묶음과 소수, 뒤의 단위. 단위는 셋으로 가른다: 퍼센트, 배수, 자릿수(만, 천, 억, k, M ...). 나머지 단위(대, 장, 명, 건, 분 ...)는 값만 본다
NUM = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(%|퍼센트|배|x|X|×|만|천|백|억|조|[kK](?![a-zA-Z])|[mM](?![a-zA-Z])|[bB](?![a-zA-Z]))?")
SCALE = {"만": 1e4, "천": 1e3, "백": 1e2, "억": 1e8, "조": 1e12, "k": 1e3, "K": 1e3, "m": 1e6, "M": 1e6, "b": 1e9, "B": 1e9}
# 숫자 낱말: 근거에 같은 낱말이 있을 때만 받는다
NUM_WORDS = re.compile(r"절반|반으로|두\s*배|세\s*배|네\s*배|다섯\s*배|여섯\s*배|일곱\s*배|여덟\s*배|아홉\s*배|열\s*배|몇\s*배|여러\s*배|"
                       r"수십|수백|수천|수만|수억|배\s*이상|"
                       r"\bhalf\b|\btwice\b|\bdouble[ds]?\b|\btriple[ds]?\b|\bquadruple[ds]?\b|\w+fold\b|\bdozens?\b|\bhundreds\b|"
                       r"\bthousands\b|\bmillions\b|\bbillions\b", re.I)
# 회사, 기관 꼬리. 이것이 붙은 한글 낱말(국민은행, 카카오페이, 금융감독원)은 근거에 있어야 한다
ORG_TAIL = ("은행", "카드", "증권", "페이", "공사", "재단", "연구원", "연구소", "대학교", "대학원", "대학", "병원", "그룹", "전자", "통신",
            "텔레콤", "생명", "보험", "화재", "캐피탈", "금융", "감독원", "위원회", "청", "부처", "협회", "공단", "랩스", "테크", "소프트",
            "시스템즈", "솔루션즈", "코리아", "커머스", "모빌리티", "엔터테인먼트", "뱅크", "투자", "자산운용")
JOSA = re.compile(r"(으로부터|에서부터|으로서|으로써|에게서|이라는|이라고|에서|에게|께서|으로|로서|로써|부터|까지|처럼|보다|이나|이며|이고|"
                  r"과|와|은|는|이|가|을|를|에|의|로|도|만|께|나)$")
# 문장 연결에 쓰는 흔한 영문 낱말(근거에 없어도 된다)
COMMON_EN = set("a an the and or of to in on for with by at from as is are was were be been this that it its into over via per vs "
                "api apis app apps ci cd ui ux id ids os db sql http https url json yaml".split())


def number_tokens(text: str) -> set:
    """글 속 숫자를 (값, 종류)로. 종류는 '%', 'x'(배수), ''(그 밖). 자릿수 단위는 값에 곱한다. 날짜의 마디(2024.05 의 2024, 5)도 '' 로 더한다"""
    out = set()
    for m in NUM.finditer(text or ""):
        raw, unit = m.group(1), (m.group(2) or "")
        v = float(raw.replace(",", ""))
        if unit in ("%", "퍼센트"):
            out.add((v, "%"))
        elif unit in ("배", "x", "X", "×"):
            out.add((v, "x"))
        else:
            out.add((v * SCALE.get(unit, 1), ""))
        if "." in raw and "," not in raw:  # 날짜 꼴(2024.05)의 마디
            out |= {(float(p), "") for p in raw.split(".") if p}
    return out


def number_words(text: str) -> set:
    """숫자 낱말(공백을 뺀 소문자)"""
    return {re.sub(r"\s+", "", m.group(0)).lower() for m in NUM_WORDS.finditer(text or "")}


def latin_tokens(text: str) -> set:
    """영문 낱말(소문자). '.', '-', '/' 로도 나눈다(Node.js -> node, js). 한 글자 대문자 낱말(R, C)도 넣는다"""
    words = set()
    for w in re.findall(r"[A-Za-z][A-Za-z0-9+#]*(?:[.\-/][A-Za-z0-9+#]+)*", text or ""):
        words.add(w.lower())
        words |= {p.lower() for p in re.split(r"[.\-/]", w) if p}
    words |= {w.lower() for w in re.findall(r"(?<![A-Za-z0-9])[A-Z](?![A-Za-z0-9])", text or "")}
    return words - COMMON_EN


def plural_ok(w: str, pool: set) -> bool:
    """복수 s 만 다른 낱말은 같은 낱말로"""
    return w in pool or (w.endswith("s") and w[:-1] in pool) or (w + "s") in pool


def korean_orgs(text: str) -> set:
    """회사, 기관 꼬리가 붙은 한글 낱말(조사를 뗀 꼴)"""
    out = set()
    for w in re.findall(r"[가-힣]{2,}", text or ""):
        stem = JOSA.sub("", w)
        if len(stem) >= 3 and stem.endswith(ORG_TAIL) and stem not in ORG_TAIL:
            out.add(stem)
    return out


def unsupported(text: str, evidence: str, *, check_latin: bool = True) -> list:
    """text 가 evidence 밖의 사실을 담았는지. 문제 목록(비면 통과)"""
    bad = []
    ev_nums = number_tokens(evidence)
    extra = sorted({(v, k) for v, k in number_tokens(text) if (v, k) not in ev_nums}, key=lambda x: x[0])
    if extra:
        bad.append("근거에 없는 숫자: " + ", ".join(f"{v:g}{k}" for v, k in extra[:5]))
    words = number_words(text) - number_words(evidence)
    if words:
        bad.append("근거에 없는 숫자 낱말: " + ", ".join(sorted(words)[:5]))
    if check_latin:
        pool = latin_tokens(evidence)
        new = sorted(w for w in latin_tokens(text) if not plural_ok(w, pool))
        if new:
            bad.append("근거에 없는 영문 낱말: " + ", ".join(new[:5]))
    ev_flat = re.sub(r"\s+", "", evidence or "")
    orgs = sorted(o for o in korean_orgs(text) if o not in ev_flat)
    if orgs:
        bad.append("근거에 없는 회사·기관 이름: " + ", ".join(orgs[:5]))
    return bad


def highlight_ok(text: str, lang: str = "ko", count: tuple = (0, 1)) -> list:
    """노란 강조(==구절==) 규칙: 개수, 한 구절의 길이(국문 4~30자, 영문 2~8낱말), 강조 밖에도 글이 남아야(문장 전체를 덮지 않게)"""
    bad = []
    marks = re.findall(r"==(.+?)==", text or "")
    if not count[0] <= len(marks) <= count[1] or (text or "").count("==") % 2:
        bad.append(f"노란 강조 {len(marks)}개(허용 {count[0]}~{count[1]})")
    for m in marks:
        size = len(m.split()) if lang == "en" else len(m.replace(" ", ""))
        lo, hi = (2, 8) if lang == "en" else (4, 30)
        if not lo <= size <= hi:
            bad.append(f"강조 길이 {size}")
    if marks:
        outside = re.sub(r"==(.+?)==", "", text)
        if len(re.sub(r"[\s.,]", "", outside)) < max(8, 0.3 * len(re.sub(r"\s", "", text.replace("==", "")))):
            bad.append("강조가 문장 거의 전부를 덮는다")
    return bad
