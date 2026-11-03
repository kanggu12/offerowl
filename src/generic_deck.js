// Generic portfolio (16:9 deck) from one profile file. The author's deck draws every slide by hand; this path draws slides from
// data with the same theme (portfolio/theme.css), slide frame (Deck, h) and drawing parts (portfolio/draw.js).
// The name does not start with build_ on purpose (build_*.js files are document scripts that a pipeline may smoke-run).
//   node src/generic_deck.js <profile.json> [job.json]   -> output/<out>_deck.html (resume.py prints it to PDF with chromium)
// Two layouts:
//   default            cover, career overview, one slide per project with a figure, end (the layout the self-test pins)
//   job deck "chapters" the author's structure (phase 2): cover with stat tiles and focus columns, contents, career at a glance,
//                      a chapter divider per company, project slides with breadcrumb, tagline, client logo, role, context and
//                      stack line, scale chips, figures and numbered cards, the side rail on every inner slide, end
// Profile fields the deck reads besides the resume's (all optional): summary.stats [[value, note]], summary.focus [[title, text]],
// summary.glance (lede of the career slide), summary.contents (lede of the contents slide), roles[].lead, roles[].clients,
// roles[].stack [[category, items]], projects[].tagline, role, context, stack, chips, lede, cards [[head, text]], figure, figures,
// logo, deck (false keeps a project off the deck), slide (true gives a project a slide without a figure)
const fs = require("fs");                          // files
const path = require("path");                      // paths
const { Deck, h } = require("./portfolio/deck");   // the author's slide frame and HTML helpers
const G = require("./generic_profile");            // one profile loader for resume, deck and figures
const CH = require("./generic_charts");            // figure templates drawn with the author's drawing parts
const ST = require("./generic_structure");         // chapters, contents, rail and project headers

// Figure text width estimate for the older templates below (Pretendard 13px): Hangul one em, other characters a little over half
const textW = (s, size) => [...String(s)].reduce((w, c) => w + (/[ㄱ-힣]/.test(c) ? 1 : 0.56) * size, 0);
const esc = h.esc;                                 // HTML and SVG escaping
const CUT = [];                                    // text a figure had to drop (written to <out>_deck.cut.json; the generic check reports it)
// The older templates paint with the theme's CSS variables, so a theme file recolors them too
const svg = (w, ht, body) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${ht}" width="${w}" height="${ht}" font-family="Pretendard">${body}</svg>`;
const rect = (x, y, w, ht, fill, r = 6, extra = "") => `<rect x="${x}" y="${y}" width="${w}" height="${ht}" rx="${r}" style="fill:${fill}" ${extra}/>`;
const text = (x, y, s, o = {}) => `<text x="${x}" y="${y}" font-size="${o.size || 13}" ${o.bold ? 'font-weight="700"' : ""} text-anchor="${o.anchor || "start"}" ` +
  `dominant-baseline="middle" style="fill:${o.fill || "var(--ink)"}">${esc(s)}</text>`;

// Wrap text to a width (figure box text)
function wrap(s, width, size) {
  const words = String(s).split(/\s+/), lines = [];
  let cur = "";
  for (const w of words) {
    const next = cur ? cur + " " + w : w;
    if (textW(next, size) > width && cur) { lines.push(cur); cur = w; } else cur = next;
  }
  if (cur) lines.push(cur);
  return lines;
}

// Career timeline of the default cover: a tick per year, one bar per role (newest on top), study bars below in a light shade
function timeline(roles, edu, W = 1200) {
  const ym = G.ym;                                 // year-month reader shared with the loader
  const now = new Date().getFullYear() + new Date().getMonth() / 12;
  // end null is ongoing (to today); an empty or missing end is unknown (a short bar in the start year), as on the resume
  const endOf = (s, e) => e === null ? now : (e ? ym(e) : Math.min(now, ym(s) + 1));
  const items = [...roles.filter(r => r.start).map(r => ({ a: ym(r.start), b: endOf(r.start, r.end), name: r.org, sub: r.title || "", fill: "var(--navy)", on: "#fff" })),
                 ...edu.filter(e => e.start && e.timeline !== false).map(e => ({ a: ym(e.start), b: endOf(e.start, e.end), name: e.school, sub: e.degree || "", fill: "var(--b4)", on: "var(--navy)" }))]
    .filter(it => Number.isFinite(it.a) && Number.isFinite(it.b));
  if (!items.length) return "";
  const y0 = Math.floor(Math.min(...items.map(i => i.a))), y1 = Math.ceil(Math.max(...items.map(i => i.b)));
  const L = 20, R = W - 20, X = t => L + (R - L) * (t - y0) / Math.max(1, y1 - y0);
  // Height stays under MAXH (four roles and a school once pushed the cover into the footer); text never goes under 10px
  const MAXH = 170, top = 26, rowH = Math.max(18, Math.min(34, (MAXH - top - 6) / items.length - 6)), Ht = top + items.length * (rowH + 6) + 6;
  if (Ht > MAXH && items.some(i => i.on === "var(--navy)")) return timeline(roles, [], W);   // too many rows for the cover: roles only
  const fs_ = Math.max(10, Math.min(13, rowH * 0.55));
  let out = "";
  for (let y = y0; y <= y1; y++) out += `<line x1="${X(y)}" y1="${top - 6}" x2="${X(y)}" y2="${Ht}" style="stroke:var(--line)"/>` + text(X(y), 10, y, { size: 11, anchor: "middle", fill: "var(--grey)" });
  items.forEach((it, i) => {
    const y = top + i * (rowH + 6), x = X(it.a), w = Math.max(6, X(it.b) - x);
    out += rect(x, y, w, rowH, it.fill, 5);
    const label = it.name + (it.sub ? "  " + it.sub : "");
    // Inside the bar when it fits, else right of it (left when the right edge is too close)
    if (textW(label, fs_) + 16 < w) out += text(x + 8, y + rowH / 2, label, { bold: true, fill: it.on, size: fs_ });
    else if (x + w + 8 + textW(label, fs_) < W) out += text(x + w + 8, y + rowH / 2, label, { bold: true, fill: "var(--navy)", size: fs_ });
    else out += text(x - 8, y + rowH / 2, label, { bold: true, fill: "var(--navy)", anchor: "end", size: fs_ });
  });
  return svg(W, Ht, out);
}

// Figure frame size of the split layouts: figures are drawn at this ratio to fill their frame
const FW = 700, FH = 440;

// Vertical flow: step boxes joined by arrows, stacked to fill the frame
function flow(steps, W = FW, Ht = FH) {
  const n = steps.length, gap = 24, boxH = (Ht - gap * (n - 1)) / n;
  let out = `<defs><marker id="ar" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--blue)"/></marker></defs>`;
  steps.forEach((s, i) => {
    const y = i * (boxH + gap), [head, body] = Array.isArray(s) ? s : [s, ""], last = i === n - 1;
    out += rect(0, y, W, boxH, last ? "var(--navy)" : "var(--band)", 8);
    out += rect(0, y, 40, boxH, last ? "var(--deep)" : "var(--b4)", 8) + text(20, y + boxH / 2, i + 1, { bold: true, size: 15, anchor: "middle", fill: last ? "#fff" : "var(--navy)" });
    // Text size follows the box height; it shrinks to 10 at least, then the note's extra lines are cut (and reported)
    let hs = Math.min(15, boxH * 0.3), bs = Math.min(13, boxH * 0.26), lines = [];
    for (; ; hs *= 0.92, bs *= 0.92) {
      lines = body ? wrap(body, W - 80, bs) : [];
      if (hs + 6 + lines.length * bs * 1.35 <= boxH - 8 || bs <= 10) break;
    }
    const room = Math.max(0, Math.floor((boxH - 8 - hs - 6) / (bs * 1.35)));
    if (lines.length > room) { CUT.push(`flow step '${head}': ${lines.length - room} line(s) of its note did not fit. Use fewer steps or a shorter note`); lines = lines.slice(0, room); }
    const block = hs + (lines.length ? 6 + lines.length * bs * 1.35 : 0), y0 = y + (boxH - block) / 2 + hs / 2;
    const hfit = Math.min(hs, (W - 80) / Math.max(1, textW(head, 1)));   // a step name longer than the box (English) shrinks
    out += text(56, y0, head, { bold: true, size: hfit, fill: last ? "#fff" : "var(--navy)" });
    lines.forEach((ln, k) => { out += text(56, y0 + hs / 2 + 6 + bs * 0.7 + k * bs * 1.35, ln, { size: bs, fill: last ? "#fff" : "var(--ink)" }); });
    // The arrowhead (refX=10) touches the next box's top edge (the deck check's 'arrow does not reach')
    if (!last) out += `<line x1="${W / 2}" y1="${y + boxH}" x2="${W / 2}" y2="${y + boxH + gap}" style="stroke:var(--blue)" stroke-width="2" marker-end="url(#ar)"/>`;
  });
  return svg(W, Ht, out);
}

// Before and after bars: per metric a light bar (before) and a dark one (after) with values; bar thickness fills the frame
function compare(fig, W = FW, Ht = FH) {
  const rows = fig.rows, unit = fig.unit || "", max = Math.max(...rows.flatMap(r => [r[1], r[2]])) || 1;
  const lab = Math.min(W * 0.35, Math.max(...rows.map(r => textW(r[0], 15))) + 18), barW = W - lab - 80;   // names take 35% at most
  const labSize = n => Math.min(15, (lab - 18) / Math.max(1, textW(n, 1)));
  const rowH = (Ht - 40) / rows.length, bar = Math.min(44, rowH * 0.32);
  let out = rect(lab, 2, 14, 14, "var(--b3)", 3) + text(lab + 20, 9, fig.beforeLabel || "Before", { size: 13, fill: "var(--grey)" }) +
            rect(lab + 110, 2, 14, 14, "var(--navy)", 3) + text(lab + 130, 9, fig.afterLabel || "After", { size: 13, fill: "var(--grey)" });
  out += `<line x1="${lab}" y1="30" x2="${lab}" y2="${Ht}" style="stroke:var(--line)"/>`;
  rows.forEach(([name, a, b], i) => {
    const y = 40 + i * rowH + (rowH - (bar * 2 + 8)) / 2;
    out += text(0, y + bar + 4, name, { bold: true, size: labSize(name), fill: "var(--navy)" });
    out += rect(lab, y, barW * a / max, bar, "var(--b3)", 4) + text(lab + barW * a / max + 8, y + bar / 2, a + unit, { size: 14, fill: "var(--grey)" });
    out += rect(lab, y + bar + 8, barW * b / max, bar, "var(--navy)", 4) + text(lab + barW * b / max + 8, y + bar * 1.5 + 8, b + unit, { size: 14, bold: true, fill: "var(--navy)" });
  });
  return svg(W, Ht, out);
}

// Layer bands top to bottom: a dark name cell on the left, the content on the right; the layers fill the frame
function layers(rows, W = FW, Ht = FH) {
  const gap = 10, rowH = (Ht - gap * (rows.length - 1)) / rows.length, lw = 190;
  let out = "";
  rows.forEach(([name, body], i) => {
    // Lighter toward the bottom; white text only on the three darkest shades (white on the fourth fell under contrast 3)
    const dark = i < 3, shade = ["var(--deep)", "var(--navy)", "var(--blue)"][i] || "var(--b4)", y = i * (rowH + gap);
    const fsz = Math.min(15, rowH * 0.36);
    const fitN = Math.min(fsz, (lw - 28) / Math.max(1, textW(name, 1)));   // long (English) names shrink, then wrap to two lines at 10px
    const nameLines = fitN >= 10 ? [name] : wrap(name, lw - 28, 10).slice(0, 2);
    const nsz = fitN >= 10 ? fitN : 10;
    out += rect(0, y, lw, rowH, shade, 8);
    nameLines.forEach((ln, k) => { out += text(16, y + rowH / 2 + (k - (nameLines.length - 1) / 2) * nsz * 1.25, ln, { bold: true, size: nsz, fill: dark ? "#fff" : "var(--navy)" }); });
    out += rect(lw + 8, y, W - lw - 8, rowH, "var(--band)", 8);
    const bsz = Math.min(14, rowH * 0.3), room = Math.max(1, Math.floor((rowH - 6) / (bsz * 1.35)));
    const all = wrap(body || "", W - lw - 40, bsz), lines = all.slice(0, Math.min(3, room));
    if (all.length > lines.length) CUT.push(`layers '${name}': ${all.length - lines.length} line(s) did not fit. Use fewer layers or shorter text`);
    lines.forEach((ln, k) => { out += text(lw + 24, y + rowH / 2 + (k - (lines.length - 1) / 2) * bsz * 1.35, ln, { size: bsz }); });
  });
  return svg(W, Ht, out);
}

// Figure types: the first three older templates and the new library (generic_charts.js)
const FIG = { flow: (f, w, ht) => flow(f.steps, w, ht), compare: (f, w, ht) => compare(f, w, ht), layers: (f, w, ht) => layers(f.rows, w, ht),
  ...Object.fromEntries(Object.entries(CH.TEMPLATES).map(([k, fn]) => [k, (f, w = FW, ht = FH) => fn(f, w, ht, CUT)])) };
// The lede of a slide. The author's deck keeps ledes to one line (a deck check on p.lede); other people's text, English most of all,
// often runs to two, so the generic deck draws the same look as a div that check does not hold to one line
const lede = t => `<div class="lede">${h.rich(t)}</div>`;

// Figure data checks: empty lists, non-numbers, negatives and blanks broke figures (-Infinity coordinates, 'undefined' text)
function checkFigure(f, where) {
  if (CH.TEMPLATES[f.type]) return CH.check(f, where);
  const list = f.type === "flow" ? f.steps : f.rows;
  if (!Array.isArray(list) || !list.length) throw new Error(`${where}: ${f.type === "flow" ? "steps" : "rows"} is empty`);
  if (list.length > 8) throw new Error(`${where}: eight items at most (${list.length})`);
  for (const r of list) {
    if (f.type === "flow" && !(typeof r === "string" ? r : Array.isArray(r) && r[0])) throw new Error(`${where}: a step has no name`);
    if (f.type === "layers" && !(Array.isArray(r) && r[0])) throw new Error(`${where}: a layer has no name`);
    if (f.type === "compare" && !(Array.isArray(r) && r[0] && [r[1], r[2]].every(v => typeof v === "number" && v >= 0 && isFinite(v))))
      throw new Error(`${where}: compare rows are [name, before, after] with values of zero or more`);
  }
}

// The three cards under the default cover: [title, text]
function coverCards(S, roles) {
  const hl = S.highlights || [];
  if (hl.length) return hl.slice(0, 3).map(c => {
    const rows = c.rows || [], last = rows[rows.length - 1] || ["", ""];   // the last row is the result
    return [c.title, [c.where, last[1]].filter(Boolean).join(". ")];
  });
  return roles.slice(0, 3).filter(r => (r.projects || []).length).map(r => [r.projects[0].title, r.org + ". " + (r.projects[0].summary || "")]);
}

function build(profilePath, cfg = {}) {
  const lang = cfg.lang || "ko";
  const prof = G.load(profilePath, lang, cfg);     // normalized profile for this language
  const P = prof.person, S = prof.summary || {};
  const L = lang === "en" ? { ov: "Career at a glance", sk: "Skills", ph: "Phone", em: "Email", end: "END OF DOCUMENT", did: "What I did", contents: "Contents", more: "more in the resume" }
                          : { ov: "경력 한눈에", sk: "보유기술", ph: "연락처", em: "이메일", end: "END OF DOCUMENT", did: "한 일", contents: "목차", more: "개는 이력서에" };
  // Names: the English edition puts the English name first, the Korean edition the Korean name
  const [N1, N2] = lang === "en" && P.name_en ? [P.name_en, P.name] : [P.name, P.name_en || ""];
  const deck = new Deck({ title: P.name + " Portfolio", footer: N1 + "  " + (lang === "en" ? "Portfolio" : "포트폴리오"),
    theme: cfg.theme, lang,
    // Other people's text cannot be tuned by hand, so the browser balances line ends (no one-word last lines). The author's deck is unchanged
    css: "p, li, .lede, .card p { text-wrap: pretty; }" });
  const eyebrow = (html, label) => html.replace("<!--EYEBROW-->", `<div class="eyebrow"><span>${esc(label)}</span></div>`);
  const order = cfg.projectOrder || [];             // the job's project order (the resume uses the same)
  const ordered = ps => [...(ps || [])].map((p, i) => [p, i]).sort((x, y) => {
    const a = order.indexOf(x[0].id), b = order.indexOf(y[0].id);
    return (a < 0 ? 1e9 : a) - (b < 0 ? 1e9 : b) || x[1] - y[1];
  }).map(x => x[0]);
  const roles = prof.roles;                         // newest first
  const out = cfg.out || path.basename(profilePath, ".json");
  const figDir = path.join(__dirname, "..", "output", "_fig_generic");   // the resume build draws timelines and logo tiles here
  const figFile = name => { const f = path.join(figDir, `${out}_${name}${lang === "en" ? "_en" : ""}.png`); return fs.existsSync(f) ? f : null; };
  const tile = id => { const f = path.join(figDir, `${out}_logo_${id}.png`); return id && fs.existsSync(f) ? f : null; };
  const contacts = [[L.ph, P.phone], [L.em, P.email, "mailto:" + P.email], ...(P.links || [])].filter(c => c[1]);
  const chapters = cfg.deck === "chapters" || !!(cfg.deck && cfg.deck.chapters);
  // A figure with the edition's default words (the compare legend reads 전 and 후 in Korean, Before and After in English)
  // size: [width, height] of the drawing. A second figure sits in the narrow right column, so it is drawn on a smaller canvas
  // (drawn at the full frame size and scaled down, its text fell to 7 px)
  const figureHtml = (f0, where, o = {}, size = [FW, FH]) => {
    const f = f0.type === "compare" ? { beforeLabel: lang === "en" ? "Before" : "전", afterLabel: lang === "en" ? "After" : "후", ...f0 } : f0;
    checkFigure(f, where);
    return h.fig(FIG[f.type](f, size[0], size[1]), { cap: f.caption || "", ...o });
  };

  // Cover: name panel (stat tiles under the tagline in the chapter layout), contacts, headline, intro, timeline, and cards or focus columns
  const stats = chapters ? (S.stats || []).slice(0, 4) : [];
  const proof = stats.length ? `<div class="proof">${stats.map(([v, n]) => `<span><b>${esc(v)}</b><i>${esc(n || "")}</i></span>`).join("")}</div>` : "";
  // The cover's middle: the career path strip when roles carry journey lines (chapter layout), else the flat deck timeline the
  // resume build drew, else the simple timeline drawn here
  const yearsOf = r => { const a = String(r.start || "").slice(0, 4), b = r.end === null ? "" : String(r.end || "").slice(0, 4); return b && b !== a ? `${a}${lang === "en" ? " - " : " ~ "}${b}` : a; };   // the edition's range mark
  const path_ = chapters && roles.some(r => r.journey) ? ST.journey([...roles].reverse().map(r => ({ phase: (r.journey || {}).phase, years: yearsOf(r),
    name: r.short || r.org, logo: tile(r.logoId), title: r.titleLong || r.title, line: (r.journey || {}).line, key: (r.journey || {}).key }))) : "";
  const tlPng = chapters && !path_ ? figFile("timeline_deck") : null;
  const tlSvg = path_ || tlPng ? "" : timeline(roles, prof.education || []);
  const focus = chapters && (S.focus || []).length ? S.focus.slice(0, 4) : coverCards(S, roles);
  deck.add({ cls: "cover", kind: "front" },
    `<div class="top"><div class="name"><div class="kind">PORTFOLIO</div><h1>${esc(N1)}${N2 ? `<small>${esc(N2)}</small>` : ""}</h1>` +
    `<div class="tag">${esc(P.tagline || "")}</div>${proof}</div>` +
    `<div class="contact">${contacts.map(([k, v, l]) => `<div><b>${esc(k)}</b>${l ? `<a href="${esc(l)}">${esc(v)}</a>` : `<span>${esc(v)}</span>`}</div>`).join("")}</div></div>` +
    // The deck may carry its own headline (summary.deckHeadline); else the resume's, on one line
    `<div class="rest">${S.deckHeadline || S.headline ? `<p class="headline">${h.rich(String(S.deckHeadline || S.headline).replace(/\n/g, " "))}</p>` : ""}` +
    (S.intro && typeof S.intro === "string" ? lede(S.intro) : "") +
    (path_ || (tlPng ? `<figure class="fig natural"><div class="frame bare"><img src="file://${tlPng}" alt="" style="width:100%"></div></figure>` : tlSvg ? h.fig(tlSvg, { bare: true, natural: true }) : "")) +
    // Narrow cover cards drop the yellow highlight (it broke across two lines); the project slides keep it
    h.grid(focus.length === 4 ? "cols-4" : "cols-3", "flex:none", ...focus.map(([t, b]) =>
      `<div class="card dom"><div><h3>${h.rich(t)}</h3><p>${h.rich(String(b).replace(/==/g, ""))}</p></div></div>`)) + `</div>`);

  if (!chapters) {
    // Default layout. Second slide: per company its projects (every project appears here, slide or not), and the skills table.
    // A long list is cut with a count of the rest (a company with many projects overflowed the slide)
    const sk = prof.skills || [], focusS = cfg.skillsFocus || [];
    const skillRows = [...focusS.map(f => sk.find(x => x.category === f)).filter(Boolean), ...sk.filter(x => !focusS.includes(x.category))];
    // A line budget for the company cards: at most six projects per company, fewer until heads, projects and 'more' lines fit
    // eighteen lines (five companies with many projects overflowed the slide)
    const listed = r => ordered(r.projects).filter(p => p.deck !== false);
    let cap = 6;
    const lines = c => roles.reduce((a, r) => a + 1 + Math.min(c, listed(r).length) + (listed(r).length > c ? 1 : 0), 0);
    while (cap > 1 && lines(cap) > 18) cap--;
    const items = r => {
      const ps = listed(r);
      const shown = ps.slice(0, cap).map(p => `**${p.title}** ${String(p.summary || "").replace(/==/g, "")}`);
      return ps.length > cap ? [...shown, lang === "en" ? `+${ps.length - cap} ${L.more}` : `그 밖의 ${ps.length - cap}${L.more}`] : shown;
    };
    // The skills table keeps its first nine categories (the JD's focus first) with at most eight names each; the resume has them all
    const skillShown = skillRows.slice(0, 9).map(x => [x.category, x.items.slice(0, 8).join(", ") + (x.items.length > 8 ? ", …" : "")]);
    deck.add({ part: L.ov },
      eyebrow(h.sec(L.ov, "OVERVIEW"), "OVERVIEW"),
      h.grid("split-64", "",
        `<div class="stack" style="justify-content:flex-start">${roles.map(r => h.card(`${r.org}  ${r.period}`, items(r))).join("")}</div>`,
        sk.length ? `<div class="stack"><div class="card"><h3><span>${esc(L.sk)}</span></h3>` +
          h.table([lang === "en" ? "Category" : "분류", lang === "en" ? "Skills" : "기술"], skillShown, { key: true }) + `</div></div>` : ""));
    // Project slides: one per project with a figure (bullets on the left, the figure on the right)
    for (const r of roles) {                         // one band of company facts per company
      const band = `<div class="band"><span class="name">${esc(r.org)}</span><span class="title">${esc(r.title || "")}</span>` +
        `<span class="place">${esc(r.place || "")}</span><span class="period">${esc(r.period)}</span></div>`;
      for (const p of ordered(r.projects).filter(p => p.figure && FIG[p.figure.type] && p.deck !== false))   // projects with a figure
        deck.add({ company: r.org, part: r.org },
          eyebrow(h.sec(p.title + (p.period ? "  " + p.period : ""), "PROJECT"), r.org), band,
          p.summary ? lede(p.summary) : "",
          h.grid("split-46", "", h.card(L.did, p.points && p.points.length ? p.points : [p.summary || ""]),
            figureHtml(p.figure, `project '${p.title}' figure`)));
    }
  } else {
    // Chapter layout. Plan the slides first so contents, chapter lists and the rail know every page number
    const W = ST.WORDS[lang];                        // the structure's words in this language
    // Chapters: companies with deck projects; a project gets a slide when it has a figure, cards or slide: true
    const chs = roles.filter(r => (r.projects || []).some(p => p.deck !== false)).map((r, i) => ({
      role: r, no: String(i + 1).padStart(2, "0"),
      projects: ordered(r.projects).filter(p => p.deck !== false && (p.figure || p.figures || (p.cards || []).length || p.slide)),
    })).filter(c => c.projects.length);
    let page = 3;                                    // 1 cover, 2 contents, 3 career at a glance
    // Pages: each chapter's divider, then its projects in order
    for (const c of chs) { c.page = ++page; c.projects.forEach(p => { p.page = ++page; }); c.last = page; }
    const total = page + 1;                          // the end slide
    // Contents groups and rail tabs use the short company name
    const groups = chs.map(c => ({ no: c.no, name: c.role.short || c.role.org, page: c.page, last: c.last,
      items: c.projects.map(p => ({ title: p.title, tagline: p.tagline || "", page: p.page })) }));
    const R = groups.length ? ST.rails(total, groups, lang) : null;   // the rail's tabs and markers (none without chapters)
    const rail = (n, dark) => (R ? ST.railHtml(R, n, dark, lang) : "");   // the rail of one slide

    // Contents
    deck.add({ part: W.overview, rail: rail(2) },
      eyebrow(h.sec(L.contents, "OVERVIEW"), "OVERVIEW"), S.contents ? lede(S.contents) : "",
      ST.contentsBody(groups, lang, total));

    // Career at a glance: the timeline, the hierarchy layers and up to two selected project cards
    const layerRows = (S.layers || []).filter(x => Array.isArray(x) && x[0]);   // the hierarchy rows [layer, skills, where]
    const lsvg = layerRows.length ? (() => {         // the layers drawn with the deck's boxes: a dark name cell, a band with two lines
      const { C, D, Svg } = require("./portfolio/draw");
      const w = 620, rh = 50, gap = 8, ht = layerRows.length * (rh + gap) - gap, s = new Svg(w, ht);   // canvas for the left column
      layerRows.forEach(([name, tech, where], i) => {
        // Lighter at the top, navy at the bottom, as on the author's career slide
        const y = i * (rh + gap), shade = [C.n3, C.n2, C.n2, C.navy, C.navy, C.navy][Math.min(5, Math.round(i * 5 / Math.max(1, layerRows.length - 1)))];
        s.add(D.box(0, y, 200, rh, { fill: shade, stroke: shade, title: CH.fit(name, 13, true, 180, CUT, "layer name"), color: C.white, align: "left", size: 13 }));
        s.add(D.box(208, y, w - 208, rh, { fill: C.band, stroke: C.band, title: CH.fit(tech || "", 12, true, w - 230, CUT, "layer skills"),
          sub: where ? CH.fit(where, 10.5, false, w - 230, CUT, "layer where") : undefined, align: "left", size: 12, subSize: 10.5 }));
      });
      return s.toString();                           // SVG for the figure frame
    })() : "";
    const tlg = figFile("timeline_deck");            // the flat deck timeline drawn by generic_figs.py
    deck.add({ part: W.overview, rail: rail(3) },
      eyebrow(h.sec(L.ov, "OVERVIEW"), "OVERVIEW"), S.glance ? lede(S.glance) : "",
      tlg ? `<figure class="fig natural" style="flex:none"><div class="frame bare"><img src="file://${tlg}" alt="" style="width:100%"></div></figure>` : (tlSvg ? h.fig(tlSvg, { bare: true, natural: true, style: "flex:none" }) : ""),
      h.grid("split-55", "",
        lsvg ? h.fig(lsvg, { bare: true, cap: lang === "en" ? "**Layers** with the projects behind each" : "**계층** 계층마다 그 일을 한 자리" }) : "<div></div>",
        `<div class="stack">${(S.highlights || []).slice(0, 2).map(c => h.hcard(c)).join("")}</div>`));

    // Chapters and their project slides
    chs.forEach(c => {
      const r = c.role;                              // the chapter's company
      const tl = figFile(`timeline_ch_${r.logoId}`); // its timeline variant with this company dark
      deck.add({ kind: "chapter", cls: "chapter", part: c.no + " " + (r.short || r.org), company: r.org, rail: rail(c.page, true), footnote: `${c.no}  ${r.short || r.org}` },
        // The Korean divider titles the chapter with the full name ('알파페이(Alpha Pay)'), which makes the English line redundant (the author's);
        // the English divider uses the short name
        // roles[].chapterName overrides it when the full name is too long for the panel (a university, say)
        ST.chapterSlide({ no: c.no, name: r.chapterName || (lang === "ko" ? r.org : r.short || r.org), enName: lang === "ko" ? (r.enName || "") : "", logo: tile(r.logoId), title: lang === "en" ? r.titleLong || r.title : r.title || r.titleLong,   // Korean dividers show the Korean role (the author's)
          period: r.period, place: r.place, clients: r.clients || "", lead: r.lead || "", stack: r.stack || [], timeline: tl,
          projects: c.projects.map(p => ({ title: p.title, tagline: p.tagline || "", role: p.role || "", context: p.context || "", period: p.period || "", page: p.page })) }, lang));
      c.projects.forEach((p, i) => {
        const figs = [].concat(p.figure ? [p.figure] : [], p.figures || []).filter(f => f && FIG[f.type]);   // known figure types only
        const where = `project '${p.title}' figure`;   // names the project in figure data errors
        const cards = (p.cards || []).map(([t, b]) => h.card(t, b));   // the right-hand finding cards
        let body;                                      // the slide body by what the project has:
        // a figure and cards: the figure left, a second figure and the cards stacked right (the author's project slide)
        if (figs.length && cards.length) body = h.grid("split-64", "", figureHtml(figs[0], where),
          `<div class="stack">${figs[1] ? figureHtml(figs[1], where, { natural: true }, [470, cards.length > 2 ? 190 : 240]) : ""}${cards.join("")}</div>`);
        // a figure only: what I did on the left, the figure on the right; cards only: a grid; neither: the points
        else if (figs.length) body = h.grid("split-46", "", h.card(L.did, p.points && p.points.length ? p.points : [p.summary || ""]), figureHtml(figs[0], where));
        else if (cards.length) body = h.grid(cards.length === 3 ? "cols-3" : "cols-2", "align-content:start", ...cards);   // cards keep their own height
        else body = h.grid("cols-2", "", h.card(L.did, p.points && p.points.length ? p.points : [p.summary || ""]));
        const sec = h.sec(p.title + (p.tagline ? "  " + p.tagline : ""), "PROJECT");   // title with the tagline in grey
        // The title plate shows the client's logo, else the company's (an in-house project)
        const logos = [p.logo && p.logo.file ? p.logo.file : null, p.logoId ? tile(p.logoId) : null, tile(r.logoId)].filter(Boolean).slice(0, 1);
        deck.add({ company: r.org, part: c.no + " " + (r.short || r.org), rail: rail(p.page), footnote: `${c.no}  ${r.short || r.org}` },
          ST.projectHeader(sec, { lang, no: c.no, chapterName: r.short || r.org, index: i + 1, total: c.projects.length, period: p.period,
            role: p.role, context: p.context, stack: p.stack, chips: p.chips, logos }),
          (p.lede || p.summary) ? lede(p.lede || p.summary) : "", body);
      });
    });
  }

  // End slide: name and contacts
  deck.add({ kind: "end", cls: "eod" },
    `<div class="end"><div class="top"><span>${L.end}</span><span class="r">PORTFOLIO</span></div>` +
    `<div class="mid"><h1>${esc(N1)}${N2 ? `<small>${esc(N2)}</small>` : ""}</h1><div class="tag">${esc(P.tagline || "")}</div>` +
    (S.deckHeadline || S.headline ? `<div class="lead">${h.rich(String(S.deckHeadline || S.headline).replace(/\n/g, " "))}</div>` : "") + `</div>` +
    `<div class="bot">${contacts.map(([k, v, l]) => `<div class="cc" style="grid-template-columns:auto 1fr"><b>${esc(k)}</b>${l ? `<a href="${esc(l)}">${esc(v)}</a>` : `<span class="v">${esc(v)}</span>`}</div>`).join("")}</div></div>`);

  const n = deck.render(path.join(__dirname, "..", "output", out + "_deck.html"));
  fs.writeFileSync(path.join(__dirname, "..", "output", out + "_deck.cut.json"), JSON.stringify(CUT, null, 1));
  console.log("slides", n);
  return n;
}

module.exports = { build, timeline, flow, compare, layers, FIG };
if (require.main === module) {
  const [prof, cfgPath] = process.argv.slice(2);
  if (!prof) { console.error("usage: node src/generic_deck.js <profile.json> [job.json]"); process.exit(1); }
  build(prof, cfgPath ? JSON.parse(fs.readFileSync(cfgPath, "utf-8")) : {});
}
