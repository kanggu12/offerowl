// Offerowl's panel, part 2: the canvas. The resume is drawn from GET /api/v1/documents/resume as it will print: A4
// sheets, the blocks in the order src/resume_form.js prints them, the theme's colours. The blocks are measured once
// and laid onto pages; the notebook's margin beside each page names its sections and marks a sentence without
// evidence in red. Every sentence is a key: a click (or Enter) opens its evidence in the inspector.
"use strict";                                                                       // catches undeclared names and silent writes early

const A4 = { w: 794, h: 1123, top: 52, bottom: 48 };                                // the page and its margins, in CSS pixels at 96 dpi
const PHONE = window.matchMedia("(max-width: 859px)");                              // a phone: the page reflows
const MARGIN_NAME = { overview: "Overview", career: "Career", edu: "Education", comp: "Strengths", skills: "Skills",  // the margin's labels, in the app's language
  detail: "Experience", about: "About me", motivation: "Motivation", list: "Lists", head: "Profile" };

function resumeKey(lang, theme, jid) { return `res|${lang}|${theme}|${(S.settings || {}).form || ""}|${jid || ""}|${rev()}`; }   // one cached model per revision
function resumeModel() {                                                            // the model for the canvas now, or null while it loads
  const lang = docLang(), jid = jobId() || "";                                      // the document's language and the job in view (none: the general edition)
  const key = resumeKey(lang, UI.theme, jid), base = `${lang}|${UI.theme}|${(S.settings || {}).form || ""}|${jid}`;   // its cache key, and the same document at any revision
  if (!UI.docs[key]) {                                                              // not fetched for this revision
    for (const k of Object.keys(UI.docs)) if (k.startsWith("res|") && k !== key && !k.endsWith(rev())) delete UI.docs[k];  // older revisions go
    getDoc(key, `/api/v1/documents/resume?lang=${lang}&theme=${UI.theme}` + (jid ? `&job=${enc(jid)}` : ""));  // fetched once
  }
  if (UI.docs[key]) UI.lastRes = { base, m: UI.docs[key] };                          // the newest model of this document
  return UI.docs[key] || (UI.lastRes && UI.lastRes.base === base ? UI.lastRes.m : null);  // the last one stays on the canvas while the new one loads
}
function coverModel() {                                                             // the cover letter of the job in view
  const jid = jobId(); if (!jid) return null;                                       // no job, no letter
  const key = `cov|${docLang()}|${jid}|${rev()}`;                                   // per revision
  if (!UI.docs[key]) getDoc(key, `/api/v1/documents/cover?job=${enc(jid)}&lang=${docLang()}`);  // fetched once
  return UI.docs[key] || null;                                                      // null while it loads
}
function deckModel() {                                                              // the deck as it will print, for the job in view or the general edition
  const ed = edition(); if (!ed) return null;                                       // nothing to draw for
  const base = `${docLang()}|${UI.theme}|${(S.settings || {}).deck_style || ""}|${ed.id}`, key = `deck|${base}|${rev()}`;  // the same document, and this revision of it
  if (!UI.docs[key]) {                                                              // not fetched for this revision
    for (const k of Object.keys(UI.docs)) if (k.startsWith("deck|") && k !== key) delete UI.docs[k];  // pages are large: older ones go
    getDoc(key, `/api/v1/jobs/${enc(ed.id)}/deck/${docLang()}?theme=${UI.theme}`);  // fetched once
  }
  if (UI.docs[key]) UI.lastDeck = { base, d: UI.docs[key] };                        // the newest page of this document
  return UI.docs[key] || (UI.lastDeck && UI.lastDeck.base === base ? UI.lastDeck.d : null);  // the last one stays on the canvas while the new one loads
}
function sentenceOf(sid) {                                                          // a sentence's record, from whichever document holds it
  if (sid && sid.startsWith("cover.")) {                                            // a cover letter sentence
    const c = coverModel();                                                         // the letter
    for (const p of (c && c.paragraphs) || []) for (const s of p.sentences) if (s.sid === sid) return s;  // found
    return null;                                                                    // gone
  }
  const m = resumeModel();                                                          // the resume
  return (m && m.sentences && m.sentences[sid]) || null;                            // its record
}

// ---------------------------------------------------------------- sentences

function sourcesOf(m) {                                                             // the document's source files in the order its sentences first cite them: [{file, n}]
  if (m._sources) return m._sources;                                                // worked out once per model
  const seen = new Map();                                                           // file -> its row
  for (const rec of Object.values(m.sentences || {})) {                            // every sentence, in the document's order
    for (const e of rec.evidence || []) {                                           // what it rests on
      if (!e || !e.file) continue;                                                  // the person's own words cite no file
      if (!seen.has(e.file)) seen.set(e.file, { file: e.file, n: 0 });              // a file not seen yet: the next number
    }
    const files = new Set((rec.evidence || []).map((e) => e && e.file).filter(Boolean));   // the files this sentence rests on, once each
    files.forEach((f) => { seen.get(f).n += 1; });                                  // a sentence more for each
  }
  m._sources = [...seen.values()];                                                  // numbered from one, in order
  return m._sources;
}
// a piece of evidence by what it is: a fact of the profile (its id), or a passage of an imported file; the person's own details cite nothing
const evKey = (e) => (!e || e.where === "details") ? null : (e.unit || (e.file || "") + "|" + String(e.quote || "").slice(0, 80));
function evidenceIndex(m) {                                                         // the document's evidence numbered in the order its sentences first cite it
  if (m._evIndex) return m._evIndex;                                                // worked out once per model
  const idx = new Map();                                                            // evidence -> its number
  for (const rec of Object.values(m.sentences || {})) for (const e of rec.evidence || []) {   // every sentence, in the document's order
    const k = evKey(e);
    if (k && !idx.has(k)) idx.set(k, idx.size + 1);                                 // first cited: the next number
  }
  m._evIndex = idx;
  return idx;
}
function evNums(m, rec) {                                                           // the numbers of the evidence one sentence rests on
  const idx = evidenceIndex(m);
  return [...new Set((rec.evidence || []).map(evKey).filter((k) => k && idx.has(k)).map((k) => idx.get(k)))].sort((a, b) => a - b);
}
// the numbers of a sentence's evidence after it, always, as a retrieval interface numbers its passages. They used to number the
// files, and only when a document had two or more, so a workspace of one file showed none. Screen only: the PDF has none
function citeMark(m, rec) {
  const nums = evNums(m, rec);
  if (!nums.length) return null;                                                    // the person's own words, or no evidence (drawn as such)
  const first = (rec.evidence || []).find((e) => evKey(e));                         // the first passage, to read on hover
  return h("sup", { class: "cite", "aria-hidden": "true", title: first ? unmarked(first.quote || first.file).slice(0, 160) : null, text: nums.join(",") });
}
function sent(m, sid, extra) {                                                      // one sentence as a key on the page
  const rec = m.sentences[sid];                                                     // its record
  if (!rec) return null;                                                            // not in this model
  const cls = ["s", rec.state === "unsupported" ? "unsupported" : "", rec.state === "edited" ? "edited" : "", UI.sel === sid ? "sel" : ""].filter(Boolean).join(" ");
  const el = h("span", { class: cls, "data-sid": sid, tabindex: "0", role: "button", "aria-pressed": UI.sel === sid ? "true" : "false",  // a key with its state
    "aria-label": rec.state === "unsupported" ? t("No evidence: {text}", { text: unmarked(rec.text) }) : null }, marks(rec.text));
  const cite = citeMark(m, rec);                                                    // which sources it rests on
  if (cite) el.append(cite);                                                        // right after its words
  if (extra) el.append(extra);                                                      // a space or a mark after it
  return el;                                                                        // in the paragraph
}
function para(m, sids, cls) {                                                       // a paragraph of sentences, a space between them
  const out = h("p", { class: cls || null });                                       // the paragraph
  (sids || []).forEach((sid, i) => { const s = sent(m, sid); if (s) { if (i) out.append(" "); out.append(s); } });  // in order
  return out;                                                                       // for the block
}

// ---------------------------------------------------------------- the resume's units, in print order

function resumeUnits(m) {                                                           // [{el, keep, label, sids}] for the pager
  const U = [], P = m.person || {}, L = m.labels || {};                             // the units, the person, the table heads
  const add = (el, opt = {}) => U.push({ el, keep: !!opt.keep, label: opt.label || null, sids: opt.sids || [] });  // one unit
  const head = h("div", { class: "r-head" },                                        // the name band and the contacts
    h("div", { class: "r-name" }, h("div", { class: "n" }, P.name || t("Your name"), P.name_en ? h("small", { text: P.name_en }) : null),
      P.tagline ? h("div", { class: "tag", text: P.tagline }) : null),
    h("div", { class: "r-contacts" }, (P.contacts || []).map(([k, v]) => [h("b", { text: k }), h("span", { text: v })])));
  add(head, { label: "head" });                                                     // the first unit, page one
  let section = null;                                                               // the current section, for the margin
  for (const b of m.blocks || []) {                                                 // in print order
    if (b.type === "headline") add(h("p", { class: "r-headline" }, sent(m, b.sid)), { sids: [b.sid] });  // one line
    else if (b.type === "intro") add(para(m, b.sids), { sids: b.sids });             // the introduction
    else if (b.type === "section") {                                                // a heading: kept with what follows
      section = sectionKey(b);                                                      // for the margin label
      add(h("div", { class: "r-sec" }, h("h2", { text: b.title }), b.en ? h("small", { text: b.en }) : null), { keep: true, label: section });
    } else if (b.type === "cards") add(h("div", { class: "r-cards" }, b.items.map((c) => h("div", { class: "r-card" }, h("b", { text: c.title }), sent(m, c.sid)))),
      { sids: b.items.map((c) => c.sid) });
    else if (b.type === "highlights") add(h("div", {}, h("div", { class: "r-sec", style: "border:0;margin:10px 0 0" }, h("h2", { text: b.title, style: "border:0;padding:0;font-size:12.5px" })),
      h("div", { class: "r-hls", style: `--n:${Math.min(b.items.length, 4)}` }, b.items.map((c) => h("div", { class: "r-hl" },
        h("header", {}, h("b", { text: c.title }), c.where ? h("small", { text: c.where }) : null),
        h("div", { class: "rows" }, c.rows.map((r) => h("div", {}, h("b", { text: r.label }), sent(m, r.sid)))))))),
      { sids: b.items.flatMap((c) => c.rows.map((r) => r.sid)) });
    else if (b.type === "career") add(h("table", { class: "r-table" },                // the career summary
      h("thead", {}, h("tr", {}, [L.period, L.org, L.dept, L.tenure].map((x) => h("th", { text: x })))),
      h("tbody", {}, b.rows.map((r) => h("tr", {}, h("td", { class: "k", text: r.period }), h("td", {}, sent(m, r.sid)), h("td", { text: r.dept }), h("td", { text: r.tenure }))))),
      { sids: b.rows.map((r) => r.sid) });
    else if (b.type === "education") add(h("table", { class: "r-table" },
      h("thead", {}, h("tr", {}, [L.period, L.school, L.major, L.degree].map((x) => h("th", { text: x })))),
      h("tbody", {}, b.rows.map((r) => h("tr", {}, h("td", { class: "k", text: r.period }), h("td", {}, sent(m, r.sid)), h("td", { text: r.major }), h("td", { text: r.degree }))))),
      { sids: b.rows.map((r) => r.sid) });
    else if (b.type === "competencies") add(h("div", { class: "r-comp" }, b.items.map((c) => h("div", { class: c.weak ? "weak" : null },
      h("span", {}, h("b", { text: c.head + " " }), sent(m, c.sid))))), { sids: b.items.map((c) => c.sid) });
    else if (b.type === "skills") add(h("table", { class: "r-table r-skills" },
      h("thead", {}, h("tr", {}, [L.cat, L.tech].map((x) => h("th", { text: x })))),
      h("tbody", {}, b.rows.map((r) => h("tr", {}, h("td", { class: "k" + (r.focus ? " focus" : ""), text: r.category }), h("td", { class: r.focus ? "focus" : null }, sent(m, r.sid)))))),
      { sids: b.rows.map((r) => r.sid) });
    else if (b.type === "role") {                                                   // an employer, then each project as its own unit
      add(h("div", { class: "r-role" }, h("b", { text: b.org }), h("span", { text: [b.dept, b.title].filter(Boolean).join(" · ") }), h("span", { class: "when", text: b.period })),
        { keep: true, sids: [] });
      for (const p of b.projects) add(h("div", { class: "r-proj" }, h("div", { class: "t" }, h("span", { text: p.title }), h("span", { class: "when", text: p.period })),
        para(m, p.sids)), { sids: p.sids });
    } else if (b.type === "list") add(h("div", { class: "r-list" }, b.items.map((x) => h("div", {}, "· ", sent(m, x.sid)))), { sids: b.items.map((x) => x.sid) });
    else if (b.type === "about") for (const a of b.items) add(h("div", { class: "r-about" }, h("div", {}, h("b", { text: a.title }), para(m, a.sids))), { sids: a.sids });
    else if (b.type === "motivation") add(para(m, b.sids), { sids: b.sids });
  }
  return U;                                                                         // in print order
}
function sectionKey(b) {                                                            // which margin label a section heading gets
  const byEn = { OVERVIEW: "overview", "CAREER SUMMARY": "career", EDUCATION: "edu", "CORE COMPETENCIES": "comp", "TECHNICAL SKILLS": "skills",
    "PROFESSIONAL EXPERIENCE": "detail", "ABOUT ME": "about", MOTIVATION: "motivation" };
  return byEn[b.en] || "list";                                                      // other lists share one label
}
function themeVars(m) {                                                             // the theme's colours as the sheet's custom properties
  const c = m.colors || {}, hex = (k, d) => "#" + (c[k] || d);                      // a colour or its default
  return `--c-name:${hex("nameFill", "1B2E4B")};--c-name-ink:${hex("nameText", "FFFFFF")};--c-sec:${hex("sec", "1B2E4B")};--c-rule:${hex("rule", "C9D4E3")};` +
    `--c-band:${hex("band", "EEF3F9")};--c-head:${hex("head", "1B2E4B")};--c-head-ink:${hex("headText", "FFFFFF")};--c-key:${hex("key", "F5F8FC")};` +
    `--c-acc2:${hex("acc2", c.acc || "2F6EBA")}`;                                   // every colour the resume prints with
}

// ---------------------------------------------------------------- the pager

function paginate(units, style) {                                                   // the units laid onto A4 pages: [[{unit, top}]]
  const probe = h("div", { class: "sheet", style: style + ";position:absolute;left:-12000px;top:0;visibility:hidden;min-height:0;zoom:1" });  // a page to measure in
  document.body.append(probe);                                                      // laid out off screen
  const room = A4.h - A4.top - A4.bottom - 14;                                      // the content height of one page (the page number below)
  const pages = [[]];                                                               // the first page
  let y = 0;                                                                        // the height used on the current page
  const heights = units.map((u) => { probe.append(u.el); const r = u.el.getBoundingClientRect(); const cs = getComputedStyle(u.el);  // each unit's height with its margins
    return r.height + parseFloat(cs.marginTop) + parseFloat(cs.marginBottom); });
  probe.remove();                                                                   // measured
  units.forEach((u, i) => {                                                         // in order
    const need = heights[i] + (u.keep && units[i + 1] ? heights[i + 1] : 0);        // a heading needs its first item beside it
    if (y > 0 && y + need > room) { pages.push([]); y = 0; }                        // a new page
    pages[pages.length - 1].push({ unit: u, top: y });                              // placed
    y += heights[i];                                                                // the page fills
  });
  return pages;                                                                     // pages of placed units
}
function drawResume(m, host) {                                                      // the resume's pages, with the margin
  document.body.dataset.form = m.form || "detailed";                                // the head of each form (app.css)
  const style = themeVars(m);                                                       // its colours
  const units = resumeUnits(m);                                                     // its parts
  if (PHONE.matches) {                                                              // a phone: one reflowed sheet
    host.append(h("div", { class: "pages" }, h("div", { class: "pagewrap" }, h("div", { class: "marginal", "aria-hidden": "true" }),
      h("article", { class: "sheet", style, "aria-label": t("Resume") }, units.map((u) => u.el)))));
    $("canvas").dataset.ready = "resume";                                           // the first-run timer waits for this
    return 1;                                                                       // one sheet
  }
  const pages = paginate(units, style);                                             // laid onto A4
  const width = host.clientWidth || 900;                                            // the canvas's room
  const twoUp = pages.length > 1 && width >= 2 * (A4.w * 0.86 + 104) + 24;          // a wide screen shows a spread
  const zoom = Math.max(0.5, Math.min(1.12, ((twoUp ? (width - 24) / 2 : width) - 104) / A4.w));  // the page as large as fits
  const grid = h("div", { class: "pages", style: `--cols:${twoUp ? 2 : 1}` });      // one or two columns
  pages.forEach((placed, i) => {                                                    // each page
    const margin = h("div", { class: "marginal", "aria-hidden": "true" });          // the notebook's margin beside it
    let lastLabel = null;                                                           // one label per section
    for (const { unit, top } of placed) {                                           // each unit on it
      const y = (A4.top + top) * zoom;                                              // its top on screen
      if (unit.label && unit.label !== lastLabel) {                                 // a section starts here
        margin.append(h("div", { class: "mlabel", style: `top:${y}px`, text: t(MARGIN_NAME[unit.label] || "Lists") }));  // its name, in the app's language
        lastLabel = unit.label;                                                     // once
      }
      const bad = unit.sids.some((sid) => (m.sentences[sid] || {}).state === "unsupported");  // a sentence without evidence here
      const locked = unit.sids.some((sid) => (m.sentences[sid] || {}).locked);      // a locked sentence here
      if (bad) margin.append(h("div", { class: "mlabel bad", style: `top:${y + 18 * zoom}px`, text: t("No evidence") }));  // said in words, not by colour alone
      if (bad || locked) margin.append(h("div", { class: "mdot " + (bad ? "bad" : "lock"), style: `top:${y + 3}px` }));  // the dot on the margin line
    }
    const sheet = h("article", { class: "sheet", style: `${style};--zoom:${zoom}`, "aria-label": t("Page {n} of {m}", { n: i + 1, m: pages.length }) },
      placed.map((p) => p.unit.el), h("span", { class: "pno", "aria-hidden": "true", text: `${i + 1} / ${pages.length}` }));
    grid.append(h("div", { class: "pagewrap" }, margin, sheet));                    // the margin, then the page
  });
  host.append(grid);                                                                // on the desk
  $("canvas").dataset.ready = "resume";                                             // the first-run timer waits for this
  return pages.length;                                                              // for the toolbar
}

// ---------------------------------------------------------------- the cover letter and the typeset pages

function drawCover(c, m, host) {                                                    // the cover letter as a page, every sentence a key
  const P = (m && m.person) || {};                                                  // the person, from the resume model
  const sheet = h("article", { class: "sheet", style: themeVars(m || {}), "aria-label": t("Cover letter") },
    h("div", { class: "c-letter" }, h("h2", { text: P.name || "" }),
      h("div", { style: "font-size:11px;color:#4a4a4a" }, (P.contacts || []).map(([, v]) => v).join(" · ")),
      (c.job && c.job.company) ? h("div", { style: "font-weight:700", text: [c.job.company, c.job.role].filter(Boolean).join(" · ") }) : null,
      c.paragraphs.map((p) => h("p", {}, p.sentences.map((s, i) => [i ? " " : "",
        h("span", { class: "s" + (s.state === "unsupported" ? " unsupported" : "") + (UI.sel === s.sid ? " sel" : ""), "data-sid": s.sid, tabindex: "0", role: "button",
          "aria-pressed": UI.sel === s.sid ? "true" : "false" }, marks(s.text))]))),
      c.signature ? h("div", { class: "sig", text: c.signature }) : null));
  host.append(h("div", { class: "pages" }, h("div", { class: "pagewrap" }, h("div", { class: "marginal", "aria-hidden": "true" }), sheet)));
  $("canvas").dataset.ready = "cover";                                              // drawn
}
function drawLiveDeck(d, host) {                                                    // the slides in a frame: the page has the deck's own styles and runs nothing
  const wrap = h("div", { class: "deckframe" });                                    // holds the frame at the pane's width
  const frame = h("iframe", { title: t("Portfolio deck"), sandbox: "allow-same-origin", tabindex: "-1" });  // no scripts run in it, so the panel's address is safe to share
  frame.srcdoc = d.html;                                                            // the page, made on the server
  wrap.append(frame);                                                               // in place
  host.append(wrap);                                                                // on the canvas
  const fit = () => {                                                               // a slide is 1280 wide: the frame is scaled, so the slides stay as they print
    let scale = 0.5;                                                                // until measured
    frame.style.height = `${d.slides * (720 + 24)}px`;                              // every slide and its gap
    // measured twice: the first height can make the page tall enough for a scroll bar, which on Windows takes its own width
    // from the pane (overlay scroll bars take none), and the second measure fits what is left
    for (let pass = 0; pass < 2; pass++) {
      scale = Math.min(wrap.clientWidth, 960) / 1280 || 0.5;                        // 960 at most, as the typeset slides are shown
      frame.style.transform = `scale(${scale})`;                                    // the whole frame
      wrap.style.height = `${Math.ceil((d.slides * (720 + 24) - 24) * scale)}px`;   // the space it takes on the canvas
    }
    wrap.style.width = `${Math.floor(1280 * scale)}px`;                             // and across, never a pixel past the pane
  };
  requestAnimationFrame(() => { wrap.style.width = "100%"; fit(); });               // measured once in the page; the pane is drawn again when its width changes
}
function drawShots(kind, host) {                                                    // the typeset pages of the job in view, else of the general edition
  const j = edition(), lang = docLang();                                            // the job and the edition
  const b = j && j.builds && j.builds[lang];                                        // its edition
  const n = b ? (kind === "deck" ? b.slides : kind === "cover" ? ((b.cover || {}).pages || 0) : b.pages) : 0;  // how many pages
  if (!n) return false;                                                             // nothing typeset yet
  const pre = { resume: "r", deck: "d", cover: "c" }[kind];                         // the pictures' prefix
  // a stamp per made document: its PDF's hash, so pages made again within the same minute (the blind switch) are never the browser's older pictures
  const v = (b.hashes || {})[kind + ".pdf"] || b.at || "";
  host.append(h("div", { class: "shots" + (kind === "deck" ? " deck" : "") }, Array.from({ length: n }, (_, i) =>
    h("img", { src: `/api/v1/jobs/${enc(j.id)}/files/${lang}/preview/${pre}-${i + 1}.png?v=${enc(v)}`, loading: "lazy",
      alt: t("{doc}, page {n} of {m}", { doc: t(kind === "deck" ? "Portfolio deck" : kind === "cover" ? "Cover letter" : "Resume"), n: i + 1, m: n }) }))));
  return true;                                                                      // drawn
}

// ---------------------------------------------------------------- the documents view

function viewDocuments(host) {                                                      // the canvas with the document as it will print
  const m = resumeModel();                                                          // the resume model (null while it loads)
  const j = job();                                                                  // the job in view
  const lang = docLang();                                                           // the document's language
  const docTabs = h("div", { class: "seg", role: "tablist", "aria-label": t("Document") }, [["resume", "Resume"], ["cover", "Cover letter"], ["deck", "Portfolio deck"]].map(([k, w]) =>
    h("button", { role: "tab", "aria-selected": UI.doc === k ? "true" : "false", onclick: () => { UI.doc = k; UI.sel = null; render(); }, text: t(w) })));
  const modes = ownFileIn(edition(), UI.doc) ? null : h("div", { class: "seg", "aria-label": t("View") }, [["live", "Live"], ["typeset", "Typeset PDF"]].map(([k, w]) =>   // a file the person made is shown as its pages only
    h("button", { "aria-pressed": UI.mode === k ? "true" : "false", onclick: () => { UI.mode = k; render(); }, text: t(w) })));
  const cov = UI.doc === "cover" ? coverModel() : null;                              // the cover letter, on its tab
  const counts = (cov && cov.state === "drafted" ? cov.counts : null) || (UI.doc === "cover" ? {} : (m && m.counts)) || {};  // the evidence totals of the document on screen
  const evsum = !m || !counts.sentences || ownFileIn(edition(), UI.doc) || m.missing && m.missing.length && !(m.blocks || []).length ? null :   // a file the person made has no sentences of Offerowl's
    h("span", { class: "evsum" }, counts.unsupported ? h("span", { class: "chip bad", text: t("{n} without evidence", { n: counts.unsupported }) })
      : h("span", { class: "chip ok", text: t("Every sentence has evidence") }), " ", tn(counts.sentences || 0, "{n} sentence", "{n} sentences"));
  const ed = edition(), b = ed && ed.builds && ed.builds[lang];                     // the typeset edition
  const sent = !!(j && j.locked && j.locked.lang === lang);                         // submitted in this language: export gives the copies that went out
  const why = sent ? null : !b ? t("Make the PDFs to export them.") : counts.unsupported > 0 ? t("Every sentence needs evidence before export.") : null;   // why export waits, said beside it
  const exportBtn = h("button", { class: "btn" + (b ? " primary" : ""), disabled: why || null,   // export needs the PDFs, and evidence everywhere; the main key once they are there
    title: why, onclick: () => exportPdfs(), text: t("Export to Desktop") });
  const building = !!ed && task("build:" + ed.id).state === "running";              // PDFs on the way
  const makeBtn = h("button", { class: "btn" + (b || !ed ? "" : " primary"), disabled: !ed || building || null,   // the next step before any PDF, once there is an edition to make them of
    onclick: () => makePdfs(), text: building ? t("Making the PDFs…") : t("Make PDFs") });
  // The blind edition's switch: on, the PDFs are made again with the names of the person's table under bars. It shows what the
  // pages are, or while they are made, what was asked for them
  const asked = building && UI.blindAsk && UI.blindAsk.key === (ed ? ed.id : "") + "|" + lang ? UI.blindAsk.on : null;   // the switch pressed for this edition, while it is made
  const blindSwitch = !ed ? null : h("label", { class: "toggle" }, h("input", { type: "checkbox", checked: asked === null ? !!(b && b.blind) : asked,   // the pages as they are, or as asked
    disabled: building || !!S.engine || !!(j && j.locked) || null, onchange: (e) => makeBlind(e.target.checked) }), h("span", { class: "track" }), t("Blind edition"));   // a submitted edition stays as it went
  // a document the person made: their own file stands for the typeset resume, or the resume they wrote prints as written
  const ownChip = b && (b.notes || []).includes("own_file") ? h("span", { class: "chip", text: t("Your own file") })
    : ed && (ed.own || []).includes(lang) ? h("span", { class: "chip", text: t("As you wrote it") }) : null;
  const lockBtn = !j ? null : j.locked ? h("span", { class: "chip ok", text: t("Submitted and locked") }) :  // the general edition is never submitted
    h("button", { class: "btn", disabled: !b || counts.unsupported > 0 || null, onclick: () => lockJob(j.id), text: t("Lock when submitted") });  // the rule of the export
  fill($("dochead"),                                                                // the head, over the document and its inspector
    h("div", { class: "viewhead" }, h("h1", { text: t("Documents") }),
      h("span", { class: "sub", text: j ? t("For {job}", { job: [j.company, j.role].filter(Boolean).join(" · ") || j.id }) : named() ? named().name : (S.jobs || []).length ? t("General edition") : t("Your general edition: add a job to tailor it") }),
      h("span", { class: "grow" }), h("div", { class: "docacts" }, ownChip, blindSwitch, makeBtn, exportBtn, lockBtn,   // the page's actions beside its title, as one group
        why && !counts.unsupported ? h("span", { class: "hint why", text: why }) : null)),   // why export waits, right under it
    h("div", { class: "doctools" }, docTabs, modes, evsum, h("span", { class: "grow" }),   // what is shown; the inspector's key at the row's end where it is a drawer
      h("button", { class: "btn insp-toggle", onclick: () => { UI.drawer = true; render(); }, "aria-label": t("Open the inspector") }, icon("panel"), t("Inspector"))));
  fill(host,
    counts.unsupported ? h("div", { class: "band" }, h("p", { text: t("A sentence with no evidence is marked with a red wave and cannot be exported. Click it to fix it, regenerate it or put the evidence in your profile.") }),
      h("button", { class: "btn small", onclick: () => selectNextBad(), text: t("Show the first one") })) : null,
    blindBand(b),                                                                   // a blind edition says what its pages are
    checksBand(b),                                                                  // the checks its typeset pages failed, which keep them home
    docBody(m, j));
  // one main key in sight: an empty page's own next step, or the Save of a sentence being edited in the inspector, outranks the head's
  if (UI.editing || host.querySelector(".btn.primary")) $("dochead").querySelectorAll(".btn.primary").forEach((k) => k.classList.remove("primary"));
  host.dataset.ready = "";                                                          // set again once the pages are drawn
}
function checksBand(b) {                                                            // the checks a typeset edition failed: what keeps its PDFs from going out
  const lines = b ? [...(b.issues || []), ...(((b.cover || {}).issues) || [])].filter((x) => typeof x === "string" && x) : [];
  if (!lines.length) return null;                                                   // passed, or not made
  return h("div", { class: "band", role: "status" }, h("p", { text: t("These documents did not pass their checks:") }),
    h("ul", { class: "checklist" }, lines.slice(0, 8).map((x) => h("li", { text: x === "check_failed" ? t("The checks did not run.") : x }))),
    lines.length > 8 ? h("p", { class: "hint", text: t("{n} more", { n: lines.length - 8 }) }) : null);
}
function docBody(m, j) {                                                            // the page area under the toolbar
  const body = h("div", { id: "docbody" });                                         // where the pages go
  if (UI.offline) return fill(body, band("unexpected", { retry: refresh }));         // the server is gone
  if (!m) return fill(body, h("div", { class: "empty glass" }, h("p", { text: t("Laying out your pages…") })));  // loading
  if (m.missing && m.missing.includes("needs_translation")) return fill(body, band("needs_translation"));  // the English edition without its profile
  if (!(m.blocks || []).length) return fill(body, h("div", { class: "empty glass" }, h("h3", { text: t("Your resume starts with your files") }),  // nothing kept yet
    h("p", { text: t("Add an old resume, a portfolio or notes, and keep the facts you want. The resume appears here as it will print.") }),
    h("button", { class: "btn primary", onclick: () => go("profile"), text: t("Add material") })));
  const top = UI.doc === "deck" ? figureBand(m) : null;                             // what the agent can do for the deck
  const area = top ? h("div", {}) : body;                                           // the slides go under it
  if (top) body.append(top, area);                                                  // both in place
  if (UI.mode === "typeset" || ownFileIn(edition(), UI.doc)) {                    // the PDF's own pages (a file the person made has only those)
    const gone = blindLeft(UI.doc);                                                 // a document the blind edition left out
    if (gone) return fill(area, h("div", { class: "empty glass" }, h("h3", { text: t("Not in the blind edition") }), h("p", { text: t(BLIND_NOTES[gone]) }))), body;
    if (!drawShots(UI.doc, area)) fill(area, h("div", { class: "empty glass" }, h("h3", { text: t("No PDF yet") }),
      h("p", { text: t("Make the PDFs to see the typeset pages. The live canvas shows the same document now.") }),
      S.engine ? band(S.engine) : null));
    return body;                                                                    // drawn
  }
  if (UI.doc === "resume") {                                                        // the live resume
    const top = writeBand(m);                                                       // what the agent can do for it
    const pages = h("div", {});                                                     // the pages go here
    if (top) body.append(top);                                                      // above the pages
    body.append(pages);                                                             // the pages' place
    requestAnimationFrame(() => { if (pages.isConnected && !pages.childElementCount) drawResume(m, pages); });  // laid out once in the page
    return body;                                                                    // drawn
  }
  if (UI.doc === "cover") {                                                         // the cover letter
    const c = coverModel();                                                         // its model
    if (!j) return fill(body, h("div", { class: "empty glass" }, h("h3", { text: t("A cover letter is written for one job") }), h("button", { class: "btn primary", onclick: () => go("jobs"), text: t("Add a job") })));
    if (!c) return fill(body, h("div", { class: "empty glass" }, h("p", { text: t("Laying out your pages…") })));
    if (c.state !== "drafted") return fill(body, h("div", { class: "empty glass" }, h("h3", { text: t("No cover letter yet") }),
      h("p", { text: t("The agent writes it from this job's posting and your evidence, and every sentence names the fact it rests on.") }),
      sendNote(t("Tailoring sends the posting and your evidence to the agent.")),
      S.agent.state !== "ready" ? band("agent_unavailable") : h("button", { class: "btn primary", onclick: () => tailorJob(j.id), text: t("Tailor this job") })));
    drawCover(c, m, body); return body;                                             // the letter
  }
  const d = deckModel();                                                            // the deck as it will print
  if (!d) return fill(area, h("div", { class: "empty glass" }, h("p", { text: t("Laying out your pages…") }))), body;  // loading
  if (d.html) { drawLiveDeck(d, area); return body; }                               // the slides now
  if (d.missing === "needs_translation") return fill(area, band("needs_translation")), body;  // the English edition without its profile
  if (d.missing === "build_failed") area.append(band("build_failed"));              // the slides cannot be drawn: why, above the last printed ones
  if (d.missing === "own_deck") area.append(h("p", { class: "hint", text: t("Your own portfolio, page for page as you made it. Make the PDFs to see it here.") }));   // a deck the person made: its printed pages
  if (drawShots("deck", area)) return body;                                         // no live page: its slides as printed, once there are any
  fill(area, h("div", { class: "empty glass" }, h("h3", { text: t("The deck is made with the PDFs") }),  // none yet
    h("p", { text: t("Its slides come from the same profile. Make the PDFs to see them, then switch to Typeset PDF.") }),
    h("button", { class: "btn", onclick: () => { UI.mode = "typeset"; makePdfs(); }, text: t("Make PDFs") })));
  return body;                                                                      // drawn
}
function figureBand(m) {                                                            // the deck's figures: the state of drawing them, and the button
  const ed = edition(), d = m && m.draft, tk = ed ? task("figures:" + ed.id) : {};  // the edition, its draft, the drawing now
  if (!ed || (job() && job().locked)) return null;                                  // nothing to draw for
  if (deckModel() && deckModel().missing === "own_deck") return null;               // the person's own portfolio: nothing to draw
  if (tk.state === "running") return h("div", { class: "band ai" }, pill("busy", t("Drawing the figures from your evidence")), h("span", { class: "hint", text: t("This can take several minutes.") }));  // shown while it runs
  const error = tk.state === "error" ? band(tk.error.code, { retry: () => drawFigures(ed.id) }) : null;  // why the last try stopped
  if (d && d.figures && d.drawn && d.drawn.added) return h("div", { class: "band info" }, h("p", { text: t(d.drawn.added === 1 ? "{n} figure drawn, {m} left out by the checks." : "{n} figures drawn, {m} left out by the checks.", { n: d.drawn.added, m: d.drawn.left_out || 0 }) }), error);  // what the last run did
  if ((d && d.figures) || !agentOn()) return error;                                 // drawn, or no agent to draw them
  if (!d) return h("div", { class: "band offer" }, h("p", { text: t("The slides use the resume's sentences. Write the resume first.") }),  // the words come first
    h("button", { class: "btn small", onclick: () => { UI.doc = "resume"; writeResume(ed.id); }, text: t("Write the resume") }), error);
  return h("div", { class: "band offer" }, h("p", { text: t("The agent can draw figures for each project from its evidence. A figure that says what the evidence does not is left out.") }),  // what it does
    sendNote(t("Drawing sends each project's evidence to the agent.")), h("button", { class: "btn small", onclick: () => drawFigures(ed.id), text: t("Draw the figures") }), error);  // what it sends, and the button
}
function drawFigures(jid) { return act("/api/v1/jobs/figures", { job: jid, lang: docLang() }); }  // the task starts; the band follows it
function select(sid) {                                                              // a sentence opens its evidence
  UI.sel = sid; UI.editing = false; UI.tab = "evidence"; forget("sentence-edit");    // the inspector shows it
  if (window.matchMedia("(max-width: 1000px)").matches) UI.drawer = true;           // the drawer opens where the rail sits under the page
  render();                                                                         // drawn
}
function selectNextBad() {                                                          // the first sentence without evidence
  const cov = UI.doc === "cover" ? coverModel() : null, m = resumeModel();          // the letter when it is on screen, else the resume
  const sid = cov && cov.paragraphs ? ((cov.paragraphs.flatMap((p) => p.sentences).find((s) => s.state === "unsupported") || {}).sid)  // the letter's first one
    : m && Object.keys(m.sentences).find((k) => m.sentences[k].state === "unsupported");  // the resume's first one
  if (sid) { select(sid); const el = document.querySelector(`[data-sid="${CSS.escape(sid)}"]`); if (el) el.scrollIntoView({ block: "center" }); }
}
async function makePdfs(blind) {                                                   // the typeset PDFs of the job in view
  const ed = edition(); if (!ed) return;                                            // the job in view, else the general edition
  if (S.engine) { toast(errorInfo(S.engine).msg); return; }                         // the typesetting cannot run here
  const b = ed.builds && ed.builds[docLang()];                                      // the edition as last made
  // a blind edition stays blind and an ordinary one ordinary, unless the switch says otherwise; before the first PDFs the server
  // decides (a resume brought in as a blind edition is made blind)
  const keep = blind === undefined ? (b ? !!b.blind : undefined) : blind;
  await act("/api/v1/jobs/build", { job: ed.id, lang: docLang(), theme: UI.theme, maxPages: UI.maxPages, cover: UI.cover && !!job(), blind: keep });  // started; a letter needs a job
}
function makeBlind(on) {                                                            // the blind edition's switch: the PDFs again, with or without the bars
  const ed = edition(); if (!ed) return;                                            // nothing to make
  UI.blindAsk = { key: ed.id + "|" + docLang(), on };                               // the switch shows what was asked while the PDFs are made
  UI.mode = "typeset";                                                              // the bars are on the typeset pages: show them
  makePdfs(on);                                                                     // made again
}
// What a blind edition leaves out, said where the document would be (src/blind.js cannot cover a file the person made)
const BLIND_NOTES = { blind_no_deck: "The portfolio you made is not in the blind edition: its pages cannot be covered.",
  blind_no_cover: "The cover letter is not in the blind edition: it is written to one company by name.",
  blind_own_file: "The blind edition's resume is typeset from your words: the file you brought in cannot be covered." };
function blindLeft(doc) {                                                           // the note of a document the blind edition left out, or null
  const ed = edition(), b = ed && ed.builds && ed.builds[docLang()];                // the edition as made
  if (!b || !b.blind) return null;                                                  // an ordinary edition leaves nothing out
  if (doc === "cover") return "blind_no_cover";                                     // a blind edition never has a letter
  return doc === "deck" && (b.notes || []).includes("blind_no_deck") ? "blind_no_deck" : null;   // the deck, when it was the person's own
}
function blindBand(b) {                                                             // what a blind edition's pages are, above them
  if (!b || !b.blind) return null;                                                  // an ordinary edition
  const bl = S.blind || {}, typeset = UI.mode === "typeset";                        // the table in use; the view
  const words = [typeset ? t("These are the blind edition's pages: what your table covers is under bars, and the first page carries the blind band.")
    : t("The live canvas shows your words as they are. The blind edition's bars are on the typeset pages."),
    !((bl.counts || {}).mask) ? t("Your table covers nothing yet. Add your own in the inspector's Style tab.") : "",   // an empty table: only the band and the label
    (b.blind_table || "") !== (bl.stamp || "") ? t("Your table changed after these pages were made. Make the PDFs again.") : "",   // the bars are the older table's
    ...(b.notes || []).filter((n) => BLIND_NOTES[n] && n !== "blind_no_cover").map((n) => t(BLIND_NOTES[n]))].filter(Boolean);   // what it left out (the letter is said on its own tab)
  return h("div", { class: "band info", role: "status" }, h("p", { text: words.join(" ") }),
    typeset ? null : h("button", { class: "btn small", onclick: () => { UI.mode = "typeset"; render(); }, text: t("Typeset PDF") }));
}
function ownFileIn(ed, doc = "resume") {                                           // the edition's resume (or letter) is the person's own file in this language
  const b = ed && ed.builds && ed.builds[docLang()];                                // the typeset edition
  if (!b) return false;                                                             // not made yet
  return doc === "cover" ? !!(b.cover && b.cover.own) : doc === "resume" && (b.notes || []).includes("own_file");   // the build said so
}
function writeBand(m) {                                                             // the resume's state of writing, and the button that writes it
  const ed = edition(), d = m.draft, tk = ed ? task("write:" + ed.id) : {};         // the edition, its draft, the writing now
  if (!ed || (job() && job().locked)) return null;                                  // nothing to write for: no edition, or it was submitted
  if ((ed.own || []).includes(docLang()) || ownFileIn(ed)) return null;            // the person's own edition or file: written already, printed as it is
  if (tk.state === "running" || task("tailor:" + ed.id).state === "running") return h("div", { class: "band ai" }, pill("busy", t("Writing the resume from your evidence")), h("span", { class: "hint", text: t("This can take several minutes.") }));  // shown while it runs, on its own or as part of tailoring
  const error = tk.state === "error" ? band(tk.error.code, { retry: () => writeResume(ed.id) }) : null;  // why the last try stopped
  const own = d && d.own;                                                           // this edition's own draft
  if (d && d.stale) return h("div", { class: "band" }, h("p", { text: t("Your facts changed after this was written. Write it again to use them.") }),  // the facts moved on
    agentOn() ? h("button", { class: "btn small", onclick: () => writeResume(ed.id), text: t("Write it again") }) : null);
  if (own || !agentOn()) return error;                                              // written for this edition, or no agent to write it
  const words = d ? t("This is your general resume. Write it for this job, from the same facts.") : t("Sentences straight from your facts.");
  return h("div", { class: "band offer" }, h("p", { text: words }), sentLine(true, job() ? t("Writing sends your facts and the posting to the agent.") : t("Writing sends your facts to the agent.")),  // what it does; what it sends on hover
    h("button", { class: "btn small", onclick: () => writeResume(ed.id), text: t("Write the resume") }), error);
}
function writeResume(jid) { return act("/api/v1/jobs/write", { job: jid, lang: docLang() }); }  // the task starts; the band follows it
async function lockJob(jid) {                                                       // keep exact copies of what was sent
  const r = await act("/api/v1/jobs/lock", { job: jid, lang: docLang() });          // refused when a sentence lacks evidence
  if (r && r.locked) toast(t("Locked. Exact copies of what you submitted are kept with this job."));
}
async function exportPdfs() {                                                       // copies on the Desktop
  const ed = edition(); if (!ed) return;                                            // the job in view, else the general edition
  const r = await act("/api/v1/jobs/export", { job: ed.id, lang: docLang() });      // refused when a sentence lacks evidence
  if (r && r.exported) toast([r.exported.length ? t("On your Desktop: {names}", { names: r.exported.join(", ") }) : t("Make the PDFs first."),   // what went
    ...(r.refused || []).map((x) => refusedWords(x.why))].filter(Boolean).join(" "));   // and a Word or PowerPoint file that stayed home, with why
}
let lastHit = { sid: "", at: 0 };                                                   // the last click on a sentence: the first click redraws the canvas, so a browser's own double click would lose its target
function editInPlace(sid, tries = 12) {                                             // type over a sentence where it stands on the page
  const rec = sentenceOf(sid), el = document.querySelector(`#canvas .s[data-sid="${CSS.escape(sid)}"]`);  // its record and its words on the page
  if (!rec || sid.startsWith("cover.")) return;                                     // only the resume's sentences can be changed
  if (rec.locked) { toast(errorInfo("locked").msg); return; }                       // said plainly
  if (!el) { if (tries) setTimeout(() => editInPlace(sid, tries - 1), 50); return; }  // the pages are still being laid out
  UI.inplace = sid;                                                                 // the canvas is not redrawn under the caret
  el.textContent = rec.text;                                                        // the words with their == marks, as the inspector's form has them
  el.setAttribute("contenteditable", "plaintext-only");                             // plain words only, nothing pasted with its own style
  el.classList.add("typing");                                                       // it looks like a field
  el.focus();                                                                       // the keyboard goes here
  const range = document.createRange(); range.selectNodeContents(el);               // every word of it
  const sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(range);    // selected, ready to be typed over
  const finish = async (save) => {                                                  // Enter or leaving the sentence saves, Esc puts it back
    if (UI.inplace !== sid) return;                                                 // already finished
    UI.inplace = null;                                                              // the canvas may be redrawn again
    const text = el.textContent.trim();                                             // the new words
    el.removeAttribute("contenteditable");                                          // a sentence again
    UI.sel = sid;                                                                   // saveSentence writes the selected sentence
    if (save && text && text !== rec.text) await saveSentence(text);                // checked against the evidence there
    $("canvas")._key = null; render();                                              // drawn from the model again
  };
  el.addEventListener("keydown", (e) => {                                           // the keys that end the typing
    e.stopPropagation();                                                            // the page's own keys wait
    if (e.isComposing) return;                                                      // a Korean syllable being put together: its Enter ends the syllable, not the edit
    if (e.key === "Enter") { e.preventDefault(); el.blur(); }                       // saved through blur, once
    if (e.key === "Escape") { e.preventDefault(); finish(false).then(() => {}); }   // put back
  });
  el.addEventListener("blur", () => finish(true), { once: true });                  // leaving it saves
}
document.addEventListener("click", (e) => {                                         // a sentence on the canvas
  const s = e.target.closest && e.target.closest(".s[data-sid]");                   // the sentence clicked
  if (!s || s.isContentEditable) return;                                            // elsewhere, or moving the caret inside the sentence being typed
  e.preventDefault();                                                               // no text selection jump
  const sid = s.dataset.sid, again = lastHit.sid === sid && Date.now() - lastHit.at < 450;  // the second click of a double click
  lastHit = { sid, at: Date.now() };                                                // remembered
  select(sid);                                                                      // its evidence
  if (again) editInPlace(sid);                                                      // and the words, where they stand
});
document.addEventListener("keydown", (e) => {                                       // Enter or Space on a sentence
  const s = e.target.closest && e.target.closest(".s[data-sid]");                   // the focused sentence
  if (!s || s.isContentEditable) return;                                            // elsewhere, or typing in it
  if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(s.dataset.sid); }  // as a click
  if (e.key === "F2") { e.preventDefault(); select(s.dataset.sid); editInPlace(s.dataset.sid); }  // as a double click
});
