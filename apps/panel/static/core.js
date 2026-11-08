// Offerowl's panel, part 1: small helpers, the API, the state and the words shared by every view.
// The server (apps/api) keeps every file and does every piece of work; this page draws its state and sends each change
// at once (autosave). Text from the person's files is always set as text, never as HTML.
"use strict";                                                                       // catches undeclared names and silent writes early

// ---------------------------------------------------------------- elements

const $ = (id) => document.getElementById(id);                                      // one element by id
function h(tag, props, ...kids) {                                                   // an element with props and children
  const el = document.createElement(tag);                                           // the element
  for (const [k, v] of Object.entries(props || {})) {                               // each prop
    if (v === null || v === undefined || v === false) continue;                     // absent
    if (k === "class") el.className = v;                                            // classes
    else if (k === "text") el.textContent = v;                                      // text, never HTML
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);                // events: onclick ...
    else if (k === "style") el.style.cssText = v;                                   // inline style
    else if (k === "value") el.value = v;                                           // a field's value
    else if (["checked", "disabled", "hidden", "selected", "multiple"].includes(k)) el[k] = !!v;  // booleans
    else el.setAttribute(k, v === true ? "" : String(v));                           // any other attribute
  }
  for (const kid of kids.flat(3)) if (kid !== null && kid !== undefined && kid !== false && kid !== "") el.append(kid);  // children
  const key = props && props["data-key"];                                           // a field the person may be typing in
  if (key && (tag === "input" || tag === "textarea") && typeof UI !== "undefined" && UI.typed[key] !== undefined) el.value = UI.typed[key];  // their words survive a redraw
  return el;                                                                        // callers nest it straight into another h()
}
function fill(el, ...kids) {                                                       // replaceChildren without empty entries
  el.replaceChildren(...kids.flat(3).filter((k) => k !== null && k !== undefined && k !== false && k !== ""));  // null would become the text "null"
  return el;                                                                        // lets callers return fill() in one expression
}
const SVGNS = "http://www.w3.org/2000/svg";                                         // icons are SVG
function icon(name, w) {                                                            // a line icon in Sidenote's hand: a 24 grid, round ends, the text's colour
  const s = document.createElementNS(SVGNS, "svg");                                 // the svg
  const filled = name === "pause";                                                  // the one solid mark
  for (const [k, v] of Object.entries({ viewBox: "0 0 24 24", fill: filled ? "currentColor" : "none", stroke: filled ? "none" : "currentColor", "stroke-width": "1.8",
    "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true", focusable: "false" })) s.setAttribute(k, v);  // outline in the text's colour
  if (w) { s.setAttribute("width", w); s.setAttribute("height", w); }               // a size of its own; else the stylesheet's
  s.innerHTML = ICONS[name] || "";                                                  // fixed paths written here, never data
  return s;                                                                         // ready to put inside a key
}
const ICONS = {                                                                     // every icon of the page: each key that carries one is also labelled
  gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.9 2.9l-.1-.1a1.7 1.7 0 0 0-2.8 1.2V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-2.9-1.2l-.1.1a2 2 0 1 1-2.8-2.9l.1-.1a1.7 1.7 0 0 0-1.2-2.8H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.2-2.9l-.1-.1a2 2 0 1 1 2.9-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.9l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  undo: '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
  edit: '<path d="M21.2 6.8a2.8 2.8 0 0 0-4-4L3.8 16.2 3 21l4.8-.8z"/><path d="m15 5 4 4"/>',   // a pencil: change what is shown
  mail: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-9 5.7a2 2 0 0 1-2 0L2 7"/>',   // an envelope: an email address
  phone: '<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M11 18h2"/>',     // a handset: a phone number
  refresh: '<path d="M20 12a8 8 0 1 1-2.3-5.7"/><path d="M20 4v5h-5"/>',
  pause: '<rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/>',
  stop: '<rect x="6.5" y="6.5" width="11" height="11" rx="1.5"/>',
  close: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
  agent: '<path d="M12 3.5v17M3.5 12h17M6 6l12 12M18 6L6 18"/>',
  make: '<path d="M12 3.5l1.9 5.1 5.1 1.9-5.1 1.9L12 17.5l-1.9-5.1-5.1-1.9 5.1-1.9z"/><path d="M19 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6 6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a13.5 13.5 0 0 1 0 18M12 3a13.5 13.5 0 0 0 0 18"/>',
  folder: '<path d="M3 7.5A2 2 0 0 1 5 5.5h4.2l2 2.3H19a2 2 0 0 1 2 2V17a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  file: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h4"/>',
  download: '<path d="M12 4v11M7.5 11 12 15.5 16.5 11M5 20h14"/>',
  upload: '<path d="M12 15.5V4.5M7.5 9 12 4.5 16.5 9M5 20h14"/>',
  send: '<path d="M21 3 10.5 13.5"/><path d="M21 3l-6.5 18-4-7.5L3 9.5z"/>',
  link: '<path d="M9 15l6-6"/><path d="M11 6l1.5-1.5a4.2 4.2 0 0 1 6 6L17 12"/><path d="M13 18l-1.5 1.5a4.2 4.2 0 0 1-6-6L7 12"/>',
  open: '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
  copy: '<rect x="9" y="9" width="11.5" height="11.5" rx="2.5"/><path d="M15 5.5A2.5 2.5 0 0 0 12.5 3h-7A2.5 2.5 0 0 0 3 5.5v7A2.5 2.5 0 0 0 5.5 15"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  lock: '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
  panel: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M15 4v16"/>',
  desktop: '<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M9 20.5h6M12 17v3.5"/>',
  person: '<circle cx="12" cy="8.5" r="3.5"/><path d="M5 20a7 7 0 0 1 14 0"/>',
  chat: '<path d="M4.5 5.5h15v10h-9l-4.5 4v-4h-1.5z"/>',
  motion: '<path d="M3 12h4l3-7 4 14 3-7h4"/>',
  back: '<path d="M14.5 5.5 8 12l6.5 6.5"/>',
};
const debounce = (fn, ms) => { let tm = null; return (...a) => { clearTimeout(tm); tm = setTimeout(() => fn(...a), ms); }; };  // the last call wins
function localStore(key, value) {                                                   // localStorage that may be blocked
  try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); } catch (_) { /* blocked */ }
  return null;                                                                      // a write, or blocked storage, gives nothing back
}
const enc = encodeURIComponent;                                                     // job ids may be Hangul
function tn(n, one, many, vars) { return t(Number(n) === 1 ? one : many, { n, ...(vars || {}) }); }  // English counts one thing differently; Korean has one form for both

// ---------------------------------------------------------------- state

let S = null;                                                                       // the server's state (GET /api/v1/state)
const UI = {                                                                        // what this page alone remembers
  view: localStore("offerowl-view") || "make",                                      // the navigation's choice; making comes first
  doc: "resume",                                                                    // the canvas's document: resume, cover, deck
  mode: "live",                                                                     // live (the canvas) or typeset (the PDF's pages)
  docLang: localStore("offerowl-doclang") || null,                                   // the document's language (null: the profile's own)
  theme: localStore("offerowl-doctheme") || "navy",                                 // the resume's colour pack
  maxPages: Number(localStore("offerowl-maxpages") || 3),                           // the page limit
  cover: localStore("offerowl-cover") !== "0",                                      // tailoring writes the cover letter too
  typeset: localStore("offerowl-typeset") === "1",                                  // tailoring makes the PDFs too
  tab: "evidence",                                                                  // the inspector's tab
  sel: null,                                                                        // the selected sentence id
  editing: false,                                                                   // the selected sentence is being edited
  filter: null,                                                                     // the facts shown: todo, kept, dropped, all; first the ones to confirm, else the kept ones
  factEdit: null,                                                                   // the fact being edited
  jobPhone: false,                                                                  // on a phone: one application open on its own (else the list of them)
  adding: false,                                                                    // the job form is open
  jobsMode: "list",                                                                 // the applications as a list beside the one open, a board by stage, or by date
  menu: false,                                                                      // the settings menu is open
  drawer: false,                                                                    // the inspector drawer is open (narrow windows)
  offline: false,                                                                   // the server stopped answering
  docs: {},                                                                         // fetched documents by key
  docsVer: 0,                                                                       // counts every document that arrived (the panes redraw on it)
  fits: {},                                                                         // fetched fits by job and revision
  boards: {},                                                                       // fetched interview boards by job and revision
  pending: {},                                                                      // keys being fetched now
  notified: {},                                                                     // reminders already shown as notifications
  typed: {},                                                                        // words typed in forms not sent yet, by field key
};
const DRAFT_KEYS = /^(j-|r-|f-|sentence-edit$)/;                                    // forms whose words are kept until sent (the rest save as you type)
document.addEventListener("input", (e) => {                                         // every keystroke in a kept form
  const k = e.target && e.target.dataset && e.target.dataset.key;                   // its field
  if (k && DRAFT_KEYS.test(k)) UI.typed[k] = e.target.value;                        // kept until the form is sent or closed
});
function forget(prefix) { for (const k of Object.keys(UI.typed)) if (k.startsWith(prefix)) delete UI.typed[k]; }  // a form was sent or closed

// ---------------------------------------------------------------- the API

async function api(path, body) {                                                    // one request; writes return the new state
  let r;                                                                            // declared outside try so the checks below can read it
  try {                                                                             // only a network failure throws here, not an HTTP error
    r = await fetch(path, body === undefined ? { cache: "no-store" } :              // no body means a read, never served from the cache
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });  // JSON only
  } catch (_) {                                                                     // fetch itself failed: no server at all
    setOffline(true);                                                               // the server is not answering
    throw new Error("offline");                                                     // callers stop here; the band already says why
  }
  setOffline(false);                                                                // any answer at all means the server is back
  const j = await r.json().catch(() => ({ error: "unexpected" }));                  // the answer
  if (j && j.state) { S = j.state; render(); }                                      // every write sends the state back
  if (!r.ok) throw Object.assign(new Error(j.error || "unexpected"), { info: j });  // a refused request
  if (body !== undefined) flashSaved();                                             // autosave: say it was kept
  return j;                                                                         // callers read extra fields such as started or undone
}
async function act(path, body, okText) {                                            // a write from a button: errors become a toast
  try { const j = await api(path, body); if (okText) toast(okText); schedule(); return j; }  // done, and polled while a task runs
  catch (e) { if (e.message !== "offline") toast(errorText(e)); return null; }      // the reason in words
}
async function refresh() {                                                          // the state again
  try { S = await api("/api/v1/state"); render(); } catch (_) { /* shown as offline */ }
  schedule();                                                                       // and again later
}
let pollTimer = null;                                                               // the next refresh
function schedule() {                                                               // fast while something runs
  clearTimeout(pollTimer);                                                          // one pending refresh at a time, never a pile
  const running = S && (Object.values(S.tasks || {}).some((x) => x.state === "running") || S.agent.state === "checking" || S.agent.signing_in);  // anything in progress
  pollTimer = setTimeout(refresh, running ? 900 : 8000);                            // a second, or eight
}
function setOffline(off) {                                                          // the band that says the server is gone
  if (UI.offline === off) return;                                                   // no redraw when nothing changed
  UI.offline = off;                                                                 // the views read this flag
  if (S) render();                                                                  // nothing to draw before the first state arrives
}
async function upload(files) {                                                      // files to the workspace, then read them
  const ids = [];                                                                   // the new materials
  for (const f of files) {                                                          // one request per file, in order
    const r = await fetch("/api/v1/materials", { method: "POST", body: f,           // fetch, not api(): the body is the raw file
      headers: { "Content-Type": "application/octet-stream", "X-File-Name": enc(f.name) } });  // raw bytes and the file's own name
    const j = await r.json().catch(() => ({}));                                     // a refused upload may not answer with JSON
    if (!r.ok) { toast(t(j.error === "empty" ? "{name} could not be added: the file is empty." : "{name} could not be added: it is larger than 60 MB.", { name: f.name })); continue; }  // said, then the next file
    ids.push(...(j.materials || [j.material]).map((m) => m.id));                    // read together once every file is in; a zip gives several
  }
  if (ids.length) await act("/api/v1/materials/read", { ids });                     // read them (the agent, or a profile as it is)
}
async function getDoc(key, path) {                                                  // a fetched document, cached by key
  if (UI.docs[key] || UI.pending[key]) return UI.docs[key] || null;                 // cached, or on its way
  UI.pending[key] = true;                                                           // one fetch per key
  try { const r = await fetch(path, { cache: "no-store" }); UI.docs[key] = await r.json(); }  // the answer, whatever its status
  catch (_) { UI.docs[key] = { error: "offline" }; }                                // shown as an error
  delete UI.pending[key];                                                           // done
  UI.docsVer++;                                                                     // something new arrived
  render();                                                                         // drawn with it
  return UI.docs[key];                                                              // for callers that wait
}

// ---------------------------------------------------------------- words shared by several places

const KIND = { role: "Employment", project: "Project", education: "Education", skill: "Skills", paper: "Paper", patent: "Patent",  // fact kinds; t() translates them
  award: "Award", certificate: "Certificate", other: "Other", card: "Overview", highlight: "Key project", layer: "Stack",
  competency: "Strength", about: "About me", motivation: "Motivation", typed: "Typed by you", profile: "Profile" };
const STAGE = { preparing: "Preparing", submitted: "Submitted", interview: "Interview", result: "Result" };  // the tracker's columns
const RATING = { strong: "Strong", weak: "Weak", none: "None" };                    // how well a posting line is covered
const RATING_CLS = { strong: "ok", weak: "warn", none: "bad", draft: "ai" };                     // its lamp
const CATEGORY = { posting: "Posting lines", resume: "Resume lines", portfolio: "Portfolio pages", term: "Terms", behavioral: "Behavioral",  // the question map's kinds
  company: "Company", opening: "Opening", scenario: "Scenarios", technical: "Technical questions" };
const AGENT_NAME = { "claude-code": "Claude Code", codex: "Codex", "openai-compat": "Local model", none: "No agent", standin: "Stand-in" };  // names a person knows
const VIEWS = [["make", "Make"], ["profile", "Profile"], ["jobs", "Applications"], ["documents", "Documents"]];   // an application holds its fit, questions, interview and progress  // the navigation, in order: making first
const ISSUE = { number: "a number the evidence does not have: {w}", number_word: "a counted word the evidence does not have: {w}",  // why a sentence is stopped
  latin: "a tool or name the evidence does not have: {w}", org: "a company the evidence does not have: {w}", no_evidence: "no fact backs this sentence",
  claim: "it says {w}, the evidence says {said}", other: "something the evidence does not say: {w}" };
const GENERAL = "-general";                                                         // the edition with no job (apps/api/app.py has the same name)
const job = () => (S.jobs || []).find((j) => j.id === S.job) || null;               // the job in view (none while the general edition is)
const named = () => (S.editions || []).find((e) => e.id === S.job) || null;       // the named general edition in view, if one is
const jobId = () => (job() || named() ? S.job : undefined);                         // the job or named edition a request names: none for the general edition
const edition = () => job() || named() || S.general || null;                        // what PDFs are made for: the job in view, a named edition, else the general edition
const task = (key) => (S.tasks || {})[key] || {};                                   // one task's state
const docLang = () => UI.docLang || S.profile_lang || "ko";                         // the document's language
const rev = () => [S.history, S.undo && S.undo.code, (S.facts || {}).counts && JSON.stringify(S.facts.counts),  // what changes when the profile changes
  JSON.stringify((S.jobs || []).map((j) => [j.id, j.plan && j.plan.at, j.plan && (j.plan.projectOrder || []).join(), j.kit])),
  JSON.stringify(Object.entries(S.tasks || {}).map(([k, v]) => [k, v.state, v.t]))].join("|");

function errorInfo(code, ctx = {}) {                                                // what went wrong, in words, and the one fix for it
  const agent = t(AGENT_NAME[(S && S.agent && S.agent.backend) || "claude-code"]);  // the agent's name, in the page's language
  const E = {
    agent_unavailable: { msg: t("No agent is turned on, so the agent could not do this."), fix: t("Turn on the agent"), go: () => openAgentMenu() },
    agent_stopped: { msg: t("The agent stopped part way."), fix: t("Try again"), go: ctx.retry },
    needs_draft: { msg: t("The slides use the resume's sentences. Write the resume first."), fix: t("Write the resume"), go: () => { const ed = edition(); if (ed) writeResume(ed.id); } },
    needs_translation: { msg: t("The English edition needs your profile in English."), fix: t("Translate with the agent"), sent: t("Translating sends the words of your profile that a draft does not hold to the agent."), go: () => act("/api/v1/translate", { job: jobId() }) },
    own_lang: { msg: t("The resume you brought in for this one has no edition in this language."), fix: null },   // an own edition, in its languages only
    own_file_type: { msg: t("Bring in a PDF or a Word file for a resume or a cover letter, and a PDF for a portfolio."), fix: null },   // what an own file may be
    name_missing: { msg: t("Your name is missing."), fix: t("Fill in your details"), go: () => go("profile") },
    email_missing: { msg: t("Your email address is missing."), fix: t("Fill in your details"), go: () => go("profile") },
    no_roles: { msg: t("Keep at least one job you held."), fix: t("Open your profile"), go: () => go("profile") },
    engine_not_ready: { msg: t("The typesetting tools are not installed yet."), fix: t("Install them"), go: () => act("/api/v1/engine/setup", {}) },
    renderer_missing: { msg: t("Making PDFs needs Docker on this PC for now. The live canvas shows the same document."), fix: t("Get Docker"), href: "https://docs.docker.com/get-docker/" },
    locked: { msg: t("This sentence is locked. Unlock it to change it."), fix: null },
    regen_rejected: { msg: t("The agent's new words said something the evidence does not, so they were not used."), fix: t("Try again"), go: ctx.retry },
    no_evidence: { msg: t("There is no evidence to write from."), fix: null },
    build_failed: { msg: t("The documents could not be made.") + (ctx.detail ? " " + ctx.detail : ""), fix: t("Try again"), go: ctx.retry },
    blind_table: { msg: t("Your table for the blind edition cannot be read. Pick it again in the inspector's Style tab."), fix: t("Open the Style tab"),   // a table changed by hand since it was kept
      go: () => { UI.tab = "style"; UI.drawer = true; render(); } },
    setup_failed: { msg: t("The typesetting tools could not be installed."), fix: t("Try again"), go: () => act("/api/v1/engine/setup", {}) },
    unexpected: { msg: t("Something went wrong on this PC's side. It is written in the log."), fix: t("Try again"), go: ctx.retry },
  };
  return E[code] || E.unexpected;                                                   // an unknown code is a general error
}
function refusedWords(why) {                                                        // why a Word or PowerPoint file stayed home while its PDF went, in words
  const [code, a, b] = String(why || "").split(":");                                // word_pages:7:6, ppt_slides:12:13, or a code alone
  if (code === "word_pages") return t("Word file not exported: Word gives it {word} pages, the PDF has {pdf}.", { word: a, pdf: b });   // Word breaks the pages elsewhere
  if (code === "ppt_slides") return t("PowerPoint file not exported: PowerPoint gives it {slides} slides, the PDF has {pages} pages.", { slides: a, pages: b });
  const W = { word_unopened: t("Word file not exported: Word did not open it."), docx_unready: t("Word file not exported: it could not be made ready for Word."),
    ppt_unopened: t("PowerPoint file not exported: PowerPoint did not open it."), pptx_unmade: t("PowerPoint file not exported: it could not be made from the PDF.") };
  return W[code] || "";                                                             // another code: nothing to add
}
function errorText(e) {                                                             // a refused request as one sentence
  const what = (e.info && e.info.what) || e.message || "";                          // the server's own word
  if (/^unsupported:(\d+)/.test(what)) return tn(what.split(":")[1], "{n} sentence has no evidence. Fix it before exporting.", "{n} sentences have no evidence. Fix them before exporting.");
  if (/^blind_leak:(\d+)/.test(what)) return tn(what.split(":")[1], "{n} pattern of your table still shows in the blind edition, so nothing was exported. Add it to what the table covers and make the PDFs again.",   // a covered name in a PDF's text, title or link
    "{n} patterns of your table still show in the blind edition, so nothing was exported. Add them to what the table covers and make the PDFs again.");
  if (/^blind_pattern:\w+:\d+$/.test(what)) { const [, list, n] = what.split(":"); return t("Pattern {n} of {list} in that table cannot be used. Fix it and pick the file again.", { n, list }); }   // the first pattern Python or JavaScript would read otherwise
  const words = { posting: t("Paste the whole posting: it is too short to read."), bad_link: t("That link cannot be read. Paste the posting's text instead."),
    unreachable: t("The page did not answer. Paste the posting's text instead."), not_text: t("That link is not a web page. Paste the posting's text instead."),
    empty: t("That page has no text Offerowl can read. Paste the posting's text instead."), too_large: t("That page is too large. Paste the posting's text instead."),
    not_built: t("Make the PDFs first."), locked: t("This application was submitted and locked."), edit_in_korean: t("Edit the Korean sentence, then translate again."),
    no_fact: t("Change this part in your profile."), at: t("Pick a date for the reminder."), text: t("Write what to be reminded of."), sentence: t("That sentence changed. Pick it again."),
    style: t("That file is not a rules file."), photo: t("Use a JPEG or PNG photo."), answers_need_attention: t("An answer still needs your fix. Its problems are under it."),
    questions: t("Write the question first."), no_questions: t("No question was found in it. Paste the form's questions as they appear."), question: t("That question changed. Open the job again."),
    checks_failed: t("These documents did not pass their checks, so they stay here. The inspector's Problems tab says what to fix."),
    changed: t("The PDFs changed after they were checked. Make the PDFs again."), copy_unreadable: t("The copy on the Desktop did not read back, so it was taken away. Try again."),
    material_changed: t("This file changed after you added it, so no copy was made."), material: t("That file is no longer in the list. Open the job again."),
    blind_table: t("That file is not a mask table."), blind_unread: t("The blind edition's text could not be read, so nothing was exported. Make the PDFs again.") };
  return words[what] || errorInfo(e.message === "bad_request" ? "unexpected" : e.message).msg;  // a known refusal, else the general words
}

// ---------------------------------------------------------------- small shared pieces

function toast(text) {                                                              // a short note at the foot of the window
  const el = $("toast");                                                            // the one toast
  el.textContent = text;                                                            // as text
  el.classList.add("show");                                                         // shown
  clearTimeout(toast.tm);                                                           // the newest note decides how long
  toast.tm = setTimeout(() => el.classList.remove("show"), 3600);                   // gone after a few seconds
}
function flashSaved() {                                                             // "Saved" in the bar for a moment
  const el = document.querySelector(".saved");                                      // drawn by the bar
  if (!el) return;                                                                  // not drawn yet
  el.classList.add("show");                                                         // shown
  clearTimeout(flashSaved.tm);                                                      // the newest save decides
  flashSaved.tm = setTimeout(() => el.classList.remove("show"), 1600);              // faded
}
function pill(cls, text) { return h("span", { class: "pill " + cls, text }); }      // a lamp and a word
function band(code, ctx) {                                                          // an error band with its one fix
  const e = errorInfo(code, ctx);                                                   // the words
  return h("div", { class: "band", role: "alert" }, h("p", { text: e.msg }), e.sent ? sendNote(e.sent) : null,
    e.fix ? (e.href ? h("a", { class: "btn small", href: e.href, target: "_blank", rel: "noopener", text: e.fix })
      : h("button", { class: "btn small", onclick: () => e.go && e.go(), text: e.fix })) : null);
}
function agentOn() { return !!(S && S.agent && S.agent.state === "ready"); }         // an agent that would answer now: the only case in which anything is sent
function sendNote(what) {                                                           // the line beside a button that asks the agent: what goes to it
  return agentOn() ? h("p", { class: "hint" }, sentLine(true), " ", what) : null;    // with no agent nothing is sent, so there is nothing to say
}
function sentLine(sent, why) {                                                      // what an action sends to the agent, or that nothing leaves the PC; its sentence on hover
  return sent ? h("span", { class: "chip ai", title: why || null, text: t("Sent to the agent") }) : h("span", { class: "chip pc", title: why || null, text: t("Stays on this PC") });
}
function ago(ts) {                                                                  // a time as "3 min ago"
  const s = Math.max(0, Math.round(Date.now() / 1000 - ts));                        // seconds since
  if (s < 60) return t("just now");                                                 // under a minute
  if (s < 3600) return t("{n} min ago", { n: Math.round(s / 60) });                 // minutes
  if (s < 86400) return t("{n} h ago", { n: Math.round(s / 3600) });                // hours
  return t("{n} d ago", { n: Math.round(s / 86400) });                              // days
}
// the words of a quote or a sentence without the marks the documents keep (==highlight==, **bold**): a source's own words carry them
// when the file was written in Markdown, and every place that shows those words as plain text drops them
const unmarked = (text) => String(text || "").replace(/==|\*\*/g, "");
function marks(text, cls = "dochl") {                                               // ==phrase== as the highlighter, the rest as text
  const out = [];                                                                   // text and marks
  String(text || "").split(/(==[^=]+==)/).forEach((part) => {                       // marks never nest
    if (/^==[^=]+==$/.test(part)) out.push(h("mark", { class: cls, text: part.slice(2, -2) }));  // the highlighted phrase
    else if (part) out.push(document.createTextNode(part.replace(/\*\*/g, "")));    // plain text, stray bold marks dropped
  });
  return out;                                                                       // nodes for an element
}
function go(view) {                                                                 // open a view of the navigation
  if (view === "interview") { UI.jobTab = "interview"; view = "jobs"; }              // the interview is a part of each application
  else if (view === "tracker") { UI.jobsMode = "board"; view = "jobs"; }             // the tracker is every application by stage
  UI.view = view; localStore("offerowl-view", view);                                // remembered in this browser
  UI.drawer = false;                                                                // the drawer closes on a move
  render();                                                                         // drawn
  const c = $("canvas"); if (c) c.focus({ preventScroll: true });                   // the keyboard follows
  window.scrollTo({ top: 0, behavior: "instant" });                                 // the view starts at its top
}
