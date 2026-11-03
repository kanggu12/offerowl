// 포트폴리오 두 언어.
//
// 국문이 원본이다. 영문판은 같은 소스를 DECK_LANG=en으로 빌드하고, 글자가 그려지거나 재지기 직전에 en.js 대응표로 바꾼다.
// 바꾸는 자리는 다섯뿐이다: draw.js의 P.text(그림 글자)와 tw(글자 폭), templates.js의 wrap(줄 나눔), deck.js의 rich(HTML 글)와
// tags. 줄 나눔과 상자 폭이 영문 글자로 계산되므로 배치가 영문에 맞게 다시 잡히고, 넘친 글은 deck.js 측정이 그대로 잡는다.
//
// 대응이 없는 한글 문자열은 모아 두었다가 빌드를 실패시킨다(build_portfolio.js 끝). 국문을 고치면 그 문장의 영문 대응이 끊겨
// 영문 빌드가 멈춘다. 한쪽만 고쳐져 두 판이 조용히 갈리는 일을 막으려는 것이다
const LANG = process.env.DECK_LANG === "en" ? "en" : "ko";
const HANGUL = /[ㄱ-ㆎ가-힣]/;
let DICT = null;
const miss = new Map();
// 영문 빌드에서 실제로 찾은 대응표 항목. 국문을 고칠 때마다 옛 문장의 항목이 대응표에 남아 쌓였다(2026-10-15 2,800줄 가운데 다수).
// 빌드가 쓰지 않은 항목을 판마다 output/<판>.i18n-unused.json으로 내보내고, 두 영문 판이 모두 쓰지 않은 항목은 check_unused.py가 실패시킨다(2026-10-25 464개를 지웠다)
const used = new Set();
// 줄 나눔(templates.js wrap)이 대응 없는 문장을 쪼갠 조각. 부모 문장이 번역되면 생기지 않으므로 누락 목록에서 뺀다
const frag = new Set();

// quiet: 글자 폭을 잴 때(draw.js tw). 줄 나눔은 후보 줄을 수없이 재므로 그 조각을 누락으로 세지 않는다. 실제로 그려지는 글은 P.text가 센다
function tr(s, quiet) {
  if (LANG !== "en" || s === undefined || s === null || s === "") return s;
  if (!DICT) DICT = require("./en");
  const k = String(s);
  let v = Object.prototype.hasOwnProperty.call(DICT, k) ? DICT[k] : undefined;
  if (v !== undefined) used.add(k);
  if (v === undefined) {
    if (HANGUL.test(k)) { if (!quiet) miss.set(k, (miss.get(k) || 0) + 1); return k; }
    v = k;
  }
  // 기간은 영문 하이픈. 대응표 밖의 기간 문자열("2020.01 ~ 2021.02")도 여기서 바뀐다
  return String(v).replace(/(\d)\s*~\s*(\d)/g, "$1 - $2");
}

// 같은 국문 낱말이 자리마다 다른 영문이 되는 곳(모델 레지스트리의 단계 '운영' 은 Production, 메뉴의 '운영' 은 Operations).
// 부르는 쪽이 문맥 이름을 붙이면 대응표의 '문맥|낱말' 을 먼저 찾는다. 국문판은 낱말 그대로다
function trc(ctx, s) {
  if (LANG !== "en") return s;
  if (!DICT) DICT = require("./en");
  const k = ctx + "|" + s;
  if (Object.prototype.hasOwnProperty.call(DICT, k)) { used.add(k); return DICT[k]; }
  return s;
}

module.exports = { LANG, tr, trc, HANGUL, fragment: lines => lines.forEach(l => frag.add(l)), misses: () => [...miss.keys()].filter(k => !frag.has(k)),
  unused: () => Object.keys(DICT || require("./en")).filter(k => !used.has(k)) };
