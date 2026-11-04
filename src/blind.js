// Blind edition, for sharing a document with names and contacts hidden. With OFFEROWL_BLIND=1, text that matches the mask patterns of src/blind.json is
// covered by a bar of the original width (mask_fill color, dark red). The text is never replaced by other words, only
// covered. save.js calls this for each text run of the docx, and deck.js for each text node of the HTML and SVG. The
// table and the principles are in the header comment of blind.json.
const T = require("./blind.json");
const M = require("./blind_metrics.json");
const on = process.env.OFFEROWL_BLIND === "1";
// The resume layout (layout.js) does not know the document language (the Korean and the English base editions both call
// setLangKo(true)), so the English entry script passes OFFEROWL_BLIND_LANG=en.
const lang = process.env.OFFEROWL_BLIND_LANG === "en" ? "en" : "ko";
const RE = new RegExp(T.mask.map(p => "(?:" + p + ")").join("|"), "g");
const WHOLE = (T.mask_whole || []).map(p => new RegExp("^(?:" + p + ")$"));

// Splits s into [text, masked] pieces. The spaces inside a matched phrase are not masked, so the bar is cut at each
// word, as the original words are, and the line can wrap there.
function segments(s) {
  const out = [];
  let last = 0;
  for (const m of s.matchAll(RE)) {
    if (!m[0]) continue;
    if (m.index > last) out.push([s.slice(last, m.index), false]);
    // A value that is one unit, such as a contact value, is covered with its spaces by a single bar (cutting at every
    // space scattered the bar into small pieces and looked untidy)
    if (WHOLE.some(r => r.test(m[0]))) out.push([m[0], true]);
    else for (const part of m[0].split(/(\s+)/)) if (part) out.push([part, !/^\s+$/.test(part)]);
    last = m.index + m[0].length;
  }
  if (last < s.length) out.push([s.slice(last), false]);
  return out;
}
const hit = s => typeof s === "string" && s.search(RE) >= 0;

// Width of a text in em, from the real advance widths of Pretendard (the table in blind_metrics.json). All Hangul
// characters share one width from the table, and a character missing from the table counts as 0.6
function widthEm(s, bold) {
  const t = M[bold ? "bold" : "regular"];
  let w = 0;
  for (const ch of s) w += /[\u1100-\u11FF\u3130-\u318F\uAC00-\uD7A3]/.test(ch) ? t.hangul : (t.ascii[ch] ?? 0.6);
  return w;
}
// Makes the bar exactly as wide as the original text. It places the rounded-up number of squares (U+25A0) and takes the
// surplus width back with a negative character spacing. The squares have the same color as the background, so they read
// as one continuous bar, and only the square glyphs are left in the text layer. A bar made of space characters would be
// stretched by justification (the Korean resume went to seven pages), and the spaces in the text layer would make a
// checker read the bar as a column break.
const FIG = "\u25A0";
function fit(s, bold, extraEm = 0) {
  const w = widthEm(s, bold) + extraEm, nb = M[bold ? "bold" : "regular"].box;
  const n = Math.max(1, Math.ceil(w / nb - 1e-9));
  return { n, ls: w / n - nb };          // number of squares, and the spacing to add per glyph (em)
}
// For HTML text nodes: a bar of squares on a mask_fill background (the squares are transparent, and only the square
// glyphs remain in the text layer). In places such as titles the weight and letter spacing differ, so the pre-measured
// width would be off. The original text is therefore kept in data-t, the browser measures it with the real font before
// printing, fits the bar width to it and then removes data-t (BLIND_JS in deck.js). Nothing of it remains in the PDF.
const attr = s => s.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");
function htmlBar(s) {
  const { n, ls } = fit(s, false);
  return `<span class="bm" data-t="${attr(s)}" style="letter-spacing:${ls.toFixed(4)}em">${FIG.repeat(n)}</span>`;
}
// For SVG figures: one square glyph of the same font is stretched horizontally to the original width (textLength), so
// the glyph height and the vertical alignment stay the same. The width is estimated from the font table, and before
// printing the browser replaces it with the real width, measured by briefly putting the original text into the same
// <text> element (BLIND_JS in deck.js). The table has only two weights, regular and bold, so a bar for semibold text at
// another size was off by almost 2pt and pushed the text after it.
function svgBar(s, fontSize, bold) {
  return `<tspan class="bms" data-t="${attr(s)}" fill="#${T.mask_fill}" textLength="${(widthEm(s, bold) * fontSize).toFixed(2)}" lengthAdjust="spacingAndGlyphs">\u25A0</tspan>`;
}

module.exports = { on, lang, T, M, FIG, segments, hit, widthEm, fit, htmlBar, svgBar };
