#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""일반 경로 산출물 검사. 다른 사람의 이력서와 포트폴리오 덱에 거는 검사다.

기본 판의 verify.py 는 한 경력에 묶인 규칙(고객사, 블라인드 표, 회사 수)이 대부분이라 그대로 쓰지 않는다. 여기에는
누구에게나 맞는 것만 둔다.
  이력서: 프로필의 회사와 과제가 빠짐없이 실렸나, 쪽 수 상한, 본문과 쪽번호가 닿지 않나, 수와 단위가 줄에서 갈리지 않나, 마지막 쪽 채움
  덱: 쪽 수 = 장 수, 16:9 쪽 크기, 브라우저가 잰 결함(슬라이드 밖으로 나감, 칸 넘침, 바닥글 침범, 그림 속 글자 겹침과 상자 넘침)
  문체: 설정의 style 묶음(src/style/<이름>.json)의 금지 글자와 금지 꼴. 기본 묶음은 비어 있다

  python3 src/check_generic.py <프로필.json> <이력서.pdf> [덱.pdf] [--style 이름] [--max-pages N]
"""
import json  # 프로필, 측정 결과, 문체 묶음
import pathlib  # 경로
import re  # 글 찾기
import subprocess  # pdftotext, pdfinfo, pdftoppm
import sys  # 인자
import tempfile  # 쪽 그림

import check_render as CR  # 바닥글 여유, 수와 단위 갈림(조판 공통 검사)

ROOT = pathlib.Path(__file__).resolve().parent.parent  # 저장소 뿌리
LAST_FILL_MIN = 0.15  # 마지막 쪽에서 글이 차지하는 높이의 하한(본문 영역 기준). 그보다 적으면 한 쪽이 거의 비어 넘어간 것이다
# 다듬을 거리(경고): 남의 글을 다듬어야 풀리는 것. 결함(실패)과 갈라 보인다. 기본 문서 검사(check_deck.py)는 그대로 실패로 둔다
WARN = ("외톨이 줄", "마지막 쪽이 거의 비었다")


def flat(s: str) -> str:
    """대조용: 공백과 강조 표시를 지운다"""
    return re.sub(r"\s+|==", "", s or "")


def last_fill(pdf: str) -> float:
    """마지막 쪽에서 위 여백부터 마지막 잉크 줄까지가 쪽 높이에서 차지하는 비율(바닥글 줄은 뺀다)"""
    from PIL import Image  # 컨테이너와 호스트 모두 있다
    with tempfile.TemporaryDirectory() as tmp:
        n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
        subprocess.run(["pdftoppm", "-r", "30", "-gray", "-f", str(n), "-l", str(n), "-png", pdf, f"{tmp}/p"], check=True)
        im = Image.open(next(pathlib.Path(tmp).glob("p*.png"))).convert("L")  # 회색조 한 값(pdftoppm 출력이 여러 채널이면 비교가 죽었다)
        w, h = im.size
        px = im.load()
        rows = [y for y in range(h) if any(px[x, y] < 200 for x in range(0, w, 2))]  # 잉크가 있는 줄
        body = [y for y in rows if y < h * 0.94]  # 바닥글(쪽 아래 6%)은 뺀다
        return (max(body) / h) if body else 0.0


def style_issues(text: str, style: str) -> list:
    """문체 묶음의 금지 글자와 금지 꼴"""
    f = ROOT / "src" / "style" / f"{style}.json"
    if not f.exists():
        return [f"문체 묶음이 없다: src/style/{style}.json"]
    pack = json.loads(f.read_text(encoding="utf-8"))
    out = [f"금지 글자 '{c}'" for c in pack.get("banned_chars", "") if c in text]
    for pat, why in pack.get("banned_patterns", []):
        m = re.search(pat, text)
        if m:
            out.append(f"{why}: '{m.group(0)[:30]}'")
    return out


def check_resume(prof: dict, pdf: str, style: str, max_pages: int) -> list:
    """이력서 검사. 문제 목록"""
    text = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True).stdout
    if not text.strip():
        return ["이력서 글자를 못 읽었다"]
    bad, ft = [], flat(text)
    for r in prof.get("roles", []):  # 회사와 과제가 다 실렸나(조용히 빠진 것이 없게)
        if r.get("org") and flat(r["org"]) not in ft:
            bad.append(f"회사가 빠졌다: {r['org']}")
        for p in r.get("projects", []):
            if flat(p.get("title")) not in ft:
                bad.append(f"과제가 빠졌다: {p.get('title')}")
    pages = text.count("\f")
    if pages > max_pages:
        bad.append(f"쪽 수 {pages} > 상한 {max_pages}")
    bad += CR.footer_clearance(pdf) + CR.number_unit_split(pdf)  # 조판 공통 검사
    if pages > 1 and last_fill(pdf) < LAST_FILL_MIN:  # 한 쪽짜리는 짧아도 된다
        bad.append(f"마지막 쪽이 거의 비었다(채움 {last_fill(pdf):.0%}, 하한 {LAST_FILL_MIN:.0%}). 앞 쪽에서 줄이거나 내용을 더한다")
    return bad + style_issues(text, style)


def check_deck(pdf: str, style: str) -> list:
    """덱 검사. 브라우저 측정(.probe.json)과 PDF"""
    probe = pathlib.Path(pdf).with_suffix(".probe.json")
    if not probe.exists():
        return [f"측정 결과 {probe.name} 이 없다"]
    slides = json.loads(probe.read_text(encoding="utf-8"))["slides"]
    info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    bad = []
    pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    if pages != len(slides):
        bad.append(f"PDF {pages}쪽, 장 {len(slides)}개")
    if "960 x 540 pts" not in info:
        bad.append("쪽 크기가 16:9 가 아니다")
    for s in slides:
        tag = f"{s['n']}장 '{s['title'][:20]}'"
        bad += [f"{tag}: {i}" for i in s["issues"]]  # 나감, 넘침, 바닥글 침범
        bad += [f"{tag}: [{i['kind']}] {i['msg']}" for i in s.get("svg", [])]  # 그림 속 결함
    cut = pathlib.Path(str(pdf)[:-len(".pdf")] + ".cut.json")  # 그림 틀에 들지 않아 잘라 낸 글(generic_deck.js)
    if cut.exists():
        bad += json.loads(cut.read_text(encoding="utf-8"))
    text = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True).stdout
    return bad + style_issues(text, style)


def main() -> int:
    args = sys.argv[1:]
    style = args[args.index("--style") + 1] if "--style" in args else "default"
    max_pages = int(args[args.index("--max-pages") + 1]) if "--max-pages" in args else 3
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--style", "--max-pages"))]
    if len(pos) < 2:
        print(__doc__)
        return 1
    prof = json.loads(pathlib.Path(pos[0]).read_text(encoding="utf-8"))
    bad = check_resume(prof, pos[1], style, max_pages)
    if len(pos) > 2:
        bad += check_deck(pos[2], style)
    warn = [b for b in bad if any(w in b for w in WARN)]
    bad = [b for b in bad if b not in warn]
    for w in warn:
        print("  다듬을 거리: " + w)
    if bad:
        print(f"일반 경로 검사: 결함 {len(bad)}건" + (f", 다듬을 거리 {len(warn)}건" if warn else "") + "  실패")
        for b in bad:
            print("  - " + b)
        return 1
    print(f"일반 경로 검사: 이력서{'와 덱' if len(pos) > 2 else ''} 통과" + (f"(다듬을 거리 {len(warn)}건)" if warn else "") + f" (문체 묶음 {style})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
