// Offerowl's panel, the Insights view: the person's whole search on one screen. Where the applications stand (a funnel,
// the weeks they moved in, how ready each open one is), what the evidence holds (the career's spans, facts by kind and
// by company), and where the postings ask for more than the evidence shows (every requirement line of every posting,
// sorted into areas: met, in part, not met). The numbers come from GET /api/v1/insights, the same for a program.
// Every figure keeps its words beside it (a legend with counts, a label on the mark) and answers a hover with the
// exact numbers; colour carries one meaning each: a stage's colour, or how well a requirement is met.
"use strict";                                                                       // catches undeclared names and silent writes early

const SVGN = "http://www.w3.org/2000/svg";                                          // the figures are SVG
function sv(tag, attrs, ...kids) {                                                  // an SVG element with attributes and children
  const el = document.createElementNS(SVGN, tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v !== null && v !== undefined && v !== false) el.setAttribute(k, String(v));
  for (const kid of kids.flat(3)) if (kid !== null && kid !== undefined && kid !== false) el.append(typeof kid === "string" ? document.createTextNode(kid) : kid);
  return el;
}
const MET = { strong: "var(--met-strong)", weak: "var(--met-weak)", none: "var(--met-none)" };   // met, in part, not met: two poles and a neutral middle
const MET_WORD = { strong: "Met", weak: "In part", none: "Not met" };
const MET_SOLO = { strong: "var(--met-strong)", weak: "var(--ink-3)", none: "var(--met-none)" };   // a bar standing alone: "in part" darker than in a stack, so it still reads              // their words, in every legend
const metTone = (v) => v === null || v === undefined ? "none" : v >= 60 ? "strong" : v >= 35 ? "weak" : "none";   // a share met, read as the three (the fit's own thresholds)
const RESULT_COLOR = { offer: "var(--met-strong)", rejected: "var(--met-none)", closed: "var(--ink-3)", none: "var(--line-2, var(--line))" };   // how the ended ones ended
const RESULT_WORD = { offer: "Offer", rejected: "Rejected", closed: "Closed", none: "No result written" };

function insightsDoc() {                                                            // the numbers, fetched again only when what they count changed
  const key = "insights|" + JSON.stringify([(S.facts || {}).rev, (S.facts || {}).counts, (S.jobs || []).map((j) => [j.id, j.stage, j.result, j.dates, j.next, j.kit, (j.fit || {}).score, (j.questions || []).length])]);
  if (!UI.docs[key]) {                                                              // new numbers to fetch: the old ones go, and stay drawn until the new arrive
    for (const k of Object.keys(UI.docs)) if (k.startsWith("insights|") && k !== key && k !== UI.insKey) delete UI.docs[k];
    getDoc(key, "/api/v1/insights");
  }
  if (UI.docs[key] && !UI.docs[key].error) UI.insKey = key;                         // the newest that came
  return UI.docs[key] || (UI.insKey && UI.docs[UI.insKey]) || null;                 // the last numbers while new ones load
}

function insLayout() {                                                              // the grid at this width: its columns, a figure's span, the wide one's span
  const w = innerWidth;                                                             // skin.css switches the grid's columns at the same widths
  if (w <= 720) return { cols: 1, tile: 1, wide: 1 };                               // a phone: one under another
  if (w <= 1180) return { cols: 6, tile: 3, wide: 6 };                              // two to a row
  if (w >= 1800) return { cols: 12, tile: 3, wide: 6 };                             // a wide screen: four to a row, all of it on one screen
  return { cols: 12, tile: 4, wide: 12 };                                           // three to a row
}
function tileW(host, wide) {                                                        // the drawing width of a figure in a tile, or in the wide tile
  const cs = getComputedStyle(host);                                                // the canvas's own padding
  const inner = (host.clientWidth || 1200) - parseFloat(cs.paddingLeft || 0) - parseFloat(cs.paddingRight || 0);
  const L = insLayout(), gap = L.cols === 1 ? 8 : 10, pad = 28;                     // as skin.css lays them out: the gap and a tile's padding on both sides
  const s = wide ? L.wide : L.tile;                                                 // its span
  return Math.max(240, Math.floor((inner - gap * (L.cols - 1)) * s / L.cols + gap * (s - 1) - pad));   // its columns, the gaps it spans, less its padding
}

function tile(name, ic, title, sub, ...body) {                                     // one panel of the view: its mark, its name, a line under it, its figure
  const id = "ins-" + name;                                                         // for the heading's name
  return h("section", { class: "ins-tile " + id, "aria-labelledby": id + "-h" },
    h("header", { class: "ins-head" }, h("span", { class: "ins-ic", "aria-hidden": "true" }, icon(ic)), h("h3", { id: id + "-h", text: t(title) }),
      sub ? h("span", { class: "ins-sub", text: sub }) : null),
    body);
}
function legend(parts) {                                                            // a row of keys: a mark of the colour, its words, its number
  return h("div", { class: "ins-legend", "aria-hidden": "true" }, parts.map((p) =>
    h("span", { class: "ins-key" + (p.ring ? " ring" : "") }, h("i", { style: `--c:${p.color}` }), h("span", { text: p.words }), p.n !== undefined ? h("b", { text: String(p.n) }) : null)));
}
const pct = (n, d) => d ? Math.round(100 * n / d) : 0;                              // a share in whole percent
let measurer = null;                                                                // one canvas to measure words with, made once
function textW(text, px) {                                                          // the width of a line of words in the page's font, at a size
  if (!measurer) measurer = document.createElement("canvas").getContext("2d");
  measurer.font = `${px}px ${getComputedStyle(document.body).fontFamily}`;
  return Math.ceil(measurer.measureText(String(text)).width);
}
const ym = (s) => { const [y, m] = String(s).split("-").map(Number); return y + (m - 1) / 12; };   // "2024-02" as a year with its fraction

// ---------------------------------------------------------------- the numbers at the top

function kpiRow(d) {
  const k = d.kpi || {};
  const years = Math.floor((k.career_months || 0) / 12), rest = (k.career_months || 0) % 12;   // as a resume writes a career: years and months
  const st = d.stages || {}, f = d.funnel || {}, lanes = ((d.evidence || {}).lanes || []).filter((l) => l.kind === "role");
  const mini = (parts) => h("span", { class: "ins-mini", "aria-hidden": "true" }, parts.filter((p) => p.n > 0).map((p) => h("i", { style: `flex-grow:${p.n};--c:${p.c}` })));   // a thin bar under a number: what it is made of
  const minis = [                                                                   // one per number, in the tiles' order
    mini(["preparing", "submitted", "interview", "result"].map((s) => ({ n: st[s] || 0, c: `var(--stage-${s})` }))),   // the applications by stage
    mini([{ n: f.interview || 0, c: "var(--stage-interview)" }, { n: Math.max(0, (f.submitted || 0) - (f.interview || 0)), c: "var(--line-2)" }]),   // the share that reached an interview
    k.fit_avg === null || k.fit_avg === undefined ? null : h("span", { class: "ins-mini scale", "aria-hidden": "true" },   // the average on a scale of 100, the best marked
      h("i", { style: `width:${k.fit_avg}%;--c:var(--ink-2)` }), k.fit_best ? h("b", { style: `left:${k.fit_best.score}%` }) : null),
    mini([{ n: k.projects || 0, c: "var(--blue-bar)" }, { n: Math.max(0, (k.facts || 0) - (k.projects || 0)), c: "var(--line-2)" }]),   // projects among the facts
    mini(lanes.map((l) => ({ n: l.months, c: "var(--ink-3)" }))),                  // each company's months, in order
    null,
  ];
  const tiles = [
    ["case", t("Applications"), String(k.applications || 0), t("{n} still open", { n: k.open || 0 })],
    ["chat", t("Reached interview"), k.interview_rate === null || k.interview_rate === undefined ? "–" : k.interview_rate + "%",
      t("{i} of {s} submitted", { i: (d.funnel || {}).interview || 0, s: (d.funnel || {}).submitted || 0 })],
    ["check", t("Average fit"), k.fit_avg === null || k.fit_avg === undefined ? "–" : String(k.fit_avg), k.fit_best ? t("Best: {c} {n}", { c: k.fit_best.company, n: k.fit_best.score }) : t("No posting rated yet")],
    ["list", t("Facts kept"), String(k.facts || 0), t("{n} projects", { n: k.projects || 0 })],
    ["person", t("Career length"), years || rest ? t("{y}y {m}m", { y: years, m: rest }) : "–", t("{n} companies", { n: k.companies || 0 })],
    ["clock", t("Submission to interview"), k.wait_days === null || k.wait_days === undefined ? "–" : t("{n} days", { n: k.wait_days }), t("the middle of every wait")],
  ];
  return h("div", { class: "ins-kpis" }, tiles.map(([ic, w, n, sub], i) =>
    h("div", { class: "ins-kpi" }, h("span", { class: "ins-ic", "aria-hidden": "true" }, icon(ic)),
      h("div", { class: "ins-kpi-t" }, h("span", { class: "ins-kpi-w", text: w }), h("b", { class: "ins-kpi-n", text: n }), h("span", { class: "ins-kpi-s", text: sub }), minis[i]))));
}

// ---------------------------------------------------------------- the persona: who the evidence says the person is

function personaTile(d) {
  const p = d.persona || {};
  const rated = (d.areas || []).filter((a) => a.demand >= 2 && a.met !== null);    // areas asked for often enough to judge
  const strong = [...rated].sort((a, b) => b.met - a.met || b.demand - a.demand).slice(0, 3);   // met best
  const weak = [...rated].sort((a, b) => a.met - b.met || b.demand - a.demand).filter((a) => !strong.includes(a)).slice(0, 3);   // met least
  const row = (a) => h("li", { "data-tip": t("{area}: {s} met, {w} in part, {n} not met, of {d} lines in {p} postings", { area: t(a.area), s: a.strong, w: a.weak, n: a.none, d: a.demand, p: a.postings }), tabindex: "0" },
    h("span", { class: "pa-name", text: t(a.area) }), h("span", { class: "pa-bar", "aria-hidden": "true" }, h("i", { style: `width:${a.met}%;--c:${MET_SOLO[metTone(a.met)]}` })),
    h("b", { text: a.met + "%" }));
  return h("section", { class: "ins-tile ins-persona", "aria-labelledby": "ins-persona-h" },
    h("div", { class: "pa-id" },
      h("header", { class: "ins-head" }, h("span", { class: "ins-ic", "aria-hidden": "true" }, icon("person")), h("h3", { id: "ins-persona-h", text: t("Persona") })),
      h("div", { class: "pa-who" }, S.photo && S.photo.on && S.photo.at ? h("img", { class: "pa-photo", src: `/api/v1/photo?w=160&v=${S.photo.at}`, alt: "" }) : null,   // an ID card: the photo, the name, the line under it
        h("div", {}, p.name ? h("b", { text: p.name }) : null, p.tagline ? h("span", { text: p.tagline }) : null)),
      p.headline ? h("p", { class: "pa-head", text: p.headline }) : null,
      (p.competencies || []).length ? h("ul", { class: "pa-chips", "aria-label": t("Competencies") }, p.competencies.slice(0, 6).map((c) => h("li", { text: c }))) : null),
    (p.cards || []).length ? h("dl", { class: "pa-cards" }, p.cards.map((c) => h("div", { class: "pa-card" }, h("dt", { text: c.title }), h("dd", { text: c.text })))) : null,
    h("div", { class: "pa-sw" }, rated.length ? [
      h("div", {}, h("h4", {}, icon("check"), t("Strongest areas")), h("ol", { class: "pa-list" }, strong.map(row))),
      h("div", {}, h("h4", {}, icon("refresh"), t("Areas to build")), h("ol", { class: "pa-list" }, weak.map(row)))]
      : h("p", { class: "ins-none", text: t("Add a posting to see where you are strong.") })));
}

// ---------------------------------------------------------------- the funnel: how far the applications got

function funnelTile(d) {
  const f = d.funnel || {}, r = d.results || {};
  const steps = [["added", "On the board", "var(--stage-preparing)"], ["submitted", "Submitted", "var(--stage-submitted)"], ["interview", "Interview", "var(--stage-interview)"], ["offer", "Offer", "var(--met-strong)"]];
  const top = f.added || 0;                                                         // the first step's width
  const ended = Object.values(r).reduce((s, n) => s + n, 0);                       // the ended ones
  return tile("funnel", "columns", "Progress funnel", tn(top, "{n} application", "{n} applications"),
    h("ol", { class: "fn-steps" }, steps.map(([k, w, c], i) => {
      const n = f[k] || 0, prev = i ? f[steps[i - 1][0]] || 0 : 0;                  // this step, and the one before it
      return h("li", { class: "fn-step", "data-tip": i ? t("{w}: {n}, {p}% of the step before", { w: t(w), n, p: pct(n, prev) }) : t("{w}: {n}", { w: t(w), n }), tabindex: "0" },
        h("span", { class: "fn-w", text: t(w) }),
        h("span", { class: "fn-track", "aria-hidden": "true" }, h("i", { class: "fn-bar", style: `width:${top ? Math.max(n ? 2 : 0, 100 * n / top) : 0}%;--c:${c}` })),
        h("b", { class: "fn-n", text: String(n) }), h("span", { class: "fn-p", text: i ? pct(n, prev) + "%" : "" }));
    })),
    h("div", { class: "fn-ends" }, h("h4", { text: t("Where the cards stand now") }), stageBar(S.jobs || [], { compact: true, id: "ins-stages" })),
    h("div", { class: "fn-ends" }, h("h4", { text: t("How the ended ones ended") }),
      segBar(["rejected", "closed", "none", "offer"].map((k) => ({ n: r[k] || 0, words: t(RESULT_WORD[k]), color: RESULT_COLOR[k] })), { label: t("How the ended ones ended"), id: "ends", total: ended || 0, compact: true })));
}

// ---------------------------------------------------------------- the weeks: what moved, week by week

function weeksTile(d, host) {
  const W = tileW(host), H = 196, padL = 22, padB = 18, padT = 6;               // the drawing's size and its margins for the axis words
  const weeks = d.weeks || [];
  const max = Math.max(1, ...weeks.map((w) => w.submitted + w.interview));          // the tallest column
  const step = max <= 4 ? 1 : max <= 10 ? 2 : 5;                                    // the grid's lines: whole counts
  const top = Math.ceil(max / step) * step;                                         // the axis's top
  const y = (n) => padT + (H - padT - padB) * (1 - n / top);                        // a count's height
  const cw = (W - padL) / Math.max(1, weeks.length);                                // one week's width
  const bw = Math.max(6, Math.min(22, cw - 8));                                     // a column: thin, with air between
  const svg = sv("svg", { class: "ins-svg", width: W, height: H, viewBox: `0 0 ${W} ${H}`, style: `width:${W}px`, "data-w": W, role: "img", "aria-label": t("Moves by week") });
  for (let g = 0; g <= top; g += step) svg.append(sv("line", { class: "grid", x1: padL, x2: W, y1: y(g), y2: y(g) }), sv("text", { class: "ax", x: padL - 6, y: y(g) + 3, "text-anchor": "end" }, String(g)));
  weeks.forEach((w, i) => {
    const x = padL + i * cw + (cw - bw) / 2;                                        // the column's left edge
    const g = sv("g", { class: "col", tabindex: "0", "data-tip": t("Week of {d}: {s} submitted, {i} interviews, {r} results", { d: shortDay(w.week), s: w.submitted, i: w.interview, r: w.result }) });
    let base = 0;                                                                   // stacked from the axis up
    for (const [k, c] of [["submitted", "var(--ev-submitted)"], ["interview", "var(--ev-interview)"]]) {
      const n = w[k] || 0;
      if (!n) continue;
      const y1 = y(base + n), y0 = y(base);                                        // its top and bottom
      g.append(sv("rect", { class: "mk", x, y: y1, width: bw, height: Math.max(1, y0 - y1 - (base ? 2 : 0)), style: `fill:${c}` }));   // a 2px gap between the parts
      base += n;
    }
    g.append(sv("rect", { class: "hit", x: padL + i * cw, y: padT, width: cw, height: H - padT - padB }));   // the hover's target: the whole week
    if ((weeks.length - 1 - i) % 2 === 0) g.append(sv("text", { class: "ax", x: x + bw / 2, y: H - 4, "text-anchor": "middle" }, shortDay(w.week)));
    svg.append(g);
  });
  const sums = weeks.reduce((s, w) => ({ s: s.s + w.submitted, i: s.i + w.interview }), { s: 0, i: 0 });
  return tile("weeks", "clock", "Moves by week", t("The last {n} weeks", { n: weeks.length }),
    legend([{ words: t("Submitted"), color: "var(--ev-submitted)", n: sums.s }, { words: t("Interview"), color: "var(--ev-interview)", n: sums.i }]), svg);
}

// ---------------------------------------------------------------- the map: how often an area is asked for, and how well it is met

function mapTile(d, host) {
  const areas = (d.areas || []).filter((a) => a.demand > 0);                        // the areas a posting asks for
  const W = tileW(host), H = 206, pl = 30, pr = 10, pt = 10, pb = 22;            // its size and the axes' room
  const maxD = Math.max(4, ...areas.map((a) => a.demand));                          // the widest demand
  const x = (v) => pl + (W - pl - pr) * v / maxD, y = (v) => pt + (H - pt - pb) * (1 - v / 100);   // demand across, the share met up
  const sorted = areas.map((a) => a.demand).sort((a, b) => a - b);
  const midD = sorted.length ? sorted[Math.floor(sorted.length / 2)] : 0;           // the middle demand: left of it asked less often
  const svg = sv("svg", { class: "ins-svg", width: W, height: H, viewBox: `0 0 ${W} ${H}`, style: `width:${W}px`, "data-w": W, role: "img", "aria-label": t("Strengths and gaps map") });
  for (const v of [0, 50, 100]) svg.append(sv("line", { class: "grid", x1: pl, x2: W - pr, y1: y(v), y2: y(v) }), sv("text", { class: "ax", x: pl - 6, y: y(v) + 3, "text-anchor": "end" }, v + "%"));
  svg.append(sv("line", { class: "mid", x1: x(midD), x2: x(midD), y1: pt, y2: H - pb }), sv("line", { class: "mid", x1: pl, x2: W - pr, y1: y(50), y2: y(50) }));
  const placed = areas.map((a) => ({ x: x(a.demand) - 7, y: y(a.met) - 7, w: 14, h: 14 }));   // every dot's box first: no label goes over a dot
  const dots = placed.slice();                                                      // the dots alone, before any words
  const words = (cx, cy, anchor, text, cls, step = 0) => {                         // a quiet line of words, its box kept so no label covers it
    const w = textW(text, 10.5);
    for (const dy of step ? [0, step, 2 * step] : [0]) {                            // a corner's name moves off a dot that sits there, or is left out
      const box = { x: anchor === "end" ? cx - w : cx, y: cy + dy - 10, w, h: 13 };
      if (step && dots.some((p) => box.x < p.x + p.w && box.x + box.w > p.x && box.y < p.y + p.h && box.y + box.h > p.y)) continue;
      placed.push(box);
      return sv("text", { class: cls, x: cx, y: cy + dy, "text-anchor": anchor }, text);
    }
    return null;
  };
  svg.append(...[words(W - pr - 2, pt + 10, "end", t("Strong where asked"), "qd", 14), words(W - pr - 2, H - pb - 6, "end", t("Build these first"), "qd", -14),
    words(pl + 4, pt + 10, "start", t("Strong, asked less"), "qd", 14), words(pl + 4, H - pb - 6, "start", t("Later"), "qd", -14),
    words(W - pr, H - 4, "end", t("lines asked for →"), "ax")].filter(Boolean));
  const free = (b) => !placed.some((p) => b.x < p.x + p.w && b.x + b.w > p.x && b.y < p.y + p.h && b.y + b.h > p.y);
  [...areas].sort((a, b) => b.demand - a.demand).forEach((a) => {                   // the most asked first: they get their labels
    const cx = x(a.demand), cy = y(a.met), tone = metTone(a.met), name = t(a.area);
    const g = sv("g", { class: "dot", tabindex: "0", "data-tip": t("{area}: {m}% met over {d} lines in {p} postings; {e} facts back it", { area: name, m: a.met, d: a.demand, p: a.postings, e: a.evidence }) });
    g.append(sv("circle", { class: "hit", cx, cy, r: 11 }), sv("circle", { class: "mk" + (a.soft ? " ring" : ""), cx, cy, r: 5, style: `--c:${MET[tone]}` }));
    const w = textW(name, 11) + 4;                                                  // the label's width, as the font sets it
    for (const [lx, ly, anchor] of [[cx + 8, cy + 4, "start"], [cx - 8, cy + 4, "end"], [cx, cy - 10, "middle"], [cx, cy + 18, "middle"],   // right, left, above, below,
      [cx + 6, cy - 8, "start"], [cx - 6, cy - 8, "end"], [cx + 6, cy + 16, "start"], [cx - 6, cy + 16, "end"]]) {                       // then the four corners
      const bx = anchor === "start" ? lx : anchor === "end" ? lx - w : lx - w / 2;
      const box = { x: bx, y: ly - 11, w, h: 13 };
      if (box.x >= pl && box.x + box.w <= W - pr && box.y >= 0 && box.y + box.h <= H - pb + 4 && free(box)) { placed.push(box); g.append(sv("text", { class: "lb", x: lx, y: ly, "text-anchor": anchor }, name)); break; }
    }
    svg.append(g);
  });
  return tile("map", "map", "Strengths and gaps map", t("Each dot is an area of the postings"),
    legend([{ words: t(MET_WORD.strong), color: MET.strong }, { words: t(MET_WORD.weak), color: MET.weak }, { words: t(MET_WORD.none), color: MET.none }, { words: t("Any trade"), color: "var(--ink-3)", ring: true }]),
    areas.length ? svg : h("p", { class: "ins-none", text: t("Add a posting to see where you are strong.") }));
}

// ---------------------------------------------------------------- the areas: every requirement line, by area

function areasTile(d) {
  const areas = (d.areas || []).filter((a) => a.demand > 0).sort((a, b) => b.demand - a.demand);   // the most asked first
  const max = Math.max(1, ...areas.map((a) => a.demand));                           // the longest bar
  const shown = areas.slice(0, insLayout().tile === 3 ? 10 : 15), more = areas.length - shown.length;   // as many as its row has room for
  const tot = areas.reduce((s, a) => ({ s: s.s + a.strong, w: s.w + a.weak, n: s.n + a.none }), { s: 0, w: 0, n: 0 });
  const u = d.unsorted || {};
  return tile("areas", "list", "What postings ask, by area", tn((d.fits || []).length, "{n} lines in {p} posting", "{n} lines in {p} postings", { n: tot.s + tot.w + tot.n, p: (d.fits || []).length }),
    legend([{ words: t(MET_WORD.strong), color: MET.strong, n: tot.s }, { words: t(MET_WORD.weak), color: MET.weak, n: tot.w }, { words: t(MET_WORD.none), color: MET.none, n: tot.n }]),
    h("ul", { class: "ar-rows" }, shown.map((a) => h("li", { class: "ar-row", tabindex: "0",
      "data-tip": t("{area}: {s} met, {w} in part, {n} not met, of {d} lines in {p} postings; {e} facts back it", { area: t(a.area), s: a.strong, w: a.weak, n: a.none, d: a.demand, p: a.postings, e: a.evidence }) },
      h("span", { class: "ar-name", text: t(a.area) }),
      h("span", { class: "ar-track", "aria-hidden": "true" }, h("span", { class: "ar-bar", style: `width:${100 * a.demand / max}%` },
        ["strong", "weak", "none"].map((k) => a[k] ? h("i", { style: `flex-grow:${a[k]};--c:${MET[k]}` }) : null))),
      h("b", { class: "ar-n", text: String(a.demand) }), h("span", { class: "ar-ev", text: t("{n} facts", { n: a.evidence }) })))),
    h("p", { class: "ins-foot", text: [more > 0 ? t("{n} more areas", { n: more }) : "", (u.other || 0) ? t("{n} lines of no area", { n: u.other }) : "", (u.process || 0) ? t("{n} lines about the hiring itself, left out", { n: u.process }) : ""].filter(Boolean).join(" · ") }));
}

// ---------------------------------------------------------------- the fits and the lines to work on

function gapsTile(d, host) {
  const fits = d.fits || [];
  const stacks = {};                                                               // dots at about one score stack upward: the strip grows to hold them
  for (const f of fits) { const k = Math.round(f.score / 3); stacks[k] = (stacks[k] || 0) + 1; }
  const extra = Math.max(0, Math.max(0, ...Object.values(stacks)) - 1) * 9;        // the room the tallest stack needs above the axis
  const W = tileW(host), H = 44 + extra, pl = 6, pr = 6;                           // a strip of the postings' scores
  const x = (v) => pl + (W - pl - pr) * v / 100;
  const svg = sv("svg", { class: "ins-svg strip", width: W, height: H, viewBox: `0 0 ${W} ${H}`, style: `width:${W}px`, "data-w": W, role: "img", "aria-label": t("Fit per posting") });
  const ay = 22 + extra;                                                            // the axis, under the room the dots need
  svg.append(sv("line", { class: "axis", x1: pl, x2: W - pr, y1: ay, y2: ay }));
  for (const v of [0, 25, 50, 75, 100]) svg.append(sv("line", { class: "tick", x1: x(v), x2: x(v), y1: ay - 4, y2: ay + 4 }), sv("text", { class: "ax", x: x(v), y: ay + 18, "text-anchor": v === 0 ? "start" : v === 100 ? "end" : "middle" }, String(v)));
  const seen = {};                                                                  // dots at one score stack upward a little
  for (const f of fits) {
    const k = Math.round(f.score / 3), lift = (seen[k] = (seen[k] || 0) + 1) - 1;  // near the same score: lifted, not hidden
    svg.append(sv("g", { class: "dot", tabindex: "0", "data-tip": t("{c}: fit {n}, {s} met, {w} in part, {m} not met", { c: f.company, n: f.score, s: f.counts.strong, w: f.counts.weak, m: f.counts.none }) },
      sv("circle", { class: "hit", cx: x(f.score), cy: ay - lift * 9, r: 9 }), sv("circle", { class: "mk", cx: x(f.score), cy: ay - lift * 9, r: 5, style: `--c:var(--stage-${f.stage})` })));
  }
  const pick = (d.areas || []).filter((a) => a.none > 0 && !a.soft).sort((a, b) => b.none - a.none || b.demand - a.demand).slice(0, 3);   // the craft's areas most often not met
  const soft = (d.areas || []).filter((a) => a.none > 0 && a.soft).sort((a, b) => b.none - a.none)[0];   // and the general one most often not met
  const lines = [...pick, soft].filter(Boolean).flatMap((a) => (a.unmet || []).filter((l) => l.rating === "none").slice(0, a === soft ? 1 : 2).map((l) => ({ ...l, area: a.area })));
  return tile("gaps", "refresh", "Requirements to work on", t("Not met, in the areas asked most"),
    h("h4", { class: "ins-h4", text: t("Fit per posting") }), svg,
    lines.length ? h("ul", { class: "gp-rows" }, lines.slice(0, 6).map((l) => h("li", { class: "gp-row" },
      mono(l.company, "sm", ((S.jobs || []).find((j) => j.id === l.job) || {}).stage), h("div", { class: "gp-t" }, h("span", { class: "gp-area", text: t(l.area) + " · " + l.company }), h("span", { class: "gp-text", text: l.text, title: l.text })))))
      : h("p", { class: "ins-none", text: t("Nothing unmet yet.") }));
}

// ---------------------------------------------------------------- readiness: the open applications and their kits

function readyTile(d) {
  const all = d.ready || [], rows = all.slice(0, 5);                                // the nearest interviews first; the rest are on the board
  const goJob = (r, tab) => { S.job = r.job; UI.jobTab = tab; act("/api/v1/jobs/select", { job: r.job }); go("jobs"); };   // that application, on its tab
  return tile("ready", "mic", "Interview readiness", tn(all.length, "{n} open application", "{n} open applications"),
    rows.length ? h("ul", { class: "rd-list" }, rows.map((r) => {
      const c = r.coverage, sum = c ? c.strong + c.weak + c.none : 0;               // the kit's likely questions
      return h("li", { class: "rd-item", "data-stage": r.stage },
        mono(r.company, "sm", r.stage),
        h("button", { class: "rd-name", type: "button", onclick: () => goJob(r, "interview"), title: t("Open its interview tab") }, h("b", { text: r.company }), h("small", { text: t(STAGE[r.stage]) })),
        h("span", { class: "rd-fit", "data-tip": r.fit === null ? null : t("Fit {n} / 100", { n: r.fit }) }, r.fit === null ? h("small", { text: t("No posting") }) : [h("b", { text: String(r.fit) }), h("i", { class: "rd-fitbar", style: `--w:${r.fit}%;--c:${MET_SOLO[metTone(r.fit)]}`, "aria-hidden": "true" })]),
        h("span", { class: "rd-meta" },
          c ? h("span", { class: "rd-cov", tabindex: "0", "data-tip": t("Interview map: {s} met, {w} in part, {n} not met, {k} scripts", { s: c.strong, w: c.weak, n: c.none, k: r.scripts }) },
            h("span", { class: "rd-seg", "aria-hidden": "true" }, ["strong", "weak", "none"].map((k) => c[k] ? h("i", { style: `flex-grow:${c[k]};--c:${MET[k]}` }) : null)), h("small", { text: t("map {p}%", { p: pct(c.strong, sum) }) }))
            : h("button", { class: "btn small", type: "button", onclick: () => goJob(r, "interview"), text: t("Make the kit") }),
          r.questions ? h("small", { class: "rd-q", text: t("answers {a}/{n}", { a: r.answered, n: r.questions }) }) : null,
          r.next ? h("small", { class: "rd-next", text: r.next }) : r.interview ? h("small", { class: "rd-next", text: t("Interview {d}", { d: shortDay(r.interview) }) }) : null));
    })) : h("p", { class: "ins-none", text: t("No application is open.") }),
    all.length > rows.length ? h("button", { class: "btn small ghost ins-more", type: "button", onclick: () => { UI.jobsMode = "board"; go("jobs"); }, text: t("{n} more on the board", { n: all.length - rows.length }) }) : null);
}

// ---------------------------------------------------------------- the career and its evidence

function careerTile(d, host) {
  const ev = d.evidence || {}, lanes = ev.lanes || [];
  const W = tileW(host, true), rowH = insLayout().wide === 6 ? 22 : 16, pl = Math.min(150, Math.round(W * 0.27)), pr = 54, pt = 4;   // a lane per span; the names on the left, the counts on the right
  const H = pt + lanes.length * rowH + 18;
  const from = Math.floor(Math.min(...lanes.map((l) => ym(l.start)), 2020)), to = Math.ceil(Math.max(...lanes.map((l) => ym(l.end) + 1 / 12), from + 1));
  const x = (v) => pl + (W - pl - pr) * (v - from) / Math.max(1, to - from);
  const svg = sv("svg", { class: "ins-svg", width: W, height: H, viewBox: `0 0 ${W} ${H}`, style: `width:${W}px`, "data-w": W, role: "img", "aria-label": t("Career and evidence") });
  const every = to - from > 10 ? 2 : 1;                                             // a year's mark, every year or every other
  for (let yv = from; yv <= to; yv += every) svg.append(sv("line", { class: "grid v", x1: x(yv), x2: x(yv), y1: pt, y2: H - 16 }), sv("text", { class: "ax", x: x(yv), y: H - 4, "text-anchor": "middle" }, String(yv)));
  lanes.forEach((l, i) => {
    const y0 = pt + i * rowH, x0 = x(ym(l.start)), x1 = Math.max(x0 + 3, x(ym(l.end) + 1 / 12));   // the span, a month at least
    let name = l.org;                                                               // the lane's name, kept to its room (a phone's is narrow)
    while (name.length > 2 && textW(name, 11) > pl - 12) name = name.slice(0, -1);
    if (name !== l.org) name = name.slice(0, -1) + "…";
    const g = sv("g", { class: "lane " + l.kind, tabindex: "0", "data-tip": `${l.org} · ${l.title} · ${l.start.replace("-", ".")} ~ ${l.ongoing ? t("now") : l.end.replace("-", ".")} (${t("{n} months", { n: l.months })})` + (l.kind === "role" ? " · " + t("{n} facts", { n: l.facts }) : "") });
    g.append(sv("text", { class: "lb", x: pl - 8, y: y0 + 12, "text-anchor": "end" }, name),
      sv("rect", { class: "hit", x: 0, y: y0, width: W, height: rowH }),
      sv("rect", { class: "mk", x: x0, y: y0 + 4, width: x1 - x0, height: rowH - 8 }));
    if (l.kind === "role") g.append(sv("text", { class: "ct", x: x1 + 6, y: y0 + 12 }, t("{n} facts", { n: l.facts })));
    svg.append(g);
  });
  const kinds = Object.entries(ev.kinds || {}).filter(([k]) => k !== "skill" && k !== "other");   // what the facts are, the skill lists aside
  const top = kinds.slice(0, 3), restN = kinds.slice(3).reduce((s, [, n]) => s + n, 0) + ((ev.kinds || {}).other || 0);   // three kinds, then the rest together
  const KC = ["var(--blue-bar)", "var(--violet-bar)", "var(--ink-2)"];               // fixed order: the most common first
  return tile("career", "layers", "Career and evidence", t("{n} facts, {m} of them with no company", { n: (d.kpi || {}).facts || 0, m: ev.unattached || 0 }),
    segBar([...top.map(([k, n], i) => ({ n, words: t(KIND[k] || k), color: KC[i] })), ...(restN ? [{ n: restN, words: t("Other"), color: "var(--line-2)" }] : [])],
      { label: t("Facts by kind"), id: "kinds", compact: true }),
    lanes.length ? svg : h("p", { class: "ins-none", text: t("No role with a period yet.") }),
    legend([{ words: t("Employment"), color: "var(--ink-2)" }, { words: t("Education"), color: "var(--ink-3)", ring: true }]));
}

// ---------------------------------------------------------------- the view

function viewInsights(host) {
  const d = insightsDoc();                                                          // the numbers
  if (!d) return fill(host, h("div", { class: "ins loading", "aria-busy": "true" }, h("div", { class: "ins-kpis" }, [1, 2, 3, 4, 5, 6].map(() => h("div", { class: "ins-kpi ghost" }))),
    h("p", { class: "ins-none", text: t("Counting…") })));
  if (d.error) return fill(host, h("div", { class: "ins" }, h("p", { class: "ins-none", text: t("The numbers could not be read.") })));
  const out = h("div", { class: "ins" },
    personaTile(d),
    kpiRow(d),
    h("div", { class: "ins-grid" },
      funnelTile(d), weeksTile(d, host), mapTile(d, host),
      areasTile(d), gapsTile(d, host), readyTile(d),
      careerTile(d, host)));
  const L = insLayout();                                                            // the same spans the figures were drawn for
  if (L.cols > 1) for (const el of out.querySelectorAll(".ins-grid > .ins-tile")) el.style.gridColumn = "span " + (el.classList.contains("ins-career") ? L.wide : L.tile);
  for (const el of out.querySelectorAll(".ins-tile")) el.dataset.viz = (el.className.split(" ")[1] || "") + ":" + hashText(el.textContent);   // its name and numbers: motion.js plays it again only when they change
  fill(host, out);
  // drawn for the width the canvas had a moment ago (opening from Documents, whose inspector takes a side): when a
  // figure's box turns out wider or narrower once laid out, the view is drawn again for it, once
  requestAnimationFrame(() => {
    const off = [...out.querySelectorAll(".ins-svg[data-w]")].some((svg) => Math.abs(svg.parentElement.clientWidth - padOf(svg.parentElement) - Number(svg.dataset.w)) > 6);
    if (off && (UI.insRedrawn || 0) < 2) { UI.insRedrawn = (UI.insRedrawn || 0) + 1; host._key = null; render(); }
    else UI.insRedrawn = 0;
  });
}
function padOf(el) { const cs = getComputedStyle(el); return parseFloat(cs.paddingLeft || 0) + parseFloat(cs.paddingRight || 0); }   // a box's own padding, both sides
function hashText(s) { let x = 0; for (const ch of s) x = (x * 31 + ch.codePointAt(0)) >>> 0; return x.toString(36); }   // a short stamp of what a tile says

// the numbers are counted once in the background after the page starts, so the view opens with them: the first count
// reads every interview kit, which takes the server a few seconds
setTimeout(function warm() { if (typeof S !== "undefined" && S && S.jobs) insightsDoc(); else setTimeout(warm, 2000); }, 4000);

// ---------------------------------------------------------------- the hover: the exact numbers of a mark

(function () {
  let tip = null;                                                                   // the one tooltip of the page
  function show(el) {
    const words = el.getAttribute("data-tip");
    if (!words) return;
    if (!tip) { tip = document.createElement("div"); tip.className = "viz-tip"; tip.setAttribute("role", "tooltip"); document.body.append(tip); }
    tip.textContent = words;
    const r = el.getBoundingClientRect();                                           // above the mark, inside the window
    tip.style.left = "0px"; tip.style.top = "0px"; tip.hidden = false;
    const w = tip.offsetWidth, hh = tip.offsetHeight;
    tip.style.left = Math.round(Math.max(8, Math.min(innerWidth - w - 8, r.left + r.width / 2 - w / 2))) + "px";
    tip.style.top = Math.round(r.top - hh - 8 < 8 ? r.bottom + 8 : r.top - hh - 8) + "px";
  }
  function hide() { if (tip) tip.hidden = true; }
  document.addEventListener("mouseover", (e) => { const el = e.target.closest && e.target.closest("[data-tip]"); if (el) show(el); else hide(); });
  document.addEventListener("focusin", (e) => { const el = e.target.closest && e.target.closest("[data-tip]"); if (el) show(el); else hide(); });
  document.addEventListener("scroll", hide, true);                                  // the mark moved away from it
})();
