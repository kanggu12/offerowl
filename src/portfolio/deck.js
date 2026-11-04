// Assembler for the 16:9 portfolio deck. It builds the slides as HTML; a separate step prints that HTML to PDF with chromium
// (resume.py does it for the generic path).
// The look (colors, font, bands, cards, tags, yellow highlight) lives in theme.css and is carried over unchanged from the
// career-history resume layout (layout.js).
//
// A measurement script (PROBE, at the bottom) runs on every slide. It measures elements that leave the slide, text that overflows
// its box, footer intrusion, picture resolution and the empty space below a box, and leaves the result as JSON in #probe-out.
// The checks (check_generic.py) judge the deck from that JSON, so none of this has to be found by eye.
const fs = require("fs");
const path = require("path");
// Blind edition, made for attaching to a public profile. Text matched by "mask" in src/blind.json is hidden behind a bar of its
// original width (color mask_fill). Pictures are not hidden as a whole; only the matching text inside them is. A band across the
// top of the cover and a label in every slide footer make the blind edition obvious at a glance (BLIND_CSS).
const BL = require("../blind");
// A word joiner (U+2060, no line break allowed) goes between a bar and a Latin letter, digit or Hangul letter right next to it
// (for example a bar followed by "Gbps"). The original word is never split (keep-all) and moves to the next line as a whole, but
// the edge of a bar is a break opportunity, so the blind edition would wrap between the bar and the rest of the word. Inside the
// bar, white-space: nowrap on .bm prevents wrapping.
const WORD = /[A-Za-z0-9\u1100-\u11FF\u3130-\u318F\uAC00-\uD7A3]/;
function maskHtmlText(t) {
  if (!BL.hit(t)) return t;
  const segs = BL.segments(t);
  return segs.map(([s, m], i) => {
    if (!m) return s;
    const prev = i > 0 ? segs[i - 1][0].slice(-1) : "", next = i + 1 < segs.length ? segs[i + 1][0][0] : "";
    return (WORD.test(prev) ? "\u2060" : "") + BL.htmlBar(s) + (WORD.test(next) ? "\u2060" : "");
  }).join("");
}
// In SVG the bar width is fitted per <text> element, from its font size and weight
function maskSvg(svg) {
  return svg.replace(/<text\b([^>]*)>([\s\S]*?)<\/text>/g, (all, attrs, inner) => {
    const fs = Number((attrs.match(/font-size="([\d.]+)"/) || [0, 12])[1]);
    const bold = Number((attrs.match(/font-weight="(\d+)"/) || [0, 400])[1]) >= 600 || /font-weight="bold"/.test(attrs);
    const body = inner.replace(/(^|>)([^<]+)/g, (m, a, t) => a + (BL.hit(t) ? BL.segments(t).map(([s, mk]) => mk ? BL.svgBar(s, fs, bold) : s).join("") : t));
    return `<text${attrs}>${body}</text>`;
  });
}
function blindHtml(html) {
  const repl = s => s.replace(/(^|>)([^<]+)/g, (m, a, t) => a + maskHtmlText(t));
  let out = "", depth = 0, start = 0, m;
  const re = /<svg\b|<\/svg>/g;
  while ((m = re.exec(html))) {
    if (m[0] !== "</svg>") { if (depth === 0) { out += repl(html.slice(start, m.index)); start = m.index; } depth++; }
    else if (--depth === 0) { out += maskSvg(html.slice(start, re.lastIndex)); start = re.lastIndex; }
  }
  return out + repl(html.slice(start));
}
// Bar width fitting before printing: measure the original text (data-t) on a canvas with the real font, weight, size and letter
// spacing of its place, set the letter spacing of the bar (a run of square glyphs) so that it matches that width, then delete
// data-t. It runs before the measurement script (PROBE). Chromium finishes it inside --virtual-time-budget, before it prints
// the PDF.
const BLIND_JS = `(async () => {
  await document.fonts.ready;
  const cv = document.createElement("canvas").getContext("2d");
  for (const el of document.querySelectorAll(".bm[data-t]")) {
    const cs = getComputedStyle(el.parentElement);
    cv.font = cs.fontStyle + " " + cs.fontWeight + " " + cs.fontSize + " " + cs.fontFamily;
    cv.letterSpacing = cs.letterSpacing === "normal" ? "0px" : cs.letterSpacing;
    const want = cv.measureText(el.getAttribute("data-t")).width;
    el.removeAttribute("data-t");
    el.style.letterSpacing = "0px";
    const have = el.getBoundingClientRect().width, n = el.textContent.length;
    el.style.letterSpacing = ((want - have) / n).toFixed(3) + "px";
  }
  // SVG 막대: 같은 <text> 안에 원래 글을 잠깐 넣어 실제 폭(굵기, 크기, 자간 그대로)을 재고 textLength로 맞춘 뒤 원래 글을 지운다
  for (const ts of document.querySelectorAll("tspan.bms[data-t]")) {
    const tmp = document.createElementNS("http://www.w3.org/2000/svg", "tspan");
    tmp.textContent = ts.getAttribute("data-t");
    ts.parentNode.insertBefore(tmp, ts);
    const w = tmp.getComputedTextLength();
    tmp.remove();
    ts.removeAttribute("data-t");
    if (w > 0) ts.setAttribute("textLength", w.toFixed(2));
  }
})();`;
// Blind edition markers: a band across the top of the cover (.blindbar) and a label in every slide footer (.bv), both in dark red
// (mark_fill). The masking bars use the same red, so markers and bars read as one set.
const BLIND_CSS = lang => `
/* 막대는 바탕색만 보인다. 네모 글자는 투명(음수 간격으로 줄인 폭 밖으로 글자가 삐져나와 뒤 글자에 붙어 보였다). 표지 글자색 규칙(.cover .contact span 등)에
   덮이지 않게 !important */
.bm { background: #${BL.T.mask_fill} !important; color: transparent !important; border-radius: 1.5px; white-space: nowrap; }
.cover .top { position: relative; }
.cover .blindbar { position: absolute; left: 0; right: 0; top: 0; height: 26px; background: #${BL.T.mark_fill}; color: #FFFFFF;
  display: flex; align-items: center; justify-content: center; gap: 16px; }
.cover .blindbar b { font-size: 11.5px; font-weight: 700; letter-spacing: 2.2px; }
.cover .blindbar i { width: 1px; height: 11px; background: rgba(255,255,255,0.75); }
.cover .blindbar span { font-size: 11.5px; font-weight: 400; color: #FFECEA; }
.foot .bv { margin-left: 10px; padding: 1px 6px; background: #${BL.T.mark_fill}; color: #FFFFFF; font-weight: 700; letter-spacing: 1px; border-radius: 2px; }
`;

const ROOT = path.join(__dirname, "..", "..");
// Screen captures and design-document pictures from work stay outside the repository, like the logos. run.sh mounts them at
// /resume-assets.
const ASSETS = fs.existsSync("/resume-assets") ? "/resume-assets" : path.join(ROOT, "..", "resume-assets");

const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
// rich() below turns ==phrase== into a yellow highlight (the same notation as the resume) and **text** into bold. In the English
// edition the whole sentence goes through the table first and the notation is expanded afterwards (i18n.js).
const { tr, LANG, HANGUL, fragment } = require("./i18n");
// A hyphenated word (SD-WAN, Scale-out) is wrapped into one nowrap unit so that a line never breaks after its hyphen. In a Korean
// card, 'SD-WAN' used to split into 'SD-' at the end of a line and 'WAN' on the next.
// A command-line option (--user) gets the same treatment: 'systemctl --user' used to split into '--' and 'user'.
const nobreak = t => t.replace(/(^|[^\w&#;-])([A-Za-z0-9]+(?:-[A-Za-z0-9]+)+)(?=$|[^\w-])/g, '$1<span class="nw">$2</span>')
  .replace(/(^|[\s(])(--?[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*)(?=$|[^\w-])/g, '$1<span class="nw">$2</span>');
// The house style puts a space between a Latin word and the Korean particle (josa) that follows it. If the line broke at that
// space, the next line would start with the particle (the deck check flags this), and rewording the sentence only moved the break
// somewhere else. So that one space becomes a no-break space. The source string is untouched, so the keys of the English table
// are not affected.
const JOSA = "을|를|이|가|은|는|의|으로|로|와|과|에서|에|까지|부터|도|만|에는|에서는|으로는|이나|이라|이며|이고|이라는|라는|보다|처럼|마다|와는|과는|로는|에게";
const keepJosa = t => t.replace(new RegExp(`([A-Za-z0-9)\\]%+]) (${JOSA})(?=[\\s.,)/]|$)`, "g"), "$1\u00a0$2");
const rich = s => nobreak(keepJosa(esc(tr(s)))).replace(/==(.+?)==/g, "<mark>$1</mark>").replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");

// Picture path. Forms: "pf:<folder>/<file>.png" (a picture under portfolio/ in the assets folder), "fig:<file>.png" (a generated
// figure under output/_fig) and "logo:<name>" (a logo tile under output/_logos).
function src(ref) {
  const [kind, rest] = ref.split(/:(.+)/);
  let p;
  if (kind === "pf") p = path.join(ASSETS, "portfolio", rest);
  else if (kind === "fig") p = path.join(ROOT, "output", "_fig", rest);
  else if (kind === "logo") p = path.join(ROOT, "output", "_logos", "tile_" + rest + ".png");
  else throw new Error("그림 경로 종류를 모름: " + ref);
  if (!fs.existsSync(p)) throw new Error("그림이 없다: " + p);
  return "file://" + p;
}

// Number circle on a card title. The baseline of HTML text snaps to whole pixels, so depending on the fractional position of the
// card the digit moved up and down inside the circle by as much as 1.1px. The circle and the digit are drawn in one SVG so they
// share a coordinate system, and the vertical center of the digit's ink lands on the center of the circle (9).
const mkSvg = n => {
  const { inkV } = require("./draw"), [t, b] = inkV(String(n), 10.5, true), y = Math.round((9 - (t + b) / 2) * 100) / 100;
  return `<svg class="mkc" viewBox="0 0 18 18" width="18" height="18"><circle cx="9" cy="9" r="9" fill="#1B2E4B"/>` +
    `<text x="9" y="${y}" font-size="10.5" font-weight="700" fill="#FFFFFF" text-anchor="middle">${esc(String(n))}</text></svg>`;
};
const h = {
  esc, rich, src,
  // Header: the part of the title before a double space is the large title, the part after it the grey subtitle. The header line
  // (chapter, project, label on the right) and the chips are filled in by generic_structure.js.
  sec: (title, en, note) => {
    const t = String(tr(title)), [main, ...rest] = t.split(/\s{2,}/);
    // Pieces of a title that has no table entry are not added to the missing list (the whole title is already on it)
    if (HANGUL.test(t)) fragment([main, rest.join(" ")].filter(x => x && x !== t));
    return `<div class="sec" data-en="${esc(en || "")}"><!--EYEBROW--><div class="ttl"><h1>${rich(main)}` +
      (rest.length ? `<span class="t2">${rich(rest.join(" "))}</span>` : "") + `</h1>${note ? `<span class="note">${rich(note)}</span>` : ""}</div></div>`;
  },
  lede: t => `<p class="lede">${rich(t)}</p>`,
  cap: t => `<div class="cap">${rich(t)}</div>`,
  sub: t => `<div class="sub">${rich(t)}</div>`,
  tags: ts => ts && ts.length ? `<div class="tags">${ts.map(t => `<span>${esc(tr(t))}</span>`).join("")}</div>` : "",
  // Card. A body that is an array becomes a bullet list. The number that pairs a card with a figure sits at the right end of the
  // title line (the same side where the figure panel carries its number), so the titles of cards with and without a number start
  // in the same column. Cards carry no line icon: it would be decoration with no fixed meaning.
  card: (title, body, o = {}) => `<div class="card${o.white ? " white" : ""}"${o.style ? ` style="${o.style}"` : ""}>` +
    (title ? `<h3><span>${rich(title)}</span>${o.no ? `<span class="mk">${mkSvg(o.no)}</span>` : ""}</h3>` : "") +
    // No technology tag row under a card. The names already appear in the stack entry of the header line, in the figure and in the
    // card text, so they are woven into those instead of being listed again.
    (Array.isArray(body) ? `<ul>${body.map(b => `<li>${rich(b)}</li>`).join("")}</ul>` : `<p>${rich(body)}</p>`) + `</div>`,
  // Flagship project card (the resume's fhighlights): problem / what was done / result
  hcard: c => `<div class="hcard"><div class="hd"><b>${rich(c.title)}</b><span>${rich(c.where || "")}</span></div>` +
    // A row's third value (extra detail) follows the main value only on the wide portfolio card; the narrow resume card shows the
    // main value alone.
    `<div class="bd">${c.rows.map(([k, v, more]) => `<span class="k">${esc(tr(k))}</span><span class="v">${rich(v)}${more ? ". " + rich(more) : ""}</span>`).join("")}` + `</div></div>`,
  // Bullet list (the resume's fbul). An item may be a [bold lead, text] pair.
  bul: items => `<ul class="bul">${items.map(it => Array.isArray(it)
    ? `<li><b>${rich(it[0])}</b> ${rich(it[1])}</li>` : `<li>${rich(it)}</li>`).join("")}</ul>`,
  quote: (head, text) => `<div class="quote"><b>${rich(head)}</b><p>${rich(text)}</p></div>`,
  // Figure. ref is either a path for src() or an SVG string. o.cap is the caption below the figure and o.style sets the cell size.
  fig: (ref, o = {}) => `<figure class="fig${o.natural ? " natural" : ""}${o.cls ? " " + o.cls : ""}"${o.style ? ` style="${o.style}"` : ""}><div class="frame${o.bare ? " bare" : ""}">` +
    (ref.trim().startsWith("<svg") ? ref : `<img src="${src(ref)}" alt="">`) + `</div>` +
    (o.cap ? `<figcaption>${rich(o.cap)}</figcaption>` : "") + `</figure>`,
  table: (head, rows, o = {}) => `<table class="t"${o.style ? ` style="${o.style}"` : ""}><tr>${head.map(x => `<th>${rich(x)}</th>`).join("")}</tr>` +
    rows.map(r => `<tr>${r.map((x, i) => `<td${i === 0 && o.key ? ' class="k"' : ""}>${rich(x)}</td>`).join("")}</tr>`).join("") + `</table>`,
  div: (cls, ...kids) => `<div class="${cls}">${kids.join("")}</div>`,
  grid: (cls, style, ...kids) => `<div class="body ${cls}"${style ? ` style="${style}"` : ""}>${kids.join("")}</div>`,
};

// Table of glyph outline bounds for the characters used in figure text (SVG text). The probe's check of text inside boxes uses it
// to work out where the ink falls.
const glyphsOf = body => {
  const chars = new Set(" -0123456789");
  // Strip the tspan elements inside the text (draw.js splitSub) and collect only the characters
  for (const m of body.matchAll(/<text[^>]*>([\s\S]*?)<\/text>/g))
    for (const ch of m[1].replace(/<[^>]+>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&amp;/g, "&")) chars.add(ch);
  return require("./draw").glyphTable([...chars]);
};

// A color set from a theme file (OFFEROWL_THEME_FILE, the same file the resume's layout.js reads). Its colors override the theme.css
// variables. The mapping is the same pair list that the resume and the deck keep in step (nameFill is --navy, acc2 is --blue, band
// is --band, rule is --rule, key is --key). --deep is the name-cell color made a little darker. Without a theme file this
// returns an empty string, so the default output stays byte-identical.
function themeFileCss(name) {
  // With a set name (the theme setting of the generic deck) use that set. Without a name, use OFFEROWL_THEME or navy, but only when a
  // theme file exists. With neither a name nor a file, return an empty string.
  if (!name && !process.env.OFFEROWL_THEME_FILE) return "";
  if (name === "navy" && !process.env.OFFEROWL_THEME_FILE) return "";   // the built-in navy is theme.css as it is, with hand-picked pale steps
  const t = require("../theme_load").theme(name || process.env.OFFEROWL_THEME || "navy");
  const dark = hex => "#" + [0, 2, 4].map(i => Math.round(parseInt(hex.slice(i, i + 2), 16) * 0.75).toString(16).padStart(2, "0")).join("");
  // Pale steps mixed toward white (--b2, --b3 and --b4 are pale steps of the accent color, --paper is the figure frame background)
  const tint = (hex, k) => "#" + [0, 2, 4].map(i => Math.round(parseInt(hex.slice(i, i + 2), 16) * (1 - k) + 255 * k).toString(16).padStart(2, "0")).join("");
  // Dark color: the name-cell color, but when that is light (the mono set's E4E4E4) the section-title color, then the accent color,
  // whichever is dark enough first, else near black. Otherwise white text lands on a light fill and fails the contrast check.
  const lum = hex => [0, 2, 4].map(i => parseInt(hex.slice(i, i + 2), 16)).reduce((a, c, i) => a + c * [0.299, 0.587, 0.114][i], 0);
  const deepC = [t.nameFill, t.sec, t.acc].find(x => x && lum(x) < 140) || "1F1F1F";
  const acc0 = t.acc2 || t.acc, acc = lum(acc0) < 170 ? acc0 : deepC;
  const v = { navy: deepC, blue: acc, band: t.band, rule: t.rule, key: t.key };
  return ":root{" + Object.entries(v).filter(([, x]) => x).map(([k, x]) => `--${k}:#${x};`).join("") + `--deep:${dark(deepC)};` +
    `--b2:${tint(acc, 0.3)};--b3:${tint(acc, 0.55)};--b4:${tint(acc, 0.8)};--paper:${tint(deepC, 0.95)};}`;
}

class Deck {
  // theme: name of a color set (generic deck). lang: 'ko' or 'en' (generic deck; without it the language comes from the DECK_LANG
  // environment variable as before). css: CSS to append (generic deck only; a caller that omits it keeps the output byte-identical).
  constructor({ title, footer, theme, lang, css }) { this.title = title; this.footer = footer; this.slides = []; this.theme = theme; this.lang = lang || LANG; this.css = css || ""; }
  // meta.company: the company section a slide belongs to (the length check counts by it). meta.part: the contents group.
  add(meta, ...parts) { this.slides.push({ meta, html: parts.join("") }); return this.slides.length; }
  render(outPath) {
    // The English edition appends theme_en.css (body text size and letter spacing). The Korean HTML is not affected.
    const css = fs.readFileSync(path.join(__dirname, "theme.css"), "utf8") +
      (this.lang === "en" ? fs.readFileSync(path.join(__dirname, "theme_en.css"), "utf8") : "") +
      (BL.on ? BLIND_CSS(LANG) : "") + themeFileCss(this.theme) + this.css;
    const n = this.slides.length;
    let body = this.slides.map((s, i) =>
      `<section class="slide${s.meta.cls ? " " + s.meta.cls : ""}" data-company="${esc(s.meta.company || "")}" data-part="${esc(s.meta.part || "")}" ` +
      `data-kind="${esc(s.meta.kind || "")}">` +
      s.html + (s.meta.rail || "") + (s.meta.nofoot ? "" : `<div class="foot"><span>${esc(tr(this.footer))}${BL.on ? `<b class="bv">${BL.T.footer[LANG === "en" ? "en" : "ko"]}</b>` : ""}${s.meta.footnote ? "   " + esc(tr(s.meta.footnote)) : ""}</span>` +
        `<span class="n">${i + 1} / ${n}</span></div>`) +
      `</section>`).join("\n");
    // The blind edition (OFFEROWL_BLIND=1) masks matching text run by run (src/blind.json: customer names and the like). Attributes
    // inside tags (picture paths, links) are left alone.
    if (BL.on) body = blindHtml(body);
    const html = `<!doctype html><html lang="${this.lang}"><head><meta charset="utf-8"><title>${esc(tr(this.title))}</title>` +
      `<style>${css}</style><script>if (location.search.indexOf("prose") >= 0) document.documentElement.classList.add("prose-only")</script>` +
      `</head><body>${body}<pre id="probe-out"></pre><script>window.GLYPHS = ${JSON.stringify(glyphsOf(body))};</script>${BL.on ? `<script>${BLIND_JS}</script>` : ""}<script>${PROBE}</script></body></html>`;
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, html);
    // check_render.py expects a list of the labels the layout drew. Slides have no tab labels, so both lists are empty.
    const stem = outPath.replace(/\.html$/, "");
    fs.writeFileSync(stem + ".labels.json", "[]");
    fs.writeFileSync(stem + ".labels-tab.json", "[]");
    // A project that spans several slides carries the same title (the project name) on each of them (generic_structure.js). The
    // repetition is intended, so the texts listed in <name>.repeat.json are exempt from the text-reuse check (a run of six words used
    // twice). A part marker such as (1/2) is cut from the title, and only texts that occur at least twice are listed.
    // The role, context and stack line (pmeta) repeats word for word on the following slides too, so it is listed as well.
    const plain = s => s.replace(/<[^>]+>/g, " ").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"')
      .replace(/\s+/g, " ").trim();
    // The part marker (1/2) is attached to the large title, and the grey one-line introduction (t2) is the same on every slide. The
    // title is listed without (1/2). The introduction and the pmeta right after it are listed as one joined piece, since a six-word
    // run across the end of the introduction and the start of pmeta is an intended repeat too.
    const titleCount = {};
    for (const s of this.slides) {
      const m = s.html.match(/<h1>([\s\S]*?)<\/h1>/);
      const pm = s.html.match(/<div class="pmeta">([\s\S]*?)<\/div>/);
      const t2 = m && (m[1].match(/<span class="t2">([\s\S]*?)<\/span>/) || [])[1];
      // The prose-check view (.prose-only) hides the labels in pmeta (for example the bold role label), so the text is listed without
      // the labels.
      const parts = [m && plain(m[1].replace(/<span class="t2">[\s\S]*?<\/span>/g, "")).replace(/\s*\(\d+\/\d+\)$/, ""),
        [t2 && plain(t2), pm && plain(pm[1].replace(/<b>[\s\S]*?<\/b>/g, " "))].filter(Boolean).join(" ")];
      for (const x of parts) if (x) titleCount[x] = (titleCount[x] || 0) + 1;
    }
    fs.writeFileSync(stem + ".repeat.json", JSON.stringify(Object.keys(titleCount).filter(t => titleCount[t] > 1)));
    return n;
  }
}

// Measured in the browser, slide by slide, once the fonts and pictures have loaded.
const PROBE = String.raw`
(async () => {
  await document.fonts.ready;
  await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
  const name = e => e.tagName.toLowerCase() + (e.className && typeof e.className === "string" ? "." + e.className.trim().split(/\s+/).join(".") : "");
  const txt = e => (e.textContent || "").trim().replace(/\s+/g, " ").slice(0, 40);
  // 글자와 그림이 실제로 찍힌 맨 아래 y
  const inkBottom = el => {
    let b = -1e9;
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) {
      if (!t.textContent.trim()) continue;
      const rg = document.createRange(); rg.selectNodeContents(t);
      for (const r of rg.getClientRects()) if (r.height) b = Math.max(b, r.bottom);
    }
    el.querySelectorAll("img, svg, table").forEach(x => { const r = shown(x); if (r) b = Math.max(b, r.bottom); });
    return b;
  };
  // object-fit: contain으로 실제 그려진 그림 영역
  const shown = x => {
    const r = x.getBoundingClientRect();
    if (!r.width || !r.height) return null;
    if (x.tagName === "svg" && x.viewBox && x.viewBox.baseVal && x.viewBox.baseVal.width) {
      const vb = x.viewBox.baseVal, k = Math.min(r.width / vb.width, r.height / vb.height);
      const w = vb.width * k, hh = vb.height * k;
      return { left: r.left + (r.width - w) / 2, top: r.top + (r.height - hh) / 2, width: w, height: hh, bottom: r.top + (r.height + hh) / 2, right: r.left + (r.width + w) / 2 };
    }
    if (x.tagName !== "IMG" || !x.naturalWidth) return r;
    const s = Math.min(r.width / x.naturalWidth, r.height / x.naturalHeight);
    const w = x.naturalWidth * s, hh = x.naturalHeight * s;
    return { left: r.left + (r.width - w) / 2, top: r.top + (r.height - hh) / 2, width: w, height: hh, bottom: r.top + (r.height + hh) / 2, right: r.left + (r.width + w) / 2 };
  };
  const out = { slides: [] };
  document.querySelectorAll(".slide").forEach((s, si) => {
    // 아래 가려짐 검사(elementFromPoint)는 화면 안의 점만 본다. 슬라이드마다 화면에 올려 놓고 잰다.
    // 사각형은 모두 이 위치 기준이라 한 슬라이드를 재는 동안에는 다시 굴리지 않는다
    s.scrollIntoView();
    const R = s.getBoundingClientRect();
    const foot = s.querySelector(".foot");
    const limit = foot ? foot.getBoundingClientRect().top - 4 : R.bottom - 30;
    const rec = { n: si + 1, company: s.dataset.company, part: s.dataset.part, kind: s.dataset.kind,
                  title: txt(s.querySelector(".sec h1") || s), issues: [], imgs: [], gaps: [] };
    s.querySelectorAll("*").forEach(e => {
      // 왼쪽 길잡이 막대는 슬라이드 높이 끝까지 서는 바탕이라 바닥글 침범 대상이 아니다(탭 배치는 structure.js가 계산한다)
      if (e.closest(".foot, .rail") || e.id === "probe-out") return;
      // 챕터 표지의 좌우 판은 바탕이라 슬라이드 끝까지 칠한다. 판 속 글과 그림은 그대로 잰다
      if (e.matches(".chapter .cl, .chapter .cr")) return;
      const r = e.getBoundingClientRect();
      if (!r.width && !r.height) return;
      if (r.left < R.left - 0.5 || r.right > R.right + 0.5 || r.top < R.top - 0.5 || r.bottom > R.bottom + 0.5)
        rec.issues.push("슬라이드 밖으로 나감: " + name(e) + " '" + txt(e) + "'");
      else if (r.bottom > limit + 0.5 && !e.closest(".cover .top"))
        rec.issues.push("바닥글 자리를 침범: " + name(e) + " '" + txt(e) + "' (" + Math.round(r.bottom - limit) + "px)");
    });
    s.querySelectorAll(".card, .hcard, .hcard .bd, .fig .frame, .body > *, .stack > *, .body, .rest, .plist, .toc2, .pcover .main > *, .pcover .blk, .chapter .cl, .chapter .cr").forEach(e => {
      if (e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1)
        rec.issues.push("칸을 넘침: " + name(e) + " '" + txt(e) + "' (" + (e.scrollHeight - e.clientHeight) + "px)");
    });
    // HTML 글자의 겹침과 가려짐. 2026-10-14 회사 챕터 표지에서 열세 번째 프로젝트 줄이 목록 칸을 넘어 아래 그림에 덮였는데,
    // 칸 넘침 검사가 그 목록을 재지 않았고 그림 검사는 HTML 글자를 보지 않아 통과했다("…"). 칸 이름을 늘리는 것만으로는
    // 다음 새 칸에서 같은 일이 난다. 글자 줄마다 사각형을 모아 서로 겹치는지, 그 자리 맨 위에 다른 요소가 올라와 있는지 본다
    const lines = [];
    const tw2 = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
    for (let t = tw2.nextNode(); t; t = tw2.nextNode()) {
      const p = t.parentElement;
      if (!t.textContent.trim() || !p || p.closest("svg, .foot, .rail, #probe-out")) continue;
      const rg = document.createRange(); rg.selectNodeContents(t);
      for (const r of rg.getClientRects()) if (r.width > 1 && r.height > 1) lines.push({ p, r, t: t.textContent.trim().replace(/\s+/g, " ").slice(0, 24) });
    }
    // 노란 강조가 두 줄로 꺾인 것. 이력서는 check_lines.py가 PDF 좌표로 본다
    s.querySelectorAll("mark").forEach(m => {
      if (m.closest("svg, .foot, .rail")) return;
      rec.marks = (rec.marks || 0) + 1;
      (rec.markText = rec.markText || []).push((m.textContent || "").trim().replace(/\s+/g, " "));   // 길이와 이름은 check_deck.py가 본다
      const tops = [];
      for (const r of m.getClientRects()) if (r.width > 1 && r.height > 1 && !tops.some(t => Math.abs(t - r.top) < r.height * 0.5)) tops.push(r.top);
      if (tops.length > 1) rec.issues.push("강조가 두 줄로 꺾임: '" + txt(m) + "'");
    });
    for (let i = 0; i < lines.length; i++) for (let j = i + 1; j < lines.length; j++) {
      const a = lines[i], c = lines[j];
      if (a.p === c.p) continue;
      const ix = Math.min(a.r.right, c.r.right) - Math.max(a.r.left, c.r.left), iy = Math.min(a.r.bottom, c.r.bottom) - Math.max(a.r.top, c.r.top);
      if (ix > 2 && iy > Math.min(a.r.height, c.r.height) * 0.3) rec.issues.push("글 겹침: '" + a.t + "' / '" + c.t + "'");
    }
    lines.forEach(l => {
      const x = l.r.left + Math.min(l.r.width / 2, 12), y = (l.r.top + l.r.bottom) / 2;
      const top = document.elementFromPoint(x, y);
      if (top && !l.p.contains(top) && !top.contains(l.p)) rec.issues.push("글이 가려짐: '" + l.t + "' 위에 " + name(top));
    });
    // 한 줄이어야 하는 글: 제목 줄, 리드, 그림 설명, 챕터 표지와 목차의 프로젝트 이름.
    // 두 줄이 되면 리드와 설명은 그림을 줄이고 이름은 끝 낱말 하나가 다음 줄에 혼자 남는다. 눈으로 훑다 영문 설명 둘과 표지 이름 하나를 놓쳤다.
    // 줄 수는 글자 사각형을 세로로 겹치는 것끼리 묶어 센다(굵은 머리와 회색 본문이 한 줄에 섞인 설명도 한 줄로 센다)
    const lineCount = (el, direct) => {
      const nodes = [];
      // direct는 이름 글자만 본다. 같은 칸 안에 블록으로 따로 서는 부제(.tg), 역할 줄(.rc), 기간(.per), 목차 설명(em)은 뺀다.
      // 하이픈 낱말을 묶은 span.nw는 이름의 일부라 넣는다
      const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      for (let t = w.nextNode(); t; t = w.nextNode()) if (!direct || !t.parentElement.closest(".tg, .rc, .per, em, .pg")) nodes.push(t);
      const rs = [];
      nodes.forEach(t => {
        if (!t.textContent.trim()) return;
        const rg = document.createRange(); rg.selectNodeContents(t);
        for (const r of rg.getClientRects()) if (r.width > 1 && r.height > 1) rs.push({ top: r.top, bottom: r.bottom });
      });
      rs.sort((a, b) => a.top - b.top);
      const ls = [];
      rs.forEach(r => {
        const l = ls.find(l => Math.min(l.bottom, r.bottom) - Math.max(l.top, r.top) > Math.min(l.bottom - l.top, r.bottom - r.top) * 0.5);
        if (l) { l.top = Math.min(l.top, r.top); l.bottom = Math.max(l.bottom, r.bottom); } else ls.push({ ...r });
      });
      return ls.length;
    };
    rec.oneLine = 0;
    [[".sec h1", false], ["p.lede", false], ["figcaption", false], [".plist .p > .t", true], [".toc2 .it > .t", true]].forEach(([sel, direct]) =>
      s.querySelectorAll(sel).forEach(e => {
        rec.oneLine++;
        const n = lineCount(e, direct);
        if (n > 1) rec.issues.push("한 줄을 넘김: " + name(e) + " '" + txt(e) + "' (" + n + "줄)");
      }));
    // 외톨이 줄: 카드와 결과 글의 마지막 줄에 낱말 하나만 남은 것('분리', '추가',
    // '근거' 가 홀로 한 줄을 차지했다). 줄마다 글자 조각의 왼쪽 끝과 오른쪽 끝을 모아 마지막 줄 폭을 칸 폭과 견준다
    rec.orphanChecked = 0;
    s.querySelectorAll(".card p, .card li, .hcard .v, .quote p").forEach(e => {
      const rs = [];
      const tw = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
      for (let t = tw.nextNode(); t; t = tw.nextNode()) {
        if (!t.textContent.trim()) continue;
        const rg = document.createRange(); rg.selectNodeContents(t);
        for (const r of rg.getClientRects()) if (r.width > 1 && r.height > 1) rs.push(r);
      }
      if (!rs.length) return;
      rec.orphanChecked++;
      rs.sort((a, b) => a.top - b.top);
      const lines = [];
      rs.forEach(r => { const L = lines.find(l => Math.abs(l.top - r.top) < 4); if (L) { L.l = Math.min(L.l, r.left); L.r = Math.max(L.r, r.right); } else lines.push({ top: r.top, l: r.left, r: r.right }); });
      if (lines.length < 2) return;
      const last = lines[lines.length - 1], W = e.getBoundingClientRect().width;
      if (last.r - last.l < 0.15 * W) rec.issues.push("외톨이 줄: " + name(e) + " '" + (e.textContent || "").trim().slice(-16) + "' 마지막 줄 폭 " + Math.round((last.r - last.l) / W * 100) + "%");
    });
    s.querySelectorAll("img").forEach(i => {
      if (!i.naturalWidth) { rec.issues.push("그림을 못 읽음: " + i.getAttribute("src")); return; }
      const r = shown(i);
      const ppi = i.naturalWidth / (r.width / 96);
      rec.imgs.push({ src: i.getAttribute("src"), natural: [i.naturalWidth, i.naturalHeight], shown: [Math.round(r.width), Math.round(r.height)], ppi: Math.round(ppi) });
    });
    // 그림 속 글자: 그릴 때 정한 폭(data-maxw, 그림 좌표)보다 실제 글자가 길면 상자를 넘친 것이다
    s.querySelectorAll("svg text[data-maxw]").forEach(t => {
      const len = t.getComputedTextLength(), mx = +t.getAttribute("data-maxw");
      if (len > mx + 0.5) rec.issues.push("그림 글자가 칸을 넘침: '" + t.textContent.slice(0, 30) + "' (" + Math.round(len - mx) + ")");
    });
    const on = s.querySelector(".rail .seg.on"), here = s.querySelector(".rail .here");
    rec.rail = on ? { on: on.dataset.name, tabs: s.querySelectorAll(".rail .seg").length, here: here ? Math.round(here.getBoundingClientRect().top - R.top) : null } : null;
    // 카드 번호 원(.mkc)도 svg 지만 그림이 아니다
    rec.figures = s.querySelectorAll(".fig, .body svg:not([data-icon]):not(.mkc), .rest svg:not([data-icon]):not(.mkc)").length;
    // 그림 속 배치 결함.
    // 위의 검사는 HTML 요소만 봐서 SVG 안에서 잘리거나 겹치는 것을 못 봤다. 요소마다 화면 사각형을 그림 좌표로 바꿔 잰다
    rec.svg = [];
    s.querySelectorAll(".fig svg, .body svg:not([data-icon]), .rest svg:not([data-icon])").forEach((svg, fi) => {
      const vb = svg.viewBox && svg.viewBox.baseVal;
      if (!vb || !vb.width) return;
      const sh = shown(svg);
      if (!sh) return;
      const k = sh.width / vb.width;
      const U = r => ({ x0: (r.left - sh.left) / k, y0: (r.top - sh.top) / k, x1: (r.right - sh.left) / k, y1: (r.bottom - sh.top) / k });
      const area = r => Math.max(0, r.x1 - r.x0) * Math.max(0, r.y1 - r.y0);
      const inter = (a, c) => Math.max(0, Math.min(a.x1, c.x1) - Math.max(a.x0, c.x0)) * Math.max(0, Math.min(a.y1, c.y1) - Math.max(a.y0, c.y0));
      const inside = (a, c, t) => a.x0 >= c.x0 - t && a.y0 >= c.y0 - t && a.x1 <= c.x1 + t && a.y1 <= c.y1 + t;
      const hasPt = (r, x, y) => x >= r.x0 && x <= r.x1 && y >= r.y0 && y <= r.y1;
      const fmt = r => "(" + [r.x0, r.y0, r.x1, r.y1].map(v => Math.round(v)).join(",") + ")";
      const cap = svg.closest(".fig") && svg.closest(".fig").querySelector("figcaption b");
      const fig = cap ? cap.textContent.trim() : "그림" + (fi + 1);
      const add = (kind, msg) => rec.svg.push({ fig, kind, msg });
      // 아이콘(data-icon) 속 도형과 장식(data-deco, 그림자와 겹쳐 쌓은 종이)은 상자가 아니다
      const els = [...svg.querySelectorAll("text, rect, circle, ellipse, line, path, polygon")].filter(e => !e.closest("defs, marker, [data-icon], [data-deco]"));
      const boxes = els.map(e => ({ e, t: e.tagName.toLowerCase(), r: U(e.getBoundingClientRect()) }));
      const tx = b => "'" + b.e.textContent.trim().slice(0, 22) + "'";
      boxes.forEach(b => {
        if (b.r.x0 < -0.6 || b.r.y0 < -0.6 || b.r.x1 > vb.width + 0.6 || b.r.y1 > vb.height + 0.6)
          add("잘림", (b.t === "text" ? tx(b) : b.t) + " " + fmt(b.r) + " 그림 " + vb.width + "x" + vb.height);
      });
      const texts = boxes.filter(b => b.t === "text" && b.e.textContent.trim() && area(b.r) > 0);
      // 채움이 없는 도형(고리, 점선 틀)은 담는 상자가 아니라 선이다
      const shapes = boxes.filter(b => (b.t === "rect" || b.t === "circle" || b.t === "ellipse") && getComputedStyle(b.e).fill !== "none" && area(b.r) > 1);
      for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
        const a = texts[i].r, c = texts[j].r, ov = inter(a, c);
        if (ov > 4 && ov > 0.12 * Math.min(area(a), area(c))) add("글자 겹침", tx(texts[i]) + " / " + tx(texts[j]));
      }
      // 글자와 글자가 닿기만 해도(겹침 4 미만) 읽을 때는 붙어 보인다. 같은 줄(세로로 절반 넘게 겹침)에서 사이가 3 미만이면 잡는다.
      // 2026-10-14 영문판 과제명 그림에서 상자 제목 'First token latency target' 과 점선 설명이 맞붙어 한 낱말처럼 읽혔는데 겹침 검사는 통과했다
      for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
        const a = texts[i].r, c = texts[j].r;
        const vy = Math.min(a.y1, c.y1) - Math.max(a.y0, c.y0), hmin = Math.min(a.y1 - a.y0, c.y1 - c.y0);
        if (vy < 0.5 * hmin) continue;
        // 필수 표시(*) 같은 한 글자 기호는 이름 바로 뒤에 붙이는 것이 꼴이다
        if ([texts[i], texts[j]].some(b => /^[^A-Za-z0-9가-힣]$/.test(b.e.textContent.trim()))) continue;
        const gap = Math.max(c.x0 - a.x1, a.x0 - c.x1), ov = inter(a, c);
        // 조금 겹친 것(겹침 검사의 12% 문턱 아래)도 같은 줄에서는 글자가 부딪친다. 크게 겹친 것은 위 검사가 이미 잡았다
        if (gap < 3 && !(ov > 4 && ov > 0.12 * Math.min(area(a), area(c)))) add("글자 맞붙음", tx(texts[i]) + " / " + tx(texts[j]) + " 사이 " + gap.toFixed(1));
      }
      texts.forEach(tb => {
        const cx = (tb.r.x0 + tb.r.x1) / 2, cy = (tb.r.y0 + tb.r.y1) / 2;
        const cont = shapes.filter(sb => hasPt(sb.r, cx, cy)).sort((p, q) => area(p.r) - area(q.r))[0];
        if (cont) {
          const o = Math.max(cont.r.x0 - tb.r.x0, tb.r.x1 - cont.r.x1, cont.r.y0 - tb.r.y0, tb.r.y1 - cont.r.y1);
          if (o > 1) add("상자 넘침", tx(tb) + " " + o.toFixed(1) + " 넘음");
        }
        shapes.forEach(sb => {
          if (hasPt(sb.r, cx, cy)) return;
          if (cont && (inside(sb.r, cont.r, 0.5) || inside(cont.r, sb.r, 0.5)) && !inside(sb.r, cont.r, 0.5)) return;
          const ov = inter(tb.r, sb.r);
          if (ov > 3 && ov > 0.15 * area(tb.r)) add("상자 침범", tx(tb) + " 가 " + sb.t + fmt(sb.r) + " 에 걸침");
          // 조금 걸친 것: 글자 끝이 옆 막대나 상자 안으로 몇 픽셀 들어간 것. 위 문턱(글자 면적의 15%)은 긴 이름표가 막대 첫머리에
          // 3~10px 들어간 것을 놓쳤다(2026-10-14 영문판 'Per-accelerator performance ratio' 가 막대를 덮었다)
          // 글자를 담은 상자 안에서 같은 색으로 칠한 도형(머리 띠 모서리를 메우는 막대)은 그 상자의 일부라 뺀다
          else if (ov > 6 && !(cont && inside(sb.r, cont.r, 0.5) && getComputedStyle(sb.e).fill === getComputedStyle(cont.e).fill)) add("글자 걸침", tx(tb) + " 가 " + sb.t + fmt(sb.r) + " 에 " + ov.toFixed(0) + " 걸침");
        });
        const fs = parseFloat(getComputedStyle(tb.e).fontSize) * k;
        if (fs < 8.6) add("작은 글자", tx(tb) + " " + fs.toFixed(1) + "px");
      });
      const rects = shapes.filter(b => b.t === "rect");
      for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
        const a = rects[i].r, c = rects[j].r, ov = inter(a, c);
        if (ov > 4 && ov > 0.04 * Math.min(area(a), area(c)) && !inside(a, c, 0.6) && !inside(c, a, 0.6)) add("상자 겹침", "rect" + fmt(a) + " / rect" + fmt(c));
      }
      // 여백 부족: 안에 든 상자가 바깥 상자 테두리에 거의 붙었다(0.6~5).
      //. 딱 맞물린 머리 띠(좌우나 위아래가 0)와 왼쪽 강조 막대는 의도한 모양이라 뺀다
      for (const a of rects) {
        const c = rects.filter(q => q !== a && inside(a.r, q.r, 0.5) && area(q.r) > area(a.r) * 1.05).sort((p, q) => area(p.r) - area(q.r))[0];
        if (!c) continue;
        const g = [a.r.x0 - c.r.x0, c.r.x1 - a.r.x1, a.r.y0 - c.r.y0, c.r.y1 - a.r.y1];
        // 두 변 이상이 테두리에 딱 붙은 것은 칸을 채운 판(머리 띠, 창의 메뉴 판, 단계 상자의 머리)이고, 폭이 좁은 것은 왼쪽 강조 막대다.
        // 한 변만 붙었거나(0~1.6) 붙지는 않았는데 3.5 안쪽이면 테두리에 닿아 보인다
        const flushN = g.filter(v => Math.abs(v) <= 1.6).length;
        if (flushN >= 2 || (flushN >= 1 && a.r.x1 - a.r.x0 <= 6)) continue;
        const tight = g.filter(v => v > -0.5 && v < 3.5);
        if (tight.length) add("여백 부족", "rect" + fmt(a.r) + " 가 rect" + fmt(c.r) + " 테두리에서 " + Math.min(...tight).toFixed(1));
      }
      // 글자 여백: 글자가 담은 상자의 좌우 테두리에 붙었다
      texts.forEach(tb => {
        const cx = (tb.r.x0 + tb.r.x1) / 2, cy = (tb.r.y0 + tb.r.y1) / 2;
        const cont = shapes.filter(sb => sb.t === "rect" && hasPt(sb.r, cx, cy)).sort((p, q) => area(p.r) - area(q.r))[0];
        if (!cont) return;
        const gx = Math.min(tb.r.x0 - cont.r.x0, cont.r.x1 - tb.r.x1);
        if (gx > -0.5 && gx < 2.5) add("글자 여백 부족", tx(tb) + " 좌우 " + gx.toFixed(1));
      });

      // 화살표 자리.
      // 위 검사들은 선과 화살촉을 보지 않았다. marker가 달린 선마다 화살촉 끝과 꼬리를 그림 좌표로 구해,
      // 닿아야 할 상자 테두리에 붙었는지, 상자 가운데로 들어가는지, 축에서 살짝 기울었는지, 글자를 덮는지 잰다.
      // 상자 = 채웠거나 테두리를 그린 사각형과 원. 화살표 전체를 품은 사각형(묶음 판)은 닿을 상자가 아니다
      const ptU = (el, p) => { const q = new DOMPoint(p.x, p.y).matrixTransform(el.getScreenCTM()); return { x: (q.x - sh.left) / k, y: (q.y - sh.top) / k }; };
      const skipA = e => e.closest("defs, marker, [data-icon], [data-deco]");
      // 칠한 닫힌 path(3D 블록의 면, 꺾인 띠)도 상자다. 원과 타원은 곡선으로 잰다(r.ell). 2026-10-15 까지는 경계 상자로 재
      // 루프 고리에서 16 떨어진 화살표도 닿았다고 봤고, path로 그린 Conv 블록 옆면을 꼬리가 뚫어도 몰랐다
      const closedPath = e => e.tagName.toLowerCase() === "path" && /[Zz]\s*$/.test(e.getAttribute("d") || "") && getComputedStyle(e).fill !== "none";
      const boxA = [...svg.querySelectorAll("rect, circle, ellipse, polygon, image, path")].filter(e => !skipA(e))
        .filter(e => { const tg = e.tagName.toLowerCase(); if (tg === "image") return true; if (tg === "path") return closedPath(e); const cs = getComputedStyle(e); return cs.fill !== "none" || (cs.stroke !== "none" && parseFloat(cs.strokeWidth) > 0); })
        .map(e => { const r = U(e.getBoundingClientRect()); if (/^(circle|ellipse)$/i.test(e.tagName)) r.ell = { cx: (r.x0 + r.x1) / 2, cy: (r.y0 + r.y1) / 2, rx: (r.x1 - r.x0) / 2, ry: (r.y1 - r.y0) / 2 }; return { e, r }; })
        .filter(b => area(b.r) > 4);
      // 아이콘도 화살표가 닿는 대상이다(복제 화살표가 DB 아이콘 둘을 잇는다). 화면에 그린 범위로 잰다
      svg.querySelectorAll("[data-icon]").forEach(g => { if (!g.parentElement.closest("[data-icon]")) boxA.push({ e: g, r: U(g.getBoundingClientRect()) }); });
      const strokes = [...svg.querySelectorAll("path, line, polyline")].filter(e => !skipA(e) && getComputedStyle(e).stroke !== "none");
      const smp = new Map();
      const samplesOf = e => {
        if (smp.has(e)) return smp.get(e);
        const L = e.getTotalLength(), pts = [];
        for (let d = 0; d < L; d += 2) pts.push(ptU(e, e.getPointAtLength(d)));
        pts.push(ptU(e, e.getPointAtLength(L)));
        smp.set(e, pts); return pts;
      };
      // t만큼 넓힌(음수면 좁힌) 도형 안에 점이 있나. 타원은 반지름을 t만큼 넓혀 본다
      const inR = (r, p, t = 0) => {
        if (r.ell) { const ax = r.ell.rx + t, ay = r.ell.ry + t; return ax > 0 && ay > 0 && ((p.x - r.ell.cx) / ax) ** 2 + ((p.y - r.ell.cy) / ay) ** 2 < 1; }
        return p.x > r.x0 - t && p.x < r.x1 + t && p.y > r.y0 - t && p.y < r.y1 + t;
      };
      // 점 p에서 방향 d로 나아가 도형 r에 처음 닿는 거리와 빠져나가는 거리(사각형은 slab, 타원은 이차방정식)
      const slab = (r, p, d) => {
        if (r.ell) {
          const E = r.ell, ox = (p.x - E.cx) / E.rx, oy = (p.y - E.cy) / E.ry, dx = d.x / E.rx, dy = d.y / E.ry;
          const A = dx * dx + dy * dy, B = 2 * (ox * dx + oy * dy), Cc = ox * ox + oy * oy - 1, D = B * B - 4 * A * Cc;
          if (A < 1e-12 || D < 0) return null;
          return [(-B - Math.sqrt(D)) / (2 * A), (-B + Math.sqrt(D)) / (2 * A)];
        }
        let t0 = -Infinity, t1 = Infinity;
        for (const [pp, dd, lo, hi] of [[p.x, d.x, r.x0, r.x1], [p.y, d.y, r.y0, r.y1]]) {
          if (Math.abs(dd) < 1e-9) { if (pp < lo || pp > hi) return null; continue; }
          const a = (lo - pp) / dd, b = (hi - pp) / dd;
          t0 = Math.max(t0, Math.min(a, b)); t1 = Math.min(t1, Math.max(a, b));
        }
        return t0 <= t1 ? [t0, t1] : null;
      };
      const unit = (a, b) => { const dx = b.x - a.x, dy = b.y - a.y, n = Math.hypot(dx, dy) || 1; return { x: dx / n, y: dy / n }; };
      const tilt = d => Math.atan2(Math.min(Math.abs(d.x), Math.abs(d.y)), Math.max(Math.abs(d.x), Math.abs(d.y))) * 180 / Math.PI;
      const P1 = p => "(" + Math.round(p.x) + "," + Math.round(p.y) + ")";
      const hits = [], outs = [], tipsAll = [];
      // 화살촉이나 꼬리가 상자의 어느 변에 붙었나(L, R, T, B). d는 그 끝에서 상자 쪽으로 향하는 방향
      const sideOf = d => Math.abs(d.x) >= Math.abs(d.y) ? (d.x > 0 ? "L" : "R") : (d.y > 0 ? "T" : "B");
      svg.querySelectorAll("[marker-end], [marker-start]").forEach(el => {
        if (skipA(el)) return;
        const L = el.getTotalLength();
        if (L < 3) return;
        rec.arrows = (rec.arrows || 0) + 1;
        // 화살표마다 슬라이드 위 자리(CSS px)를 남긴다. 렌더한 PDF에서 화살표를 하나씩 크게 잘라 보는 데 쓴다
        {
          const scr = p => { const q = new DOMPoint(p.x, p.y).matrixTransform(el.getScreenCTM()); return [+(q.x - R.left).toFixed(1), +(q.y - R.top).toFixed(1)]; };
          const bb = el.getBoundingClientRect();
          (rec.arrowList = rec.arrowList || []).push({ fig, d: (el.getAttribute("d") || "").slice(0, 60), a: scr(el.getPointAtLength(0)), b: scr(el.getPointAtLength(L)),
            box: [bb.left - R.left, bb.top - R.top, bb.right - R.left, bb.bottom - R.top].map(v => +v.toFixed(1)),
            end: !!el.getAttribute("marker-end"), start: !!el.getAttribute("marker-start"), dash: getComputedStyle(el).strokeDasharray,
            sw: +(parseFloat(getComputedStyle(el).strokeWidth) * k).toFixed(2), len: +(L * k).toFixed(1), free: el.hasAttribute("data-free") });
        }
        // data-free: 상자에 닿지 않는 표시용 화살표(순서, 그래프 사이 변환). 닿음, 꼬리, 기울기, 가운데는 재지 않는다
        const free = el.hasAttribute("data-free");
        const sw = parseFloat(getComputedStyle(el).strokeWidth) || 1;
        const pA = ptU(el, el.getPointAtLength(0)), pB = ptU(el, el.getPointAtLength(L));
        // 화살표 전체(양 끝)를 품은 사각형은 묶음 판이다
        const outer = boxA.filter(b => inR(b.r, pA, 1) && inR(b.r, pB, 1));
        const cand = boxA.filter(b => !outer.includes(b));
        const ends = [];
        if (el.getAttribute("marker-end")) ends.push({ tip: pB, pre: ptU(el, el.getPointAtLength(Math.max(0, L - 3))), tail: pA, tailNext: ptU(el, el.getPointAtLength(Math.min(L, 3))) });
        if (el.getAttribute("marker-start")) ends.push({ tip: pA, pre: ptU(el, el.getPointAtLength(Math.min(L, 3))), tail: pB, tailNext: ptU(el, el.getPointAtLength(Math.max(0, L - 3))) });
        const name = "'" + (el.getAttribute("d") || [el.getAttribute("x1"), el.getAttribute("y1"), el.getAttribute("x2"), el.getAttribute("y2")].join(",")).slice(0, 34) + "'";
        // 몸통 없는 화살표: 화살촉(marker 폭 x 0.9 x 선 굵기)을 빼고 남는 선이 3px 아래면 촉과 꼬리 끝만 보인다(2026-10-15 단계 상자 사이 화살표)
        const headOf = at => { const m2 = (el.getAttribute(at) || "").match(/#([^)]+)\)/); const mk = m2 && svg.querySelector("marker#" + CSS.escape(m2[1])); return mk ? 0.75 * parseFloat(mk.getAttribute("markerWidth") || "7") * sw : 0; };
        const shaft = (L - headOf("marker-end") - headOf("marker-start")) * k;
        if (shaft < 3) add("화살표 몸통 없음", name + " 몸통 " + shaft.toFixed(1) + "px");
        if (el.getAttribute("marker-end")) tipsAll.push({ el, p: pB, name });
        if (el.getAttribute("marker-start")) tipsAll.push({ el, p: pA, name });
        // 도형 관통: 몸통이 연결하지 않는 칠한 도형 속을 지난다(양 끝 6은 뺀다). 다른 도형을 품은 판과 굵기 6 아래 막대(판의 왼쪽 띠)는
        // 넘어가도 된다. 2026-10-15 레지스트리 그림에서 Executor 화살표가 제품 서버 상자를 관통한 것을 아무 검사도 못 봤다
        {
          const leaf = b => !b.e.matches("[data-icon]") && getComputedStyle(b.e).fill !== "none" && Math.min(b.r.x1 - b.r.x0, b.r.y1 - b.r.y0) > 6 &&
            !boxA.some(o => o !== b && !o.e.matches("[data-icon]") && area(o.r) < area(b.r) * 0.9 && o.r.x0 >= b.r.x0 - 0.5 && o.r.y0 >= b.r.y0 - 0.5 && o.r.x1 <= b.r.x1 + 0.5 && o.r.y1 <= b.r.y1 + 0.5);
          const own = b => inR(b.r, pA, 2) || inR(b.r, pB, 2);
          // 선 위에 얹은 이름표(TLS, LDAP 알약처럼 선보다 나중에 그렸고 가운데가 선 위)는 관통이 아니다. data-through는 일부러 지나는 선(GPU Passthrough)
          const onLabel = b => (el.compareDocumentPosition(b.e) & Node.DOCUMENT_POSITION_FOLLOWING) && samplesOf(el).some(q => Math.hypot(q.x - (b.r.x0 + b.r.x1) / 2, q.y - (b.r.y0 + b.r.y1) / 2) <= 2.5);
          const pts2 = samplesOf(el).filter(q => Math.hypot(q.x - pA.x, q.y - pA.y) > 6 && Math.hypot(q.x - pB.x, q.y - pB.y) > 6);
          const crossed = new Set();
          if (!el.hasAttribute("data-through")) for (const q of pts2) for (const b of boxA) if (!crossed.has(b) && !own(b) && inR(b.r, q, -1) && leaf(b) && !onLabel(b)) crossed.add(b);
          crossed.forEach(b => add("화살표가 도형을 지나감", name + " 이 " + touch_name(b) + " 속을 지남"));
        }
        // 띠와 선 가로지름.
        // 위 관통 검사는 굵기 6 아래 막대(판의 왼쪽 띠)를 일부러 봐줬고 다른 선과 엇갈리는 것은 재지 않았다. 하네스 그림에서 '방향 제한' 화살표가
        // 판의 세로 띠를 뚫고 원에 꽂혔고, 배치 기준 그림에서는 가지 화살표가 남의 세로 줄기를 가로질렀다. 몸통(양 끝 6 제외)이
        // 칠한 가는 막대 속을 지나거나 다른 선과 1.2 안으로 만나면 운다. 꼬리나 촉이 그 선 위에 있는 경우(줄기에서 갈라지는 가지)는 연결이다
        if (!el.hasAttribute("data-through") && !free) {
          const thin = boxA.filter(b => !b.e.matches("[data-icon]") && getComputedStyle(b.e).fill !== "none" && Math.min(b.r.x1 - b.r.x0, b.r.y1 - b.r.y0) <= 6 &&
            Math.max(b.r.x1 - b.r.x0, b.r.y1 - b.r.y0) > 12 && !inR(b.r, pA, 2) && !inR(b.r, pB, 2));
          const mid = samplesOf(el).filter(q => Math.hypot(q.x - pA.x, q.y - pA.y) > 6 && Math.hypot(q.x - pB.x, q.y - pB.y) > 6);
          const barHit = thin.find(b => mid.some(q => inR(b.r, q, -0.3)));
          if (barHit) add("화살표가 띠를 가로지름", name + " 이 " + touch_name(barHit) + " 를 지남");
          const near = (o, p) => samplesOf(o).some(q => Math.hypot(q.x - p.x, q.y - p.y) <= 2.5);
          // 다른 선의 끝이 이 화살표 위에 있으면(이 화살표에서 갈라지는 가지) 엇갈림이 아니라 연결이다
          const endsOn = o => { const L2 = o.getTotalLength(); return [0, L2].some(d0 => { const q = ptU(o, o.getPointAtLength(d0)); return samplesOf(el).some(m2 => Math.hypot(q.x - m2.x, q.y - m2.y) <= 2.5); }); };
          const other = strokes.find(o => o !== el && !o.closest("[data-icon]") && !near(o, pA) && !near(o, pB) && !endsOn(o) &&
            samplesOf(o).some(q => mid.some(m2 => Math.hypot(q.x - m2.x, q.y - m2.y) <= 1.2)));
          if (other) add("화살표가 선을 가로지름", name + " 이 '" + (other.getAttribute("d") || [other.getAttribute("x1"), other.getAttribute("y1"), other.getAttribute("x2"), other.getAttribute("y2")].join(",")).slice(0, 30) + "' 과 엇갈림");
        }
        ends.forEach(({ tip, pre, tail, tailNext }) => {
          const d = unit(pre, tip);
          // 화살촉 끝: 상자 테두리에 닿았나(뚫고 들어간 깊이, 못 미친 틈)
          let touch = null, deep = null, near = null;
          for (const b of cand) {
            if (inR(b.r, tip)) {
              const s2 = slab(b.r, tip, { x: -d.x, y: -d.y });
              const depth = s2 ? s2[1] : 0;
              if (depth <= 3) { if (!touch) touch = { b, gap: -depth }; }
              else if (!deep || area(b.r) < area(deep.b.r)) deep = { b, depth };
            } else {
              const s2 = slab(b.r, tip, d);
              if (s2 && s2[0] >= 0 && s2[0] <= 40 && (!near || s2[0] < near.gap)) near = { b, gap: s2[0] };
            }
          }
          // 닿음: 선 끝이 테두리 앞 3 안이거나 테두리를 3 안쪽까지만 넘었다(화살촉 끝은 선 끝보다 1 쯤 더 나간다)
          if (!touch && near && near.gap <= 3) touch = near;
          if (!free) {
            if (touch) hits.push({ el, tip, d, b: touch.b });
            else if (deep) add("화살촉 파고듦", name + " 끝 " + P1(tip) + " 이 " + touch_name(deep.b) + " 안으로 " + deep.depth.toFixed(1));
            else if (near) add("화살표 못 닿음", name + " 끝 " + P1(tip) + " 과 " + touch_name(near.b) + " 사이 " + near.gap.toFixed(1));
            else add("화살표 끝에 상자 없음", name + " 끝 " + P1(tip));
            // 축에서 살짝 기운 화살표: 두 상자의 높이가 조금 달라 생긴다
            const tl = tilt(d);
            if (tl > 0.4 && tl < 12) add("화살표 비스듬", name + " 끝 " + P1(tip) + " " + tl.toFixed(1) + "°");
          }
          // 꼬리: 상자 테두리(3 안)에서 시작하거나 다른 선 위에서 갈라져야 한다
          if (!free && (!el.getAttribute("marker-start") || !el.getAttribute("marker-end"))) {
            const src = cand.filter(b => b.r.ell ? Math.abs(Math.hypot((tail.x - b.r.ell.cx) / b.r.ell.rx, (tail.y - b.r.ell.cy) / b.r.ell.ry) - 1) * Math.min(b.r.ell.rx, b.r.ell.ry) <= 3
              : inR(b.r, tail, 3) && !inR(b.r, tail, -3)).sort((p, q) => area(p.r) - area(q.r))[0];
            const onLine = !src && strokes.some(o => o !== el && samplesOf(o).some(q => Math.hypot(q.x - tail.x, q.y - tail.y) <= 2.2));
            const inBox = cand.filter(b => inR(b.r, tail, -3));
            if (src) outs.push({ el, tail, d: unit(tail, tailNext), b: src });
            else if (!onLine) add(inBox.length ? "꼬리가 상자 속" : "꼬리가 허공", name + " 꼬리 " + P1(tail));
          }
          // 화살촉이 덮은 글자(촉 크기는 marker 폭을 따른다)
          const hs = (headOf(el.getAttribute("marker-end") ? "marker-end" : "marker-start") / (0.75 * sw)) / 7;
          const n = { x: -d.y * hs, y: d.x * hs }, head = [
            { x: tip.x + d.x * 0.7 * sw, y: tip.y + d.y * 0.7 * sw },
            { x: tip.x - d.x * 6.3 * sw + n.x * 3.5 * sw, y: tip.y - d.y * 6.3 * sw + n.y * 3.5 * sw },
            { x: tip.x - d.x * 6.3 * sw - n.x * 3.5 * sw, y: tip.y - d.y * 6.3 * sw - n.y * 3.5 * sw }];
          const hb = { x0: Math.min(...head.map(q => q.x)), y0: Math.min(...head.map(q => q.y)), x1: Math.max(...head.map(q => q.x)), y1: Math.max(...head.map(q => q.y)) };
          texts.forEach(tb => { if (inter(hb, tb.r) > 4) add("화살촉이 글자를 덮음", name + " 끝 " + P1(tip) + " 이 " + tx(tb)); });
        });
        // 선이 글자를 지나감(양 끝 2는 뺀다). 선 위에 얹은 이름표(선보다 나중에 그린 불투명 알약)가 덮는 글자는 뺀다
        const pts = samplesOf(el).slice(1, -1);
        texts.forEach(tb => {
          const r = { x0: tb.r.x0 + 1, y0: tb.r.y0 + 1, x1: tb.r.x1 - 1, y1: tb.r.y1 - 1 };
          if (!pts.some(q => inR(r, q))) return;
          const c = { x: (tb.r.x0 + tb.r.x1) / 2, y: (tb.r.y0 + tb.r.y1) / 2 };
          const cover = boxA.find(b => b.e.tagName.toLowerCase() !== "image" && inR(b.r, c) && getComputedStyle(b.e).fill !== "none" &&
            (el.compareDocumentPosition(b.e) & Node.DOCUMENT_POSITION_FOLLOWING));
          if (!cover) add("화살표가 글자를 지나감", name + " 이 " + tx(tb));
        });
      });
      function touch_name(b) { return b.e.tagName.toLowerCase() + fmt(b.r); }
      // 화살촉 겹침: 서로 다른 화살표의 촉 끝이 10 안에 모였다(2026-10-15 루프 고리의 촉과 들어오는 화살표 촉이 한 점에 꽂혔다)
      for (let i = 0; i < tipsAll.length; i++) for (let j = i + 1; j < tipsAll.length; j++) {
        const a2 = tipsAll[i], b2 = tipsAll[j];
        if (a2.el !== b2.el && Math.hypot(a2.p.x - b2.p.x, a2.p.y - b2.p.y) < 10) add("화살촉 겹침", a2.name + " 과 " + b2.name + " 의 촉이 " + P1(a2.p) + " 에 모임");
      }
      // 이중선: 서로 다른 두 선의 가로나 세로 구간이 0.4~4 떨어져 나란히 4 넘게 겹친다(2026-10-15 데이터 경로 그림에서 갈래마다 따로
      // 그린 꺾은선이 2px 어긋나 이중선으로 보였다). 곧은 구간만 본다
      {
        const segs = [];
        strokes.forEach(e => {
          const tg = e.tagName.toLowerCase(); let P = null;
          if (tg === "line") P = [[+e.getAttribute("x1"), +e.getAttribute("y1")], [+e.getAttribute("x2"), +e.getAttribute("y2")]];
          else if (tg === "path" && /^M[-\d.]+,[-\d.]+( L[-\d.]+,[-\d.]+)+$/.test(e.getAttribute("d") || "")) P = e.getAttribute("d").slice(1).split(" L").map(q => q.split(",").map(Number));
          // 꺾인 점이 여섯을 넘는 선은 그래프 계열이다(두 계열이 잠깐 나란히 가는 것은 결함이 아니다)
          if (!P || P.length > 6) return;
          const Q = P.map(([x, y]) => ptU(e, { x, y }));
          for (let i = 1; i < Q.length; i++) segs.push({ e, a: Q[i - 1], b: Q[i] });
        });
        for (let i = 0; i < segs.length; i++) for (let j = i + 1; j < segs.length; j++) {
          const s1 = segs[i], s2 = segs[j];
          if (s1.e === s2.e) continue;
          for (const ax of ["x", "y"]) {
            const o = ax === "x" ? "y" : "x";
            if (Math.abs(s1.a[ax] - s1.b[ax]) > 0.3 || Math.abs(s2.a[ax] - s2.b[ax]) > 0.3) continue;
            const off = Math.abs(s1.a[ax] - s2.a[ax]);
            const ov = Math.min(Math.max(s1.a[o], s1.b[o]), Math.max(s2.a[o], s2.b[o])) - Math.max(Math.min(s1.a[o], s1.b[o]), Math.min(s2.a[o], s2.b[o]));
            if (off > 0.4 && off <= 4 && ov > 4) add("이중선", "선 두 개가 " + off.toFixed(1) + " 떨어져 " + ov.toFixed(0) + " 나란히 " + P1(s1.a) + "~" + P1(s1.b));
          }
        }
      }
      // 상자 가운데: 한 상자의 한 변에 화살표가 하나만 붙으면(들어오든 나가든) 그 변의 가운데에 붙어야 한다.
      // 들어오는 것 하나와 나가는 것 하나가 한 변을 나눠 쓰면 가운데를 두고 마주 보게(두 어긋남의 합이 3 안), 셋 이상이면 재지 않는다
      const ends2 = [...hits.map(h2 => ({ p: h2.tip, d: h2.d, b: h2.b, io: "in" })),
                     ...outs.map(o2 => ({ p: o2.tail, d: { x: -o2.d.x, y: -o2.d.y }, b: o2.b, io: "out" }))].filter(e2 => tilt(e2.d) <= 0.4);
      const offOf = e2 => { const r = e2.b.r, sd = sideOf(e2.d); return sd === "L" || sd === "R" ? e2.p.y - (r.y0 + r.y1) / 2 : e2.p.x - (r.x0 + r.x1) / 2; };
      const spanOk = e2 => { const r = e2.b.r, sd = sideOf(e2.d); return sd === "L" || sd === "R" ? r.y1 - r.y0 <= 80 : r.x1 - r.x0 <= 220; };
      ends2.forEach(e2 => {
        if (!spanOk(e2)) return;
        const same = ends2.filter(o => o.b === e2.b && sideOf(o.d) === sideOf(e2.d));
        const off = offOf(e2);
        if (same.length === 1 && Math.abs(off) > 3)
          add("화살표가 가운데를 비껴감", (e2.io === "in" ? "끝 " : "꼬리 ") + P1(e2.p) + " 이 " + touch_name(e2.b) + " 의 가운데에서 " + off.toFixed(1));
        if (same.length === 2 && e2.io === "in" && same.some(o => o.io === "out")) {
          const o = same.find(o2 => o2.io === "out");
          if (Math.abs(off + offOf(o)) > 3) add("화살표가 가운데를 비껴감", "마주 보는 두 화살표 " + P1(e2.p) + ", " + P1(o.p) + " 가 " + touch_name(e2.b) + " 가운데에서 " + off.toFixed(1) + ", " + offOf(o).toFixed(1));
        }
      });
      // 숫자 배지. D.mark는 그림과 카드를 짝짓는 번호, D.num은 단계 번호다(data-badge 묶음).
      //. 상자 모서리에 반쯤 얹힌 배지(신규 클러스터 그림의 IB 스위치 B)와 담은 상자 테두리에 딱 붙은 배지(리비전 상자)를
      // 아무 검사도 보지 않았다. 다른 도형 테두리에 걸치거나, 담은 도형 테두리와 3 안으로 붙거나, 바깥 도형과 2 안으로 맞붙거나,
      // 글자를 덮거나, 배지보다 나중에 그린 선이 배지를 지나가면 잡는다(먼저 그린 선은 배지 밑으로 들어가 안 보인다)
      svg.querySelectorAll("[data-badge]").forEach(g => {
        const br = U(g.getBoundingClientRect()), bk = g.getAttribute("data-badge");
        const c = { x: (br.x0 + br.x1) / 2, y: (br.y0 + br.y1) / 2 }, rad = (br.x1 - br.x0) / 2;
        const label = bk + " '" + g.textContent.trim() + "' " + P1(c);
        rec.badges = (rec.badges || 0) + 1;
        // 배지를 담은 가장 작은 도형. 그 도형과 같은 색에 테두리 없는 조각(둥근 머리 띠의 아래 모서리를 메우는 막대)은 바탕과 구별되지
        // 않아 배지와 부딪칠 수 없다. 테두리가 있으면 같은 색이어도 보이는 상자다(흰 판 안의 흰 상자. 처음에 이것까지 빼서 모서리에
        // 얹힌 배지를 놓쳤다)
        const home = boxA.filter(b => !b.e.closest("[data-badge]") && inside(br, b.r, 0)).sort((p, q) => area(p.r) - area(q.r))[0];
        const noEdge = e => { const cs = getComputedStyle(e); return cs.stroke === "none" || !(parseFloat(cs.strokeWidth) > 0); };
        const sameAsHome = b => home && b !== home && inter(b.r, home.r) > 0 && noEdge(b.e) && getComputedStyle(b.e).fill === getComputedStyle(home.e).fill;
        boxA.forEach(b => {
          if (b.e.closest("[data-badge]") || sameAsHome(b)) return;
          if (inter(br, b.r) <= 0) {
            const gap = Math.max(b.r.x0 - br.x1, br.x0 - b.r.x1, b.r.y0 - br.y1, br.y0 - b.r.y1);
            if (gap >= 0 && gap < 2) add("배지가 도형에 맞붙음", label + " 와 " + touch_name(b) + " 사이 " + gap.toFixed(1));
            return;
          }
          if (inside(b.r, br, 0.5)) return;
          if (inside(br, b.r, 0)) {
            const m = Math.min(br.x0 - b.r.x0, b.r.x1 - br.x1, br.y0 - b.r.y0, b.r.y1 - br.y1);
            if (m < 3) add("배지가 테두리에 붙음", label + " 이 " + touch_name(b) + " 안쪽 테두리와 " + m.toFixed(1));
            return;
          }
          add("배지가 도형에 걸침", label + " 이 " + touch_name(b) + " 테두리에 걸침");
        });
        texts.forEach(tb => { if (!g.contains(tb.e) && inter(br, tb.r) > 1) add("배지가 글자를 덮음", label + " 이 " + tx(tb)); });
        strokes.forEach(e => {
          if (e.closest("[data-badge]") || !(g.compareDocumentPosition(e) & Node.DOCUMENT_POSITION_FOLLOWING)) return;
          if (samplesOf(e).some(p => Math.hypot(p.x - c.x, p.y - c.y) < rad + 1)) add("배지 위로 선이 지나감", label + " 를 " + e.tagName.toLowerCase() + " 가 지남");
        });
      });
      // 글자와 바탕의 명도 대비(WCAG 상대 휘도). 글자를 담은 가장 작은 채운 도형을
      // 바탕으로 보고, 없으면 흰 바탕이다. 화면 크기 14px 미만 굵은 글자와 일반 글자는 4.5, 그 밖은 3을 하한으로 둔다
      const rgbOf = v => { const m = (v || "").match(/[\d.]+/g); return m && m.length >= 3 ? m.slice(0, 3).map(Number) : null; };
      const lumOf = q => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(q[0]) + 0.7152 * f(q[1]) + 0.0722 * f(q[2]); };
      texts.forEach(tb => {
        const cx = (tb.r.x0 + tb.r.x1) / 2, cy = (tb.r.y0 + tb.r.y1) / 2;
        // 바탕 후보: 채운 사각형과 원, 칠한 다각형과 닫힌 path(쉐브론). 아이콘과 그림 파일은 바탕이 아니다
        const cont = boxA.filter(sb => !sb.e.closest("[data-icon]") && /^(rect|circle|ellipse|polygon|path)$/i.test(sb.e.tagName) && getComputedStyle(sb.e).fill !== "none"
          && hasPt(sb.r, cx, cy) && !tb.e.contains(sb.e)).sort((p, q) => area(p.r) - area(q.r))[0];
        const fg = rgbOf(getComputedStyle(tb.e).fill), bg = cont ? rgbOf(getComputedStyle(cont.e).fill) : [255, 255, 255];
        if (!fg || !bg) return;
        const a1 = lumOf(fg), a2 = lumOf(bg), ratio = (Math.max(a1, a2) + 0.05) / (Math.min(a1, a2) + 0.05);
        const cs = getComputedStyle(tb.e), fs = parseFloat(cs.fontSize) * k, bold = parseInt(cs.fontWeight) >= 600;
        const need = fs >= 18.5 || (bold && fs >= 14) ? 3 : 4.5;
        if (ratio < need) add("명도 대비 낮음", tx(tb) + " " + ratio.toFixed(2) + ":1 (하한 " + need + ", 글자 " + cs.fill + " 바탕 " + (cont ? getComputedStyle(cont.e).fill : "흰색") + ")");
      });
    });
    // 칸 아래 빈 공간: 본문 칸마다 마지막 글자나 그림 아래로 남은 높이
    s.querySelectorAll(".body > *, .card, .hcard .bd, .stack > *").forEach(e => {
      if (e.classList.contains("fig") || e.closest(".fig")) return;
      const r = e.getBoundingClientRect();
      const ib = inkBottom(e);
      if (ib > -1e8) rec.gaps.push({ el: name(e), text: txt(e), gap: Math.round(r.bottom - ib) });
    });
    // 세로 묶음의 빈 공간. 오른쪽 칸은 space-between이라
    // 항목이 적으면 남는 높이가 항목 사이로 벌어진다. 칸 높이, 항목 높이 합, 항목 사이 간격을 남겨 check_deck.py가 잰다
    rec.stacks = [];
    s.querySelectorAll(".body > .stack").forEach(st => {
      const kids = [...st.children].filter(e => e.getBoundingClientRect().height > 0), sr = st.getBoundingClientRect();
      const rs = kids.map(e => e.getBoundingClientRect());
      rec.stacks.push({ h: Math.round(sr.height), used: Math.round(rs.reduce((a, r) => a + r.height, 0)), n: kids.length,
                        between: rs.slice(1).map((r, i) => Math.round(r.top - rs[i].bottom)), text: txt(st).slice(0, 24) });
    });
    // 그림 칸: 그림이 칸을 얼마나 채우나(contain으로 남는 띠)
    s.querySelectorAll(".fig .frame").forEach(f => {
      const fb = f.getBoundingClientRect(), cs = getComputedStyle(f), pd = k => parseFloat(cs["padding" + k]) || 0;
      const fr = { width: fb.width - pd("Left") - pd("Right"), height: fb.height - pd("Top") - pd("Bottom") };
      const x = f.querySelector("img, svg");
      const r = x ? shown(x) : null;
      if (r) rec.gaps.push({ el: "frame", text: (x.getAttribute("src") || "svg").split("/").pop(), fill: +(r.width * r.height / (fr.width * fr.height)).toFixed(2),
                             frame: [Math.round(fr.width), Math.round(fr.height)],
                             canvas: x.viewBox && x.viewBox.baseVal ? [x.viewBox.baseVal.width, x.viewBox.baseVal.height] : null });
    });
    // 상자 속 글자 맞춤.
    // 위 검사들은 글자의 em 상자만 봐서 em 상자 안 어디에 획(잉크)이 찍히는지 몰랐다. 영문 g의 아래 획이 이름표 테두리에 닿거나,
    // 세 줄이 된 영문 문단이 상자 아래 테두리를 넘거나, 두 줄 덩어리가 가운데에서 1~7px 비켜 있어도 통과했다. 이 자리에 있던
    // 정렬 자료(align)는 내보내기만 하고 읽는 검사가 저장소에 없었다(주석이 가리킨 check_align.py는 작업 폴더의 일회용 도구였다).
    // 잉크 = 글꼴 윤곽 경계 표(GLYPHS, 빌드 때 opentype으로 뽑는다) + 브라우저가 놓은 기준선(첫 글자 시작점). 300, 600dpi 래스터와
    // 대조해 0.1~0.2px 안으로 맞았다. 판정(CSS px): 잉크가 상자 안쪽 테두리에서 1.5 안이면 닿음, 덩어리 가운데가 0.6 넘게 비키면
    // 세로 어긋남(라틴 아래 획은 빼고 잰다), 가운데 정렬 줄이 1.0 넘게 비키면 가로 어긋남
    // 카드 제목 줄 끝 번호 배지(.mk)와 제목 첫 줄의 높이. 제목 앞에 높이 0인 inline-block을 잠깐 넣어 첫 줄 기준선을 읽고, 한글과 라틴 대문자의
    // 눈에 보이는 가운데(기준선 위 0.36em, Pretendard 잉크 계측)와 배지 가운데를 견준다. PDF는
    // 다른 chromium이 찍으므로 이 잠깐의 DOM 변경은 인쇄에 닿지 않는다
    s.querySelectorAll(".card h3").forEach(h => {
      const mk = h.querySelector(".mk svg"), sp = h.querySelector("span");
      if (!mk || !sp) return;
      const b = mk.getBoundingClientRect(), z = document.createElement("span");
      z.style.cssText = "display:inline-block;width:0;height:0;vertical-align:baseline";
      sp.insertBefore(z, sp.firstChild);
      const base = z.getBoundingClientRect().bottom;
      z.remove();
      const dy = (b.top + b.bottom) / 2 - (base - 0.36 * parseFloat(getComputedStyle(sp).fontSize));
      if (Math.abs(dy) > 1.5) rec.svg.push({ fig: "카드 번호", kind: "카드 번호 높이", msg: "'" + sp.textContent.trim().slice(0, 24) + "' 첫 줄과 번호 배지 높이 차 " + dy.toFixed(1) + "px" });
    });
    rec.boxtext = 0;
    if (window.GLYPHS) {
      const TOUCH = 1.5, OFF_V = 0.6, OFF_H = 1.0, DESC = new Set("gjpqy,;()[]{}/|_@$Q");
      const within = (b, r, t) => b.left >= r.left - t && b.right <= r.right + t && b.top >= r.top - t && b.bottom <= r.bottom + t;
      s.querySelectorAll(".fig svg, .body svg:not([data-icon]), .rest svg:not([data-icon]), .card h3 .mk svg").forEach((svg, fi) => {
        if (svg.closest("[data-icon]")) return;
        const cap = svg.closest(".fig") && svg.closest(".fig").querySelector("figcaption b");
        const fig = cap ? cap.textContent.trim() : svg.closest(".mk") ? "카드 번호" : "그림" + (fi + 1);
        const add = (kind, msg) => rec.svg.push({ fig, kind, msg });
        const shapes = [...svg.querySelectorAll("rect, circle, ellipse, polygon")].filter(e => !e.closest("defs, marker, [data-icon], [data-deco]")).map(e => {
          const cs = getComputedStyle(e), m = e.getScreenCTM();
          return { e, r: e.getBoundingClientRect(), tag: e.tagName.toLowerCase(), fill: cs.fill, stroke: cs.stroke,
                   sw: cs.stroke === "none" ? 0 : parseFloat(cs.strokeWidth) * (m ? m.a : 1), badge: e.closest("[data-badge]") ? e.closest("[data-badge]").getAttribute("data-badge") : null,
                   valign: e.getAttribute("data-valign") };
        }).filter(o => o.r.width > 5 && o.r.height > 5 && (o.fill !== "none" || o.stroke !== "none"));
        // 글 줄 하나(text, 또는 tspan)의 잉크 상자. 돌린 글자는 뺀다
        const runInk = run => {
          const n = run.getNumberOfChars(), cs = getComputedStyle(run), m = run.getScreenCTM();
          const str = run.textContent.replace(/\s+/g, " ").trim();
          if (!n || !str || !m || Math.abs(m.b) > 1e-6 || Math.abs(m.c) > 1e-6) return null;
          const wt = parseFloat(cs.fontWeight), G = GLYPHS.w[wt >= 650 ? 700 : wt >= 550 ? 600 : 400], kk = parseFloat(cs.fontSize) / GLYPHS.upm;
          // 그림 글자는 alphabetic 기준선으로 찍는다(draw.js P.text). 첫 글자 시작점의 y가 곧 기준선이다. 다른 기준선은 재지 않는다
          if (!/^(auto|alphabetic)$/.test(cs.dominantBaseline)) return null;
          const e0 = run.getExtentOfChar(0), eN = run.getExtentOfChar(n - 1), base = run.getStartPositionOfChar(0).y;
          const chars = [...str];
          let top = -1e9, bot = 1e9, body = 1e9, adv = 0;
          for (const ch of chars) {
            const g = G[ch];
            if (!g) continue;
            adv += g[0];
            if (g[4] > g[3]) { top = Math.max(top, g[4]); bot = Math.min(bot, g[3]); if (!DESC.has(ch)) body = Math.min(body, g[3]); }
          }
          if (top < -1e8) return null;
          if (body > 1e8) body = bot;
          const ls = parseFloat(cs.letterSpacing) || 0;
          const x0u = Math.min(e0.x, eN.x), x1u = Math.max(e0.x + e0.width, eN.x + eN.width) - ls;
          const nat = adv * kk + ls * Math.max(0, chars.length - 1), sx = nat > 0 ? (x1u - x0u) / nat : 1;
          const f = chars.find(c => c.trim() && G[c]), l = chars.slice().reverse().find(c => c.trim() && G[c]);
          const P = (x, y) => new DOMPoint(x, y).matrixTransform(m);
          const a = P(x0u + (f ? G[f][1] : 0) * kk * sx, base - top * kk), b = P(x1u - (l ? G[l][0] - G[l][2] : 0) * kk * sx, base - bot * kk);
          const em0 = P(x0u, e0.y), em1 = P(x1u, e0.y + e0.height);
          return { s: str, anchor: cs.textAnchor, ink: [a.x, a.y, b.x, b.y], body: P(0, base - body * kk).y, base: P(0, base).y,
                   cx: (em0.x + em1.x) / 2, cy: (em0.y + em1.y) / 2 };
        };
        const groups = new Map();
        [...svg.querySelectorAll("text")].filter(t => !t.closest("defs, [data-icon]") && t.textContent.trim()).forEach(t => {
          const runs = t.querySelector("tspan") ? [...t.querySelectorAll("tspan")].filter(x => !x.querySelector("tspan") && x.textContent.trim()) : [t];
          runs.forEach(run => {
            const u = runInk(run);
            if (!u) return;
            // 담는 도형 중 가장 작은 것. 같은 크기가 겹쳐 쌓였으면(카드 더미) 맨 위(문서 순서로 나중)
            const cand = shapes.filter(o => u.cx >= o.r.left - 0.5 && u.cx <= o.r.right + 0.5 && u.cy >= o.r.top - 0.5 && u.cy <= o.r.bottom + 0.5);
            if (!cand.length) return;
            const amin = Math.min(...cand.map(o => o.r.width * o.r.height)), home = cand.filter(o => o.r.width * o.r.height <= amin * 1.02).pop();
            if (!groups.has(home)) groups.set(home, []);
            groups.get(home).push(u);
          });
        });
        // 아이콘과 이름 사이. 2026-10-15 상자 글자 계측 중 D.box의 아이콘 오른쪽 끝과 이름 첫 획 사이가 1~2px로 붙어 보였다.
        // 같은 줄(세로로 절반 넘게 겹침)에서 아이콘 오른쪽 20px 안에 시작하는 글 줄의 잉크까지 4.5px 미만이면 잡는다(아이콘은 선 굵기
        // 절반만큼 더 나와 보인다)
        const runsAll = [...groups.values()].flat();
        svg.querySelectorAll("[data-icon]").forEach(ic => {
          const b = ic.getBoundingClientRect();
          if (b.width < 3) return;
          runsAll.forEach(u => {
            const vy = Math.min(b.bottom, u.ink[3]) - Math.max(b.top, u.ink[1]);
            if (vy < 0.5 * Math.min(b.height, u.ink[3] - u.ink[1])) return;
            const gap = u.ink[0] - b.right;
            if (u.ink[0] > (b.left + b.right) / 2 && gap < 4.5) add("아이콘 글자 붙음", "'" + ic.getAttribute("data-icon") + "' 아이콘과 '" + u.s.slice(0, 24) + "' 사이 " + gap.toFixed(1) + "px");
          });
        });
        // 같은 줄의 배지, 아이콘과 글 높이. 배지나 아이콘 바로 옆
        // (가로 틈 24 안, 세로로 절반 넘게 겹침) 글 줄의 눈에 보이는 가운데(잉크 위끝과 아래 획을 뺀 바닥의 가운데)와 배지, 아이콘 가운데의
        // 높이 차가 1.5를 넘으면 잡는다. 배지 안 숫자와 아이콘이 든 상자 이름(상자 가운데 정렬이 따로 본다)은 대상이 아니다
        const vmid = u => (u.ink[1] + u.body) / 2;
        svg.querySelectorAll("[data-badge], [data-icon]").forEach(g => {
          if (g.parentElement && g.parentElement.closest("[data-badge], [data-icon]")) return;
          const b = g.getBoundingClientRect();
          if (b.width < 3 || b.height < 3) return;
          const cyB = (b.top + b.bottom) / 2, kind = g.hasAttribute("data-badge") ? "배지 글줄 높이" : "아이콘 글줄 높이";
          const name = g.getAttribute("data-badge") ? "배지 '" + g.textContent.trim() + "'" : "'" + g.getAttribute("data-icon") + "' 아이콘";
          runsAll.forEach(u => {
            if (u.cx >= b.left && u.cx <= b.right && u.cy >= b.top && u.cy <= b.bottom) return;
            const ov = Math.min(b.bottom, u.ink[3]) - Math.max(b.top, u.ink[1]);
            if (ov < 0.5 * Math.min(b.height, u.ink[3] - u.ink[1])) return;
            const gap = Math.max(u.ink[0] - b.right, b.left - u.ink[2]);
            if (gap < -0.5 || gap > 24) return;
            const dy = cyB - vmid(u);
            if (Math.abs(dy) > 1.5) add(kind, name + " 과 '" + u.s.slice(0, 24) + "' 높이 차 " + dy.toFixed(1) + "px (배지가 " + (dy > 0 ? "아래" : "위") + ")");
          });
        });
        // 글자와 그 글을 담지 않은 둘레 상자 사이. 2026-10-15 영문판 서비스명 그림에서 줄 이름 'Accelerators' 끝이 오른쪽 칩 두 줄의
        // 모서리에 1px로 붙었는데 걸침 검사(겹침 6 이상)는 통과했다. 잉크 상자와 상자 사이 거리(모서리 쪽은 대각 거리)가 2.5px 미만이면
        // 잡는다. 글을 담은 상자(가운데가 그 안)와, 그 상자 밖에서 그 상자에 붙은 조각(머리 띠 모서리를 메우는 막대)은 대상이 아니다
        const homeOf = new Map();
        groups.forEach((rs, hm) => rs.forEach(u => homeOf.set(u, hm)));
        const dist = (a, b) => {
          const gx = Math.max(b.left - a.right, a.left - b.right), gy = Math.max(b.top - a.bottom, a.top - b.bottom);
          return gx > 0 && gy > 0 ? Math.hypot(gx, gy) : Math.max(gx, gy);
        };
        runsAll.forEach(u => {
          const ib = { left: u.ink[0], top: u.ink[1], right: u.ink[2], bottom: u.ink[3] }, hm = homeOf.get(u);
          shapes.forEach(o => {
            const b = o.r;
            if (o === hm || b.width * b.height < 30) return;
            if (u.cx >= b.left - 0.5 && u.cx <= b.right + 0.5 && u.cy >= b.top - 0.5 && u.cy <= b.bottom + 0.5) return;
            if (hm && !within(b, hm.r, 0.5) && dist(b, hm.r) <= 0.5) return;
            // 담은 상자와 같은 색으로 칠한 안쪽 조각(머리 띠 아래 모서리를 메우는 막대)도 그 상자의 일부다
            if (hm && o.fill !== "none" && o.fill === hm.fill && within(b, hm.r, 0.5)) return;
            const d = dist(ib, b);
            if (d < 2.5 && d > -6) add("글자 상자 붙음", "'" + u.s.slice(0, 24) + "' 잉크와 " + o.tag + " 사이 " + d.toFixed(1) + "px (슬라이드 글 " +
              [u.ink[0] - R.left, u.ink[1] - R.top, u.ink[2] - R.left, u.ink[3] - R.top].map(Math.round).join(",") + ", 상자 " +
              [b.left - R.left, b.top - R.top, b.right - R.left, b.bottom - R.top].map(Math.round).join(",") + ")");
          });
        });
        groups.forEach((runs, home) => {
          rec.boxtext++;
          const r = home.r, iw = home.sw / 2, ix0 = r.left + iw, iy0 = r.top + iw, ix1 = r.right - iw, iy1 = r.bottom - iw;
          const ik = [Math.min(...runs.map(u => u.ink[0])), Math.min(...runs.map(u => u.ink[1])), Math.max(...runs.map(u => u.ink[2])), Math.max(...runs.map(u => u.ink[3]))];
          const label = "'" + runs.map(u => u.s).join(" / ").slice(0, 34) + "'";
          const g = [ik[1] - iy0, iy1 - ik[3], ik[0] - ix0, ix1 - ik[2]];
          if (Math.min(...g) < TOUCH) add("글자 닿음", label + " 안쪽 테두리까지 위 " + g[0].toFixed(1) + ", 아래 " + g[1].toFixed(1) + ", 왼쪽 " + g[2].toFixed(1) + ", 오른쪽 " + g[3].toFixed(1));
          const lines = [];
          runs.slice().sort((p, q) => p.base - q.base).forEach(u => { const L = lines[lines.length - 1]; if (L && Math.abs(L[0].base - u.base) < 1.5) L.push(u); else lines.push([u]); });
          let bt = ik[1], bb = Math.max(...runs.map(u => u.body));
          // 상자 안 단계 번호 원(D.num)은 글과 한 덩어리다. 모서리 표식(D.mark)은 넣지 않는다
          shapes.forEach(o => { if (o.badge === "num" && o.tag === "circle" && o !== home && within(o.r, r, 1)) { bt = Math.min(bt, o.r.top); bb = Math.max(bb, o.r.bottom); } });
          // 상자 안에 다른 상자나 선, 곡선이 있으면 판(도식, 차트)이다. 가운데 판정은 잎 상자만
          const kids = shapes.filter(o => o !== home && !o.badge && within(o.r, r, 0.5) && (o.r.width < r.width - 1 || o.r.height < r.height - 1)).length +
            [...svg.querySelectorAll("path, line, polyline")].filter(e => !e.closest("defs, marker, [data-icon]")).map(e => e.getBoundingClientRect())
              .filter(b => (b.width > 4 || b.height > 4) && within(b, r, 0.5)).length;
          const icons = [...svg.querySelectorAll("[data-icon]")].map(e => e.getBoundingClientRect()).filter(b => within(b, r, 1));
          const ih = iy1 - iy0, cover = (bb - bt) / ih;
          if (!kids && !home.valign && !icons.some(b => b.bottom <= bt + 1) && lines.length <= 4 && (cover >= 0.33 || (lines.length === 1 && ih <= 44))) {
            const dy = (bt + bb) / 2 - (iy0 + iy1) / 2;
            if (Math.abs(dy) > OFF_V) add("글자 세로 어긋남", label + " 덩어리 가운데가 상자 가운데보다 " + Math.abs(dy).toFixed(2) + "px " + (dy > 0 ? "아래" : "위"));
          }
          if (!kids && !icons.length && home.tag !== "polygon") lines.forEach(L => {
            if (!L.every(u => u.anchor === "middle")) return;
            // 블라인드판 가림 막대(■)만 있는 줄은 글이 아니다. 막대 글꼴의 잉크 바닥이 글 기준선과 달라 따로 한 줄로 잡혔다.
            // 같은 글의 가운데 맞춤은 원본판에서 잰다
            if (L.every(u => /^■+$/.test(u.s))) return;
            const dx = (Math.min(...L.map(u => u.ink[0])) + Math.max(...L.map(u => u.ink[2]))) / 2 - (ix0 + ix1) / 2;
            if (Math.abs(dx) > OFF_H) add("글자 가로 어긋남", "'" + L.map(u => u.s).join(" ").slice(0, 30) + "' 잉크 가운데가 상자 가운데보다 " + Math.abs(dx).toFixed(2) + "px " + (dx > 0 ? "오른쪽" : "왼쪽"));
          });
        });
      });
    }
    out.slides.push(rec);
  });
  document.getElementById("probe-out").textContent = JSON.stringify(out);
})();
`;

module.exports = { Deck, h };
