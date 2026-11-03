#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""일반 경로 이력서의 개요 그림 둘(경력 시간축, 계층도)을 프로필에서 그린다.

기본 판의 그림(src/infographic.py)과 같은 크기, 글꼴, 색, 막대 꼴로 그린다. 기본 판 코드는 회사 이름으로 막대 색을 고르고 해 범위를
한 경력에 맞춰 손으로 정해 두어 그대로 쓰지 않고, 그리는 방식만 옮겨 데이터는 프로필에서 읽는다.
기본 판 그림 코드는 건드리지 않는다(기본 문서는 기준선이 바이트까지 본다).

2026-10-30 검토 반영: 기간이 겹치는 경력은 줄을 나누고(서로 가렸다), 이름표는 막대 안, 오른쪽 빈자리, 왼쪽 빈자리 순으로 둔다(막대 위에 두면
윗줄 글자와 겹쳤다). 들어갈 자리가 없으면 줄여 쓰고 알린다. 연월은 '2022.03', '2022-03', '2022년 3월' 을 읽고, 못 읽는 항목은 빼고 알린다
(빌드 전체가 멈추지 않게). 밝은 색 묶음(mono)은 짙은 색을 고른다

  python3 src/generic_figs.py <프로필.json> <out 이름> [ko|en]   -> output/_fig_generic/<out>_timeline[_en].png, <out>_stack[_en].png
  프로필 칸: roles[].start/end, education[].start/end, service(선택) {label, start, end}, summary.layers [[계층, 기술, 자리], ...]
  끝(end): null 이면 재직 중(오늘까지), 빈 글이거나 칸이 없으면 모름(시작 해 안에서 짧게)
"""
import datetime  # 재직 중 막대의 끝
import json  # 프로필, 색 묶음
import os  # 환경 변수
import pathlib  # 경로
import re  # 연월 읽기
import sys  # 인자

from PIL import Image, ImageDraw, ImageFont  # 그리기

ROOT = pathlib.Path(__file__).resolve().parent.parent  # 저장소 뿌리
OUT = ROOT / "output" / "_fig_generic"  # 일반 경로 그림(내 그림 output/_fig 와 섞이지 않게)
FD = str(ROOT / "fonts") + "/"  # Pretendard
S = 4  # 그리는 배율. 문서에는 1/S 크기로 들어간다(기본 판과 같다)
W = 694 * S  # 본문 폭 10406 twips = 694 px(96 dpi)
NAVY, INK, GREY, FAINT, TINT = (31, 58, 95), (31, 31, 31), (107, 107, 107), (200, 205, 212), (232, 238, 245)  # 기본 판과 같은 색
LABELS = {"ko": ("경력", "학력", "병역"), "en": ("Career", "Study", "Service")}  # 줄 이름
WARN = []  # 그리며 생긴 알림(빠진 항목, 줄인 이름표)


def hex_rgb(h):
    h = str(h or "").lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if re.fullmatch(r"[0-9A-Fa-f]{6}", h) else None


def theme_navy():
    """막대 바탕색. 색 묶음 파일(RESUME_THEME_FILE)이나 설정의 theme 이 내장 navy 가 아니면 그 묶음의 이름 칸 색(theme_load.js 와 같은 규칙).
    이름 칸 색이 밝은 묶음(mono 의 E4E4E4)은 절 제목, 강조 색 가운데 짙은 것을 쓴다(밝은 막대에 밝은 글자가 찍혔다)"""
    name = os.environ.get("RESUME_THEME") or os.environ.get("GENERIC_THEME") or "navy"
    themes = json.loads((ROOT / "src" / "themes.json").read_text(encoding="utf-8"))
    if os.environ.get("RESUME_THEME_FILE"):
        themes.update(json.loads(pathlib.Path(os.environ["RESUME_THEME_FILE"]).read_text(encoding="utf-8")))
    elif name == "navy":  # 내장 navy 는 기본 판 그림과 같은 색
        return NAVY
    t = themes.get(name)
    if not t:
        raise SystemExit(f"모르는 색 묶음 '{name}'")
    for key in ("nameFill", "sec", "acc"):  # 짙은 것부터
        c = hex_rgb(t.get(key))
        if c and (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) < 140:
            return c
    return INK


def font(px, bold=False):
    return ImageFont.truetype(FD + ("Pretendard-Bold.ttf" if bold else "Pretendard-Regular.ttf"), round(px * S))


def mix(c, t):
    """c 를 흰색 쪽으로 t 만큼 섞는다"""
    return tuple(round(a + (255 - a) * t) for a in c)


def ym(s):
    """연월 -> 해(소수). '2022.03', '2022-03', '2022/3', '2022년 3월', '2022'. 못 읽으면 None"""
    m = re.search(r"((?:19|20)\d{2})(?:\s*[.\-/년]\s*(\d{1,2}))?", str(s or ""))
    if not m:
        return None
    mon = int(m.group(2)) if m.group(2) and 1 <= int(m.group(2)) <= 12 else 1
    return int(m.group(1)) + (mon - 1) / 12


def now_y():
    t = datetime.date.today()
    return t.year + (t.month - 1) / 12


def span(x):
    """항목의 (시작, 끝) 해. 끝이 null 이면 오늘, 비었거나 없으면 시작 해 안에서 짧게. 못 읽으면 None"""
    a = ym(x.get("start"))
    if a is None:
        return None
    e = x.get("end", "")
    b = now_y() if e is None else (ym(e) if e else min(now_y(), a + 0.5))
    if b is None or b < a:
        return None
    return a, b


def lanes(items):
    """기간이 겹치는 항목을 줄로 나눈다(앞 줄의 마지막 막대가 끝난 뒤에 시작하면 그 줄에). [(줄 번호, 항목, (시작, 끝)), ...]"""
    ends, out = [], []
    for it, (a, b) in sorted(items, key=lambda x: x[1][0]):
        for i, e in enumerate(ends):
            if a >= e + 1 / 24:
                ends[i] = b
                out.append((i, it, (a, b)))
                break
        else:
            ends.append(b)
            out.append((len(ends) - 1, it, (a, b)))
    return out, max(1, len(ends))


def timeline(prof, lang, path, navy):
    """경력, 학력(, 병역) 시간축. 해 범위는 데이터에서. 경력은 최근일수록 짙게. 겹치는 기간은 줄을 나눈다"""
    def collect(xs, what):
        got = []
        for x in xs or []:
            if not isinstance(x, dict) or not x.get("start"):
                continue
            sp = span(x)
            if sp is None:
                WARN.append(f"{what} '{x.get('org') or x.get('school') or x.get('label') or '?'}' 의 기간을 읽지 못해 그림에서 뺐다({x.get('start')} ~ {x.get('end')})")
                continue
            got.append((x, sp))
        return got

    roles = collect(prof.get("roles"), "경력")
    edus = collect(prof.get("education"), "학력")
    svc = collect([prof.get("service")] if isinstance(prof.get("service"), dict) else [], "병역")
    if not roles and not edus:
        return None
    allsp = [sp for _, sp in roles + edus + svc]
    t0, t1 = int(min(a for a, _ in allsp)), max(b for _, b in allsp) + 0.4
    role_l, nr = lanes(roles)
    edu_l, ne = lanes(edus) if edus else ([], 0)
    svc_l, ns = lanes(svc) if svc else ([], 0)
    LH_C, LH_S, GAP = 32, 20, 4  # 경력 줄, 학력·병역 줄 높이, 줄 사이
    blocks, y = [], 14  # (이름, 첫 줄 y, 줄 높이, 줄 수, 줄 배치)
    for key, lay, n, h in (("career", role_l, nr, LH_C), ("edu", edu_l, ne, LH_S), ("svc", svc_l, ns, LH_S)):
        if n:
            blocks.append((key, y, h, n, lay))
            y += n * (h + GAP) + 10
    H = (y + 22) * S
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    L, R = 54 * S, 8 * S

    def X(t):
        return L + (t - t0) / (t1 - t0) * (W - R - L)

    axis_y = H - 18 * S
    step = 1 if t1 - t0 <= 14 else 2  # 해가 많으면 두 해마다 눈금
    for yr in range(t0, int(t1) + 1, step):  # 연도 눈금과 옅은 세로선
        x = X(yr)
        d.line([(x, 8 * S), (x, axis_y)], fill=(238, 238, 238), width=S)
        tw = d.textlength(str(yr), font=font(10))
        d.text((x - tw / 2, axis_y + 4 * S), str(yr), fill=GREY, font=font(10))
    d.line([(L, axis_y), (W - R, axis_y)], fill=FAINT, width=S)
    names = dict(zip(("career", "edu", "svc"), LABELS[lang]))
    recency = {id(it): i for i, (it, _) in enumerate(sorted(roles, key=lambda x: x[1][0], reverse=True))}

    for key, by, h, n, lay in blocks:
        d.text((4 * S, (by + (n * (h + GAP) - GAP) / 2 - 7) * S), names[key], fill=navy, font=font(12, True))
        per_lane = {}
        for lane, it, sp in lay:
            per_lane.setdefault(lane, []).append((it, sp))
        for lane, bars in per_lane.items():
            bars.sort(key=lambda x: x[1][0])
            yy = by + lane * (h + GAP)
            for k, (it, (a, b)) in enumerate(bars):
                x0, x1 = X(a), max(X(a) + 2 * S, X(b) - 1.5 * S)
                if key == "career":
                    color, label, sub = mix(navy, min(.70, recency[id(it)] * .16)), it.get("org", ""), it.get("title", "")
                elif key == "edu":
                    color, label, sub = mix(GREY, .62), " ".join(v for v in (it.get("school", ""), it.get("degree", "")) if v), ""
                else:
                    color, label, sub = mix(GREY, .70), it.get("label", ""), ""
                d.rounded_rectangle([x0, yy * S, x1, (yy + h) * S], radius=3 * S, fill=color)
                f, fs = font(12 if key == "career" else 11, True), font(9.5)
                sub = sub if key == "career" else ""
                tw = max(d.textlength(label, font=f), d.textlength(sub, font=fs) if sub else 0)
                left_free = X(bars[k - 1][1][1]) + 6 * S if k else L  # 왼쪽 빈자리의 시작
                right_free = X(bars[k + 1][1][0]) - 6 * S if k + 1 < len(bars) else W - R  # 오른쪽 빈자리의 끝
                pad = 4 * S
                if x1 - x0 - 2 * pad >= tw:  # 막대 안
                    tx, fill = x0 + pad, ("white" if sum(color) < 450 else navy)
                elif right_free - (x1 + pad) >= tw:  # 막대 오른쪽 빈자리
                    tx, fill = x1 + pad, INK
                elif (x0 - pad) - left_free >= tw:  # 막대 왼쪽 빈자리
                    tx, fill = x0 - pad - tw, INK
                else:  # 자리가 없다: 막대와 오른쪽 빈자리를 합친 폭에 맞춰 줄인다
                    room = max(x1 - x0 - 2 * pad, right_free - (x1 + pad))
                    tx, fill = (x0 + pad, ("white" if sum(color) < 450 else navy)) if x1 - x0 - 2 * pad >= right_free - (x1 + pad) else (x1 + pad, INK)
                    while label and d.textlength(label + "…", font=f) > room:
                        label = label[:-1]
                    label = (label + "…") if label else ""
                    sub = ""
                    WARN.append(f"시간축 이름표 '{it.get('org') or it.get('school') or it.get('label')}' 를 줄였다(들어갈 자리가 좁다)")
                ty = yy + (h - (25 if sub else 13)) / 2
                d.text((tx, ty * S), label, fill=fill, font=f)
                if sub:
                    d.text((tx, (ty + 13.5) * S), sub, fill=(fill if fill != INK else GREY), font=fs)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, dpi=(96 * S, 96 * S))
    return path


def stack(prof, lang, path, navy):
    """계층도(기본 판 stack 과 같은 꼴): 왼쪽 띠에 계층 이름, 오른쪽에 기술과 그 일을 한 자리. 아래로 갈수록 짙게"""
    layers = (prof.get("summary") or {}).get("layers") or []
    layers = layers.get(lang, []) if isinstance(layers, dict) else layers
    layers = [r for r in layers if isinstance(r, (list, tuple)) and r]
    if not layers:
        return None
    n = len(layers)
    row, gap = 38, 4
    H = (row * n + gap * (n - 1)) * S
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    # 왼쪽 칸 폭. 영문 계층 이름도 한 줄에 들도록 infographic.py 와 같게 둔다
    lw = int(W * 0.27)
    for i, item in enumerate(layers):
        name, tech, where = [str(v) for v in (list(item) + ["", "", ""])[:3]]
        y0 = i * (row + gap) * S
        y1 = y0 + row * S
        # 같은 폭의 칸(2026-11-03 기본 이력서, 포트폴리오와 같은 꼴). 층이 많아도 색이 음수로 가지 않게 0 에서 멈춘다
        c = mix(navy, max(0, .30 - i * .075))
        d.rounded_rectangle([0, y0, lw, y1], radius=3 * S, fill=c)
        d.text((8 * S, y0 + 11 * S), name, fill="white", font=font(12.5, True))
        d.rounded_rectangle([lw + 10 * S, y0, W, y1], radius=3 * S, fill=TINT)
        d.text((lw + 18 * S, y0 + 4 * S), tech, fill=navy, font=font(11.5, True))
        d.text((lw + 18 * S, y0 + 21 * S), where, fill=GREY, font=font(10.5))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, dpi=(96 * S, 96 * S))
    return path


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    prof = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    out, lang = sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "ko")
    navy = theme_navy()
    suffix = "_en" if lang == "en" else ""
    for kind, fn in (("timeline", timeline), ("stack", stack)):
        p = OUT / f"{out}_{kind}{suffix}.png"
        p.unlink(missing_ok=True)  # 지난 그림(프로필에서 칸을 지웠으면 그림도 없어야 한다)
        try:
            made = fn(prof, lang, p, navy)
        except Exception as e:  # 그림 하나가 죽어도 이력서 빌드는 이어 간다(그림만 빠진다)
            WARN.append(f"{kind} 그림을 그리지 못했다: {type(e).__name__}: {e}")
            made = None
        print(kind, made.name if made else "없음")
    for w in WARN:
        print("  알림: " + w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
