#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Typesetting regression check: compares the rendered pages with a baseline.

Text checks cannot see a label that wraps onto two lines or a company header left alone at the end of a page. Those
only show up when the document is rendered, so this check looks at the rendered pages.

It does not check how full the last page is, because that would amount to a page limit.

It does two things.
  1. Baseline comparison  reports when the hash of a page image changes. Run with --update when the change is intended
  2. Rule checks          always run, independent of the baseline (the constants below)

Rendering is deterministic: converting the same docx twice gives identical page hashes. When the hashes wobble,
suspect the rendering before this check.

Usage:
  python3 src/check_render.py output/resume.pdf
  python3 src/check_render.py output/resume.pdf --update    # update the baseline
"""
import sys, json, re, hashlib, math, subprocess, tempfile, pathlib

DPI = 100
ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = ROOT / "render-baseline"

# thresholds of the rule checks
#
# **The bottom gap of the last page is not checked.** The place where the body ends is the last page, and the only ways
# to fill it are to cut content or to shave the margins. Such a check works as a page cap, and it pushes the layout to
# shave the bottom margin and merge items just to pass, which breaks the layout rules. So the check does not exist.
#
# The bottom gap of the middle pages is still checked. An empty stretch in the middle of a document is not an ending,
# it is a layout accident from a keepNext or a table that is bound the wrong way.
SHORT_DOC_PAGES = 12   # up to this many pages counts as a short document
# upper bound of the bottom gap of a middle page in a short document (%). The project header (number, title, subtitle)
# and the first label row are bound with keepNext and move to the next page as one block. That block takes nearly 20% of
# a page, so a bound of 18 cannot be met. A real hole (30% or more) is still caught
MAX_MID_GAP = 22
# upper bound of the bottom gap of a middle page in a long document (%). 35 suits table rows of two or three lines, but
# the awards table of the English edition has long organisation names and one row takes five or six lines. When the
# section title and the first row move together (keepNext), 38% remains, which is correct behaviour and not an accident.
# A middle page that is more than half empty is still caught
LONG_MID_GAP = 42
# Under --fill-last (a resume tailored to one application and not yet submitted) the bottom gap of the last page is
# checked as well. This is the opposite of the last-page check that is deliberately absent: that one could only be passed
# by shaving margins and merging items, while this one has a single fix, filling the page with facts from the profile,
# and the failure message says so. It is not applied to the default edition, to editions that were already submitted or
# to old label-style resumes (the caller decides when to pass the flag)
FILL_LAST_MAX = 12
# the share that the bottom margin of 1080 twips (54 pt) takes of the A4 height of 841.9 pt. It is the lowest point the body can reach, used when counting the lines left on the last page
BOTTOM_MARGIN_PCT = 6.4
MIN_TOP_INK = 3        # a page whose first line is thinner than this (in lines) is taken for an overflowed fragment
COVER_MAX_LINES = 12   # a first page with this many lines or fewer is taken for a cover


def wrapped_labels(pdf):
    """Checks that the labels the typesetter drew each stay whole on one line.

    When the label column is narrow, a label such as 'Incident response and root-cause analysis' splits into 'Incident
    response and root-cause' and 'analysis'. From the text alone the split pieces look like new labels and cannot be told
    apart, so the match is made against the list the typesetter actually drew (<name>.labels.json). A checker that kept its
    own copy of the list would silently go stale when the content changes.
    """
    labels_file = pathlib.Path(pdf).with_suffix(".labels.json")
    if not labels_file.exists():
        # the typesetter did not export the list. The check must not be skipped silently
        return [f"라벨 목록 {labels_file.name} 이 없어 라벨 검사를 못 함"]
    raw = labels_file.read_text(encoding="utf-8").strip()
    if not raw:
        return [f"라벨 목록 {labels_file.name} 이 비어 있어 라벨 검사를 못 함"]
    labels = json.loads(raw)
    text = subprocess.run(["pdftotext", "-layout", pdf, "-"],
                          capture_output=True, text=True).stdout.replace("\u2060", "")
    lines = text.split("\n")
    bad = []
    for lb in dict.fromkeys(labels):
        if not any(lb in ln for ln in lines):
            bad.append(f"라벨 '{lb}' 이 한 줄에 안 들어감 (열 폭 부족)")

    # Even when a label does not wrap, going past the tab stop pushes the body to the next stop. Only that line's body jumps
    # to the right, and the check above does not catch it. The character columns of -layout cannot be used to compare
    # positions because a Korean character takes two columns, so the real x coordinates of -bbox-layout are used
    tab_file = pathlib.Path(pdf).with_name(pathlib.Path(pdf).stem + ".labels-tab.json")
    if not tab_file.exists():
        return bad + [f"탭 라벨 목록 {tab_file.name} 이 없어 탭 넘침 검사를 못 함"]
    tabs = set(json.loads(tab_file.read_text(encoding="utf-8")))
    xml = subprocess.run(["pdftotext", "-bbox-layout", pdf, "-"],
                         capture_output=True, text=True).stdout
    # one visual line is split into two <line> elements at a large space. The pushed body is exactly that second fragment,
    # so without merging them the overflow is not seen. They are grouped by yMin
    rows = {}
    for ln in re.findall(r"<line[^>]*yMin=\"([\d.]+)\"[^>]*>(.*?)</line>", xml, re.S):
        y, body = ln
        rows.setdefault(round(float(y), 1), []).extend(
            re.findall(r'<word xMin="([\d.]+)"[^>]*>(.*?)</word>', body, re.S))
    starts = {}
    for y in rows:
        ws = sorted(rows[y], key=lambda p: float(p[0]))
        if len(ws) < 2:
            continue
        # a label line starts at the left margin. The description column of the table (around x=136) also has lines that begin
        # with the same word as a label, and counting those would give false failures
        if float(ws[0][0]) > 45:
            continue
        for k in (1, 2):
            if len(ws) > k and " ".join(t for _, t in ws[:k]) in tabs:
                starts.setdefault(round(float(ws[k][0])), []).append(
                    " ".join(t for _, t in ws[:k]))
                break
    if starts:
        # the most used position is the tab stop. Lines that start left of it are body lines that begin with the same word as a
        # label, so they are skipped. Only those pushed to the right are looked at
        stop = max(starts, key=lambda k: len(starts[k]))
        for xpos, labs in starts.items():
            if xpos > stop + 4:
                bad.append(f"라벨 {sorted(set(labs))} 이 탭 정지를 넘겨 본문이 "
                           f"x={xpos} 에서 시작 (탭 정지는 x={stop})")
    return bad


def render(pdf, outdir):
    # Ask pdftoppm for uncompressed PPM. Compressing PNG took 23 s for a set of 21 documents, against 2.4 s for PPM, and the
    # pixels are the same. The hash is the md5 of the PPM file bytes (header plus RGB), not of PNG bytes. The other numbers
    # (top, bottom, lines, tail_gap) do not depend on the image format
    subprocess.run(["pdftoppm", "-r", str(DPI), pdf, str(outdir / "p")], check=True)
    return sorted(outdir.glob("p-*.ppm"))


# a table that turns a brightness below 170 (text ink) into 1. For each row the ink pixels of the even columns are counted
# with bytes.translate and count. A loop that read the pixels one at a time took 30 s for a set of 21 documents; what is
# counted (even columns, below 170) is the same
_DARK = bytes(1 if v < 170 else 0 for v in range(256))


def page_stats(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    w, h = im.size
    data = im.tobytes()
    rows = [data[y * w:(y + 1) * w:2].translate(_DARK).count(1) for y in range(h)]
    # on a portrait page (a resume) the footer area (the bottom 50 pt) does not count as body. A bold name footer is caught as
    # ink, which would make every page end at the footer and shrink the measured gap of the last page (a 15% gap reads as
    # 4.9%). The body ends above the 54 pt bottom margin, so it never crosses this line (overlap is footer_clearance's job)
    floor = int(h * (1 - 50 / 841.9)) if h > w else h
    body = [y for y, v in enumerate(rows) if v > 10 and y < floor]
    lines = 0
    prev = -9
    for y in body:
        if y - prev > 3:
            lines += 1
        prev = y
    starts = [y for i, y in enumerate(body) if i == 0 or y - body[i - 1] > 3]
    gaps = sorted(b - a for a, b in zip(starts, starts[1:]))
    return {
        "hash": hashlib.md5(path.read_bytes()).hexdigest()[:12],
        "top": body[0] if body else 0,
        "bottom": body[-1] if body else 0,
        "tail_gap": round(100 * (h - (body[-1] if body else h)) / h, 1),
        "lines": lines,
        # line pitch (median, as % of the page height). Used only to count how many lines are left on the last page, not for the baseline comparison
        "pitch": round(100 * gaps[len(gaps) // 2] / h, 2) if gaps else 0,
    }


def collect(pdf):
    with tempfile.TemporaryDirectory() as d:
        return [page_stats(p) for p in render(pdf, pathlib.Path(d))]


def footer_clearance(pdf, floor=5.0):
    """Checks by coordinates that the last body line does not touch the page number.

    When the bottom margin of the docx is smaller than the footer position, the body runs into the page-number area. The
    layout looks normal and the other checks pass, and only the render shows the two overlapping. A bottom margin of 170
    twips makes them touch.
    """
    xml = subprocess.run(["pdftotext", "-bbox-layout", pdf, "-"],
                         capture_output=True, text=True).stdout
    out = []
    for i, body in enumerate(re.findall(r"<page[^>]*>(.*?)</page>", xml, re.S), 1):
        ls = sorted((float(m.group(2)), float(m.group(4)), float(m.group(3)) - float(m.group(1)))
                    for m in re.finditer(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)"', body))
        if len(ls) < 2:
            continue
        # The footer can have two text groups even in one line (the name on the left, the page number on the right). Groups at
        # the same height count together as the footer and are measured against the line above. Otherwise the footer pieces
        # would be reported as overlapping each other.
        # The fonts differ, so the top lines of the two groups are off by about 2 pt; within 4 pt counts as the same line.
        # Only narrow groups (under 150 pt) count as footer. A body line that came down and overlaps is wide, so it is not in
        # here and gets caught
        foot_rows = [l for l in ls if l[0] >= ls[-1][0] - 4.0 and l[2] < 150]
        if not foot_rows:
            foot_rows = [ls[-1]]
        above = [l for l in ls if l not in foot_rows]
        if not above:
            continue
        gap = min(l[0] for l in foot_rows) - max(l[1] for l in above)
        if gap < floor:
            out.append(f"{i}p 본문이 쪽번호에 닿음 (여유 {gap:.1f}pt, 최소 {floor}pt)")
    return out


def number_unit_split(pdf):
    """Checks whether a number and its unit were split by a line break.

    When a line ends with a number and the next line starts with its unit, that is wrong in Korean typesetting. It cannot
    be seen in the text, only by coordinates.
    """
    xml = subprocess.run(["pdftotext", "-bbox-layout", pdf, "-"],
                         capture_output=True, text=True).stdout
    # `\b` does not work after a Korean letter: the unit and the syllable after it are both word characters, so no boundary
    # is found and a real split would be missed. A line start counts as a unit when it is not followed by a Korean letter or
    # when it is followed by a particle. Words that merely start with a unit character are not in the particle list, so they
    # are not caught
    UNITS = "시간|회|건|대|장|개|명|쪽|종|배|초|분|주|월|년|행|번|권|편"
    JOSA = "을|를|이|가|은|는|과|와|씩|째|당|짜리|밖에|만큼|뿐"
    unit = rf"^(?:{UNITS})(?:(?![가-힣])|(?={JOSA}))"
    out = []
    for i, body in enumerate(re.findall(r"<page[^>]*>(.*?)</page>", xml, re.S), 1):
        # when one y has several fragments they must be read in order of x. Sorting by (y, text) would put a company name and
        # its description in alphabetical order, which breaks the comparison of neighbouring lines
        lines = []
        for m in re.finditer(r'<line xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>(.*?)</line>', body, re.S):
            lines.append((float(m.group(2)), float(m.group(1)),
                          " ".join(re.sub(r"<[^>]+>", " ", m.group(3)).split())))
        lines.sort()
        lines = [(y, t) for y, _, t in lines]
        for a, b in zip(lines, lines[1:]):
            if re.search(r"[\d,]+\s*[만억천백십]*여?$", a[1]) and re.match(unit, b[1]):
                out.append(f"{i}p 수와 단위가 갈림: …{a[1][-24:]} / {b[1][:20]}…")
    return out


def rules(stats):
    bad = []
    n = len(stats)
    for i, s in enumerate(stats, 1):
        # a cover is empty by nature: a first page with few lines is left out of the margin rule
        if i == 1 and s["lines"] <= COVER_MAX_LINES:
            continue
        # the last page is not looked at (see the comment at the top). With --fill-last it is checked against FILL_LAST_MAX
        if i == n:
            if FILL_LAST and s["tail_gap"] > FILL_LAST_MAX:
                need = math.ceil((s["tail_gap"] - FILL_LAST_MAX) / s["pitch"]) if s.get("pitch") else "?"
                bad.append(f"{i}p(마지막 쪽) 하단 공백 {s['tail_gap']}% (상한 {FILL_LAST_MAX}%, 약 {need}줄 더 채우면 든다). 여백을 깎지 말고 "
                           "남긴 항목을 대장 사실로 깊게 쓰거나 군더더기를 걷어 쪽을 줄인다. 엉뚱한 항목으로 메우지 않는다(.claude/skills/jd-resume 5단계)")
            continue
        limit = MAX_MID_GAP if n <= SHORT_DOC_PAGES else LONG_MID_GAP
        if s["tail_gap"] > limit:
            bad.append(f"{i}p 하단 공백 {s['tail_gap']}% (상한 {limit}%)")
    return bad


FILL_LAST = '--fill-last' in sys.argv


def summary_on_first_page(pdf):
    """In a career description tailored to one application, the career summary table must end on page 1.

    A table split across pages 1 and 2 shows up only in the render, so it is measured here. If a period (in the form
    2015.06 - 2016.04) appears on page 2 before the Education section title, the summary rows have spilled over.
    Only checked with --fill-last
    """
    if not FILL_LAST:
        return []
    p2 = subprocess.run(["pdftotext", "-f", "2", "-l", "2", "-layout", pdf, "-"], capture_output=True, text=True).stdout
    m = re.search(r"^\s*(학력사항|Education)\b", p2, re.M)
    head = p2[:m.start()] if m else ""
    if re.search(r"\d{4}\.\d{2}\s*[-~]\s*\d{4}\.\d{2}", head):
        return ["경력요약 표가 2쪽으로 넘어감. 1쪽 머리글, 요약, 카드 문장을 줄여 표를 1쪽 안에 넣는다(.claude/skills/jd-resume 5단계)"]
    return []


def main(pdf, update):
    name = pathlib.Path(pdf).stem
    BASE.mkdir(exist_ok=True)
    ref = BASE / f"{name}.json"
    cur = collect(pdf)

    if update or not ref.exists():
        ref.write_text(json.dumps(cur, ensure_ascii=False, indent=1), encoding="utf-8")
        bad = rules(cur) + wrapped_labels(pdf) + footer_clearance(pdf) + number_unit_split(pdf) + summary_on_first_page(pdf)
        print(f"{name}: 기준선 {'갱신' if update else '신규 저장'} ({len(cur)}쪽)"
              + (f" — 규칙 {len(bad)}건" if bad else ""))
        for b in bad:
            print("  -", b)
        return not bad

    old = json.loads(ref.read_text(encoding="utf-8"))
    bad = []
    if len(old) != len(cur):
        bad.append(f"쪽수 {len(old)} -> {len(cur)}")
    for i, (a, b) in enumerate(zip(old, cur), 1):
        if a["hash"] != b["hash"]:
            d = []
            for k in ("top", "bottom", "lines", "tail_gap"):
                if a[k] != b[k]:
                    d.append(f"{k} {a[k]}->{b[k]}")
            bad.append(f"{i}p 그림이 바뀜" + (f" ({', '.join(d)})" if d else " (수치 동일, 글자만 바뀜)"))
    bad += rules(cur)
    bad += wrapped_labels(pdf)
    bad += footer_clearance(pdf)
    bad += number_unit_split(pdf)
    bad += summary_on_first_page(pdf)

    # for an edition that is not yet submitted, also report how many more lines fit on the last page; it turns the trial and error of adjusting the page fill into a calculation
    room = ""
    if FILL_LAST and cur and cur[-1].get("pitch"):
        s = cur[-1]
        room = f", 마지막 쪽 공백 {s['tail_gap']}% 약 {max(0, int((s['tail_gap'] - BOTTOM_MARGIN_PCT) / s['pitch']))}줄 남음"
    print(f"{name}: 조판 {'통과' if not bad else str(len(bad)) + '건'}  ({len(cur)}쪽{room})")
    for b in bad:
        print("  -", b)
    if bad:
        print("  의도한 변경이면 --update 로 기준선을 갱신한다")
    return not bad


if __name__ == "__main__":
    up = "--update" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(0 if all([main(p, up) for p in args]) else 1)
