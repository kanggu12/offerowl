// The name does not start with build_ on purpose: build_*.js files are document scripts that a pipeline may smoke-run without arguments.
// Generic path: a career-description resume from one profile file (docs/profile.schema.md, "generic path fields").
// It uses the same layout functions (layout.js), themes and JD two-layer options as the author's editions, and since phase 2 the
// same parts: overview timeline and hierarchy figures, overview cards, selected project cards, a career summary with logos,
// place, department and tenure, an education table with logos, core competencies with their evidence projects, the skills
// table, company bands with logo, badge and description, structured sections (dated lines, tables, groups), about-me bands,
// motivation and a name footer.
//   node src/generic_form.js <profile.json> [job.json]
//   job fields: out, lang ("ko"|"en"), theme, skillsFocus, skillsStrong, skillsHighlight, skillsEdit, competencyWeak,
//   competencyDrop, projectOrder, motivation, photo, sections (titles to include, in order), tenure (false hides it),
//   titleView ("full" reads a role's long title)
// Section order follows the author's editions: header, headline and intro, overview, career summary, education,
// core competencies, skills, professional experience, other sections, about me, motivation.
const fs = require("fs");               // file checks
const path = require("path");           // paths
const L = require("./layout");          // the layout engine (shared with the author's editions)
const G = require("./generic_profile"); // one profile loader for the resume, deck and figures

// Section names per language. The faint right-hand label is English in both editions, as on the author's editions
const LABEL = {
  ko: { career: "경력요약", skills: "보유기술", detail: "상세경력사항", edu: "학력사항", cat: "분류", tech: "기술",
        org: "회사(소재)", period: "기간", dept: "부서 / 직급", role: "직무(포지션)", tenure: "재직", school: "학교", major: "전공",
        degree: "학위와 비고", overview: "개요", highlights: "대표 프로젝트", comp: "핵심역량", about: "자기소개",
        motivation: "지원 동기", total: "총경력", phone: "연락처", email: "이메일", location: "거주지", info: "인적사항" },
  en: { career: "Career Summary", skills: "Technical Skills", detail: "Professional Experience", edu: "Education", cat: "Category", tech: "Skills",
        org: "Company (Location)", period: "Period", dept: "Department / Title", role: "Role", tenure: "Tenure", school: "School", major: "Major",
        degree: "Degree", overview: "Overview", highlights: "Selected Projects", comp: "Core Competencies", about: "About Me",
        motivation: "Motivation", total: "total", phone: "Phone", email: "Email", location: "Location", info: "Personal" },
};

// Column widths for a table from its content: wider columns for longer text, every column at least a minimum,
// the sum equal to the body width (layout.js stops on any other sum)
function autoWidths(head, rows, fixed) {
  const W = L.CONTENT_W;                                                 // body width in twips
  if (fixed) {                                                           // the profile may give fractions or twips
    const tw = fixed.map(f => f <= 1 ? Math.round(f * W) : f);
    tw[tw.length - 1] = W - tw.slice(0, -1).reduce((a, b) => a + b, 0); // the last column takes the rounding
    return tw;
  }
  const len = s => [...String(s || "")].reduce((a, c) => a + (/[ㄱ-힣]/.test(c) ? 2 : 1), 0);   // Hangul is about two Latin letters wide
  const n = head.length;                                                 // number of columns
  const need = head.map((h, i) => Math.max(len(h), ...rows.map(r => Math.min(60, len(r[i])))));   // the longest cell, capped
  const min = 900;                                                       // no column narrower than this (about 6 Hangul characters)
  const sum = need.reduce((a, b) => a + b, 0) || 1;
  const w = need.map(x => Math.max(min, Math.round(W * x / sum)));       // proportional, floored
  const over = w.reduce((a, b) => a + b, 0) - W;                         // the floor may push the sum over the width
  const widest = w.indexOf(Math.max(...w));                              // take the excess from the widest column
  w[widest] -= over;
  return n ? w : [];
}

function build(profilePath, cfg = {}) {
  const lang = cfg.lang || "ko", T = LABEL[lang];                        // section names of the edition
  if (!T) throw new Error("lang must be ko or en");
  const prof = G.load(profilePath, lang, cfg);                           // normalized profile for this language
  const P = prof.person, S = prof.summary || {};
  const W = L.CONTENT_W, ch = [];                                        // body width, the document's paragraphs
  L.setFont("Pretendard");                                               // the author's career-description font
  L.setTheme(cfg.theme || "navy");                                       // theme (RESUME_THEME, RESUME_THEME_FILE win)
  L.setLangKo(lang === "ko");
  // Names: the English edition puts the English name first (the author's English editions), the Korean edition the Korean name
  const [N1, N2] = lang === "en" && P.name_en ? [P.name_en, P.name] : [P.name, P.name_en || ""];
  // Footer: name and page number only (a document-kind word is not repeated on every page).
  // The Korean edition adds the English name after the Korean one; the English edition shows the English name alone.
  // cfg.footerLabel keeps the older footer (a label left, the page right) for editions already submitted with it
  if (cfg.footerLabel) L.setFooterLabel(cfg.footerLabel);
  else L.setFooterName(N1, lang === "ko" ? N2 || null : null);
  const out = cfg.out || path.basename(profilePath, ".json");            // output name (figure and tile names too)
  const figDir = path.join(__dirname, "..", "output", "_fig_generic");   // generic_figs.py writes here before the build
  const fig = kind => path.join(figDir, `${out}_${kind}${lang === "en" ? "_en" : ""}.png`);
  const tile = id => { const f = path.join(figDir, `${out}_logo_${id}.png`); return id && fs.existsSync(f) ? f : null; };   // logo tiles are language-free
  // Section heading. The faint English label on the right is for the Korean edition only; an English title needs no echo
  const sec = (title, note, en) => L.fsec(title, note, lang === "ko" ? en : null);

  // Header: name, English name, tagline, contact rows (personal info and location first, as on the author's editions)
  const contacts = [];
  if (P.info) contacts.push([T.info, P.info]);
  if (P.location) contacts.push([T.location, P.location]);
  if (P.phone) contacts.push([T.phone, P.phone]);
  contacts.push([T.email, P.email, "mailto:" + P.email]);
  for (const l of P.links || []) contacts.push(l);                       // [label, shown text, address]
  ch.push(...[].concat(L.fheader(N1, N2, P.tagline || "", contacts, cfg.photo || null)));
  // Headline: a line break in the text is kept (the author breaks a long English headline after its colon so no word is left alone)
  if (S.headline) {
    const ho = { size: 24, bold: true, color: L.INK };
    const runs = String(S.headline).split("\n").map((t, i) => L.run(t, { ...ho, br: i ? 1 : 0 }));
    ch.push(L.p(runs.length > 1 ? runs : S.headline, { ...ho, before: 160, after: 60 }));
  }
  if (S.intro && typeof S.intro === "string") ch.push(L.prose(S.intro));

  // Overview: timeline figure, two-column cards (summary.cards, an even count) and selected project cards (summary.highlights)
  const cards = S.cards || [], hl = S.highlights || [];
  hl.forEach((c, i) => {                                                 // a malformed card crashed deep inside the layout engine
    if (!c || typeof c !== "object" || !c.title || !Array.isArray(c.rows) || !c.rows.every(r => Array.isArray(r) && r.length >= 2))
      throw new Error(`summary.highlights[${i}] must be { title, where, rows: [[label, text], ...] }`);
  });
  if (fs.existsSync(fig("timeline")) || cards.length || hl.length) {
    ch.push(sec(T.overview, null, "OVERVIEW"));
    if (fs.existsSync(fig("timeline"))) ch.push(L.fimage(fig("timeline"), { after: 20 }));
    if (cards.length) {
      if (cards.length % 2) throw new Error("summary.cards needs an even count (two per row)");
      ch.push(L.fcards(cards));
    }
    if (hl.length) {
      if (hl.length > 4) throw new Error("summary.highlights takes four at most (one row)");
      ch.push(L.tcap(T.highlights));
      ch.push(L.fhighlights(hl.map(c => ({ ...c, where: c.where || "" }))));
    }
  }

  // Project order: the job's projectOrder (ids from the JD analysis) first in that order, the rest as written
  const order = cfg.projectOrder || [];
  const ordered = ps => [...ps].map((p, i) => [p, i]).sort((x, y) => {
    const a = order.indexOf(x[0].id), b = order.indexOf(y[0].id);
    return (a < 0 ? 1e9 : a) - (b < 0 ? 1e9 : b) || x[1] - y[1];
  }).map(x => x[0]);
  const roles = prof.roles;                                              // newest first (the loader sorts)
  const logoCell = (text, id) => {                                       // a name cell with the logo on its left and grey lines below
    const f = tile(id);
    return f ? { t: text, logoLeft: f, subSize: 16 } : text;
  };
  const anyRoleLogo = roles.some(r => tile(r.logoId));                   // logo columns need a wider name column

  // Career summary: period, company with place (and note), department / title, role, tenure. Total tenure next to the title
  if (roles.length) {
    const showTenure = roles.some(r => r.tenure);
    ch.push(sec(T.career, prof.total && showTenure ? `  (${T.total} ${prof.total})` : null, "CAREER SUMMARY"));
    const anyDept = roles.some(r => r.dept);
    const cols = [T.period, T.org, ...(anyDept ? [T.dept] : []), T.role, ...(showTenure ? [T.tenure] : [])];
    // Column widths measured on the author's editions (Korean with logos: period 1850, company 2850, department 2600, role 2100;
    // English: 1700, 3300, 2550, 1650, so a long university name stays on one line). cfg.widths.career overrides
    const full = lang === "en" ? [1700, 3300, 2550, 1650] : anyRoleLogo ? [1850, 2850, 2600, 2100] : [1850, 2400, 3000, 2100];
    const preset = anyDept
      ? (showTenure ? full : [full[0], full[1] + 350, full[2] + 300])
      : (showTenure ? [full[0], full[1] + 750, full[2] + full[3] - 750] : [full[0], full[1] + 1350]);
    const widths = (cfg.widths && cfg.widths.career) || [...preset, W - preset.reduce((a, b) => a + b, 0)];
    ch.push(L.ftable(widths, roles.map(r => [
      r.period,
      logoCell([r.org, [r.place, r.note].filter(Boolean).join(", ")].filter(Boolean).join("\n"), r.logoId),
      ...(anyDept ? [r.dept || ""] : []),
      r.title || "",
      ...(showTenure ? [r.tenure || ""] : []),
    ]), { split: true, head: cols, align: ["c", "l", "l", "l", "c"].slice(0, cols.length - 1).concat(showTenure ? ["c"] : ["l"]) }));
  }

  // Education: period, school (with a grey second line), major (with a sub major), degree and notes
  if (prof.education.length) {
    ch.push(sec(T.edu, null, "EDUCATION"));
    const anyEduLogo = prof.education.some(e => tile(e.logoId));
    // Measured on the author's editions: Korean 1650, 3200, 3000 with logos; English 1630, 3530, 2715 so the long graduate school
    // name fits one line. cfg.widths.education overrides
    const preset = lang === "en" ? [1630, 3530, 2715] : anyEduLogo ? [1650, 3200, 3000] : [1650, 2850, 3300];
    const widths = (cfg.widths && cfg.widths.education) || [...preset, W - preset.reduce((a, b) => a + b, 0)];
    ch.push(L.ftable(widths, prof.education.map(e => [
      e.period,
      logoCell([e.school, e.sub].filter(Boolean).join("\n"), e.logoId),
      [e.major, e.majorSub].filter(Boolean).join("\n"),
      [e.degree, e.note].filter(Boolean).join("\n"),
    ]), { split: true, head: [T.period, T.school, T.major, T.degree], align: ["c", "l", "l", "l"] }));
  }

  // Core competencies: hierarchy figure and competency bullets. Each competency ends with its evidence projects in parentheses.
  // competencyWeak moves names to the back (JD two layers, nothing is dropped or faded); competencyDrop leaves names out
  const weak = cfg.competencyWeak || [], drop = cfg.competencyDrop || [];
  const comps = prof.competencies.filter(c => !drop.includes(c.name));
  const unknown = [...weak, ...drop].filter(w => !prof.competencies.some(c => c.name === w));
  if (unknown.length) throw new Error("competencyWeak or competencyDrop names a competency the profile does not have: " + unknown.join(", "));
  if (fs.existsSync(fig("stack")) || comps.length) {
    ch.push(sec(T.comp, null, "CORE COMPETENCIES"));
    if (fs.existsSync(fig("stack"))) ch.push(L.fimage(fig("stack"), { after: 80 }));
    [...comps.filter(c => !weak.includes(c.name)), ...comps.filter(c => weak.includes(c.name))]
      .forEach(c => ch.push(L.fbul(c.name, c.text + (c.evidence.length ? ` (${c.evidence.join(", ")})` : ""), { after: 50, weak: weak.includes(c.name) })));
  }

  // Skills table (JD layers: skillsFocus orders categories, skillsStrong bolds names, skillsHighlight marks a few of those)
  if (prof.skills.length) {
    ch.push(sec(T.skills, null, "TECHNICAL SKILLS"));
    const rows = prof.skills.map(s => [s.category, (s.items || []).join(", ")]);
    ch.push(L.ftable([2000, W - 2000], L.focusRows(rows, cfg.skillsFocus, cfg.skillsStrong, cfg.skillsHighlight, cfg.skillsEdit),
      { key: true, split: true, head: [T.cat, T.tech] }));
  }

  // Professional experience: company band (logo, name, badge, place, period and tenure), department line, grey description,
  // project bullets 'Title (period): summary' where ==phrase== is the yellow highlight
  if (roles.length) ch.push(sec(T.detail, null, "PROFESSIONAL EXPERIENCE"));
  // layout.js draws a badge next to a logo with src/badge.py; without that file the badge stays off rather than crashing
  const badgeOk = fs.existsSync(path.join(__dirname, "badge.py"));
  for (const r of roles) {
    const logo = tile(r.logoId);
    const band = L.fband(r.org, r.period + (r.tenure ? ` (${r.tenure})` : ""), { boldRight: true, title: r.titleLong || r.title, place: r.place,
      logo, badge: logo && !badgeOk ? "" : r.badge });
    ch.push(...[].concat(band));
    const sub = r.sub || [[r.dept, r.title].filter(Boolean).join(" / "), r.context].filter(Boolean).join(", ");
    if (sub) ch.push(L.fsub(sub));
    if (r.desc) ch.push(L.p(r.desc, { size: 16, color: L.GREY, after: 60, keepNext: true }));   // kept with the first item
    for (const x of ordered((r.projects || []).filter(x => x.resume !== false))) {   // resume: false keeps a deck-only project out
      const head = x.title + (x.period ? " (" + x.period + ")" : "");
      // A project without a summary (a ledger that has not been drafted yet) shows its title only, without a dangling colon
      ch.push(x.summary ? L.fbul(head, x.summary, { after: 90 }) : L.fbul("", head, { after: 50 }));
    }
  }

  // Other sections: items (bullets), lines ([main, org, date] dated lines), rows with head (a table), groups of those under
  // captions, or the tables and bullets of a ledger markdown body
  const block = b => {
    if (b.caption) return [L.tcap(b.caption)];
    if (b.item) return [L.fbul("", b.item, { after: 40 })];
    if (b.table) return b.table.rows.length ? [L.ftable(autoWidths(b.table.head, b.table.rows, b.widths), b.table.rows, { split: true, head: b.table.head })] : [];
    return [];
  };
  // A table cell is text or { t, bold, accent }: accent draws the text in the theme's accent color (a first-author mark, say)
  const cell = c => (c && typeof c === "object" ? { t: String(c.t ?? ""), bold: !!c.bold, ...(c.accent ? { color: L.accent2() } : {}) } : String(c ?? ""));
  const text = c => (c && typeof c === "object" ? String(c.t ?? "") : String(c ?? ""));   // the cell's text for column widths
  const bodyOf = s => [
    ...(s.items || []).map(it => L.fbul("", it, { after: 40 })),
    // Dated lines keep together within a group so one line never drops alone to the next page
    ...(s.lines || []).map((l, i, all) => L.fline(l[0], l[1] || "", l[2] || "", i < all.length - 1)),
    ...(s.rows && s.rows.length ? [L.ftable(autoWidths(s.head || s.rows[0].map(() => ""), s.rows.map(r => r.map(text)), s.widths), s.rows.map(r => r.map(cell)),
      { split: true, ...(s.head ? { head: s.head } : {}), ...(s.align ? { align: s.align } : {}) })] : []),
    ...(s.blocks || []).flatMap(block),
    ...(s.note ? [L.p(s.note, { size: 16, color: L.GREY, before: 50, after: 40 })] : []),   // a grey note under a table or list
  ];
  for (const s of prof.sections) {
    if (!s.resume) continue;                                             // the profile marks sections that stay out of resumes
    const body = s.groups ? s.groups.flatMap(g => [L.tcap(g.title), ...bodyOf(g)]) : bodyOf(s);
    if (!body.length) continue;                                          // an empty section gets no heading
    ch.push(sec(s.title, null, (s.title_en || "").toUpperCase()));
    ch.push(...body);
  }

  // About me: stage bands joined by a thin rail (about: [[title, paragraph or paragraphs], ...]); an entry { quote, text } is a
  // boxed statement with a small heading (the author's 'how I work' box) placed where it is listed
  const about = prof.about || [];
  if (about.length) {
    ch.push(sec(T.about, null, "ABOUT ME"));
    for (const item of about) {
      if (item && !Array.isArray(item) && item.quote) { ch.push(...[].concat(L.fquote(item.quote, item.text || ""))); continue; }
      const [t, body] = item;
      ch.push(L.fband(t, "", { before: 100, rail: true }));
      [].concat(body).forEach(b => ch.push(L.prose(b, { rail: true })));
    }
  }
  // Motivation: the job's motivation first (it differs per application), else the profile's
  const motive = cfg.motivation || prof.motivation;
  if (motive) {
    ch.push(sec(T.motivation, null, "MOTIVATION"));
    [].concat(motive).forEach(b => ch.push(L.prose(b)));
  }

  L.render(ch, path.join(__dirname, "..", "output", out + ".docx"));
}

module.exports = build;
if (require.main === module) {                                           // command line
  const [prof, cfgPath] = process.argv.slice(2);
  if (!prof) { console.error("usage: node src/generic_form.js <profile.json> [job.json]"); process.exit(1); }
  build(prof, cfgPath ? JSON.parse(fs.readFileSync(cfgPath, "utf-8")) : {});
}
