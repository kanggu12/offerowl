// The portfolio comes in two languages. Korean is the source text. The English edition is built from the same source with
// DECK_LANG=en, and each string goes through the table in en.js just before it is drawn or measured.
// The swap happens in five places only: P.text (figure text) and tw (text width) in draw.js, wrap (line breaking) in the slide
// templates, and rich (HTML text) and tags in deck.js. Line breaks and box widths are computed from the English text, so the
// layout is rebuilt for English, and text that still overflows is caught by the probe in deck.js as usual.
//
// Korean strings that have no entry are collected (misses) and the build fails on them at its end. Editing a Korean sentence
// breaks the link to its English entry and stops the English build, so the two editions cannot drift apart silently when only
// one side is edited.
const LANG = process.env.DECK_LANG === "en" ? "en" : "ko";
const HANGUL = /[ㄱ-ㆎ가-힣]/;
let DICT = null;
const miss = new Map();
// Table entries that the English build actually looked up. Entries for old sentences used to pile up in the table after every
// Korean edit, so unused() lists the entries a build did not touch. An entry that no English edition used is stale and can be
// deleted from the table.
const used = new Set();
// Pieces that the line breaker (wrap in the slide templates) cut from a sentence that has no entry. They stop occurring once
// the parent sentence is translated, so they are left out of the list of missing entries.
const frag = new Set();

// quiet is set when only a width is measured (tw in draw.js). Line breaking measures countless candidate lines, so those pieces
// are not counted as missing. Text that is really drawn is counted by P.text.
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
  // Periods use a plain hyphen in English ("2024.02 ~ 2025.01" becomes "2024.02 - 2025.01"). A period string that is not in the
  // table is converted here too.
  return String(v).replace(/(\d)\s*~\s*(\d)/g, "$1 - $2");
}

// For a Korean word that becomes a different English word depending on where it appears (one word for "operation" is Production
// as a stage in a model registry and Operations as a menu entry). A caller that passes a context name makes this look up the
// table key "context|word" first. The Korean edition returns the word unchanged.
function trc(ctx, s) {
  if (LANG !== "en") return s;
  if (!DICT) DICT = require("./en");
  const k = ctx + "|" + s;
  if (Object.prototype.hasOwnProperty.call(DICT, k)) { used.add(k); return DICT[k]; }
  return s;
}

module.exports = { LANG, tr, trc, HANGUL, fragment: lines => lines.forEach(l => frag.add(l)), misses: () => [...miss.keys()].filter(k => !frag.has(k)),
  unused: () => Object.keys(DICT || require("./en")).filter(k => !used.has(k)) };
