#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Checks for the output of the generic path, for anyone's resume and portfolio deck.

Rules tied to one person's career (interview weak words, customer names, a blind table, company counts) do not belong
here, so only checks that fit everyone are kept.
  resume: every company and project of the profile is listed, page limit, body text clear of the page number, numbers
          and units not split across lines, fill of the last page
  deck: page count = slide count, 16:9 page size, defects the browser measured (element outside the slide, text
        overflowing its box, footer intrusion, overlapping text and box overflow inside figures)
  style: banned characters and patterns of the style pack set in the config (src/style/<name>.json). The default pack is empty

  python3 src/check_generic.py <profile.json> <resume.pdf> [deck.pdf] [--style name] [--max-pages N]
"""
import json  # the profile, the measurement result, the style pack
import pathlib  # file paths
import re  # text search
import subprocess  # pdftotext, pdfinfo, pdftoppm
import sys  # command-line arguments
import tempfile  # page images

import check_render as CR  # footer clearance, numbers split from their units (layout checks shared with the other paths)

ROOT = pathlib.Path(__file__).resolve().parent.parent  # repository root
LAST_FILL_MIN = 0.15  # minimum share of the body area that text should fill on the last page; below it a few lines spilled onto an almost empty page
# polish items (warnings): they go away only by editing someone else's text, so they are shown apart from defects (failures)
WARN = ("외톨이 줄", "마지막 쪽이 거의 비었다")


def flat(s: str) -> str:
    """For comparison: removes whitespace and emphasis marks"""
    return re.sub(r"\s+|==", "", s or "")


def last_fill(pdf: str) -> float:
    """Share of the page height between the top margin and the last line of ink on the last page (the footer line is left out)"""
    from PIL import Image  # available both in the container and on the host
    with tempfile.TemporaryDirectory() as tmp:
        n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
        subprocess.run(["pdftoppm", "-r", "30", "-gray", "-f", str(n), "-l", str(n), "-png", pdf, f"{tmp}/p"], check=True)
        im = Image.open(next(pathlib.Path(tmp).glob("p*.png"))).convert("L")  # one grey value per pixel (with several channels from pdftoppm the comparison below broke)
        w, h = im.size
        px = im.load()
        rows = [y for y in range(h) if any(px[x, y] < 200 for x in range(0, w, 2))]  # rows that have ink
        body = [y for y in rows if y < h * 0.94]  # leave out the footer (the bottom 6% of the page)
        return (max(body) / h) if body else 0.0


def style_issues(text: str, style: str) -> list:
    """Banned characters and banned patterns of the style pack"""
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
    """Resume checks. The list of problems"""
    text = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True).stdout
    if not text.strip():
        return ["이력서 글자를 못 읽었다"]
    bad, ft = [], flat(text)
    for r in prof.get("roles", []):  # every company and project must appear (nothing may be dropped silently)
        if r.get("org") and flat(r["org"]) not in ft:
            bad.append(f"회사가 빠졌다: {r['org']}")
        for p in r.get("projects", []):
            if flat(p.get("title")) not in ft:
                bad.append(f"과제가 빠졌다: {p.get('title')}")
    pages = text.count("\f")
    if pages > max_pages:
        bad.append(f"쪽 수 {pages} > 상한 {max_pages}")
    bad += CR.footer_clearance(pdf) + CR.number_unit_split(pdf)  # layout checks shared with the other paths
    if pages > 1 and last_fill(pdf) < LAST_FILL_MIN:  # a one-page resume may be short
        bad.append(f"마지막 쪽이 거의 비었다(채움 {last_fill(pdf):.0%}, 하한 {LAST_FILL_MIN:.0%}). 앞 쪽에서 줄이거나 내용을 더한다")
    return bad + style_issues(text, style)


def check_deck(pdf: str, style: str) -> list:
    """Deck checks. The browser measurement (.probe.json) and the PDF"""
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
        bad += [f"{tag}: {i}" for i in s["issues"]]  # element outside the slide, overflow, footer intrusion
        bad += [f"{tag}: [{i['kind']}] {i['msg']}" for i in s.get("svg", [])]  # defects inside figures
    cut = pathlib.Path(str(pdf)[:-len(".pdf")] + ".cut.json")  # text that did not fit its figure frame and was cut out (generic_deck.js)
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
