#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""원자료 폴더에서 사실 후보를 뽑는다.

폴더 안 파일(md, txt, pdf, docx, pptx, 그림)을 글로 바꾸고(스캔 PDF 와 그림은 tesseract OCR), 조각마다
LLM(src/llm.py) 에 사실 후보를 묻는다. 후보마다 원문 인용(quote)을 받아 그 인용이 실제 원문에 그대로 있는지 대조하고, 없으면 버린다
(지어낸 사실을 걸러내는 첫 장치). 남은 후보는 사람이 확인한 뒤 프로필(docs/profile.schema.md)로 옮긴다. 이 스크립트는 프로필을 고치지 않는다.

  RESUME_LLM=claude-code python3 src/ingest.py <폴더나 파일> ...   # output/_ingest/candidates.json
  python3 src/ingest.py --text <파일>                               # LLM 없이 글로 바꾼 결과만(변환 확인)

호스트에서 돈다(LLM CLI 가 호스트에 있다). LLM 이 없으면(RESUME_LLM=none) 글 변환까지만 하고 멈춘다.
"""
import html  # docx, pptx 엔티티
import json  # 후보 저장
import pathlib  # 경로
import re  # XML 글 뽑기, 공백 정리
import subprocess  # pdftotext
import sys  # 인자
import zipfile  # docx, pptx 는 zip 안 XML

import factcheck as F  # 사실 대조 규칙 한 곳
import llm  # LLM 연결부

ROOT = pathlib.Path(__file__).resolve().parent.parent  # 저장소 뿌리
OUT = ROOT / "output" / "_ingest" / "candidates.json"  # 후보 저장(개인정보라 git 밖)
CHUNK = 12000  # 조각 하나의 글자 수. 길면 뒤쪽 사실을 빠뜨리고 짧으면 호출이 는다
KINDS = ("role", "project", "education", "skill", "paper", "patent", "award", "certificate", "other")  # 후보 종류

# 뽑기 지시. 형식은 하나만 둔다(형식을 늘리면 나머지 읽기가 나빠졌다, 2026-10 추출 실험)
SYSTEM = (
    "You extract career facts from a person's documents for their resume. "
    "Return only JSON. Never invent anything: every fact must be supported by a quote copied character for character from the text."
)
PROMPT = """Text from the file "{name}" (part {part} of {parts}):

<<<
{text}
>>>

List every career fact in this text: jobs and roles, projects, education, skills, papers, patents, awards, certificates.
One item per fact. Keep the text's own language.

Return JSON: {{"facts": [{{"kind": one of {kinds}, "org": company or school or "", "period": dates as written or "",
"title": short name, "statement": one sentence of what was done or achieved, "quote": exact substring of the text that supports it (under 200 characters)}}]}}"""


IMAGES = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp")  # OCR 로 읽는 그림 파일


def in_container(path: pathlib.Path, make_script) -> str:
    """조판 이미지의 도구(tesseract, pdftotext)로 파일 하나를 읽는다. 컨테이너는 저장소만 보므로 파일을 output/_ingest/_ocr/ 에 잠깐 복사했다가 지운다.
    make_script(파일 이름) 이 그 폴더 안에서 돌릴 셸 줄을 돌려준다"""
    import shutil  # 임시 복사
    work = ROOT / "output" / "_ingest" / "_ocr"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    src = work / ("in" + path.suffix.lower())
    shutil.copy(path, src)
    rel = src.relative_to(ROOT)
    script = f"cd /work/{rel.parent} && " + make_script(src.name)
    inside = pathlib.Path("/.dockerenv").exists()  # 이미 컨테이너 안(시험)이면 바로, 호스트면 ./run.sh 로
    r = subprocess.run((["bash", "-c", script.replace("/work/", str(ROOT) + "/")] if inside else [str(ROOT / "run.sh"), "bash", "-c", script]),
                       capture_output=True, text=True)
    shutil.rmtree(work, ignore_errors=True)
    return r.stdout


def ocr(path: pathlib.Path) -> str:
    """스캔 PDF 나 그림을 tesseract(한국어, 영어)로 읽는다. PDF 는 쪽마다 300dpi 그림으로 바꾼 뒤 읽고, 그림은 바로 읽는다. 쪽 사이는 빈 줄 둘"""
    return in_container(path, lambda n: (f"pdftoppm -r 300 -png {n} pg && for f in $(ls pg-*.png | sort -V); do tesseract $f stdout -l kor+eng 2>/dev/null; printf '\\n\\n'; done"
                                         if n.endswith(".pdf") else f"tesseract {n} stdout -l kor+eng 2>/dev/null"))


def pdftotext(path: pathlib.Path) -> str:
    """PDF 글자층. 호스트에 pdftotext 가 없으면 조판 이미지의 것을 쓴다(내보낸 사본은 컨테이너에서 돈다고 안내한다)"""
    import shutil
    if shutil.which("pdftotext"):
        return subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True).stdout
    return in_container(path, lambda n: f"pdftotext -layout {n} -")


# 답의 꼴(JSON Schema). 출력 스키마를 받는 백엔드(codex)에 넘긴다. 엄격 모드 규칙에 맞춰 모든 객체에 additionalProperties false, 모든 칸 required
FACTS_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["facts"],
    "properties": {"facts": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["kind", "org", "period", "title", "statement", "quote"],
        "properties": {"kind": {"type": "string", "enum": list(KINDS)}, "org": {"type": "string"}, "period": {"type": "string"},
                       "title": {"type": "string"}, "statement": {"type": "string"}, "quote": {"type": "string"}}}}},
}


def to_text(path: pathlib.Path) -> str:
    """파일 하나를 글로. 모르는 형식은 빈 글. 글자층이 없는 PDF(스캔)와 그림은 OCR"""
    suf = path.suffix.lower()  # 확장자
    if suf in IMAGES:  # 그림: OCR
        return ocr(path)
    if suf in (".md", ".txt", ".csv", ".json", ".yaml", ".yml"):  # 이미 글
        return path.read_text(encoding="utf-8", errors="replace")
    if suf == ".pdf":  # PDF 글자층. 쪽당 글자가 거의 없으면 스캔본으로 보고 OCR
        t = pdftotext(path)
        pages = max(1, t.count("\f"))
        return t if len(t.strip()) / pages >= 40 else ocr(path)
    if suf in (".docx", ".pptx"):  # zip 안 XML 의 글 조각
        with zipfile.ZipFile(path) as z:
            names = sorted(n for n in z.namelist()  # 본문 XML(docx) 또는 쪽 XML(pptx, 쪽 번호 순)
                           if n == "word/document.xml" or re.match(r"ppt/slides/slide\d+\.xml$", n))
            names.sort(key=lambda n: int(re.search(r"(\d+)\.xml$", n).group(1)) if "slide" in n else 0)
            parts = []
            for n in names:
                xml = z.read(n).decode("utf-8", errors="replace")
                xml = re.sub(r"</w:p>|</a:p>|<w:br/>|<a:br/>|<w:cr/>", "\n", xml)  # 문단 끝과 줄바꿈
                xml = re.sub(r"<w:tab/>", "\t", xml)  # 탭(표 칸 사이 날짜가 붙어 버렸다)
                parts.append(html.unescape(re.sub(r"<[^>]+>", "", xml)))  # 태그를 지우고 &amp; 같은 엔티티를 글자로
            return "\n".join(parts)
    return ""


def files_in(args) -> list[pathlib.Path]:
    """인자로 받은 폴더와 파일에서 읽을 파일 목록"""
    out = []
    for a in args:
        p = pathlib.Path(a)
        out += sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [p]  # 폴더면 아래 전부
    return [p for p in out if not p.name.startswith((".", "~$"))]  # 숨김 파일과 Office 잠금 파일 제외


def chunks(text: str) -> list[tuple[int, str]]:
    """글을 (시작 위치, 조각)으로 나눈다. 가능하면 빈 줄에서 끊는다"""
    out, i = [], 0
    while i < len(text):
        j = min(len(text), i + CHUNK)  # 최대 길이
        if j < len(text):
            k = text.rfind("\n\n", i + CHUNK // 2, j)  # 뒤쪽 절반 안의 마지막 빈 줄
            j = k if k > 0 else j
        out.append((i, text[i:j]))
        i = j
    return out


def norm(s: str) -> str:
    """인용 대조용: 공백을 하나로(줄바꿈과 PDF 띄어쓰기 차이를 덮는다)"""
    return re.sub(r"\s+", " ", s).strip()


def grounded(fact: dict, piece: str) -> str | None:
    """후보가 원문에 기대나. 문제가 있으면 그 이유, 없으면 None"""
    q = norm(fact.get("quote") or "")
    if len(q) < 4:  # 너무 짧은 인용은 근거가 못 된다('IEEE 회원' 같은 7자 인용은 받는다)
        return "인용이 너무 짧다"
    if q not in norm(piece):  # 인용이 원문에 그대로 없다(공백 차이만 허용)
        return "인용이 원문에 없다"
    # 문장, 제목, 기간의 숫자(단위 포함)와 숫자 낱말, 영문 낱말(도구 이름), 회사·기관 이름은 원문 조각에 있어야 한다(src/factcheck.py).
    # 기간은 그대로 경력 시작과 끝이 된다(지어낸 기간이 통과했다). 숫자를 조각의 부분 문자열로만 봐서
    # '23%' 가 '2023.05' 에 걸려 통과했고, 문장과 제목의 영문 낱말은 보지 않았다
    claims = " ".join(str(fact.get(k) or "") for k in ("statement", "title", "period"))
    bad = F.unsupported(claims, piece)
    if bad:
        return "; ".join(bad)
    flat = norm(piece).replace(" ", "")  # 공백 없는 원문
    # 직무, 학력, 자격은 제목이 그대로 이력서 칸이 된다. 원문에 그대로 있어야 한다(지어낸 직함 'CTO' 가 통과했다)
    if fact.get("kind") in ("role", "education", "certificate") and fact.get("title") and norm(fact["title"]).replace(" ", "") not in flat:
        return "제목이 원문에 없다"
    if fact.get("org") and org_key(fact["org"]) and org_key(fact["org"]) not in org_key(piece):  # 회사 이름도 원문에
        return "회사가 원문에 없다"
    return None


def org_key(org: str) -> str:
    """회사 이름 묶기: '(주)', '주식회사', 괄호 안 영문, 공백을 뺀다('회사(주)' 와 '회사', '회사' 와 '회사')"""
    s = re.sub(r"\(주\)|주식회사|\([^)]*\)", "", org or "")
    return re.sub(r"\s+", "", s).lower()


def dedupe(kept: list) -> list:
    """종류, 회사, 제목(공백과 부호를 뺀 글)이 같은 후보를 하나로 묶는다. 이력서와 포트폴리오처럼 같은 사실이 여러 파일에 있으면
    확인 화면에서 같은 것을 여러 번 누르게 됐다(가상 예제 두 파일에서 49개가 22개). 문장이 가장 긴 것을 남기고 출처는 모두 모은다"""
    # 제목은 공백과 부호를 빼되 + # . 는 남긴다(C, C#, C++ 가 하나로 합쳐졌다). 제목이 비면 문장으로 가른다
    word = lambda s: re.sub(r"[^\w+#.]+|_", "", (s or "").lower()).strip(".")  # 끝 마침표는 뺀다(Node.js 의 점은 남긴다)
    key = lambda f: (f["kind"], f.get("org_key", ""), word(f.get("title")) or "문장:" + word(f.get("statement")))
    groups = {}
    for f in kept:
        groups.setdefault(key(f), []).append(f)
    out = []
    for fs in groups.values():
        best = max(fs, key=lambda f: len(f.get("statement") or ""))  # 문장이 가장 긴 것
        best = {**best, "sources": [f["source"] for f in fs]}  # 같은 사실이 나온 곳 모두
        out.append(best)
    return out


class Partial(Exception):
    """LLM 이 중간에 멈췄다. 그때까지 뽑은 후보와, 몇 조각을 물었는지 들고 나온다"""

    def __init__(self, why, kept, dropped, asked):
        super().__init__(why)
        self.kept, self.dropped, self.asked = kept, dropped, asked


def extract(paths, backend=None, texts=None):
    """파일들에서 후보를 뽑아 (채택, 버림) 목록을 돌려준다. 조각 하나의 응답이 틀려도 다음 조각으로 넘어가고 그 사연은 버림에 적는다
    (응답 꼴 하나가 틀리면 앞선 결과까지 모두 잃었다). LLM 이 아예 없으면 LLMUnavailable 을 그대로 올린다"""
    kept, dropped, asked = [], [], 0  # asked: 답을 받은 조각 수
    texts = texts if texts is not None else {}
    for path in paths:
        text = texts.setdefault(str(path), to_text(path))  # 한 번만 바꾼다(OCR 은 느리다)
        if not text.strip():  # 글이 없는 파일
            dropped.append({"file": str(path), "why": "글 없음(형식 미지원이거나 OCR 로도 못 읽음)"})
            continue
        parts = chunks(text)
        for n, (start, piece) in enumerate(parts, 1):
            prompt = PROMPT.format(name=path.name, part=n, parts=len(parts), text=piece, kinds="|".join(KINDS))
            try:
                data = llm.run("ingest", prompt, system=SYSTEM, want_json=True, required=("facts",), backend=backend, timeout=600,
                               schema=FACTS_SCHEMA)
            except llm.LLMUnavailable as e:  # LLM 이 멈췄다(한도, 시간 초과, 연결): 그때까지 뽑은 것을 들고 나간다
                raise Partial(str(e), dedupe(kept), dropped, asked)
            except ValueError as e:  # 두 번 물어도 형식이 틀렸다
                dropped.append({"file": str(path), "offset": start, "why": f"응답 형식: {e}"})
                continue
            asked += 1
            facts = data.get("facts") if isinstance(data, dict) else None
            if not isinstance(facts, list):
                dropped.append({"file": str(path), "offset": start, "why": "응답의 facts 가 목록이 아니다"})
                continue
            for f in facts:
                if not isinstance(f, dict):  # 글 한 줄 같은 원소
                    continue
                f = {k: (v if isinstance(v, str) else ("" if v is None else str(v))) for k, v in f.items()}  # 칸은 모두 글로
                f["source"] = {"file": str(path), "offset": start}  # 출처: 파일과 조각 시작 위치
                if f.get("kind") not in KINDS:  # 모르는 종류는 other 로
                    f["kind"] = "other"
                f["org_key"] = org_key(f.get("org", ""))  # 같은 회사 묶기
                why = grounded(f, piece)  # 근거 대조
                if why:
                    f["why"] = why
                (dropped if why else kept).append(f)  # 근거가 없으면 버린다
    return dedupe(kept), dropped


def main() -> int:
    if "--text" in sys.argv:  # 변환만
        print(to_text(pathlib.Path(sys.argv[sys.argv.index("--text") + 1])))
        return 0
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 1
    paths = files_in(args)
    texts = {}  # 바꾼 글(LLM 이 없을 때 다시 바꾸지 않게)
    stopped = None
    try:
        kept, dropped = extract(paths, texts=texts)
    except Partial as e:  # LLM 이 멈췄다
        if not e.asked:  # 한 조각도 답을 못 받았다: 지난 후보 파일을 빈 것으로 덮지 않는다
            lens = ", ".join(f"{p.name} {len(texts[str(p)]) if str(p) in texts else len(to_text(p))}자" for p in paths)
            print(f"LLM 을 쓸 수 없다({e}). 지난 후보 파일은 그대로 둔다. 글 변환만 확인: {lens}")
            return 2
        stopped, kept, dropped = str(e), e.kept, e.dropped
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"kept": kept, "dropped": dropped}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    by = {}
    for f in kept:
        by[f["kind"]] = by.get(f["kind"], 0) + 1
    print(f"파일 {len(paths)}개, 후보 {len(kept)}개 채택(" + ", ".join(f"{k} {v}" for k, v in sorted(by.items())) +
          f"), 근거 없어 버림 {sum(1 for d in dropped if 'quote' in d)}개, 회사 {len({f['org_key'] for f in kept if f['org_key']})}곳  -> {OUT.relative_to(ROOT)}")
    if stopped:
        print(f"  LLM 이 중간에 멈춰({stopped[:120]}) 그때까지 뽑은 후보만 담았다. 남은 파일은 다시 돌린다")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
