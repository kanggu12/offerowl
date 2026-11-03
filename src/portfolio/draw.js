// 포트폴리오 그림 도구. 모든 그림을 이력서 테마의 벡터(SVG)로 새로 그린다.
// 원본(resume-assets/portfolio/)은 구조와 이름을
// 따오는 데만 쓴다. 화면 속 수치와 사람 이름은 옮기지 않는다. 값은 막대, 선, 진행 막대로 추상화하고 메뉴와 카드 이름 같은
// 정보 구조만 살린다.
//
// 글자는 SVG 라 자동 줄바꿈이 없다. 칸에 들어가는 글자에는 data-maxw를 달아 두고, 브라우저 측정(deck.js PROBE)이
// 실제 글자 폭이 그보다 크면 넘침으로 잡는다.

const C = {
  navy: "#1B2E4B", blue: "#2F6EBA", band: "#EEF3F9", key: "#F5F8FC", rule: "#C9D4E3", ink: "#1F1F1F",
  body: "#333333", grey: "#6B6B6B", faint: "#9A9A9A", line: "#D8D8D8", hl: "#FFF0A0", white: "#FFFFFF",
  // 같은 계열의 단계. 차트와 계층 구분에만 쓴다. n3은 2026-10-15 #6B819F에서 한 단계 짙게 했다(흰 글자 대비 4.0 -> 5.0,
  // 흰 바탕 위 n3 글자도 4.5를 넘는다. 덱 검사의 '명도 대비' 가 잰다)
  n2: "#3A5578", n3: "#5B7290", b2: "#6E9BD1", b3: "#A9C3E4", b4: "#D5E2F2",
  // 범주 구분 보조 색 둘. 파랑(blue), 주황(a2), 청록(t2) 세 색이 범주 구분 한 벌이다.
  // 셋은 색약 시뮬레이션 포함 모든 쌍이 구분되고(OKLab 9.7 이상) 흰 바탕 대비 3:1을 넘는다(dataviz validate_palette, light, --pairs all).
  // 단계: teal, amber는 흰 글자를 얹는 진한 칠(대비 5.2), t2, a2는 글자 없는 표식(막대, 칸), t3, a3는 남색 글자를 얹는 옅은 칠,
  // t4, a4는 묶음 바탕(흰색과 색차 9.3, 7.6). 색으로 뜻을 나누면 그림 안에 범례나 이름표로 그 뜻을 적는다
  // 파랑 범주의 묶음 바탕(b5)과 그 위 글자(b1). b4 위 파랑 글자는 3.94:1로 모자랐다(덱 검사 '명도 대비')
  b1: "#24599A", b5: "#E6EFF9",
  teal: "#137A63", t2: "#1A9C7E", t3: "#A3DCC8", t4: "#E1F3EC",
  amber: "#A9561B", a2: "#D97A2B", a3: "#F2C9A2", a4: "#FBEEE2",
};
// 바탕 단계. 밝은 바탕 넷(흰색, 그림 틀 paper #F4F6FA, band, key)은 서로 색차(CIEDE2000)가 0.6~4.2 라 바로 겹치면 상자가 사라진다
// (band가 paper 위에서 1.6).
// 그림 틀 위 상자는 흰 바탕에 rule 테두리, 흰 판 위 상자는 band(테두리 없이 4.2) 또는 흰 바탕에 rule 테두리, band와 key 위 상자는 흰 바탕에
// rule 테두리. key는 흰 판 위에서 2.6이라 상자 바탕으로 쓰지 않는다(묶음 바탕은 테두리와 함께). 선은 rule보다 옅게 쓰지 않는다(band 선은 안 보임).
// 덱 검사 '바탕 대비'(check_contrast.py)가 잰다
// 칠한 바탕 위 글자색: 밝은 바탕(b2, b3, b4, band)이면 남색, 어두운 바탕이면 흰색. 흰 글자는 휘도 0.18 아래에서, 남색 글자는
// 0.3 위에서 대비 4.5를 넘는다(b2 위 흰 글자가 2.9:1 이었다)
const lumHex = h => { const v = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(c => c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
C.on = fill => /^#[0-9A-Fa-f]{6}$/.test(fill) && lumHex(fill) > 0.24 ? C.navy : C.white;

const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
// 영문판에서는 그림 글자와 글자 폭을 영문으로 바꿔 잰다(i18n.js). 국문판에서는 그대로다
const { tr, LANG } = require("./i18n");
const r1 = v => Math.round(v * 10) / 10;

// 글자 폭. Pretendard 글꼴 파일의 글리프 폭으로 잰다(opentype.js). 2026-10-14 까지는 글자 종류별 어림값을 썼는데
// 한글을 8% 크게 잡아 상자 배치가 실제와 어긋났다. 굵기는 true/700, "semi"/600, 그 밖은 400
const path = require("path");
const opentype = require("opentype.js");
const FONT_DIR = path.join(__dirname, "..", "..", "fonts");
const FONTS = { 400: opentype.loadSync(path.join(FONT_DIR, "Pretendard-Regular.ttf")),
  600: opentype.loadSync(path.join(FONT_DIR, "Pretendard-SemiBold.ttf")), 700: opentype.loadSync(path.join(FONT_DIR, "Pretendard-Bold.ttf")) };
const weightOf = b => b === true || b === 700 || b === "bold" ? 700 : b === "semi" || b === 600 ? 600 : 400;
// em 칸 가운데에서 alphabetic 기준선까지(글자 크기 배). dominant-baseline central과 같은 자리지만 크롬은 central을 화면 크기에서
// 반올림한 글꼴 수치로 잡아, 그림이 줄어든 배율과 글자 크기에 따라 글자가 0.5px까지 오르내렸다(2026-10-15 보정 페이지 계측).
// 기준선을 직접 계산해 alphabetic으로 찍으면 어느 배율에서도 같은 자리다
const CENTRAL = (FONTS[400].ascender + FONTS[400].descender) / 2 / FONTS[400].unitsPerEm;
const r2 = v => Math.round(v * 100) / 100;
// 글자 잉크의 위아래 끝(기준선 기준, 아래가 +). 라틴 아래 획(g, j, p, q, y, 괄호 등)은 빼서 광학 가운데를 잡는다
const DESC = new Set("gjpqy,;()[]{}/|_@$Q");
function inkV(s, size, bold) {
  const f = FONTS[weightOf(bold)], k = size / f.unitsPerEm;
  let top = -Infinity, bot = Infinity;
  for (const ch of String(tr(s, true))) {
    if (!ch.trim()) continue;
    const bb = f.charToGlyph(ch).getBoundingBox();
    if (bb.y2 <= bb.y1) continue;
    top = Math.max(top, bb.y2);
    if (!DESC.has(ch)) bot = Math.min(bot, bb.y1);
  }
  if (top === -Infinity) return [-0.7 * size, 0];
  if (bot === Infinity) bot = 0;
  return [-top * k, -bot * k];
}
// 덱 측정(deck.js PROBE)이 쓰는 글자 윤곽 경계 표. chars의 글자마다 굵기별 [폭, xMin, xMax, yMin, yMax](글꼴 단위, 위가 +).
// 브라우저 canvas의 잉크 수치는 정수로 반올림되어 1px 안쪽 판정에 못 쓴다
function glyphTable(chars) {
  const w = {};
  for (const [k, f] of Object.entries(FONTS)) {
    const t = {};
    for (const ch of chars) {
      const g = f.charToGlyph(ch);
      if (!g || g.index === 0) continue;
      const bb = g.getBoundingBox();
      t[ch] = [g.advanceWidth, bb.x1, bb.x2, bb.y1, bb.y2].map(v => Math.round(v));
    }
    w[k] = t;
  }
  return { upm: FONTS[400].unitsPerEm, w };
}
// 여러 줄을 한 덩어리로 세로 가운데에 놓는다. lines = [[글, 크기, 굵기], ...], gaps = 줄 가운데 사이 간격(줄 수 - 1개).
// 첫 줄 잉크 위 끝에서 끝 줄 잉크 아래 끝(라틴 아래 획 제외)까지의 가운데가 cy에 오는 줄별 y(P.text의 y)를 돌려준다
function stackY(cy, lines, gaps = []) {
  const ys = [0]; gaps.forEach(g => ys.push(ys[ys.length - 1] + g));
  const [s0, z0, b0] = lines[0], [s1, z1, b1] = lines[lines.length - 1];
  const top = CENTRAL * fsz(z0) + inkV(s0, fsz(z0), b0)[0];
  const bot = ys[ys.length - 1] + CENTRAL * fsz(z1) + inkV(s1, fsz(z1), b1)[1];
  const sh = cy - (top + bot) / 2;
  return ys.map(v => v + sh);
}
function tw(s, size, bold, ls = 0) {
  const str = String(tr(s, true));
  return FONTS[weightOf(bold)].getAdvanceWidth(str, size) + (ls ? ls * Math.max(0, [...str].length - 1) : 0);
}

// 그림 속 글자의 최소 크기(그림 좌표). 왼쪽 큰 그림은 틀 안쪽 여백(6px)과 프로젝트 머리 때문에 0.87 배 남짓으로 놓여 10이 화면에서 8.7px이다.
// 를 듣고 검사기(작은 글자 8.6px 미만)와 함께 넣었다. 8~9로 그린 글자가 400 곳이었다
const MIN_TEXT = 10;
const fsz = v => Math.max(v, MIN_TEXT);

// 영문판 그림 글자 맞춤. 영문은 같은 뜻이 국문보다 길어 칸(maxw)을 넘는다. 넘으면 MIN_TEXT까지 줄이고, 그래도 12% 안으로 넘치면
// 글자 폭을 그만큼 눌러 칸에 넣는다. 더 넘치면 그대로 두어 deck.js 측정이 넘침으로 잡게 한다(대응표에서 문장을 줄일 자리다).
// 국문판은 크기를 바꾸지 않는다
function fitEn(s, o) {
  const size = fsz(o.size ?? 11.5);
  if (LANG !== "en" || !o.maxw) return { size };
  const wt = o.bold ? true : o.semi ? "semi" : false, w = tw(s, size, wt, o.ls || 0);
  if (w <= o.maxw) return { size };
  const z = Math.max(MIN_TEXT, Math.floor(size * o.maxw / w * 10) / 10), w2 = tw(s, z, wt, o.ls || 0);
  return w2 <= o.maxw ? { size: z } : w2 <= o.maxw * 1.12 ? { size: z, len: r1(o.maxw - 0.5) } : { size: z };
}

const attrs = o => Object.entries(o).filter(([, v]) => v !== undefined && v !== null && v !== false)
  .map(([k, v]) => `${k}="${esc(v)}"`).join(" ");

const P = {
  rect: (x, y, w, h, o = {}) => `<rect ${attrs({ x: r1(x), y: r1(y), width: r1(w), height: r1(h), rx: o.r ?? 3, fill: o.fill ?? C.white,
    stroke: o.stroke ?? "none", "stroke-width": o.sw ?? 1, "stroke-dasharray": o.dash, opacity: o.op, "data-deco": o.deco ? 1 : undefined,
    // 상자 속 글자를 일부러 위에 붙이거나(top) 따로 배치한(free) 상자. 덱 측정의 세로 가운데 판정에서 뺀다(닿음은 그대로 잰다)
    "data-valign": o.valign })}/>`,
  circle: (cx, cy, r, o = {}) => `<circle ${attrs({ cx: r1(cx), cy: r1(cy), r: r1(r), fill: o.fill ?? C.white, stroke: o.stroke ?? "none",
    "stroke-width": o.sw ?? 1, opacity: o.op })}/>`,
  line: (x1, y1, x2, y2, o = {}) => `<line ${attrs({ x1: r1(x1), y1: r1(y1), x2: r1(x2), y2: r1(y2), stroke: o.stroke ?? C.rule,
    "stroke-width": o.sw ?? 1, "stroke-dasharray": o.dash, "marker-end": o.arrow ? `url(#ah-${o.arrow})` : undefined,
    "marker-start": o.arrow2 ? `url(#ah-${o.arrow2})` : undefined, "stroke-linecap": o.cap, "data-free": o.free ? 1 : undefined, "data-through": o.through ? 1 : undefined })}/>`,
  path: (d, o = {}) => { curvedArrowGuard(d, o); return `<path ${attrs({ d, fill: o.fill ?? "none", stroke: o.stroke ?? C.rule, "stroke-width": o.sw ?? 1,
    "stroke-dasharray": o.dash, "stroke-linejoin": "round", "stroke-linecap": o.arrow ? "butt" : "round", opacity: o.op,
    "marker-end": o.arrow ? `url(#ah-${o.arrow})` : undefined, "data-free": o.free ? 1 : undefined, "data-through": o.through ? 1 : undefined })}/>`; },
  // 다각형. 화살표 끝 맞춤과 검사가 상자로 알아본다(같은 모양을 path로 그리면 둘 다 못 본다)
  poly: (pts, o = {}) => `<polygon ${attrs({ points: pts.map(p => p.map(r1).join(",")).join(" "), fill: o.fill ?? C.white, stroke: o.stroke ?? "none",
    "stroke-width": o.sw ?? 1, "stroke-linejoin": "round" })}/>`,
  // 글자. y는 글자의 가운데(em 칸 가운데, 기준선은 CENTRAL로 계산). maxw를 주면 측정 대상. 크기는 MIN_TEXT 아래로 내려가지 않는다.
  // 2026-10-15 렌더 계측(도형 가운데와 글자 잉크 가운데를 같은 래스터에서 잼)으로 central은 띠, 상자 글자에서 0.1px 안팎으로 맞았다.
  // 어긋난 것은 배지와 알약이라 그 부품에서 고친다(D.num, D.mark, D.pill)
  text: (x, y, s, o = {}) => { const f = fitEn(s, o); return `<text ${attrs({ x: r1(x), y: r2(y + CENTRAL * f.size), "font-size": f.size, "font-weight": o.bold ? 700 : o.semi ? 600 : 400,
    fill: o.fill ?? C.ink, "text-anchor": o.anchor ?? "start", "letter-spacing": o.ls,
    "data-maxw": o.maxw ? r1(o.maxw) : undefined, opacity: o.op, textLength: f.len, lengthAdjust: f.len ? "spacingAndGlyphs" : undefined,
    // halo: 선 위에 놓인 글자를 읽히게 흰 외곽을 두른다
    stroke: o.halo ? "#FFFFFF" : undefined, "stroke-width": o.halo ? 4 : undefined, "paint-order": o.halo ? "stroke" : undefined,
    "stroke-linejoin": o.halo ? "round" : undefined })}>${splitSub(tr(s), f.size, o)}</text>`; },
};

// 그림 글자의 '이름  설명'(두 칸 띄움). SVG는 연속 공백을 한 칸으로 줄여 '사전 제어 행동 전에 방향을 제한' 처럼 한 문장으로 읽혔다
// (국문 26곳, 영문 14곳). 두 칸 뒤는 tspan으로 반 글자 띄우고 굵은 글이면 보통 굵기로 내린다. 색은 그대로 둔다
function splitSub(t, size, o) {
  const parts = String(t).split(/ {2,}/);
  if (parts.length < 2 || !parts[0].trim()) return esc(t);
  const w = o.bold || o.semi ? ' font-weight="400"' : "";
  // 앞 이름도 tspan으로 감싼다. 덱 검사(PROBE)는 tspan이 있는 글이면 tspan만 재므로 감싸지 않으면 앞 이름이 검사에서 빠진다
  return `<tspan>${esc(parts[0])}</tspan>` + parts.slice(1).map(p => `<tspan dx="${r1(size * 0.5)}"${w}>${esc(p)}</tspan>`).join("");
}

// 화살표 머리. 색마다 보통(7)과 작은 것(4.5). 작은 촉은 snapArrows가 짧은 화살표에 바꿔 단다
// 2026-10-16 보통 촉을 7에서 6.4로 줄였다. 상자 사이 틈에서 촉이 몸통보다 커 보였다
// 곡선 화살표는 마지막 마디가 직선이어야 한다(촉 길이의 1.2배 이상). 촉은 끝점의 접선 방향으로 서는데 곡선이 촉 밑에서 계속 휘면 선이
// 촉 옆구리로 삐져나온다(보험사 되돌림 화살표). 곡선 path는 snapArrows와
// 덱 화살표 검사가 보지 않아 빌드에서 막는다. 절대 좌표 명령(M L H V C Q A)만 쓴다
function curvedArrowGuard(d, o) {
  if (!o.arrow || !/[CcSsQqTtAa]/.test(d)) return;
  const segs = d.match(/[A-Za-z][^A-Za-z]*/g).map(t => [t[0], (t.slice(1).match(/-?\d*\.?\d+(?:e-?\d+)?/g) || []).map(Number)]);
  if (segs.some(([c]) => c !== c.toUpperCase())) throw new Error("곡선 화살표는 절대 좌표로 쓴다: " + d);
  let x = 0, y = 0, px = 0, py = 0;
  for (const [c, a] of segs) {
    px = x; py = y;
    if (c === "H") x = a[a.length - 1]; else if (c === "V") y = a[a.length - 1];
    else { x = a[a.length - 2]; y = a[a.length - 1]; }
  }
  const last = segs[segs.length - 1][0], need = 1.2 * HEAD * (o.sw ?? 1), len = Math.hypot(x - px, y - py);
  if (!"LHV".includes(last) || len < need) throw new Error(`곡선 화살표의 마지막 마디는 직선 ${need.toFixed(1)} 이상이어야 한다(지금 ${last} ${len.toFixed(1)}): ${d}`);
}
// 확대해 보니 둥근 선 끝이 촉의 뾰족한 끝 밖으로 튀어나와 점이 찍혀 있었다(refX 9는 촉 폭이 선 굵기보다 좁은 자리).
// 선 끝을 촉 안쪽(refX 7.5)에서 끝내고 끝 모양을 butt로 둔다. 촉도 틈에 비해 커서 줄였다
const HEAD = 5.4, HEAD_S = 3.9;
const DEFS = `<defs>${[["blue", C.blue], ["navy", C.navy], ["grey", C.faint]].map(([k, c]) => [["", HEAD], ["-s", HEAD_S]].map(([sfx, mw]) =>
  `<marker id="ah-${k}${sfx}" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="${mw}" markerHeight="${mw}" orient="auto-start-reverse">` +
  `<path d="M0,0 L10,5 L0,10 z" fill="${c}"/></marker>`).join("")).join("")}</defs>`;

// ───────── 화살표 끝 맞춤 ─────────
// 그림마다 끝점을 손으로 정해, 화살촉이 대개 상자
// 앞 6에서 멈추고 몇은 8~26 떨어지거나 테두리를 뚫었다(검사 231개 중 58개가 못 닿음). 그림을 내보낼 때 한 번에 맞춘다:
// 직선 화살표(M, L만 쓴 path와 line)의 화살촉은 나아가는 방향으로 처음 만나는 상자 테두리 TIP_GAP 앞까지(화살촉 끝이 선 끝보다
// 1 쯤 더 나가므로 테두리에 닿아 보인다), 꼬리는 뒤쪽 상자 테두리에서 시작하게 옮긴다. 화살표 양 끝을 다 품은 사각형(묶음 판)은
// 닿을 상자가 아니다. 다른 선 위에서 갈라지는 꼬리와 data-free를 단 화살표(순서 표시, 그래프 사이 변환 표시)는 그대로 둔다.
// 맞는지는 deck.js PROBE의 화살표 검사가 렌더한 그림에서 따로 잰다
const TIP_GAP = 2.2, REACH = 30, PULL = 12;
// 닫힌 직선 path(M, L, H, V, Z와 그 소문자)의 꼭짓점. 곡선이 섞이면 null(상자로 치지 않는다)
function pathVertices(d) {
  if (!d || /[CcSsQqTtAa]/.test(d) || !/[Zz]\s*$/.test(d)) return null;
  const toks = d.match(/[MmLlHhVvZz]|-?\d*\.?\d+(?:e-?\d+)?/g) || [];
  const pts = [];
  let x = 0, y = 0, cmd = null, i = 0;
  const n = () => parseFloat(toks[i++]);
  while (i < toks.length) {
    if (/[A-Za-z]/.test(toks[i])) cmd = toks[i++];
    if (cmd === "Z" || cmd === "z") continue;
    if (cmd === "M" || cmd === "L") { x = n(); y = n(); }
    else if (cmd === "m" || cmd === "l") { x += n(); y += n(); }
    else if (cmd === "H") x = n(); else if (cmd === "h") x += n();
    else if (cmd === "V") y = n(); else if (cmd === "v") y += n();
    else return null;
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
    pts.push([x, y]);
  }
  return pts.length >= 3 ? pts : null;
}
function snapArrows(markup) {
  const num = v => parseFloat(v);
  const attrsOf = t => { const o = {}; t.replace(/([\w:-]+)="([^"]*)"/g, (_, k, v) => { o[k] = v; return ""; }); return o; };
  const toks = [], boxes = [], strokes = [];
  const gstack = [];
  const re = /<(\/?)(g|rect|circle|ellipse|polygon|image|path|line|defs|marker)\b([^>]*?)(\/?)>/g;
  let m, inDefs = 0;
  while ((m = re.exec(markup))) {
    const [all, close, tag, rest, self] = m;
    if (tag === "defs" || tag === "marker") { if (!self) inDefs += close ? -1 : 1; continue; }
    if (tag === "g") {
      if (close) { gstack.pop(); continue; }
      // 아이콘(lucide, 24 칸 안에 2~22로 그린다)은 그 보이는 범위를 상자로 친다. 아이콘 속 도형은 상자가 아니다
      const ic = /data-icon=/.test(rest) && !gstack.some(Boolean) && /translate\(([-\d.]+),([-\d.]+)\) scale\(([-\d.]+)\)/.exec(rest);
      if (ic) { const x = num(ic[1]), y = num(ic[2]), k = num(ic[3]); boxes.push({ x0: x + 2 * k, y0: y + 2 * k, x1: x + 22 * k, y1: y + 22 * k }); }
      if (!self) gstack.push(/data-icon=/.test(rest) || gstack.some(Boolean));
      continue;
    }
    if (close || inDefs || gstack.some(Boolean)) continue;
    const a = attrsOf(rest);
    if (a["data-deco"]) continue;
    const painted = tag === "image" || (a.fill ?? "") !== "none" || (a.stroke ?? "none") !== "none";
    let r = null;
    if (tag === "rect" || tag === "image") r = { x0: num(a.x), y0: num(a.y), x1: num(a.x) + num(a.width), y1: num(a.y) + num(a.height) };
    // 원과 타원은 실제 곡선으로 잰다. 2026-10-15까지 경계 상자로 재, 루프 고리 옆 화살표가 고리에서 16 떨어져 있어도 닿았다고 봤다
    else if (tag === "circle") r = { ell: true, cx: num(a.cx), cy: num(a.cy), rx: num(a.r), ry: num(a.r) };
    else if (tag === "ellipse") r = { ell: true, cx: num(a.cx), cy: num(a.cy), rx: num(a.rx), ry: num(a.ry) };
    else if (tag === "polygon" || (tag === "path" && (a.fill ?? "none") !== "none")) {
      // 칠한 닫힌 도형(3D 블록의 옆면, 관문 꼴)도 화살표가 닿는 상자다. 2026-10-15 까지는 빠져 있어 Conv 블록 옆면을 꼬리가 뚫었다
      const v = tag === "polygon" ? (() => { const q = (a.points || "").trim().split(/[\s,]+/).map(num); const o = []; for (let k = 0; k + 1 < q.length; k += 2) o.push([q[k], q[k + 1]]); return o; })() : pathVertices(a.d);
      if (v && v.length) r = { x0: Math.min(...v.map(p => p[0])), y0: Math.min(...v.map(p => p[1])), x1: Math.max(...v.map(p => p[0])), y1: Math.max(...v.map(p => p[1])) };
    }
    if (r && r.ell) { Object.assign(r, { x0: r.cx - r.rx, y0: r.cy - r.ry, x1: r.cx + r.rx, y1: r.cy + r.ry }); }
    if (r && [r.x0, r.y0, r.x1, r.y1].every(Number.isFinite) && r.x1 - r.x0 >= 3 && r.y1 - r.y0 >= 3 && painted) { boxes.push(r); if (tag !== "path") continue; }
    let pts = null;
    if (tag === "path" && /^M[-\d.]+,[-\d.]+( L[-\d.]+,[-\d.]+)+$/.test(a.d || "")) pts = a.d.slice(1).split(" L").map(q => q.split(",").map(num));
    else if (tag === "line") pts = [[num(a.x1), num(a.y1)], [num(a.x2), num(a.y2)]];
    if (!pts || (a.stroke ?? "none") === "none") continue;
    strokes.push(pts);
    if (a["marker-end"] || a["marker-start"]) toks.push({ i: m.index, len: all.length, all, tag, a, pts, free: !!a["data-free"] });
  }
  if (!toks.length) return markup;
  const area = r => r.ell ? Math.PI * r.rx * r.ry : (r.x1 - r.x0) * (r.y1 - r.y0);
  // 점 p가 도형 안(테두리에서 t만큼 안쪽, t가 음수면 바깥으로 넓혀)에 있나
  const inR = (r, p, t = 0) => {
    if (r.ell) { const ax = r.rx - t, ay = r.ry - t; return ax > 0 && ay > 0 && ((p[0] - r.cx) / ax) ** 2 + ((p[1] - r.cy) / ay) ** 2 < 1; }
    return p[0] > r.x0 + t && p[0] < r.x1 - t && p[1] > r.y0 + t && p[1] < r.y1 - t;
  };
  const inside = (q, r) => q.x0 >= r.x0 - 0.5 && q.y0 >= r.y0 - 0.5 && q.x1 <= r.x1 + 0.5 && q.y1 <= r.y1 + 0.5;
  // 점 p에서 방향 d로 나아갈 때 도형에 들어가고 나오는 거리 [t0, t1]
  const slab = (r, p, d) => {
    if (r.ell) {
      const ox = (p[0] - r.cx) / r.rx, oy = (p[1] - r.cy) / r.ry, dx = d[0] / r.rx, dy = d[1] / r.ry;
      const A = dx * dx + dy * dy, B = 2 * (ox * dx + oy * dy), Cc = ox * ox + oy * oy - 1, D = B * B - 4 * A * Cc;
      if (A < 1e-12 || D < 0) return null;
      const s = Math.sqrt(D);
      return [(-B - s) / (2 * A), (-B + s) / (2 * A)];
    }
    let t0 = -Infinity, t1 = Infinity;
    for (const [pp, dd, lo, hi] of [[p[0], d[0], r.x0, r.x1], [p[1], d[1], r.y0, r.y1]]) {
      if (Math.abs(dd) < 1e-9) { if (pp <= lo || pp >= hi) return null; continue; }
      const u = (lo - pp) / dd, v = (hi - pp) / dd;
      t0 = Math.max(t0, Math.min(u, v)); t1 = Math.min(t1, Math.max(u, v));
    }
    return t0 <= t1 ? [t0, t1] : null;
  };
  // 점이 도형 테두리 위(0.75 안)에 있나
  const onBorder = (r, p) => {
    if (r.ell) { const q = Math.hypot((p[0] - r.cx) / r.rx, (p[1] - r.cy) / r.ry); return Math.abs(q - 1) * Math.min(r.rx, r.ry) <= 0.75; }
    return p[0] >= r.x0 - 0.75 && p[0] <= r.x1 + 0.75 && p[1] >= r.y0 - 0.75 && p[1] <= r.y1 + 0.75 && !inR(r, p, 0.75);
  };
  const onStroke = (p, own) => strokes.some(s2 => s2 !== own && s2.some((q, k) => {
    if (!k) return false;
    const a0 = s2[k - 1], dx = q[0] - a0[0], dy = q[1] - a0[1], L2 = dx * dx + dy * dy || 1;
    const t = Math.max(0, Math.min(1, ((p[0] - a0[0]) * dx + (p[1] - a0[1]) * dy) / L2));
    return Math.hypot(a0[0] + t * dx - p[0], a0[1] + t * dy - p[1]) <= 2.5;
  }));
  // 끝점 E와 그 안쪽 이웃 F. tip이면 E는 나아가는 쪽 끝, 아니면 꼬리
  const snapEnd = (E, F, own, outer, tip) => {
    const len = Math.hypot(E[0] - F[0], E[1] - F[1]);
    if (len < 1) return E;
    const u = [(E[0] - F[0]) / len, (E[1] - F[1]) / len];
    const cand = boxes.filter(b => !outer.includes(b));
    const holders = cand.filter(b => inR(b, E, 0.25)).sort((p, q) => area(p) - area(q));
    const P0 = holders[0];
    if (tip) {
      // 화살촉이 상자 P0 안에 있으면 두 경우다. 묶음 판을 지나 안쪽 상자로 가는 길이면(판 안쪽 상자가 가까이 앞에 있다) 그 상자에
      // 맞추고, 아니면 테두리를 살짝 넘은 것이라 들어온 자리 앞으로 당긴다
      const depth = P0 ? (slab(P0, E, [-u[0], -u[1]]) || [0, 0])[1] : 0;
      const reach = P0 ? (depth <= 6 ? 12 : REACH) : REACH;
      const ahead = cand.filter(b => !inR(b, E, 0.25) && (!P0 || inside(b, P0)))
        .map(b => ({ b, h: slab(b, E, u) })).filter(o => o.h && o.h[0] >= 0 && o.h[0] <= reach).sort((p, q) => p.h[0] - q.h[0]);
      if (ahead.length) { const t = ahead[0].h[0] - TIP_GAP; return [E[0] + u[0] * t, E[1] + u[1] * t]; }
      if (P0 && depth <= PULL && depth + TIP_GAP < len - 3) { const t = depth + TIP_GAP; return [E[0] - u[0] * t, E[1] - u[1] * t]; }
      return E;
    }
    // 꼬리: 이미 어떤 상자 테두리 위면 그대로(2026-10-15 MLflow 테두리에서 나가던 꼬리를 바깥 노드 판 테두리로 10 옮긴 일이 있었다),
    // 다른 선에서 갈라지면 그대로, 뒤쪽 가까이 상자가 있으면 그 테두리로, 상자 속에서 시작하면 그 상자를 막 벗어난 자리로
    if (cand.some(b => onBorder(b, E)) || onStroke(E, own)) return E;
    const behind = cand.filter(b => !inR(b, E, 0.25)).map(b => ({ b, h: slab(b, E, u) })).filter(o => o.h && o.h[0] >= 0 && o.h[0] <= PULL).sort((p, q) => p.h[0] - q.h[0]);
    if (behind.length) { const t = behind[0].h[0]; return [E[0] + u[0] * t, E[1] + u[1] * t]; }
    if (P0) {
      const h = slab(P0, E, [-u[0], -u[1]]);
      if (h && h[1] <= PULL && h[1] < len - 3) return [E[0] - u[0] * h[1], E[1] - u[1] * h[1]];
    }
    return E;
  };
  let out = "", at = 0;
  for (const t of toks) {
    if (t.free) continue;
    const pts = t.pts.map(q => q.slice()), n = pts.length;
    const first = pts[0], last = pts[n - 1];
    const outer = boxes.filter(b => inR(b, first, -0.5) && inR(b, last, -0.5));
    const endTip = !!t.a["marker-end"], startTip = !!t.a["marker-start"];
    pts[n - 1] = snapEnd(last, pts[n - 2], t.pts, outer, endTip);
    pts[0] = snapEnd(first, pts[1], t.pts, outer, startTip);
    const r = v => Math.round(v * 10) / 10;
    let rep;
    // 촉(선 굵기의 0.9 x HEAD 배)을 빼고 남는 몸통이 짧은 화살표는 작은 촉(4.05배)으로 바꾼다. 2026-10-15까지 상자 사이 틈 10~12에
    // 보통 촉을 달아 몸통 없이 촉만 보였다("…")
    const Lt = pts.reduce((acc, q, k) => k ? acc + Math.hypot(q[0] - pts[k - 1][0], q[1] - pts[k - 1][1]) : 0, 0);
    const swv = parseFloat(t.a["stroke-width"] || "1"), heads = (endTip ? 1 : 0) + (startTip ? 1 : 0);
    // 2026-10-16 몸통 기준을 4에서 8로 올렸다. 4로는 틈 12~16의 화살표가 촉만 크고 몸통이 짧아 끊겨 보였다
    const small = Lt - heads * 0.75 * HEAD * swv < 8;
    const mk = s2 => small ? s2.replace(/url\(#(ah-[a-z]+)\)/g, "url(#$1-s)") : s2;
    if (t.tag === "path") rep = mk(t.all.replace(/ d="[^"]*"/, ` d="M${pts.map(q => q.map(r).join(",")).join(" L")}"`));
    else rep = mk(t.all.replace(/ x1="[^"]*"/, ` x1="${r(pts[0][0])}"`).replace(/ y1="[^"]*"/, ` y1="${r(pts[0][1])}"`)
      .replace(/ x2="[^"]*"/, ` x2="${r(pts[1][0])}"`).replace(/ y2="[^"]*"/, ` y2="${r(pts[1][1])}"`));
    out += markup.slice(at, t.i) + rep; at = t.i + t.len;
  }
  return out + markup.slice(at);
}

class Svg {
  constructor(w, h) { this.w = w; this.h = h; this.parts = []; }
  add(...p) { this.parts.push(...p.flat(Infinity).filter(Boolean)); return this; }
  toString() {
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${this.w} ${this.h}" width="${this.w}" height="${this.h}" ` +
      `font-family="Pretendard, sans-serif">${DEFS}${snapArrows(this.parts.join(""))}</svg>`;
  }
}

// ───────── 아이콘: lucide(ISC) 선 아이콘을 그대로 넣는다. (x, y)가 가운데, s가 한 변 ─────────
// 2026-10-14 까지는 기본 도형으로 직접 그린 기호였다. 검사기가 아이콘 속 도형을 상자로
// 오인하지 않도록 data-icon을 단다
const fs = require("fs");
const LUCIDE = path.join(__dirname, "..", "..", "node_modules", "lucide-static", "icons");
const iconCache = {};
function lucide(name) {
  if (!iconCache[name]) {
    const f = path.join(LUCIDE, name + ".svg");
    if (!fs.existsSync(f)) throw new Error("lucide 아이콘이 없다: " + name);
    iconCache[name] = fs.readFileSync(f, "utf8").replace(/^[\s\S]*?<svg[^>]*>/, "").replace(/<\/svg>\s*$/, "").replace(/\s*\n\s*/g, "");
  }
  return iconCache[name];
}
const icon = (name, x, y, s, c = C.navy, o = {}) => `<g data-icon="${name}" transform="translate(${r1(x - s / 2)},${r1(y - s / 2)}) scale(${(s / 24).toFixed(4)})" ` +
  `fill="none" stroke="${c}" stroke-width="${o.sw ?? (s < 15 ? 2.4 : 2.1)}" stroke-linecap="round" stroke-linejoin="round">${lucide(name)}</g>`;
// 예전 이름은 lucide 이름으로 잇는다. 새 그림은 icon(이름, ...)으로 lucide 이름을 바로 쓴다
const ALIAS = { server: "server", gpu: "gpu", db: "database", user: "user", cloud: "cloud", lock: "lock", gear: "settings", doc: "file-text",
  switch: "network", k8s: "ship-wheel", chart: "chart-line", bell: "bell", term: "square-terminal", model: "box", shield: "shield-check",
  flow: "workflow", dc: "building-2" };
const ICON = new Proxy({}, { get: (_, k) => (x, y, s, c) => icon(ALIAS[k] || k, x, y, s, c) });

// ───────── 도식 부품 ─────────
const D = {
  // 상자. o.head: 위 남색 띠 제목, o.title/o.sub: 가운데 글자, o.icon: 왼쪽 아이콘
  box(x, y, w, h, o = {}) {
    const out = [P.rect(x, y, w, h, { fill: o.fill ?? C.white, stroke: o.stroke ?? C.rule, sw: o.sw ?? 1, r: o.r ?? 4, dash: o.dash, valign: o.valign })];
    let top = y;
    if (o.head) {
      const hh = o.headH ?? 22;
      out.push(P.rect(x, y, w, hh, { fill: o.headFill ?? C.navy, r: o.r ?? 4 }), P.rect(x, y + hh - 4, w, 4, { fill: o.headFill ?? C.navy, r: 0 }));
      // 머리 글은 아래 줄 글과 같은 x+10(W7: 1 왼쪽이었다)
      // 머리 글 안쪽 여백은 기본 10, o.hpad로 바꾼다(위 칸의 글 열과 맞출 때)
      out.push(P.text(x + (o.hpad ?? 10), y + hh / 2, o.head, { size: o.headSize ?? 11.5, bold: true, fill: o.headText ?? C.white, maxw: w - 4 - (o.hpad ?? 10) }));
      if (o.headRight) out.push(P.text(x + w - 8, y + hh / 2, o.headRight, { size: 9.5, fill: C.white, anchor: "end", op: 0.9 }));
      top = y + hh;
    }
    // 아이콘 오른쪽 끝과 이름 사이 4. 예전 2는 이름 첫 획이 아이콘 획에 1~2px로 붙어 보였다(2026-10-15 덱 측정 '아이콘 글자 붙음')
    // 왼쪽 정렬 안쪽 여백은 기본 10, o.pad로 바꾼다(같은 열의 다른 줄과 글 시작점을 맞출 때)
    const ix = o.icon ? x + 14 + (o.iconS ?? 16) : x + (o.align === "left" ? (o.pad ?? 10) : w / 2);
    if (o.icon) out.push(ICON[o.icon](x + 10 + (o.iconS ?? 16) / 2, top + (y + h - top) / 2, o.iconS ?? 16, o.iconC));
    const anchor = o.icon || o.align === "left" ? "start" : "middle";
    // 그림-카드 번호 배지(o.mark)는 상자 오른쪽 위 안쪽(오른쪽 15, 위 14)에 놓고 제목 폭에서 그 자리를 뺀다(가운데 정렬은 양쪽)
    const avail = (o.icon ? w - (ix - x) - 6 : w - 12) - (o.mark ? (anchor === "middle" ? 48 : 24) : 0);
    const cy = top + (y + h - top) / 2;
    // 번호 배지(o.mark)는 제목 줄 높이에 둔다. 위 14 고정은 높이 48 두 줄 상자에서 제목보다 2.5 위였다(
    //, 덱 측정 '배지 글줄 높이'). 제목이 없으면 예전처럼 위 14
    let markY = y + 14;
    if (o.title && o.sub) {
      // 두 줄(가운데 사이 15)의 잉크 덩어리 가운데를 상자 가운데에 맞춘다. 고정 자리(-7, +8)는 한글 보조 글에서 덩어리가 0.7px 아래였다
      const ts = fsz(o.size ?? 11), ss = fsz(o.subSize ?? 9.5);
      const top = cy - 7 + CENTRAL * ts + inkV(o.title, ts, o.bold !== false)[0], bot = cy + 8 + CENTRAL * ss + inkV(o.sub, ss)[1];
      const sh = cy - (top + bot) / 2;
      out.push(P.text(ix, cy - 7 + sh, o.title, { size: o.size ?? 11, bold: o.bold !== false, fill: o.color ?? C.navy, anchor, maxw: avail }));
      markY = cy - 7 + sh;
      out.push(P.text(ix, cy + 8 + sh, o.sub, { size: o.subSize ?? 9.5, fill: o.subColor ?? ({ [C.a4]: C.amber, [C.t4]: C.teal, [C.b5]: C.b1 }[o.fill] ?? C.grey), anchor, maxw: avail }));
    } else if (o.title) { out.push(P.text(ix, cy, o.title, { size: o.size ?? 11, bold: o.bold !== false, fill: o.color ?? C.navy, anchor, maxw: avail })); markY = cy; }
    if (o.lines) o.lines.forEach((t, i) => out.push(P.text(x + 10, top + (o.lpad ?? 14) + i * (o.lh ?? 15), t, { size: o.lsize ?? 10, fill: C.body, maxw: w - 18 })));
    if (o.mark) out.push(D.mark(x + w - 15, markY, o.mark));
    return out.join("");
  },
  // 묶음 테두리: 옅은 바탕 또는 점선, 왼쪽 위 이름. 이름 기본색은 남색(기본 파랑이라 '맡은 부분, 바꾼 부분' 범례 뜻이 흐려졌다)
  // o.mark는 그림-카드 번호 배지. 묶음 오른쪽 위 안쪽(오른쪽 15, 위 14)에 놓는다(12로 올리면 테두리에 붙는다). 배지가 있으면 묶음 이름도 위 14로
  // 내려 배지와 같은 높이에 세운다(2026-10-24 오와 열 계측: 이름 12, 배지 14로 2 비켜 있었다). 안의 내용은 위에서 26 아래부터 둔다
  group(x, y, w, h, label, o = {}) {
    return P.rect(x, y, w, h, { fill: o.fill ?? C.key, stroke: o.stroke ?? C.rule, sw: 1, r: 6, dash: o.dash }) +
      // 이름 안쪽 여백은 기본 10, o.lpad로 바꾼다(묶음이 판과 나란히 서서 판 제목과 같은 열에 둘 때)
      // 이름 높이는 기본 위 12(배지가 있으면 14), o.ly로 바꾼다(배지 있는 묶음과 나란한 묶음의 이름을 같은 줄에 둘 때)
      (label ? P.text(x + (o.lpad ?? 10), y + (o.ly ?? (o.mark ? 14 : 12)), label, { size: o.size ?? 10, bold: true, fill: o.color ?? C.navy, ls: 0.6, maxw: w - 2 * (o.lpad ?? 10) - (o.mark ? 24 : 0) }) : "") +
      (o.mark ? D.mark(x + w - 15, y + 14, o.mark) : "");
  },
  // 꺾인 연결선. pts = [[x,y],...]
  conn(pts, o = {}) {
    const d = "M" + pts.map(p => p.map(r1).join(",")).join(" L");
    // 연결선은 남색이 기본이다. 파란 선은 그림 설명이 뜻을 정한 곳에서만 color: "blue" 로 쓰고, 회색은 옛 경로(전/후 그림의 전)다(두 갈래가 겹쳐 지적: 파란 화살표와 남색 화살표가 뜻 없이 섞였다)
    const col = o.color === "blue" ? "blue" : o.color === "grey" ? "grey" : "navy";
    return P.path(d, { stroke: { blue: C.blue, grey: C.faint, navy: C.navy }[col], sw: o.sw ?? 1.4, dash: o.dash, arrow: o.noArrow ? undefined : col, free: o.free, through: o.through }) +
      (o.label ? P.text(o.lx ?? (pts[0][0] + pts[pts.length - 1][0]) / 2, o.ly ?? (pts[0][1] + pts[pts.length - 1][1]) / 2 - 8, o.label,
        { size: 9.5, fill: C.grey, anchor: "middle" }) : "");
  },
  // 번호 동그라미
  // 단계 번호. 원과 숫자를 data-badge로 묶어 덱 검사가 배지 자리(테두리 걸침, 글자 덮음)를 잰다
  // 예전 y + 0.25 보정은 central 기준선 반올림을 메우던 것이라, 기준선을 직접 계산한 뒤(P.text)에는 0.23px 아래로 밀었다. 걷었다
  num(x, y, n, o = {}) { return `<g data-badge="num">` + P.circle(x, y, o.r ?? 8, { fill: o.fill ?? C.blue }) + P.text(x, y, String(n), { size: o.size ?? 9.5, bold: true, fill: o.color ?? C.white, anchor: "middle" }) + `</g>`; },
  // 작은 알약 모양 이름표
  // o.w를 주면 그 폭으로 고정한다(칩을 격자로 놓을 때. 글자 폭이 달라 1px 씩 어긋났다)
  pill(x, y, s, o = {}) {
    const z = fsz(o.size ?? 9.5), w = o.w ?? tw(s, z, true) + 12;
    return P.rect(x, y - 9, w, 18, { fill: o.fill ?? C.band, r: 9, stroke: o.stroke }) + P.text(x + w / 2, y, s, { size: z, bold: true, fill: o.color ?? C.blue, anchor: "middle" });
  },
  pillW: (s, size = 9.5) => tw(s, fsz(size), true) + 12,
  // 그림-카드 번호 표식(요청). 그림의 부분과 오른쪽 카드 제목에 같은 번호를 단다.
  // 단계 번호(D.num, 파랑)와 헷갈리지 않게 남색 바탕에 흰 테두리
  // 상자에 달 때는 안쪽 모서리에 둔다(중심이 모서리에서 9 안쪽). 모서리에 걸치면 글자가 상자 테두리에 붙어 '글자 여백 부족' 이 된다
  mark(x, y, n) {
    return `<g data-badge="mark">` + P.circle(x, y, 9, { fill: C.navy, stroke: C.white, sw: 2 }) + P.text(x, y, String(n), { size: 10, bold: true, fill: C.white, anchor: "middle" }) + `</g>`;
  },
  // 연결선 위 프로토콜 이름표. 대장에 근거가 있는 것만 단다. (x, y)가 가운데
  proto(x, y, s) {
    const w = tw(s, fsz(10), true) + 12;
    // 남색 테두리와 글(파란 선은 덱에서 '맡은 부분, 바꾼 부분' 뜻이라 프로토콜 이름표에 쓰지 않는다)
    return P.rect(x - w / 2, y - 8, w, 16, { fill: C.white, stroke: C.navy, r: 8 }) + P.text(x, y, s, { size: 10, bold: true, fill: C.navy, anchor: "middle" });
  },
};

// ───────── 화면 와이어프레임 부품: 값은 막대로, 이름만 남긴다 ─────────
// 결정적인 의사 난수(그림이 빌드마다 바뀌지 않게)
function rng(seed) { let s = seed >>> 0 || 1; return () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296; }

const U = {
  // 앱 창: 위 남색 막대(제품 이름), 왼쪽 메뉴, 오른쪽 내용. 내용 영역 좌표를 돌려준다
  app(x, y, w, h, o = {}) {
    const top = 26, side = o.side ?? 150;
    const out = [P.rect(x, y, w, h, { fill: C.white, stroke: C.rule, r: 6 }),
      P.rect(x, y, w, top, { fill: C.navy, r: 6 }), P.rect(x, y + top - 6, w, 6, { fill: C.navy, r: 0 }),
      P.circle(x + 12, y + top / 2, 3.2, { fill: C.b3 }), P.circle(x + 22, y + top / 2, 3.2, { fill: C.b3 }), P.circle(x + 32, y + top / 2, 3.2, { fill: C.b3 }),
      P.text(x + 46, y + top / 2, o.title ?? "", { size: 11, bold: true, fill: C.white, maxw: 260 })];
    if (o.search !== false) out.push(P.rect(x + w * 0.42, y + 6, w * 0.26, 14, { fill: "#33496A", r: 7 }));
    // 오른쪽 끝의 두 점(남색, 파랑)은 어떤 화면 조작과도 맞지 않는 장식이라 걷었다(7, 19, 28쪽 화면 흉내)
    if (o.nav) {
      // o.navDeco: 메뉴 바탕은 틀 테두리 안쪽 1에서 시작해, 틀이 그림 왼쪽 끝(0)에 있지 않으면 오와 열 검사가 틀과 1px 열로 잡는다(2026-10-26 24쪽).
      // 그 그림만 메뉴 바탕을 장식으로 표시한다(모든 화면에 걸면 메뉴 글줄이 내용 글줄과 같은 줄로 비교돼 19쪽이 1px로 잡혔다)
      out.push(P.rect(x + 1, y + top, side, h - top - 1, { fill: C.band, r: 0, deco: o.navDeco }));
      let yy = y + top + 16;
      o.nav.forEach(sec => {
        // 묶음 이름 아래 17(15는 영문 이름 아래 획이 선택 항목 바탕에 2px로 붙었다)
        if (sec.sec) { out.push(P.text(x + 14, yy, sec.sec, { size: 8.5, fill: C.grey, ls: 0.8, maxw: side - 20 })); yy += 18; }
        (sec.items || []).forEach(it => {
          const act = it === o.active;
          if (act) out.push(P.rect(x + 6, yy - 9, side - 12, 18, { fill: C.white, r: 3 }), P.rect(x + 6, yy - 9, 3, 18, { fill: C.blue, r: 1 }));
          out.push(P.text(x + 18, yy, it, { size: 10, semi: act, fill: act ? C.navy : C.body, maxw: side - 26 }));
          yy += 19;
        });
        yy += 5;
      });
    }
    const cx = x + (o.nav ? side + 14 : 14), cw = w - (o.nav ? side + 28 : 28);
    let cy = y + top + 14;
    if (o.page) { out.push(P.text(cx, cy + 4, o.page, { size: 14, bold: true, fill: C.navy, maxw: cw })); cy += 18;
      if (o.pageSub) { out.push(P.text(cx, cy + 3, o.pageSub, { size: 9.5, fill: C.grey, maxw: cw })); cy += 14; } cy += 6; }
    return { svg: out.join(""), x: cx, y: cy, w: cw, h: y + h - cy - 12 };
  },
  // 값 카드: 이름, 큰 값 대신 굵은 막대, 진행 막대, 작은 추세선
  kpi(x, y, w, h, label, o = {}) {
    const R = rng(o.seed ?? label.length * 7);
    const out = [P.rect(x, y, w, h, { fill: C.white, stroke: C.rule, r: 4 }),
      P.text(x + 10, y + 13, label, { size: 9.5, fill: C.grey, maxw: w - 20 }),
      P.rect(x + 10, y + 25, w * (0.32 + R() * 0.12), 13, { fill: o.color ?? C.navy, r: 3 }),
      P.rect(x + 10, y + h - 20, w - 20, 5, { fill: C.band, r: 2.5 }),
      P.rect(x + 10, y + h - 20, (w - 20) * (o.fill ?? (0.35 + R() * 0.55)), 5, { fill: o.color ?? C.blue, r: 2.5 })];
    if (h > 62 && o.spark !== false) {
      const pts = [...Array(9)].map((_, i) => [x + w * 0.55 + i * (w * 0.36 / 8), y + 40 - R() * 10 - i * 0.8]);
      out.push(P.path("M" + pts.map(p => p.map(r1).join(",")).join(" L"), { stroke: o.color ?? C.blue, sw: 1.4 }));
    }
    return out.join("");
  },
  // 제목이 있는 빈 카드(안에 다른 것을 그린다)
  panel(x, y, w, h, title, o = {}) {
    return P.rect(x, y, w, h, { fill: o.fill ?? C.white, stroke: C.rule, r: 4 }) +
      (title ? P.text(x + 10, y + 13, title, { size: 10.5, bold: true, fill: C.navy, maxw: w - 20 - (o.badge ? D.pillW(o.badge, 8.5) + 6 : 0) }) : "") +
      (o.badge ? D.pill(x + w - D.pillW(o.badge, 8.5) - 8, y + 13, o.badge, { size: 8.5 }) : "");
  },
  // 시계열 선 그래프(눈금 숫자 없이)
  lines(x, y, w, h, o = {}) {
    const R = rng(o.seed ?? 3), n = o.n ?? 24, series = o.series ?? 2;
    const out = [];
    for (let i = 0; i <= 3; i++) out.push(P.line(x, y + i * h / 3, x + w, y + i * h / 3, { stroke: C.band }));
    const cols = [C.blue, C.navy, C.b2, C.n3];
    for (let s = 0; s < series; s++) {
      let v = 0.3 + R() * 0.4; const pts = [];
      for (let i = 0; i < n; i++) { v = Math.max(0.08, Math.min(0.92, v + (R() - 0.5) * 0.18)); pts.push([x + i * w / (n - 1), y + h - v * h]); }
      if (o.area && s === 0) out.push(P.path("M" + pts.map(p => p.map(r1).join(",")).join(" L") + ` L${x + w},${y + h} L${x},${y + h} Z`, { fill: C.band, stroke: "none" }));
      out.push(P.path("M" + pts.map(p => p.map(r1).join(",")).join(" L"), { stroke: cols[s % 4], sw: 1.6 }));
    }
    return out.join("");
  },
  // 막대 그래프
  bars(x, y, w, h, o = {}) {
    const R = rng(o.seed ?? 5), n = o.n ?? 8, gap = w / n * 0.35, bw = w / n - gap;
    const out = [P.line(x, y + h, x + w, y + h, { stroke: C.rule })];
    for (let i = 0; i < n; i++) {
      const v = o.values ? o.values[i] : 0.25 + R() * 0.7;
      // 화면 속 막대는 장식이라 상자 검사와 오와 열 검사(check_align.py)에서 뺀다
      out.push(P.rect(x + i * (bw + gap) + gap / 2, y + h - v * h, bw, v * h, { fill: o.colors ? o.colors[i % o.colors.length] : (i === o.hi ? C.blue : C.b3), r: 1.5, deco: true }));
    }
    return out.join("");
  },
  donut(cx, cy, r, parts, o = {}) {
    let a = -Math.PI / 2; const out = []; const cols = o.colors ?? [C.blue, C.navy, C.b3, C.b4];
    parts.forEach((p, i) => {
      const b = a + p * 2 * Math.PI, large = p > 0.5 ? 1 : 0;
      out.push(P.path(`M${r1(cx + r * Math.cos(a))},${r1(cy + r * Math.sin(a))} A${r},${r} 0 ${large} 1 ${r1(cx + r * Math.cos(b))},${r1(cy + r * Math.sin(b))}`,
        { stroke: cols[i % cols.length], sw: o.sw ?? 9 }));
      a = b;
    });
    return out.join("");
  },
  // 표: 머리 칸 이름은 원본 그대로, 값은 막대. o.cells로 일부 칸에 글자를 줄 수 있다
  table(x, y, w, cols, rows, o = {}) {
    const R = rng(o.seed ?? 11), rh = o.rh ?? 19, ws = o.widths ?? cols.map(() => 1), tot = ws.reduce((a, b) => a + b, 0);
    const out = [P.rect(x, y, w, rh, { fill: C.band, r: 2 })];
    let xx = x;
    const xs = ws.map(v => { const s = xx; xx += w * v / tot; return s; });
    cols.forEach((c, i) => out.push(P.text(xs[i] + 6, y + rh / 2, c, { size: 9, bold: true, fill: C.navy, maxw: w * ws[i] / tot - 10 })));
    for (let r = 0; r < rows; r++) {
      const yy = y + rh * (r + 1);
      out.push(P.line(x, yy + rh, x + w, yy + rh, { stroke: C.band }));
      cols.forEach((c, i) => {
        const cw = w * ws[i] / tot - 12;
        const cell = o.cells && o.cells[r] && o.cells[r][i];
        if (cell && cell.pill) out.push(D.pill(xs[i] + 6, yy + rh / 2, cell.pill, { size: 8.5, fill: cell.fill, color: cell.color, stroke: cell.stroke }));
        else if (cell) out.push(P.text(xs[i] + 6, yy + rh / 2, cell, { size: 9, fill: C.body, maxw: cw }));
        else out.push(P.rect(xs[i] + 6, yy + rh / 2 - 3, cw * (0.35 + R() * 0.55), 6, { fill: i === 0 ? C.b3 : C.band, r: 3 }));
      });
    }
    return out.join("");
  },
  // 입력 양식: 이름 + 칸
  form(x, y, w, fields, o = {}) {
    const lw = o.lw ?? 90, rh = o.rh ?? 24;
    return fields.map((f, i) => {
      const yy = y + i * rh;
      // 이름과 값은 칸(높이 rh - 6)의 가운데에. 예전 yy + 9는 칸 가운데보다 1px 아래였다(2026-10-15 렌더 계측)
      const my = yy + (rh - 6) / 2;
      return P.text(x, my, f.label ?? f, { size: 9.5, fill: C.navy, semi: true, maxw: lw - 6 }) +
        (f.req ? P.text(x + tw(f.label, 9.5, true) + 3, my - 2, "*", { size: 9, fill: C.blue }) : "") +
        P.rect(x + lw, yy, w - lw, rh - 6, { fill: C.white, stroke: C.rule, r: 3 }) +
        (f.value ? P.text(x + lw + 7, my, f.value, { size: 9, fill: C.body, maxw: w - lw - 14 }) :
          P.rect(x + lw + 7, my - 3, (w - lw) * 0.4, 6, { fill: C.band, r: 3 }));
    }).join("");
  },
  // 단추
  button(x, y, s, o = {}) {
    const w = tw(s, 9.5, true) + 18;
    return P.rect(x, y, w, 18, { fill: o.primary ? C.blue : C.white, stroke: o.primary ? "none" : C.rule, r: 3 }) +
      P.text(x + w / 2, y + 9, s, { size: 9.5, bold: true, fill: o.primary ? C.white : C.navy, anchor: "middle" });
  },
  // 휴대폰 틀. 안쪽 좌표를 돌려준다
  phone(x, y, w, h) {
    return { svg: P.rect(x, y, w, h, { fill: C.navy, r: 16 }) + P.rect(x + 6, y + 18, w - 12, h - 34, { fill: C.white, r: 4 }) +
      P.rect(x + w / 2 - 14, y + 7, 28, 4, { fill: C.n3, r: 2 }) + P.circle(x + w / 2, y + h - 8, 4, { fill: C.n3 }),
      x: x + 6, y: y + 18, w: w - 12, h: h - 34 };
  },
  // 글줄 막대(문단 자리)
  lines2(x, y, w, n, o = {}) {
    const R = rng(o.seed ?? 21);
    return [...Array(n)].map((_, i) => P.rect(x, y + i * (o.lh ?? 10), w * (i === n - 1 ? 0.45 + R() * 0.2 : 0.85 + R() * 0.15), o.th ?? 5, { fill: o.fill ?? C.band, r: 2.5 })).join("");
  },
};

// HTML 안에 넣는 독립 아이콘(머리 칩, 카드 제목, 표지). 검사기가 그림으로 세지 않게 data-icon을 단다
const svgIcon = (name, s, c = C.navy, sw = 2.1) => `<svg data-icon="${name}" viewBox="0 0 24 24" width="${s}" height="${s}" fill="none" stroke="${c}" ` +
  `stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round">${lucide(name)}</svg>`;

// 글자 윤곽(path 자료와 경계 상자). PDF 글자층에 넣지 않을 길잡이 글자(왼쪽 막대)에 쓴다. 막대 글자를 HTML 글자로 두었더니
// pdftotext가 세로 글자를 머리줄 기간 옆에 이어 읽어("…") 조판 검사의 수와 단위 갈림이 장마다 났다
function outline(str, size, bold) {
  const g = FONTS[weightOf(bold)].getPath(String(str), 0, 0, size);
  return { d: g.toPathData(2), bb: g.getBoundingBox() };
}

module.exports = { C, P, D, U, ICON, icon, svgIcon, lucide, Svg, tw, fsz, rng, esc, MIN_TEXT, outline, snapArrows, inkV, CENTRAL, stackY, glyphTable };
