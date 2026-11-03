// 첨부용 블라인드판. RESUME_BLIND=1이면 src/blind.json의 mask에 걸린 글을 원래 폭의 막대(mask_fill 색, 짙은 빨강)로 가린다.
// 글을 다른 말로 바꾸지 않는다. 이력서는 save.js가 docx의 글 조각마다,
// 포트폴리오는 deck.js가 HTML과 SVG 글 마디마다 부른다. 표와 원칙은 blind.json 머리 주석
const T = require("./blind.json");
const M = require("./blind_metrics.json");
const on = process.env.RESUME_BLIND === "1";
// 이력서 조판(layout.js)은 문서 언어를 모른다(국문, 영문 기본판 모두 setLangKo(true)를 부른다). 영문 진입 스크립트가 RESUME_BLIND_LANG=en을 준다
const lang = process.env.RESUME_BLIND_LANG === "en" ? "en" : "ko";
const RE = new RegExp(T.mask.map(p => "(?:" + p + ")").join("|"), "g");
const WHOLE = (T.mask_whole || []).map(p => new RegExp("^(?:" + p + ")$"));

// s를 [글, 가림 여부] 조각으로 나눈다. 걸린 구절 안의 띄어쓰기는 가리지 않는다(막대가 낱말마다 끊기고 그 자리에서 줄이 바뀐다)
function segments(s) {
  const out = [];
  let last = 0;
  for (const m of s.matchAll(RE)) {
    if (!m[0]) continue;
    if (m.index > last) out.push([s.slice(last, m.index), false]);
    // 연락처 값처럼 한 덩어리인 것은 공백까지 막대 하나로 가린다(공백마다 끊으면 막대가 잘게 흩어져 어수선했다)
    if (WHOLE.some(r => r.test(m[0]))) out.push([m[0], true]);
    else for (const part of m[0].split(/(\s+)/)) if (part) out.push([part, !/^\s+$/.test(part)]);
    last = m.index + m[0].length;
  }
  if (last < s.length) out.push([s.slice(last), false]);
  return out;
}
const hit = s => typeof s === "string" && s.search(RE) >= 0;

// 글의 폭(em). Pretendard의 실제 진행폭(blind_metrics.py가 뽑은 표). 한글은 한 폭, 표에 없는 글자는 0.6
function widthEm(s, bold) {
  const t = M[bold ? "bold" : "regular"];
  let w = 0;
  for (const ch of s) w += /[\u1100-\u11FF\u3130-\u318F\uAC00-\uD7A3]/.test(ch) ? t.hangul : (t.ascii[ch] ?? 0.6);
  return w;
}
// 막대 폭을 원래 글자 폭과 똑같이 맞춘다. 네모(U+25A0)를 올림 개수만큼 두고 남는 폭은 글자 간격(음수)으로 줄인다. 네모는 바탕과 같은
// 색이라 이어진 막대로 보이고, 글자층에는 '■■■' 만 남는다. 공백 글자로 만들었을 때는 양쪽 정렬에서 늘어나 국문 이력서가 7쪽이 됐고
// 글자층에서 공백이 되어 검사가 막대 자리를 칸 구분으로 읽었다
const FIG = "\u25A0";
function fit(s, bold, extraEm = 0) {
  const w = widthEm(s, bold) + extraEm, nb = M[bold ? "bold" : "regular"].box;
  const n = Math.max(1, Math.ceil(w / nb - 1e-9));
  return { n, ls: w / n - nb };          // 공백 개수, 글자마다 더할 간격(em)
}
// HTML 글 마디용: mask_fill 바탕의 네모 막대(네모는 투명, 글자층에는 '■' 만 남는다). 제목처럼 굵기와 글자 간격이 다른 자리는 미리 잰 폭이 어긋나므로
// 원래 글을 data-t에 실어 두고, 인쇄 전에 브라우저가 실제 글꼴로 재서 막대 폭을 맞춘 뒤 data-t를 지운다(deck.js BLIND_JS). PDF에는 남지 않는다
const attr = s => s.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");
function htmlBar(s) {
  const { n, ls } = fit(s, false);
  return `<span class="bm" data-t="${attr(s)}" style="letter-spacing:${ls.toFixed(4)}em">${FIG.repeat(n)}</span>`;
}
// SVG 그림용: 같은 글꼴의 ■ 한 글자를 원래 폭으로 가로로 늘린다(textLength). 글꼴이 같아 글자 높이와 세로 정렬이 그대로다.
// 폭은 글꼴 표로 어림해 두고, 인쇄 전에 브라우저가 같은 <text> 안에 원래 글을 잠깐 넣어 잰 실제 폭으로 바꾼다(deck.js BLIND_JS).
// 표는 보통과 굵게 두 굵기뿐이라 2026-10-18 '서비스명' 막대가 반굵게 글자와 다른 크기에서 2pt 가까이 어긋나 뒤 글이 밀렸다
function svgBar(s, fontSize, bold) {
  return `<tspan class="bms" data-t="${attr(s)}" fill="#${T.mask_fill}" textLength="${(widthEm(s, bold) * fontSize).toFixed(2)}" lengthAdjust="spacingAndGlyphs">\u25A0</tspan>`;
}

module.exports = { on, lang, T, M, FIG, segments, hit, widthEm, fit, htmlBar, svgBar };
