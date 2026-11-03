#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
조판 회귀 검사. 렌더한 페이지를 기준선과 대조한다.

verify.py 와 check_facts.py 는 텍스트만 본다. 라벨이 두 줄로 넘어가거나,
회사 머리글만 페이지 끝에 남는 것은 텍스트로 드러나지 않아 지금까지 사람이
렌더해서 눈으로 찾아야 했다.

마지막 페이지가 얼마나 찼는지는 검사하지 않는다. 그것을 검사하면 페이지 수에
상한을 두는 것과 같아진다.

두 가지를 한다.
  1. 기준선 대조   페이지 이미지 해시가 바뀌면 알린다. 의도한 변경이면 --update
  2. 규칙 검사     기준선과 무관하게 항상 본다 (아래 상수)

렌더는 결정적이다. 같은 docx 를 두 번 변환해 페이지 해시가 일치하는 것을
2026-09-03 에 확인했다. 해시가 흔들리면 이 검사가 아니라 렌더를 먼저 의심한다.

사용:
  python3 src/check_render.py output/이력서.pdf
  python3 src/check_render.py output/이력서.pdf --update    # 기준선 갱신
"""
import sys, json, re, hashlib, math, subprocess, tempfile, pathlib

DPI = 100
ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = ROOT / "render-baseline"

# 규칙 검사 임계값
#
# **마지막 페이지 여백은 검사하지 않는다.** 본문이 끝나는 자리가 곧 마지막 장이고,
# 그것을 채우려면 내용을 줄이거나 여백을 깎는 수밖에 없다. 쪽수에는
# 상한을 두지 않는다. 2026-09-04 에 이 검사를 지웠다.
# 이 검사가 있는 동안 그것을 통과시키려고 하단 여백을 0.65인치까지 깎고
# 핵심 역량 항목 둘을 합쳤다. 검사가 규칙을 어기게 만든 것이라 원인을 지운다.
#
# 중간 페이지 여백은 계속 본다. 문서 한가운데가 비는 것은 끝나서가 아니라
# keepNext 나 표가 잘못 묶여 생긴 조판 사고이기 때문이다.
SHORT_DOC_PAGES = 12   # 이 쪽수 이하를 짧은 문서로 본다
# 짧은 문서 중간 페이지 하단 공백 상한 (%). 프로젝트 머리(번호, 제목, 부제)와
# 첫 라벨 행은 keepNext 로 묶여 있어 통째로 다음 장에 넘어간다. 그 덩어리가
# 한 쪽의 20% 가까이 되므로 18 로는 만족시킬 방법이 없다. 22 로 올렸다.
# 진짜 구멍(30% 이상)은 여전히 잡는다
MAX_MID_GAP = 22
# 긴 문서 중간 페이지 하단 공백 상한 (%). 35 는 표 행이 두세 줄이던 시절 값이고,
# 영문 대장의 수상 표는 기관명이 길어 한 행이 대여섯 줄이다. 절 제목과 첫 행을 함께
# 넘기면(keepNext) 38% 가 남는데 그건 사고가 아니라 옳은 동작이다. 42 로 올렸다.
# 절반 넘게 빈 중간 페이지는 여전히 잡는다
LONG_MID_GAP = 42
# 쓰는 중인 공고별 경력기술서(--fill-last)는 마지막 쪽 하단 공백도 본다.
#, 이어 "…". 09-04 에 지운 검사와
# 방향이 반대다. 그때는 통과시키려고 여백을 깎고 항목을 합쳤다. 이 검사의 해결은 대장 사실로 채우는 것 하나뿐이고 실패 문구에 적는다.
# 기본판과 옛 판, 라벨형 옛 이력서에는 걸지 않는다(pipeline.py)
FILL_LAST_MAX = 12
# 아래 여백 1080 twips(54pt)가 A4 높이 841.9pt 에서 차지하는 몫. 마지막 쪽에 남은 줄을 셀 때 본문이 내려갈 수 있는 끝이다
BOTTOM_MARGIN_PCT = 6.4
MIN_TOP_INK = 3        # 페이지 첫 줄이 이보다 얇으면 흘러넘친 조각으로 본다 (줄 수)
COVER_MAX_LINES = 12   # 첫 장이 이보다 적은 줄이면 표지로 본다


def wrapped_labels(pdf):
    """조판이 그린 라벨이 한 줄에 온전히 남았는지 본다.

    라벨 열이 좁으면 '장애 대응과 근본원인 분석' 이 '장애 대응과 근본원인' 과
    '분석' 로 갈라진다. 텍스트만 보면 갈라진 조각이 새 라벨처럼 보여서 구분되지
    않으므로, 조판이 실제로 그린 목록(<이름>.labels.json)을 기준으로 맞춘다.
    검사기가 목록 사본을 들고 있으면 내용이 바뀔 때 조용히 낡는다.
    """
    labels_file = pathlib.Path(pdf).with_suffix(".labels.json")
    if not labels_file.exists():
        # 조판이 목록을 안 내보냈다. 검사를 조용히 건너뛰면 안 된다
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

    # 라벨이 접히지 않아도 탭 정지를 넘기면 본문이 다음 정지로 밀린다. 그 줄만
    # 본문이 오른쪽으로 튀는데 위 검사로는 안 잡힌다. 2026-09-04 에 'Long Context'
    # 가 그랬다. -layout 의 글자 열은 한글이 두 칸을 차지해 자리 비교에 못 쓴다.
    # -bbox-layout 의 실제 x 좌표로 본다
    tab_file = pathlib.Path(pdf).with_name(pathlib.Path(pdf).stem + ".labels-tab.json")
    if not tab_file.exists():
        return bad + [f"탭 라벨 목록 {tab_file.name} 이 없어 탭 넘침 검사를 못 함"]
    tabs = set(json.loads(tab_file.read_text(encoding="utf-8")))
    xml = subprocess.run(["pdftotext", "-bbox-layout", pdf, "-"],
                         capture_output=True, text=True).stdout
    # 한 시각적 줄이 큰 공백에서 <line> 두 개로 갈린다. 밀린 본문이 바로 그
    # 두 번째 조각이라 합치지 않으면 넘침을 못 본다. yMin 으로 묶는다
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
        # 라벨 줄은 왼쪽 여백에서 시작한다. 표 설명 칸(x=136 부근)에도 라벨과
        # 같은 낱말로 시작하는 줄이 있어 그것까지 세면 거짓 실패가 난다
        if float(ws[0][0]) > 45:
            continue
        for k in (1, 2):
            if len(ws) > k and " ".join(t for _, t in ws[:k]) in tabs:
                starts.setdefault(round(float(ws[k][0])), []).append(
                    " ".join(t for _, t in ws[:k]))
                break
    if starts:
        # 가장 많이 쓰인 자리가 탭 정지다. 그보다 왼쪽에서 시작하는 줄은 라벨과
        # 같은 낱말로 시작하는 본문 줄이라 넘어간다. 오른쪽으로 밀린 것만 본다
        stop = max(starts, key=lambda k: len(starts[k]))
        for xpos, labs in starts.items():
            if xpos > stop + 4:
                bad.append(f"라벨 {sorted(set(labs))} 이 탭 정지를 넘겨 본문이 "
                           f"x={xpos} 에서 시작 (탭 정지는 x={stop})")
    return bad


def render(pdf, outdir):
    # 무압축 PPM 으로 받는다. PNG 로 받으면 pdftoppm 이 압축하는 데 21개 문서에 23초를 썼다(2026-10-14 측정, PPM 은 2.4초).
    # 화소는 같다. 해시는 PPM 파일 바이트(머리 + RGB)의 md5 라 PNG 시절 기준선과는 값이 다르다. 그때 기준선을 한 번 다시 썼고
    # 해시 말고 다른 수치(top, bottom, lines, tail_gap)는 한 쪽도 달라지지 않은 것을 확인했다
    subprocess.run(["pdftoppm", "-r", str(DPI), pdf, str(outdir / "p")], check=True)
    return sorted(outdir.glob("p-*.ppm"))


# 밝기 170 미만(글자 잉크)을 1 로 바꾸는 표. 행마다 짝수 열의 잉크 화소 수를 bytes.translate 와 count 로 센다.
# 화소를 하나씩 읽던 반복문이 21개 문서에 30초였다(2026-10-14 측정). 세는 대상(짝수 열, 170 미만)은 그대로다
_DARK = bytes(1 if v < 170 else 0 for v in range(256))


def page_stats(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    w, h = im.size
    data = im.tobytes()
    rows = [data[y * w:(y + 1) * w:2].translate(_DARK).count(1) for y in range(h)]
    # 세로 쪽(이력서)은 바닥글 자리(아래 50pt)를 본문으로 치지 않는다. 2026-11-02 이름 바닥글이 굵어 잉크로 잡히자 모든 쪽 끝이 바닥글이 되어
    # 마지막 쪽 공백 15%가 4.9%로 나왔다. 본문은 아래 여백 54pt 위에서 끝나므로 이 선을 넘지 않는다(겹침은 footer_clearance가 본다)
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
        # 줄 간격(가운데값, 쪽 높이에 대한 %). 마지막 쪽에 몇 줄이 남았는지 셈하는 데만 쓰고 기준선 대조에는 쓰지 않는다
        "pitch": round(100 * gaps[len(gaps) // 2] / h, 2) if gaps else 0,
    }


def collect(pdf):
    with tempfile.TemporaryDirectory() as d:
        return [page_stats(p) for p in render(pdf, pathlib.Path(d))]


def footer_clearance(pdf, floor=5.0):
    """본문 마지막 줄과 쪽번호가 붙지 않았는지 좌표로 본다.

    docx 의 하단 여백이 footer 위치보다 작으면 본문이 쪽번호 영역으로 흘러 들어간다.
    조판은 정상으로 보이고 검사도 통과하는데 렌더에서만 둘이 겹친다. 2026-09-05 에
    bottom 이 170 twips 라 대장 7쪽과 영문 이력서 1쪽에서 실제로 닿아 있었다.
    """
    xml = subprocess.run(["pdftotext", "-bbox-layout", pdf, "-"],
                         capture_output=True, text=True).stdout
    out = []
    for i, body in enumerate(re.findall(r"<page[^>]*>(.*?)</page>", xml, re.S), 1):
        ls = sorted((float(m.group(2)), float(m.group(4)), float(m.group(3)) - float(m.group(1)))
                    for m in re.finditer(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)"', body))
        if len(ls) < 2:
            continue
        # 바닥글은 한 줄이라도 글자 묶음이 둘일 수 있다(왼쪽 이름, 오른쪽 쪽번호). 같은 높이의 묶음은
        # 바닥글로 함께 치고 그 위 줄과 잰다. 그러지 않으면 바닥글끼리 겹쳤다고 잡는다
        # 글꼴이 달라 두 묶음의 윗선이 2pt 쯤 어긋나므로 4pt 안쪽은 같은 줄로 본다
        # 폭이 좁은 묶음(150pt 미만)만 바닥글로 친다. 본문 줄이 내려와 겹치면 폭이 넓어 여기 안 들고 잡힌다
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
    """수와 단위가 줄바꿈으로 갈렸는지 본다.

    "…" 처럼 숫자로 줄이 끝나고 다음 줄이 단위로 시작하면
    한글 조판에서 잘못된 것이다. 텍스트로는 안 보이고 좌표로만 드러난다.
    2026-09-06 에 경력 라벨 하나에서 실제로 나왔다.
    """
    xml = subprocess.run(["pdftotext", "-bbox-layout", pdf, "-"],
                         capture_output=True, text=True).stdout
    # `\b` 는 한글 뒤에서 안 먹는다. "…"와 "…" 이 둘 다 낱말 문자라 경계가
    # 서지 않아 "…" 같은 진짜 갈림을 통째로 놓쳤다(2026-09-07 확인).
    # 단위 뒤가 한글이 아니거나, 조사면 잡는다. "…", "…", "…" 처럼
    # 단위 글자로 시작하는 낱말은 조사 목록에 없어 걸리지 않는다
    UNITS = "시간|회|건|대|장|개|명|쪽|종|배|초|분|주|월|년|행|번|권|편"
    JOSA = "을|를|이|가|은|는|과|와|씩|째|당|짜리|밖에|만큼|뿐"
    unit = rf"^(?:{UNITS})(?:(?![가-힣])|(?={JOSA}))"
    out = []
    for i, body in enumerate(re.findall(r"<page[^>]*>(.*?)</page>", xml, re.S), 1):
        # 같은 y 에 조각이 여럿이면 x 로 이어 읽어야 한다. (y, 글자) 로 정렬하면
        # 회사명과 설명이 가나다순으로 뒤집혀 인접 비교가 어긋난다. 2026-09-06 에
        # 대장 5쪽의 "…" 을 이 이유로 놓쳤다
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
        # 표지는 원래 비어 있다. 첫 장이고 줄 수가 적으면 여백 규칙에서 뺀다
        if i == 1 and s["lines"] <= COVER_MAX_LINES:
            continue
        # 마지막 장은 보지 않는다. 위 주석 참조. 단 --fill-last 면 FILL_LAST_MAX 로 본다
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
    """경력기술서형 공고별 판의 경력요약 표는 1쪽 안에 끝나야 한다.

    2026-10-18 범용 AI 인프라 영문판에서 표가 1쪽과 2쪽으로 쪼개진 것을 렌더에서 봤다. 규칙은 있었지만
    재는 검사가 없어서 앞선 공고별 영문판도 쪼개진 채 나갔다. 2쪽에서 학력 절 제목보다 앞에 기간(2020.01 - 2021.02 꼴)이
    있으면 경력요약 행이 넘어온 것이다. --fill-last(쓰는 중인 공고별 판)일 때만 본다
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

    # 쓰는 중인 공고별 판은 마지막 쪽에 몇 줄이 더 들어가는지 함께 알린다. 쪽 채움을 고쳐 보며 맞추던 것을 셈으로 바꾼다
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
