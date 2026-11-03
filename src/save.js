// Packer output goes through here so every paragraph carries autoSpaceDE/DN = 0.
//
// Word inserts a gap between a digit and the Hangul that follows it, so
// "…" renders as "…". The OOXML switch that turns this off is
// w:autoSpaceDE and w:autoSpaceDN, which the docx package does not expose, so
// the attributes are written into word/document.xml after packing.
//
// w:pPr children are order-sensitive. Per CT_PPrBase the pair sits after
// keepNext, pBdr, tabs and the rest of the early group, and before spacing,
// ind, jc and rPr. Inserting it anywhere else makes Word repair the file.
//
// LibreOffice ignores both attributes on import, so the PDF produced by
// run.sh still shows the gap; the docx opened in Word does not. Measured
// 2026-09-02: the gap is 15px at 300dpi against a 22px space, and character
// spacing down to -16 twips does not close it, so there is no LibreOffice-side
// fix to apply here.
const fs = require("fs");
const JSZip = require("jszip");
const { Packer } = require("docx");

const AUTOSPACE = '<w:autoSpaceDE w:val="0"/><w:autoSpaceDN w:val="0"/>';

// LibreOffice ignores the attributes above, so the gap is also closed from the
// text side: a WORD JOINER between a digit and the Hangul that follows it
// suppresses the automatic spacing in both renderers. Measured 2026-09-02 at
// 300dpi the gap falls from 14px to 6px, which is the glyph's own sidebearing.
// U+2060 is used rather than U+200B because it carries no break opportunity.
// Wording was reworked wherever it could be; what remains here is certification
// names and phrases verify.py requires verbatim. verify.py strips U+2060 before
// matching so the invisible character cannot hide a banned term.
const WJ = "\u2060";
// 2026-10-31 영문 뒤 조사를 붙여 쓰기로 바꾸면서
// 라틴 글자와 닫는 괄호 뒤 한글에도 넣는다. 넣지 않으면 소스를 붙여 써도 PDF 에서는 'ABC 의' 처럼 띄어 보였다
// 옛 판(pipeline.py 가 RESUME_FROZEN_FIGS=1 로 빌드)은 그때의 조판을 지킨다
const FROZEN = process.env.RESUME_FROZEN_FIGS === "1";
// 한글 뒤 라틴 글자에도 같은 간격이 들어가 '가나AI' 가 '가나 AI' 처럼 띄어 보였다(9pt 에서 1.8pt).
// 새 판은 그 자리에도 넣는다. 옛 판은 줄바꿈이 바뀌지 않게 그대로 둔다
const joinDigitHangul = (t) => {
  // 숫자, 라틴 글자, 닫는 괄호 뒤 한글
  t = t.replace(/([0-9A-Za-z\)\]%])(?=[\uAC00-\uD7A3])/g, "$1" + WJ);
  // 한글 뒤 라틴 글자(새 판만)
  return FROZEN ? t : t.replace(/([\uAC00-\uD7A3])(?=[A-Za-z])/g, "$1" + WJ);
};
// first element of the group that must follow autoSpaceDN
const AFTER = /<w:(bidi|adjustRightInd|snapToGrid|spacing|ind|contextualSpacing|jc|textAlignment|outlineLvl|rPr|sectPr)[ />]/;

function withAutoSpace(pPrInner) {
  const m = pPrInner.match(AFTER);
  return m === null
    ? pPrInner + AUTOSPACE
    : pPrInner.slice(0, m.index) + AUTOSPACE + pPrInner.slice(m.index);
}

// 첨부용 블라인드판(RESUME_BLIND=1). src/blind.json mask에 걸린 글은 네모 글자(■)로 바꾸고 그 조각에
// mask_fill 색 바탕(w:shd)을 칠해 막대로 가린다. 원래 글자는 docx에도 PDF 글자층에도 남지 않는다. 조각을 나눌 때 원래 글자 속성(w:rPr)을 그대로 잇는다
const BL = require("./blind");
const unesc = s => s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, "&");
const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
// CT_RPr에서 w:shd 뒤에 와야 하는 요소. 그 앞에 넣는다(순서를 어기면 Word가 파일을 고친다)
const SHD_AFTER = /<w:(fitText|vertAlign|rtl|cs|em|lang|eastAsianLayout|specVanish|oMath)[ />]/;
// CT_RPr에서 w:color 뒤에 와야 하는 요소. 막대의 네모 글자는 바탕과 같은 색으로 칠한다
const COLOR_AFTER = /<w:(spacing|w|kern|position|sz|szCs|highlight|u|effect|bdr|shd|fitText|vertAlign|rtl|cs|em|lang|eastAsianLayout|specVanish|oMath)[ />]/;
// CT_RPr에서 w:w(가로 배율) 뒤에 와야 하는 요소
const W_AFTER = /<w:(kern|position|sz|szCs|highlight|u|effect|bdr|shd|fitText|vertAlign|rtl|cs|em|lang|eastAsianLayout|specVanish|oMath)[ />]/;
const put = (inner, el, after) => { const m = inner.match(after); return m ? inner.slice(0, m.index) + el + inner.slice(m.index) : inner + el; };
// 막대 조각의 속성: 원래 속성에 mask_fill 색 바탕을 칠하고 네모 글자도 같은 색으로, 막대 폭이 원래 글자 폭과 같도록 가로 배율(%)을 준다
function maskRPr(rPr, scale) {
  let inner = (rPr || "<w:rPr></w:rPr>").replace(/^<w:rPr>|<\/w:rPr>$/g, "")
    .replace(/<w:shd [^>]*\/>|<w:highlight [^>]*\/>|<w:spacing [^>]*\/>|<w:w [^>]*\/>|<w:color [^>]*\/>/g, "");
  inner = put(inner, `<w:color w:val="${BL.T.mask_fill}"/>`, COLOR_AFTER);
  inner = put(inner, `<w:w w:val="${scale}"/>`, W_AFTER);
  inner = put(inner, `<w:shd w:val="clear" w:color="auto" w:fill="${BL.T.mask_fill}"/>`, SHD_AFTER);
  return "<w:rPr>" + inner + "</w:rPr>";
}
// LibreOffice는 라틴 글자와 한글이 붙은 자리(부서명, 카드사)에 글자 크기의 0.2만큼 간격을 저절로 넣는다(2026-10-18 실측: 9pt에서
// 1.8pt, 8.5pt에서 1.7pt). 네모는 한글 쪽 글자로 다뤄져 그 간격이 사라지고 뒤 글이 당겨졌다. 가린 조각 안과 같은 글 조각 안의 이웃 사이
// 경계 수만큼 막대 폭에 더한다. 숫자와 한글 사이는 joinDigitHangul이 간격을 없애므로 세지 않는다
const LATIN_HANGUL_GAP_EM = 0.2;
const HANGUL = /[\u1100-\u11FF\u3130-\u318F\uAC00-\uD7A3]/;
function scriptGaps(s, prev, next) {
  const cs = [prev, ...s, next].filter(Boolean);
  let g = 0;
  for (let i = 1; i < cs.length; i++)
    // 라틴 뒤 한글은 joinDigitHangul 이 간격을 없앤다. 한글 뒤 라틴은 옛 판에서만 간격이 남아 그때만 센다
    if (FROZEN && HANGUL.test(cs[i - 1]) && /[A-Za-z]/.test(cs[i])) g++;
  return g;
}
function maskRuns(xml) {
  return xml.replace(/<w:r>(<w:rPr>[\s\S]*?<\/w:rPr>)?<w:t( xml:space="preserve")?>([^<]*)<\/w:t><\/w:r>/g, (all, rPr, sp, txt) => {
    const t = unesc(txt);
    if (!BL.hit(t)) return all;
    const bold = /<w:b(?: w:val="(?:true|1|on)")?\/>/.test(rPr || "");
    // 글자 크기(반 포인트)와 원래 글자 간격(twip). 원래 폭 = 글꼴 폭 + 글자 수 x 원래 간격
    const pt = Number(((rPr || "").match(/<w:sz w:val="(\d+)"\/>/) || [0, 18])[1]) / 2;
    const sp0 = Number(((rPr || "").match(/<w:spacing w:val="(-?\d+)"\/>/) || [0, 0])[1]);
    const segs = BL.segments(t);
    return segs.map(([s, m], i) => {
      if (!m) return `<w:r>${rPr || ""}<w:t xml:space="preserve">${esc(s)}</w:t></w:r>`;
      const prev = i > 0 ? segs[i - 1][0].slice(-1) : "", next = i + 1 < segs.length ? segs[i + 1][0][0] : "";
      // 폭은 글자 간격이 아니라 가로 배율(w:w)로 맞춘다. LibreOffice는 글자 간격을 글자 사이(n-1 곳)에만 넣고, 음수 간격은 글자 크기의
      // 1/6 쯤에서 멈춰 막대가 넓어졌다(2026-10-18 실측: '시스템A' 2.9pt, '시스템B' 3.7pt 넓어 부서 줄이 두 줄로 넘어감)
      const w = BL.widthEm(s, bold) + LATIN_HANGUL_GAP_EM * scriptGaps(s, prev, next) + (sp0 / 20) * [...s].length / pt;
      const box = BL.M[bold ? "bold" : "regular"].box;
      // 네모 하나를 가로로 늘려 막대를 만든다(w:w는 600%까지, 그보다 긴 막대만 여러 개로 나눈다). 국문 문서에서 LibreOffice는 한글 뒤에
      // 놓인 네모를 한글 쪽 글자로 묶어 네모 사이마다 줄을 바꿀 수 있고 U+2060, U+FEFF도 무시한다. '시스템A' 막대가 줄 끝 '■' 와 다음 줄
      // '■■' 로 쪼개졌다(2026-10-18 국문 6쪽, 네 방식을 변환해 비교). 네모가 하나면 원본 낱말처럼 통째로 다음 줄로 넘어간다
      const n = Math.max(1, Math.ceil(w / (box * 6) - 1e-9)), scale = Math.round(w / (n * box) * 100);
      return `<w:r>${maskRPr(rPr, scale)}<w:t xml:space="preserve">${BL.FIG.repeat(n)}</w:t></w:r>`;
    }).join("");
  });
}

// Page number fields. The docx package writes PAGE and NUMPAGES as one run holding begin, instruction, separate and end with no
// result text, and LibreOffice then draws the number in the document default (9pt, near black) instead of the run's 7pt grey.
// Writing the field the way Word does, one run per part with a result run between separate and end, keeps the formatting
// (tested in LibreOffice: only this form worked). Applied to plain editions only, so
// older editions keep their footers.
function splitFieldRuns(xml) {
  // One run at a time: a pattern spanning runs picked up the previous run's formatting.
  return xml.replace(/<w:r>((?:(?!<\/w:r>)[\s\S])*)<\/w:r>/g, (whole, inner) => {
    if (!inner.includes('<w:fldChar w:fldCharType="begin"/>')) return whole;
    const rPr = (inner.match(/^<w:rPr>[\s\S]*?<\/w:rPr>/) || [""])[0], body = inner.slice(rPr.length);
    const parts = body.match(/<w:fldChar w:fldCharType="(?:begin|separate|end)"\/>|<w:instrText[^>]*>[^<]*<\/w:instrText>|<w:t[^>]*>[^<]*<\/w:t>/g) || [];
    const r = inner => `<w:r>${rPr}${inner}</w:r>`;
    return parts.map(p => p === '<w:fldChar w:fldCharType="separate"/>' ? r(p) + r("<w:t>1</w:t>") : r(p)).join("");
  });
}

async function save(doc, outPath, o = {}) {
  const zip = await JSZip.loadAsync(await Packer.toBuffer(doc));
  if (o.fieldResults) {
    for (const f of Object.keys(zip.files).filter(n => /^word\/footer\d*\.xml$/.test(n))) {
      zip.file(f, splitFieldRuns(await zip.file(f).async("string")));
    }
  }
  let xml = await zip.file("word/document.xml").async("string");
  if (BL.on) xml = maskRuns(xml);
  xml = xml.replace(/<w:t( xml:space="preserve")?>([^<]*)<\/w:t>/g,
    (_, sp, txt) => "<w:t" + (sp || "") + ">" + joinDigitHangul(txt) + "</w:t>");
  xml = xml
    .replace(/<w:pPr>([\s\S]*?)<\/w:pPr>/g, (_, inner) => "<w:pPr>" + withAutoSpace(inner) + "</w:pPr>")
    .replace(/<w:p>(?!<w:pPr>)/g, "<w:p><w:pPr>" + AUTOSPACE + "</w:pPr>");
  zip.file("word/document.xml", xml);
  fs.writeFileSync(outPath, await zip.generateAsync({ type: "nodebuffer" }));
  console.log("written");
}
// joinDigitHangul은 시험이 옛 판과 새 판의 차이를 본다(tests/test_guards.py)
module.exports = { save, joinDigitHangul };
