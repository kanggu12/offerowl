// The profile loader.
// The resume (resume_form.js), the deck (deck_slides.js) and the figures (overview_figures.py) all read the profile through this
// one module, so the three documents cannot drift apart on names, periods, tenure or logos.
//
// It accepts two shapes of the same schema (resume-profile/0.1):
//   1. the plain fields (docs/DOCUMENTS.md "Profile fields": roles[].org, start, end, projects[].summary ...);
//   2. the ledger form (roles[].career.{start, end, ko, en}, education[].{ko, en}, service.{ko, en},
//      sections[].body_md). The loader turns it into plain fields.
// Any text field may be a language pair { ko, en }; the loader picks the build language and stops when it is missing.
//
//   node src/profile_loader.js <profile.json> [ko|en]     prints the normalized profile as JSON (overview_figures.py reads it)
const fs = require("fs");     // read the profile and probe asset files
const path = require("path"); // resolve asset paths next to the profile

const LANGS = ["ko", "en"];   // the languages a language pair may hold
// A role's type (roles[].type, src/record.py ROLE_TYPES): full-time when the profile says nothing. Only employment counts toward a
// career's length, its total and the time printed beside each job; an internship, freelance work and volunteering print under
// their own names
const ROLE_TYPES = ["full-time", "part-time", "contract", "intern", "freelance", "volunteer"];
const EMPLOYED = ["full-time", "part-time", "contract"];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];   // a year and month as an English resume writes it
function roleType(r) { const t = String((r && r.type) || "").toLowerCase(); return ROLE_TYPES.includes(t) ? t : "full-time"; }
// A list's kind (sections[].kind), else read from its title: a profile written before lists had kinds names them in words
function sectionKind(s) {
  if (s && s.kind) return s.kind;                                        // as written
  const t = String((s && (s.title_en || s.title)) || "") + " " + String((s && s.title) || "");   // its names
  if (/활동|activit/i.test(t)) return "activity";
  if (/봉사|volunteer/i.test(t)) return "volunteer";
  if (/면허|licen/i.test(t)) return "licence";
  if (/자격|certif/i.test(t)) return "certificate";
  if (/어학|외국어|language/i.test(t)) return "language";
  if (/교육|이수|training|course/i.test(t)) return "training";
  if (/수상|award|honou?r/i.test(t)) return "award";
  return "other";
}

// True when v is a language pair: a plain object whose keys are all language codes (at least one).
// Objects that merely contain a ko or en key next to other keys (a ledger's career block) are not pairs.
function isPair(v) {
  if (!v || typeof v !== "object" || Array.isArray(v)) return false;   // only plain objects can be pairs
  const keys = Object.keys(v);                                          // the object's keys
  return keys.length > 0 && keys.every(k => LANGS.includes(k));         // every key is a language code
}

// Pick the build language out of a value, deeply. Arrays and objects are walked; pairs collapse to one language.
// A pair without the build language stops the build with the field path, so an English edition never silently loses a section.
function pickDeep(v, lang, where) {
  if (isPair(v)) {                                                      // a language pair
    if (!(lang in v)) throw new Error(`${where} has no ${lang} text (translate it or write it in the profile)`);
    return pickDeep(v[lang], lang, where);                              // the chosen text may itself hold nested pairs
  }
  if (Array.isArray(v)) return v.map((x, i) => pickDeep(x, lang, `${where}[${i}]`));   // walk lists
  if (v && typeof v === "object")                                       // walk plain objects key by key
    return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, pickDeep(x, lang, `${where}.${k}`)]));
  return v;                                                             // strings, numbers, null stay as they are
}

// Year-month to a fractional year: '2022.03', '2022-03', '2022/3', '2022년 3월', '2022'. NaN when unreadable.
function ym(s) {
  const m = String(s || "").match(/((?:19|20)\d{2})(?:\s*[.\-/년]\s*(\d{1,2}))?/);   // year and optional month
  if (!m) return NaN;                                                    // not a date
  const mon = m[2] && +m[2] >= 1 && +m[2] <= 12 ? +m[2] : 1;             // month, January when missing or invalid
  return +m[1] + (mon - 1) / 12;                                         // fractional year
}

// Months between two year-months, counting both the first and the last month.
// end null means the role is ongoing, so it counts up to the current month.
function monthsBetween(start, end) {
  const a = ym(start);                                                   // start as a fractional year
  const now = new Date();                                                // today for ongoing roles
  const b = end === null ? now.getFullYear() + now.getMonth() / 12 : ym(end);   // end, or this month when ongoing
  if (!Number.isFinite(a) || !Number.isFinite(b) || b < a) return null;  // unknown or reversed periods have no tenure
  return Math.round((b - a) * 12) + 1;                                   // inclusive month count
}

// Tenure text: '2년 3개월' or '2 yrs 3 mos'. One month short of a year still reads in months
function tenureText(months, lang) {
  if (!months) return "";                                                // no tenure for unknown periods
  const y = Math.floor(months / 12), m = months % 12;                    // whole years and leftover months
  if (lang === "en") {                                                   // English abbreviations
    const ys = y ? `${y} ${y === 1 ? "yr" : "yrs"}` : "", ms = m ? `${m} ${m === 1 ? "mo" : "mos"}` : "";
    return [ys, ms].filter(Boolean).join(" ");
  }
  return [y ? `${y}년` : "", m ? `${m}개월` : ""].filter(Boolean).join(" ");   // Korean years and months
}

// Normalize one side of a period: 'YY.MM' becomes '20YY.MM', a full 'YYYY.MM(.DD)' keeps year and month.
// prevYear lets a short second side 'MM.DD' (after a first side with a day) inherit the first side's year.
function normSide(s, prevYear, firstHadDay) {
  const t = String(s || "").trim();                                      // the side as text
  let m = t.match(/^((?:19|20)\d{2})[.\-/](\d{1,2})(?:[.\-/]\d{1,2})?$/); // four-digit year form
  if (m) return { text: `${m[1]}.${m[2].padStart(2, "0")}`, year: m[1], day: /[.\-/]\d{1,2}[.\-/]\d{1,2}$/.test(t) };
  m = t.match(/^(\d{2})[.\-/](\d{1,2})([.\-/]\d{1,2})?$/);               // two-part or three-part short form
  if (m && firstHadDay && prevYear && !m[3]) return { text: `${prevYear}.${m[1].padStart(2, "0")}`, year: prevYear, day: true };   // MM.DD
  if (m) return { text: `20${m[1]}.${m[2].padStart(2, "0")}`, year: `20${m[1]}`, day: !!m[3] };   // YY.MM(.DD)
  m = t.match(/^((?:19|20)\d{2})$/);                                     // a bare year
  if (m) return { text: m[1], year: m[1], day: false };
  return { text: t, year: prevYear, day: false };                        // anything else is shown as written
}

// A normalized year and month in the edition's date style: '2022.03' as written, or 'Mar 2022' (an English resume's way).
// Anything else (a bare year, words) stays as it is
function styleDate(text, style) {
  const m = style === "Mar 2022" && String(text).match(/^((?:19|20)\d{2})\.(\d{2})$/);   // a year and a month
  return m && +m[2] >= 1 && +m[2] <= 12 ? `${MONTHS[+m[2] - 1]} ${m[1]}` : text;
}

// Normalize a period string like '26.04 ~ 26.06' or '2023.08' and join with the language's range mark
// (Korean '~', English '-'), each side in the edition's date style
function normPeriod(p, lang, style) {
  if (!p) return "";                                                     // no period
  if (/,/.test(String(p))) return String(p);                             // several ranges are already written out; keep them as given
  const parts = String(p).split(/\s*[~–—]\s*|\s+-\s+/);       // split on the range mark
  const a = normSide(parts[0], null, false);                             // first side
  const out = [a.text];                                                  // normalized sides
  if (parts.length > 1) out.push(normSide(parts[1], a.year, a.day).text);   // second side may inherit the year
  if (out.length === 2 && out[0] === out[1]) out.pop();                  // '2026.05 ~ 2026.05' reads as one month
  return out.map(x => styleDate(x, style)).join(lang === "en" ? " - " : " ~ ");   // the edition's range mark
}

// A role or education period from start and end: end null means ongoing ('재직 중' or 'Present'), an empty or missing end means unknown
function periodOf(start, end, lang, nowWord, style) {
  if (!start) return "";                                                 // nothing known
  const mark = lang === "en" ? " - " : " ~ ";                            // range mark of the edition
  return (styleDate(normSide(start).text, style) + mark + (end === null ? nowWord : end ? styleDate(normSide(end).text, style) : "")).trimEnd();   // an open end reads '2023.03 ~'
}

// The months of employment, two jobs held at once counted once: the roles that count (EMPLOYED) with a known length
function employedMonths(roles) {
  const now = new Date(), here = now.getFullYear() * 12 + now.getMonth();   // this month, for an ongoing job
  const spans = roles.filter(r => EMPLOYED.includes(r.type) && r.months).map(r => {   // [first month, last month]
    const a = Math.round(ym(r.start) * 12);                              // its first month
    return [a, r.end === null ? here : Math.round(ym(r.end) * 12)];       // its last, or this month
  }).sort((x, y) => x[0] - y[0]);                                        // by their start
  let total = 0, end = -Infinity;                                        // months counted; the last month counted so far
  for (const [a, b] of spans) {                                          // in order
    if (a <= end) { if (b > end) { total += b - end; end = b; } continue; }   // only the months after what is counted
    total += b - a + 1; end = b;                                         // both ends counted
  }
  return total;
}

// The span of a role's projects, for a role whose own dates are unknown (one made from a project's fact): '2024.03 ~ 2024.09'
function projectsSpan(projects, lang, style) {
  const sides = [];                                                      // every dated side of every project
  for (const p of projects) for (const s of String(p.rawPeriod || "").split(/\s*[~–—]\s*|\s+-\s+/)) {
    const v = ym(normSide(s).text);                                      // a year and month, read
    if (Number.isFinite(v)) sides.push([v, normSide(s).text]);
  }
  if (!sides.length) return "";                                          // no project says when
  sides.sort((x, y) => x[0] - y[0]);                                     // earliest first
  const [a, b] = [sides[0][1], sides[sides.length - 1][1]];              // the first and the last
  return a === b ? styleDate(a, style) : styleDate(a, style) + (lang === "en" ? " - " : " ~ ") + styleDate(b, style);
}

// Resolve an asset path written in the profile: absolute, next to the profile, or under the repository root
function asset(p, profileDir) {
  if (!p || typeof p !== "string") return null;                          // no asset given
  const tries = [p, path.join(profileDir, p), path.join(__dirname, "..", p)];   // the places an asset may live
  return tries.find(x => path.isAbsolute(x) && fs.existsSync(x)) || null;   // the first that exists
}

// A logo spec: an image path, or a monogram { text, color } that overview_figures.py draws as a tile
function logoSpec(v, key, assets, profileDir) {
  if (v && typeof v === "object" && v.text) return { monogram: String(v.text), color: v.color || null };   // drawn initials
  const file = asset(typeof v === "string" ? v : null, profileDir) ||   // an explicit image path
    (assets.logos && key ? ["png", "jpg", "jpeg", "webp"].map(e => asset(path.join(assets.logos, `${key}.${e}`), profileDir)).find(Boolean) : null);   // a logo folder keyed by role
  return file ? { file } : null;                                         // no logo when nothing was found
}

// Split a ledger-style education title 'Degree  School' (two spaces) into its two parts
function splitTitle(t) {
  const parts = String(t || "").split(/\s{2,}/);                         // a ledger separates with two spaces
  return parts.length > 1 ? { degree: parts[0], school: parts.slice(1).join(" ") } : { degree: "", school: parts[0] || "" };
}

// Person name cleanup: a ledger may write '홍 길 동 (Gil-Dong Hong)'. Single Hangul syllables spaced apart are joined,
// and a Latin name in parentheses becomes name_en when the profile does not give one
function cleanName(name, nameEn) {
  let n = String(name || "").trim(), en = nameEn || "";                   // the name as written and the English name
  const m = n.match(/^(.*?)\s*\(([A-Za-z][A-Za-z .,'-]+)\)$/);           // 'Name (Latin Name)'
  if (m) { n = m[1].trim(); en = en || m[2].trim(); }                    // split off the Latin name
  if (/^[가-힣](\s[가-힣])+$/.test(n)) n = n.replace(/\s/g, "");          // '홍 길 동' to '홍길동'
  return { name: n, name_en: en };
}

// Markdown body of a ledger section to blocks: tables (head and rows), bullet items and sub captions.
// HTML comments, prose notes and links are dropped: a ledger section holds notes for its owner that must not reach a resume
function mdBlocks(md) {
  let text = String(md || ""), was;                                       // drop comments first (they may span lines),
  do { was = text; text = text.replace(/<!--[\s\S]*?-->/g, ""); } while (text !== was);   // until none is left: a comment inside another leaves one
  const blocks = [];                                                     // the blocks in reading order
  let table = null;                                                      // the table being collected
  const cells = ln => ln.trim().replace(/^\||\|$/g, "").split("|").map(c => c.trim().replace(/\*\*(.+?)\*\*/g, "$1").replace(/`/g, ""));   // a table row's cells
  for (const ln of text.split("\n")) {                                   // line by line
    if (/^\s*\|/.test(ln)) {                                             // a table line
      const c = cells(ln);
      if (c.every(x => /^:?-{2,}:?$/.test(x))) continue;                 // the separator row
      if (!table) { table = { head: c, rows: [] }; blocks.push({ table }); }   // the first line is the head
      else table.rows.push(c);                                           // later lines are rows
      continue;
    }
    table = null;                                                        // any other line ends the table
    const h = ln.match(/^#{2,4}\s+(.+)$/);                               // a sub heading
    if (h) { blocks.push({ caption: h[1].trim() }); continue; }
    const b = ln.match(/^\s*[-*]\s+(.+)$/);                              // a bullet item
    if (b && !/https?:\/\//.test(b[1])) blocks.push({ item: b[1].replace(/\*\*(.+?)\*\*/g, "$1").replace(/`/g, "") });   // linked items (press lists) are dropped
  }
  return blocks.filter(x => !x.table || x.table.rows.length);            // tables without rows say nothing
}

// Competencies: [head, body] pairs or { name, text, evidence: [project ids or names] }.
// Evidence names the projects behind a competency, in parentheses at the end of the line (four to six
// competencies, each line with its evidence projects)
function competencies(list, projectIndex) {
  return (list || []).map((c, i) => {
    if (Array.isArray(c)) return { name: c[0], text: c[1] || "", evidence: [] };   // the older pair form
    if (!c || !c.name) throw new Error(`competencies[${i}] needs name`);   // an unnamed competency cannot be ordered or weakened
    const ev = (c.evidence || []).map(e => {                              // evidence ids become short project names
      const p = projectIndex[e];                                          // a project id written in the profile
      return p ? (p.short || p.title) : String(e);                        // otherwise the evidence is a name already
    });
    return { name: c.name, text: c.text || "", evidence: ev };
  });
}

// Load and normalize a profile for one language. cfg is the job config (out name, language)
function load(profilePath, lang = "ko", cfg = {}) {
  const raw = JSON.parse(fs.readFileSync(profilePath, "utf-8"));        // the profile as written
  if (raw.schema !== "resume-profile/0.1") throw new Error("unknown profile schema: " + raw.schema);
  if (!LANGS.includes(lang)) throw new Error("lang must be ko or en");
  const dir = path.dirname(path.resolve(profilePath));                   // assets resolve next to the profile
  const nowWord = lang === "en" ? "Present" : "재직 중";                  // the ongoing end of a role
  const assets = raw.assets || {};                                       // asset folders (logos, photo)

  // Person: name and contacts. The ledger form keeps LinkedIn and Scholar as separate keys; they become links
  const P0 = pickDeep(raw.person || {}, lang, "person");
  const nm = cleanName(P0.name, P0.name_en);
  const WEB = { ko: "웹", en: "Web" };                                    // a page of the person's own on no named site (src/review.py link_of), named in the edition's language
  const links = (P0.links || []).map(l => Array.isArray(l) && ["web", "Web", "웹"].includes(l[0]) ? [WEB[lang] || WEB.en, ...l.slice(1)] : l);   // [label, shown text, address]
  for (const [k, label] of [["linkedin", "LinkedIn"], ["github", "GitHub"], ["scholar", "Scholar"], ["homepage", "Web"]])
    if (P0[k] && !links.some(l => l[0] === label)) links.push([label, String(P0[k]).replace(/^https?:\/\/(www\.)?/, ""), P0[k]]);
  const person = { ...P0, ...nm, links };
  for (const k of ["name", "email"]) if (!person[k]) throw new Error("person." + k + " is missing");

  // Summary blocks shared by the resume and the deck (one source so the two documents say the same thing)
  const S = pickDeep(raw.summary || {}, lang, "summary");

  // Roles: plain fields first, a ledger's career block fills what is missing
  const roles = (raw.roles || []).filter(r => r && (r.org || r.career)).map((r0, ri) => {
    const c = r0.career || {};                                           // a ledger's career block (may be absent)
    const cl = c[lang] || {};                                            // its language half
    const full = c.full ? (c.full[lang] || {}) : {};                     // a longer job title some roles carry
    const r = pickDeep({ ...r0, career: undefined, projects: undefined, context: undefined }, lang, `roles[${ri}]`);   // the role's own text fields
    const key = r.key || c.key || `role${ri + 1}`;                       // a stable key for logos and chapters
    // null end means ongoing, and an empty one says nothing: the panel's facts write "" beside a ledger's career block, whose end must still count
    const start = r.start || c.start || "", end = r.end === null ? null : (r.end || ("end" in c ? c.end : ""));
    const months = monthsBetween(start, end);                            // inclusive tenure in months
    const projects = (r0.projects || []).filter(p0 => !p0.lang || p0.lang === lang).map((p0, pi) => {   // a project written for one language prints in that edition only
      const p = pickDeep(p0, lang, `roles[${ri}].projects[${pi}]`);      // the project's text fields
      return { ...p, id: p.id || `${key}-${pi + 1}`, period: normPeriod(p.period, lang, cfg.dateStyle), rawPeriod: p.period || "",   // periods read the same everywhere
        logo: p0.logo ? logoSpec(p0.logo, null, assets, dir) : null };   // a client logo for the deck's title plate
    });
    const type = roleType(r0);                                           // what kind of work it was
    const counts = EMPLOYED.includes(type);                              // employment: its time is printed and counted
    return {
      ...r, key, start, end, months, type,
      org: r.org || cl.name || r.heading || key,                         // the shown company name
      short: r.short || cl.short || r.org || cl.name || key,             // a short name for evidence, rails and timeline
      title: r.title || cl.role || c.title || "",                        // the role shown in tables and bands
      titleLong: r.titleLong || (full.role) || c.title || r.title || cl.role || "",   // the long title (export: English job title)
      dept: r.dept || cl.dept || "", place: r.place || cl.place || "",
      enName: r.enName || (c.en && c.en.name) || "",                     // the English company name a Korean chapter divider shows under the name
      chart: r.chart || (cfg.titleView === "full" && full.chart) || cl.chart || r.title || cl.role || "",   // the timeline's sub label (cfg.titleView "full" reads the long one)
      badge: "badge" in r ? (r.badge || "") : cl.badge || "",            // a small mark next to the name (co-founder and the like); an empty one written in the profile hides the career's
      note: r.note || "",                                                // a grey second line under the name in the career table
      period: periodOf(start, end, lang, nowWord, cfg.dateStyle) || projectsSpan(projects, lang, cfg.dateStyle),   // the shown period; a role made from a project's fact has its projects' span
      tenure: cfg.tenure === false || !counts ? "" : tenureText(months, lang),   // the shown tenure: employment only
      logo: logoSpec(r0.logo, key, assets, dir),                         // the company logo (image or monogram)
      logoId: "role_" + String(key).replace(/[^\w-]/g, "_"),            // the tile name overview_figures.py writes
      projects,
    };
  });
  // Newest first (by start); equal starts keep the written order
  roles.sort((a, b) => (ym(b.start) || 0) - (ym(a.start) || 0));

  // Work outside employment (projects[]): a study, club, bootcamp, personal or freelance project, printed as Projects and never in
  // the career table or its total. An id is its own, else "projects-<n>" as the engine numbers them (src/record.py PROJECTS_KEY)
  const projects = (raw.projects || []).filter(p0 => p0 && (!p0.lang || p0.lang === lang)).map((p0, pi) => {
    const p = pickDeep(p0, lang, `projects[${pi}]`);                     // its text fields
    return { ...p, id: p.id || `projects-${pi + 1}`, context: p.context || "", kind: p.kind || "",
      period: normPeriod(p.period, lang, cfg.dateStyle) || periodOf(p.start, p.end, lang, lang === "en" ? "Present" : "진행 중", cfg.dateStyle) };
  }).filter(p => p.title || p.summary);                                  // an entry with neither says nothing

  // Project index for evidence lookups (ids and titles)
  const projectIndex = {};
  for (const r of roles) for (const p of r.projects) { projectIndex[p.id] = p; projectIndex[p.title] = p; }
  for (const p of projects) { projectIndex[p.id] = p; projectIndex[p.title] = p; }

  // Education: plain fields, or the ledger form's { key, start, end, logo, ko: { title, sub, chart } }
  const education = (raw.education || []).map((e0, i) => {
    const el = e0[lang] || {};                                           // the ledger's language half
    const e = pickDeep({ ...e0, ko: undefined, en: undefined }, lang, `education[${i}]`);
    const t = splitTitle(el.title);                                      // 'Degree  School' from a ledger
    // A bar that fades out (an unfinished degree) has no end date and is not ongoing: show the start only, like '2023.03 ~'
    const fadeTo = e.fadeTo || e0.chart_fade_to || null, end = fadeTo && e.end === null ? "" : e.end;
    return {
      ...e,
      school: e.school || t.school, degree: e.degree || t.degree,
      major: e.major || el.sub || "", sub: e.sub || "", majorSub: e.majorSub || "", note: e.note || "",
      chart: e.chart || el.chart || [e.degree || t.degree, e.school || t.school].filter(Boolean).join("  "),
      chartTitle: e.chartTitle || el.title || "", chartSub: e.chartSub || el.sub || "",   // the timeline's own labels (shorter than the table)
      timeline: e.timeline !== false,                                    // false keeps an entry (high school) off the timeline
      chartShort: e.chartShort || el.chart_short || "", fadeTo, end,
      period: periodOf(e.start, end, lang, lang === "en" ? "Present" : "재학 중", cfg.dateStyle),
      gpa: e.gpa || "", honors: e.honors || "",                          // printed only when filled
      logo: logoSpec(e0.logo, typeof e0.logo === "string" && !/[./]/.test(e0.logo) ? e0.logo : e0.key, assets, dir),
      logoId: "edu_" + String(e0.key || i + 1).replace(/[^\w-]/g, "_"),   // the tile name overview_figures.py writes
    };
  }).filter(e => e.school || e.degree);                                  // an entry with neither says nothing

  // Service (military or similar): { label, start, end } or the ledger form's { start, end, ko: { chart } }
  let service = null;
  if (raw.service && typeof raw.service === "object" && cfg.service !== false) {   // an edition that leaves it out (an English one) has none
    const s0 = raw.service, sl = s0[lang] || {};
    const s = pickDeep({ ...s0, ko: undefined, en: undefined }, lang, "service");
    service = { label: s.label || sl.chart || "", start: s.start, end: s.end };
  }

  // Sections: item lists, dated lines, tables, groups of those, or a ledger markdown body (tables and bullets only).
  // cfg.sections (a list of titles) picks and orders them; a ledger body is skipped when the profile marks it resume: false
  let sections = (raw.sections || []).filter(s0 => !s0.lang || s0.lang === lang).map((s0, i) => {   // a section written for one language prints in that edition only
    const s = pickDeep(s0, lang, `sections[${i}]`);
    const some = a => (Array.isArray(a) && a.length ? a : null);         // an empty list is no list: it must not hide the ledger body
    const out = { title: s.title, title_en: s.title_en || "", kind: sectionKind(s), items: some(s.items), lines: some(s.lines),
      head: s.head || null, rows: some(s.rows), groups: some(s.groups), widths: s.widths || null, align: s.align || null,
      note: s.note || null, resume: s.resume !== false };
    if (!out.items && !out.lines && !out.rows && !out.groups && s.body_md) out.blocks = mdBlocks(s.body_md);   // ledger body
    return out;
  });
  const skillsLike = /^(기술\s*스택|기술|보유\s*기술|skills?|technical skills|tech stack)$/i;   // a section that repeats the skills table
  if (!Array.isArray(cfg.sections) && (raw.skills || []).length)          // no pick: the skills table already says it once
    sections = sections.filter(s => !skillsLike.test(String(s.title || "").trim()));
  if (Array.isArray(cfg.sections)) {                                     // the job picks sections by title
    const unknown = cfg.sections.filter(t => !sections.some(s => s.title === t));
    if (unknown.length) throw new Error("cfg.sections names sections the profile does not have: " + unknown.join(", "));
    sections = cfg.sections.map(t => sections.find(s => s.title === t));
  }

  return {
    lang, person, summary: S, roles, projects, education, service,
    fullTime: roles.some(r => r.type === "full-time"),                   // a full-time job held: a new graduate's resume opens with the education
    skills: pickDeep((raw.skills || []).filter(s0 => !s0 || !s0.lang || s0.lang === lang), lang, "skills"),   // a row written for one language prints in that edition only
    sections,
    competencies: competencies(pickDeep(raw.competencies || [], lang, "competencies"), projectIndex),
    about: pickDeep(raw.about || [], lang, "about"),
    motivation: pickDeep(raw.motivation || null, lang, "motivation"),
    motivationTitle: pickDeep(raw.motivationTitle || null, lang, "motivationTitle"),   // the person's own name for the last section ("커리어 목표" in a general edition)
    motivationTitleEn: raw.motivationSub || pickDeep(raw.motivationTitle || null, "en", "motivationTitle"),   // the section's small English subtitle: written, or the English name
    totalMonths: employedMonths(roles),                                  // the months of employment shown next to the career summary title, overlaps once
    total: tenureText(employedMonths(roles), lang),
    projectIndex,
  };
}

module.exports = { load, pickDeep, isPair, ym, monthsBetween, tenureText, normPeriod, mdBlocks, roleType, sectionKind, styleDate, employedMonths, EMPLOYED };
if (require.main === module) {                                           // command line: print the normalized profile
  const [prof, lang, cfgPath] = process.argv.slice(2);
  if (!prof) { console.error("usage: node src/profile_loader.js <profile.json> [ko|en] [job.json]"); process.exit(1); }
  const cfg = cfgPath ? JSON.parse(fs.readFileSync(cfgPath, "utf-8")) : {};   // the edition's choices the loader reads (titleView, tenure)
  const out = load(prof, lang || "ko", cfg);
  delete out.projectIndex;                                               // the index repeats projects; the figures do not need it
  process.stdout.write(JSON.stringify(out));
}
