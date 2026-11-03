// Figure templates for the generic deck (phase 2, quality parity).
// The author's portfolio draws every figure by hand in code (about five thousand lines). These templates draw the most common
// shapes from data, with the same drawing parts (portfolio/draw.js: boxes, groups, connectors whose arrowheads snap to the box
// they point at, measured text), so the deck checks (overflow, overlap, arrows, small text, contrast) read them like the author's.
//   pipeline     steps left to right with arrows, optional group bands over them       { steps: [[title, sub]], groups: [[label, from, to]] }
//   beforeAfter  two panels, the old structure and the new one, an arrow between them   { before: { title, items }, after: { title, items } }
//   bars         one value per row as horizontal bars, highlighted rows in the accent   { unit, rows: [[label, value]], highlight: [label] }
//   matrix       rows against columns with marks (yes, partial, no) or short text        { cols: [...], rows: [[name, ...cells]] }
//   phases       named periods on a month axis (a project's stages)                       { rows: [[name, start, end]] }
//   cluster      groups of nodes as small squares with their counts                      { groups: [[name, count, note]] }
// Every template returns an SVG string sized for a figure frame (W x H) and records text it had to drop in the cut list.
const { C, D, P, Svg, tw } = require("./portfolio/draw");   // the author's drawing parts

// Fit text to a width by trimming words, so a label never runs out of its box (the cut is reported, not silent)
function fit(s, size, bold, width, cut, where) {
  let t = String(s || "");                                   // the label as given
  if (tw(t, size, bold) <= width) return t;                  // it fits
  const words = t.split(/\s+/);                              // drop words from the end until it fits
  while (words.length > 1 && tw(words.join(" ") + "…", size, bold) > width) words.pop();
  t = words.join(" ") + "…";
  cut.push(`${where}: '${s}' was shortened to fit its box`);
  return t;
}

// Wrap text into lines of a width (Hangul and Latin measured with the real font widths)
function wrap(s, size, width, bold) {
  const words = String(s || "").split(/\s+/).filter(Boolean), lines = [];   // words of the text
  let cur = "";
  for (const w of words) {                                   // greedy line filling
    const next = cur ? cur + " " + w : w;
    if (cur && tw(next, size, bold) > width) { lines.push(cur); cur = w; } else cur = next;
  }
  if (cur) lines.push(cur);
  return lines;
}

// Steps left to right. Up to five fit one row; more wrap to a second row that runs right to left under the first (a snake),
// so every arrow stays short and horizontal or vertical
function pipeline(fig, W, H, cut) {
  const steps = fig.steps.map(s => (Array.isArray(s) ? s : [s, ""]));   // [title, sub] pairs
  const perRow = steps.length > 5 ? Math.ceil(steps.length / 2) : steps.length;   // boxes per row
  const rows = Math.ceil(steps.length / perRow);             // one or two rows
  const groups = fig.groups || [];                           // [label, first index, last index] bands over steps
  const top = groups.length ? 34 : 6, gapX = 34, gapY = 46;  // room for group bands, gaps between boxes
  const bw = (W - gapX * (perRow - 1) - 12) / perRow;        // box width
  const bh = Math.min(96, (H - top - 10 - gapY * (rows - 1)) / rows);   // box height
  H = Math.min(H, top + rows * bh + gapY * (rows - 1) + 10);   // the canvas ends under the last row (a one-row flow left the frame empty)
  const svg = new Svg(W, H);                                 // the drawing with snapped arrows
  const pos = steps.map((_, i) => {                          // box positions, the second row reversed
    const r = Math.floor(i / perRow), k = i % perRow, col = r % 2 ? perRow - 1 - k : k;   // row, place in the row, column (reversed on row two)
    return { x: 6 + col * (bw + gapX), y: top + r * (bh + gapY) };   // the box's corner
  });
  groups.forEach(([label, a, b], gi) => {                    // a band over a run of steps in the first row
    const xa = pos[a].x - 4, xb = pos[Math.min(b, steps.length - 1)].x + bw + 4;   // the band spans its first to its last step
    svg.add(D.group(xa, 4, xb - xa, top + bh + 6 - 4, label, { fill: gi % 2 ? C.b5 : C.key }));
  });
  steps.forEach(([t, sub], i) => {                           // the step boxes; the last one is dark (the outcome)
    const last = i === steps.length - 1, p = pos[i];         // the outcome step and this box's place
    const size = 12.5, ssize = 10.5;                         // title and note sizes
    // A long title wraps to two lines before anything is trimmed (narrow boxes in a five-step row cut 'Software design')
    const tl = wrap(t, size, bw - 16, true), titles = tl.length > 2 ? [tl[0], fit(tl.slice(1).join(" "), size, true, bw - 16, cut, "pipeline step")] : tl.map(x => fit(x, size, true, bw - 16, cut, "pipeline step"));
    const room = Math.max(0, Math.floor((bh - 14 - titles.length * 15) / 14));   // note lines that fit under the title
    const all = sub ? wrap(sub, ssize, bw - 16) : [], lines = all.slice(0, room);   // the note's lines, as many as fit
    if (all.length > lines.length) cut.push(`pipeline step '${t}': part of its note did not fit`);
    svg.add(D.box(p.x, p.y, bw, bh, { fill: last ? C.navy : C.white, stroke: last ? C.navy : C.rule }));   // the box
    const block = titles.length * 15 + lines.length * 14, y0 = p.y + (bh - block) / 2 + 7;   // title lines and note as one centered block
    // Title lines, then the note lines, centered in the box
    titles.forEach((tt, k) => svg.add(P.text(p.x + bw / 2, y0 + k * 15, tt, { size, bold: true, fill: last ? C.white : C.navy, anchor: "middle", maxw: bw - 8 })));
    lines.forEach((ln, k) => svg.add(P.text(p.x + bw / 2, y0 + titles.length * 15 + 1 + k * 14, ln, { size: ssize, fill: last ? "#DCE6F3" : C.body, anchor: "middle", maxw: bw - 8 })));
    if (i + 1 < steps.length) {                              // arrow to the next step (horizontal in a row, down at the turn)
      const q = pos[i + 1];                                  // the next box
      if (q.y === p.y) {                                     // same row: a horizontal arrow, rightward on row one, leftward on row two
        const fwd = q.x > p.x;
        svg.add(D.conn(fwd ? [[p.x + bw, p.y + bh / 2], [q.x, q.y + bh / 2]] : [[p.x, p.y + bh / 2], [q.x + bw, q.y + bh / 2]]));
      } else svg.add(D.conn([[p.x + bw / 2, p.y + bh], [q.x + bw / 2, q.y]]));   // the turn: straight down
    }
  });
  return svg.toString();                                     // SVG text for the figure frame
}

// Two panels: before (grey, the old structure) and after (the new one), with one arrow between them
function beforeAfter(fig, W, H, cut) {
  const pw = (W - 70) / 2, ph = H - 8;                       // panel size, the gap holds the arrow
  const svg = new Svg(W, H);                                 // the drawing with snapped arrows
  const panel = (x, side, isAfter) => {                      // one side: a titled group with stacked item boxes
    const items = (side.items || []).map(it => (Array.isArray(it) ? it : [it, ""]));   // [title, sub] pairs
    svg.add(D.group(x, 4, pw, ph, side.title || (isAfter ? "After" : "Before"), { fill: isAfter ? C.b5 : C.key, color: isAfter ? C.b1 : C.grey }));
    const n = Math.max(1, items.length), gap = 10, ih = Math.min(64, (ph - 40 - gap * (n - 1)) / n);   // item boxes fill the panel
    const y0 = 4 + 30 + (ph - 36 - (ih * n + gap * (n - 1))) / 2;   // the stack centered under the panel title
    items.forEach(([t, sub], i) => {                         // one box per item
      const y = y0 + i * (ih + gap);                         // its top
      const title = fit(t, 12, true, pw - 36, cut, "before/after item");   // a title never runs out of its box
      const s = sub ? fit(sub, 10.5, false, pw - 36, cut, "before/after note") : "";   // the grey note line
      // White boxes inside the tinted group (the theme's contrast rule); the new side's boxes get the accent outline
      svg.add(D.box(x + 14, y, pw - 28, ih, { fill: C.white, stroke: isAfter ? C.b3 : C.rule, title, sub: s || undefined,
        color: isAfter ? C.navy : C.grey, size: 12, subSize: 10.5 }));
    });
  };
  panel(4, fig.before || {}, false);                         // the old structure on the left
  panel(W - pw - 4, fig.after || {}, true);                  // the new one on the right
  svg.add(D.conn([[4 + pw, 4 + ph / 2], [W - pw - 4, 4 + ph / 2]], { sw: 2 }));   // the change itself
  return svg.toString();
}

// Horizontal bars, one per row, value at the end; rows named in highlight are drawn in the accent color
function bars(fig, W, H, cut) {
  const rows = fig.rows, unit = fig.unit || "", hi = new Set(fig.highlight || []);   // rows, value unit, highlighted labels
  const max = Math.max(...rows.map(r => r[1])) || 1;         // the scale's top
  const lab = Math.min(W * 0.36, Math.max(...rows.map(r => tw(r[0], 12.5, true))) + 14);   // label column
  const vw = Math.max(...rows.map(r => tw(String(r[1]) + unit, 12, true))) + 12;   // room for the value text
  const barW = W - lab - vw - 8, rowH = Math.min(54, (H - 12) / rows.length), bh = Math.min(26, rowH * 0.56);   // bar room, row and bar height
  const svg = new Svg(W, H);                                 // the drawing
  svg.add(P.line(lab, 4, lab, H - 4, { stroke: C.rule }));  // the baseline
  rows.forEach(([name, v], i) => {
    const y = 6 + i * rowH + (rowH - bh) / 2, on = hi.has(name);   // bar top, centered in its row; highlighted or not
    const w = Math.max(2, barW * v / max);                   // bar length (a zero still shows a sliver)
    svg.add(P.text(lab - 10, y + bh / 2, fit(name, 12.5, true, lab - 14, cut, "bar label"), { size: 12.5, bold: true, fill: C.navy, anchor: "end", maxw: lab - 12 }));   // the label, right-aligned to the baseline
    svg.add(P.rect(lab, y, w, bh, { fill: on ? C.blue : C.n3, r: 3 }));   // the bar: accent when highlighted, slate otherwise
    svg.add(P.text(lab + w + 8, y + bh / 2, String(v) + unit, { size: 12, bold: on, fill: on ? C.b1 : C.grey }));   // the value after the bar
  });
  return svg.toString();
}

// Rows against columns. A cell is "yes", "partial", "no", "" or short text; marks get a legend so color is never the only sign
function matrix(fig, W, H, cut) {
  const cols = fig.cols, rows = fig.rows;                    // column heads and rows
  const nameW = Math.min(W * 0.34, Math.max(...rows.map(r => tw(r[0], 12, true))) + 20);   // the row-name column
  const cw = (W - nameW - 8) / cols.length, headH = 34, legendH = 22;   // column width, head row and legend heights
  const rh = Math.min(44, (H - headH - legendH - 8) / rows.length);   // row height fills the frame up to a cap
  const svg = new Svg(W, H);                                 // the drawing
  cols.forEach((c, j) => {                                   // column heads
    const x = nameW + j * cw;                                // the column's left edge
    svg.add(P.rect(x + 2, 2, cw - 4, headH - 6, { fill: C.navy, r: 4 }));   // a navy head cell
    svg.add(P.text(x + cw / 2, 2 + (headH - 6) / 2, fit(c, 11.5, true, cw - 12, cut, "matrix column"), { size: 11.5, bold: true, fill: C.white, anchor: "middle", maxw: cw - 8 }));   // its name in white
  });
  const mark = (x, y, v) => {                                // one cell mark
    if (v === "yes") return P.circle(x, y, 7, { fill: C.blue });   // a full dot
    // A half dot: a ring with its right half filled
    if (v === "partial") return P.circle(x, y, 7, { fill: C.white, stroke: C.blue, sw: 2 }) + `<path d="M${x} ${y - 7} A7 7 0 0 1 ${x} ${y + 7} Z" fill="${C.blue}"/>`;
    if (v === "no") return P.line(x - 6, y, x + 6, y, { stroke: C.faint, sw: 2 });   // a dash
    return "";                                                // an empty cell
  };
  rows.forEach((r, i) => {                                   // one row per entry
    const y = headH + i * rh;                                // its top
    if (i % 2 === 0) svg.add(P.rect(0, y, W, rh, { fill: C.key, r: 0, deco: true }));   // zebra rows
    svg.add(P.text(10, y + rh / 2, fit(r[0], 12, true, nameW - 16, cut, "matrix row"), { size: 12, bold: true, fill: C.navy, maxw: nameW - 12 }));   // the row name
    r.slice(1).forEach((v, j) => {                           // the cells
      const cx = nameW + j * cw + cw / 2, cy = y + rh / 2;   // the cell's center
      if (["yes", "partial", "no", ""].includes(v)) svg.add(mark(cx, cy, v));   // a mark
      else svg.add(P.text(cx, cy, fit(v, 11, false, cw - 12, cut, "matrix cell"), { size: 11, fill: C.body, anchor: "middle", maxw: cw - 8 }));   // or short text
    });
  });
  const used = new Set(rows.flatMap(r => r.slice(1)));       // a legend for the marks that appear
  let lx = 4;                                                // the legend runs left to right
  const ly = H - legendH / 2 - 2;                            // under the table
  for (const [k, label] of [["yes", fig.yes || "yes"], ["partial", fig.partial || "partial"], ["no", fig.no || "no"]]) {
    if (!used.has(k)) continue;                              // only marks the table uses
    svg.add(mark(lx + 7, ly, k), P.text(lx + 20, ly, label, { size: 10.5, fill: C.grey }));   // the mark and its word
    lx += 30 + tw(label, 10.5) + 14;                         // the next legend item
  }
  return svg.toString();
}

// Named periods on a month axis (YYYY.MM). A row without an end runs to the latest end
function phases(fig, W, H, cut) {
  // YYYY.MM to a month count
  const ym = s => { const m = String(s || "").match(/((?:19|20)\d{2})[.\-/](\d{1,2})/); return m ? +m[1] * 12 + (+m[2] - 1) : NaN; };
  const rows = fig.rows.map(([n, a, b, note]) => [n, ym(a), Number.isFinite(ym(b)) ? ym(b) + 1 : NaN, note]);   // a period runs through its last month
  const lo = Math.min(...rows.map(r => r[1])), hi = Math.max(...rows.map(r => (Number.isFinite(r[2]) ? r[2] : r[1] + 1)));   // the axis range
  const nameW = Math.min(W * 0.32, Math.max(...rows.map(r => tw(r[0], 12, true))) + 16);   // the name column
  const X = t => nameW + (W - nameW - 10) * (t - lo) / Math.max(1, hi - lo);   // month to x
  const axisH = 24, rh = Math.min(46, (H - axisH - 8) / rows.length), bh = Math.min(24, rh * 0.6);   // axis band, row and bar heights
  const svg = new Svg(W, H);                                 // the drawing
  const span = hi - lo, step = span > 36 ? 12 : span > 12 ? 3 : 1;   // tick every year, quarter or month
  for (let t = lo; t <= hi; t += step) {                     // the ticks
    const x = X(t);                                          // the tick's x
    svg.add(P.line(x, 2, x, H - axisH, { stroke: C.line, deco: true }));   // a faint vertical line
    const yy = Math.floor(t / 12), mm = (t % 12) + 1;        // year and month of the tick
    const label = step === 12 ? String(yy) : `${String(yy).slice(2)}.${String(mm).padStart(2, "0")}`;   // '2024' or '24.03'
    if (x + tw(label, 10) / 2 > W - 1 || x - tw(label, 10) / 2 < nameW - 4) continue;   // a tick label never runs past the frame or into the names
    svg.add(P.text(x, H - axisH / 2, label, { size: 10, fill: C.grey, anchor: "middle" }));   // the tick label
  }
  rows.forEach(([n, a, b, note], i) => {
    const y = 4 + i * rh + (rh - bh) / 2, end = Number.isFinite(b) ? b : hi;   // bar top; an open period runs to the axis end
    svg.add(P.text(nameW - 10, y + bh / 2, fit(n, 12, true, nameW - 14, cut, "phase name"), { size: 12, bold: true, fill: C.navy, anchor: "end", maxw: nameW - 12 }));   // the phase name
    const x0 = X(a), x1 = Math.max(x0 + 6, X(end));          // the bar's ends (a one-month phase still shows)
    svg.add(P.rect(x0, y, x1 - x0, bh, { fill: i === rows.length - 1 ? C.navy : C.b3, r: 4 }));   // the last phase dark, the earlier ones light
    if (note) {                                              // a note inside the bar when it fits, else after it
      const inside = tw(note, 10.5) + 12 < x1 - x0;          // does the note fit in the bar
      svg.add(P.text(inside ? x0 + 6 : x1 + 6, y + bh / 2, inside ? note : fit(note, 10.5, false, W - x1 - 10, cut, "phase note"),
        { size: 10.5, fill: inside ? (i === rows.length - 1 ? C.white : C.navy) : C.grey, maxw: inside ? x1 - x0 - 8 : W - x1 - 8 }));
    }
  });
  return svg.toString();
}

// Groups of nodes: one panel per group with up to forty small squares; the count is written, the squares only show proportion
function cluster(fig, W, H, cut) {
  const groups = fig.groups, n = groups.length;              // the groups and their number
  const cols = n > 3 ? 2 : n, rowsN = Math.ceil(n / cols), gap = 14;   // up to three side by side, more in two columns
  const gw = (W - gap * (cols - 1) - 8) / cols, gh = (H - gap * (rowsN - 1) - 8) / rowsN;   // panel size
  const max = Math.max(...groups.map(g => g[1])) || 1;      // the largest group sets the square count scale
  const svg = new Svg(W, H);                                 // the drawing
  groups.forEach(([name, count, note], i) => {               // one panel per group
    const x = 4 + (i % cols) * (gw + gap), y = 4 + Math.floor(i / cols) * (gh + gap);   // the panel's corner
    svg.add(D.group(x, y, gw, gh, fit(name, 10, true, gw - 80, cut, "cluster group"), { fill: C.key }));   // the panel with its name
    svg.add(P.text(x + gw - 12, y + 12, String(count) + (fig.unit || ""), { size: 11, bold: true, fill: C.navy, anchor: "end" }));   // the count, top right
    const k = Math.max(1, Math.round(40 * count / max));     // squares in proportion to the largest group
    const per = Math.ceil(Math.sqrt(k * (gw - 24) / Math.max(1, gh - 50))), sz = Math.min(18, (gw - 24) / per - 4);   // squares per row and their size
    for (let j = 0; j < k; j++) {                            // the squares, row by row
      const cx = x + 12 + (j % per) * (sz + 4), cy = y + 28 + Math.floor(j / per) * (sz + 4);   // this square's corner
      if (cy + sz > y + gh - (note ? 22 : 8)) break;         // keep inside the panel
      svg.add(P.rect(cx, cy, sz, sz, { fill: C.b4, stroke: C.b3, r: 2 }));   // one node
    }
    if (note) svg.add(P.text(x + 12, y + gh - 11, fit(note, 10.5, false, gw - 24, cut, "cluster note"), { size: 10.5, fill: C.grey, maxw: gw - 20 }));   // the note at the panel's foot
  });
  return svg.toString();
}

// Checks shared by the templates: the list each one needs is present, small enough, and its values are usable numbers
function check(fig, where) {
  const need = { pipeline: "steps", bars: "rows", matrix: "rows", phases: "rows", cluster: "groups" }[fig.type];
  if (fig.type === "beforeAfter") {
    if (!fig.before || !fig.after || !(fig.before.items || []).length || !(fig.after.items || []).length) throw new Error(`${where}: beforeAfter needs before.items and after.items`);
    if (fig.before.items.length > 6 || fig.after.items.length > 6) throw new Error(`${where}: beforeAfter takes six items a side at most`);
    return;
  }
  const list = fig[need];
  if (!Array.isArray(list) || !list.length) throw new Error(`${where}: ${need} is empty`);
  if (list.length > 10) throw new Error(`${where}: ten ${need} at most (${list.length})`);
  if (fig.type === "bars" && !list.every(r => Array.isArray(r) && r[0] && typeof r[1] === "number" && r[1] >= 0 && isFinite(r[1])))
    throw new Error(`${where}: bars rows are [label, value] with a value of zero or more`);
  if (fig.type === "matrix" && (!Array.isArray(fig.cols) || !fig.cols.length || !list.every(r => Array.isArray(r) && r.length === fig.cols.length + 1)))
    throw new Error(`${where}: matrix needs cols and rows of [name, one cell per column]`);
  if (fig.type === "phases" && !list.every(r => Array.isArray(r) && r[0] && /\d{4}[.\-/]\d{1,2}/.test(r[1])))
    throw new Error(`${where}: phases rows are [name, YYYY.MM start, YYYY.MM end]`);
  if (fig.type === "cluster" && !list.every(r => Array.isArray(r) && r[0] && typeof r[1] === "number" && r[1] > 0))
    throw new Error(`${where}: cluster groups are [name, count, note] with a count above zero`);
}

const TEMPLATES = { pipeline, beforeAfter, bars, matrix, phases, cluster };   // the new figure types
module.exports = { TEMPLATES, check, wrap, fit };
