// Offerowl's panel. The server (apps/panel/server.py) keeps every file; this page draws its state and sends each
// change at once (autosave), and the bar's Undo takes the last change back. Every word goes through t() (i18n.js).
// Text that comes from the person's files is always set as text, never as HTML.
"use strict";                                                                       // catches undeclared names and silent writes early

// ---------------------------------------------------------------- small helpers

const $ = (id) => document.getElementById(id);                                      // one element by id
function h(tag, props, ...kids) {                                                   // an element with props and children
  const el = document.createElement(tag);                                           // the element
  for (const [k, v] of Object.entries(props || {})) {                               // each prop
    if (v === null || v === undefined || v === false) continue;                     // absent
    if (k === "class") el.className = v;                                            // classes
    else if (k === "text") el.textContent = v;                                      // text, never HTML
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);                // events: onclick ...
    else if (k === "style") el.style.cssText = v;                                   // inline style
    else if (k === "value") el.value = v;                                           // field value
    else if (k === "checked" || k === "disabled" || k === "hidden" || k === "selected") el[k] = !!v;  // booleans
    else el.setAttribute(k, v === true ? "" : String(v));                           // any other attribute
  }
  for (const kid of kids.flat()) if (kid !== null && kid !== undefined && kid !== false && kid !== "") el.append(kid);  // children
  return el;                                                                        // callers nest it straight into another h()
}
const svg = (d, w = 16) => {                                                        // a line icon (a meaning, never decoration)
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");          // the svg
  s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("width", w); s.setAttribute("height", w);  // one 24-unit grid, drawn at the asked size
  s.setAttribute("fill", "none"); s.setAttribute("stroke", "currentColor"); s.setAttribute("stroke-width", "1.9");  // outline only, in the colour of the text around it
  s.setAttribute("stroke-linecap", "round"); s.setAttribute("stroke-linejoin", "round"); s.setAttribute("aria-hidden", "true");  // soft ends; hidden from screen readers
  s.innerHTML = d;                                                                  // fixed paths written here, never data
  return s;                                                                         // ready to put inside a button or a label
};
const ICON = {                                                                      // the few icons the panel uses
  undo: '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',     // the Undo key in the bar
  // the Settings key that opens the menu
  gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.9 2.9l-.1-.1a1.7 1.7 0 0 0-2.8 1.2V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-2.9-1.2l-.1.1a2 2 0 1 1-2.8-2.9l.1-.1a1.7 1.7 0 0 0-1.2-2.8H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.2-2.9l-.1-.1a2 2 0 1 1 2.9-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.9l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  moon: '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>',                // the theme key while the page is light
  // the theme key while the page is dark
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  close: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',                              // the remove, hide and close keys
  check: '<path d="M5 12.5 10 17l9-10"/>',                                          // Keep, the Saved mark and finished steps
  edit: '<path d="M4 20h4L19 9l-4-4L4 16v4z"/><path d="M13.5 6.5l4 4"/>',           // the Edit key of a fact
  upload: '<path d="M12 16V4M7 9l5-5 5 5"/><path d="M5 20h14"/>',                   // the drop zone of step 1
};
function fill(el, ...kids) {                                                       // replaceChildren without empty entries
  el.replaceChildren(...kids.flat().filter((k) => k !== null && k !== undefined && k !== false && k !== ""));  // null would become the text "null"
  return el;                                                                        // lets callers return fill() in one expression
}
const debounce = (fn, ms) => { let tm = null; return (...a) => { clearTimeout(tm); tm = setTimeout(() => fn(...a), ms); }; };  // last call wins

// ---------------------------------------------------------------- state

let S = null;                                                                       // the server's state
const UI = {                                                                        // what this page alone remembers
  open: Number(localStore("offerowl-open") || 0),                                   // the step card that is open (0: by progress)
  tab: "resume",                                                                    // the notebook's tab
  filter: "todo",                                                                   // the facts shown: todo, kept, dropped, all
  editing: null,                                                                    // the fact being edited
  adding: false,                                                                    // the typed-fact form is open
  lang: localStore("offerowl-doclang") || "ko",                                     // the edition's language
  theme: localStore("offerowl-doctheme") || "navy",                                 // the resume's colour pack
  maxPages: Number(localStore("offerowl-maxpages") || 3),                           // the page limit
  cover: localStore("offerowl-cover") !== "0",                                      // make the cover letter too
  boardSel: null,                                                                   // the job picked on the board
  typing: {},                                                                       // fields typed but not yet saved
  menu: false,                                                                      // the menu is open
  more: false,                                                                      // more of "Your details"
  form: JSON.parse(localStore("offerowl-jobform") || "{}"),                         // the job form being written
  offline: false,                                                                   // the server stopped answering
  errDismissed: {},                                                                 // error bands closed by hand
};
function localStore(key, value) {                                                   // localStorage that may be blocked
  try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); } catch (_) { /* blocked */ }
  return null;                                                                      // a write, or blocked storage, gives nothing back
}

// ---------------------------------------------------------------- the server

async function api(path, body) {                                                    // one request; writes return the new state
  let r;                                                                            // declared outside try so the checks below can read it
  try {                                                                             // only a network failure throws here, not an HTTP error
    r = await fetch(path, body === undefined ? { cache: "no-store" } :              // no body means a read, never served from the cache
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });  // JSON only
  } catch (_) {                                                                     // fetch itself failed: no server at all
    setOffline(true);                                                               // the server is not answering
    throw new Error("offline");                                                     // callers stop here; the offline band already says why
  }
  setOffline(false);                                                                // any answer at all means the server is back
  const j = await r.json().catch(() => ({ error: "unexpected" }));                  // the answer
  if (j && j.state) { S = j.state; render(); }                                      // every write sends the state back
  if (!r.ok) throw Object.assign(new Error(j.error || "unexpected"), { info: j });  // a refused request
  if (body !== undefined) flashSaved();                                             // autosave: say it was kept
  return j;                                                                         // callers read extra fields such as started or undone
}
async function refresh() {                                                          // the state again
  try { S = await api("/api/state"); render(); } catch (_) { /* shown as offline */ }
  schedule();                                                                       // and again later
}
let pollTimer = null;                                                               // the next refresh
function schedule() {                                                               // fast while something runs
  clearTimeout(pollTimer);                                                          // one pending refresh at a time, never a pile
  const running = S && (Object.values(S.tasks || {}).some((x) => x.state === "running") || S.agent.state === "checking"  // a task, an agent check, a sign-in, or the kit
    || S.agent.signing_in || UI.waitInterview);                                     // anything in progress
  pollTimer = setTimeout(refresh, running ? 1000 : 10000);                          // a second, or ten
}
function setOffline(off) {                                                          // the band that says the server is gone
  if (UI.offline === off) return;                                                   // no redraw when nothing changed
  UI.offline = off;                                                                 // the guide band reads this flag
  if (S) render();                                                                  // nothing to draw before the first state arrives
}
async function upload(files) {                                                      // files to the workspace, then read them
  const ids = [];                                                                   // the new materials
  for (const f of files) {                                                          // one request per file, in order
    const r = await fetch("/api/material", { method: "POST", body: f,               // fetch, not api(): the body is the raw file
      headers: { "Content-Type": "application/octet-stream", "X-File-Name": encodeURIComponent(f.name) } });  // raw bytes
    const j = await r.json().catch(() => ({}));                                     // a refused upload may not answer with JSON
    if (!r.ok) { toast(t(j.error === "empty" ? "{name} could not be added: the file is empty." : "{name} could not be added: it is larger than 60 MB.", { name: f.name })); continue; }  // an empty file or one over the size cap: said, then the next file
    ids.push(j.material.id);                                                        // read together once every file is in
  }
  if (ids.length) await api("/api/ingest", { ids });                                // read them (the agent, or a profile as it is)
  schedule();                                                                       // poll fast while the reading task runs
}

// ---------------------------------------------------------------- words shared by several places

const KIND = { role: "Employment", project: "Project", education: "Education", skill: "Skills", paper: "Paper", patent: "Patent",  // English words; t() translates them
  award: "Award", certificate: "Certificate", other: "Other", card: "Overview", highlight: "Key project", layer: "Stack",  // card onward are a resume's summary parts
  competency: "Strength", about: "About me", motivation: "Motivation" };            // fact kinds
const KCOLOR = { role: "k1", project: "k3", education: "k0", skill: "k2", paper: "k6", patent: "k5", award: "k4",  // each kind's chip colour, from the CSS palette
  certificate: "k8", other: "graphite", card: "k9", highlight: "k7", layer: "k9", competency: "k5", about: "k8", motivation: "k6" };  // one hue each
const STAGE = { preparing: "Preparing", submitted: "Submitted", interview: "Interview", result: "Result" };  // board columns
const STEP_TITLES = ["Add material", "Confirm facts", "Add a job", "Make documents", "Prepare the interview", "Track applications"];  // in order; step n is index n - 1
const AGENT_NAME = { "claude-code": "Claude Code", codex: "Codex", "openai-compat": "Local model", none: "No agent", standin: "Stand-in" };  // names a person would know
const KINDFILE = { profile: "Profile", pdf: "PDF", word: "Word", slides: "Slides", image: "Picture", text: "Text", other: "File" };  // the tag before a material's name
const sizeText = (n) => n > 1e6 ? t("{n} MB", { n: (n / 1e6).toFixed(1) }) : t("{n} KB", { n: Math.max(1, Math.round(n / 1e3)) });  // MB above a million bytes, else KB
const job = () => (S.jobs || []).find((j) => j.id === S.job) || null;               // the job in view
const task = (key) => (S.tasks || {})[key] || {};                                   // one task's state
const counts = () => S.facts.counts;                                                // fact totals

// What went wrong, in words, and the one fix for it. ctx carries what the fix needs.
function errorInfo(code, ctx = {}) {                                                // used by every error band in the steps
  const a = S.agent;                                                                // the agent card
  const agentFix = () => {                                                          // the fix for "no agent"
    if (a.state === "off") return { fix: "Turn on the agent", act: () => agentOn(ctx.retry) };  // turning it on also retries what failed
    if (a.state === "signed_out") return { fix: "Sign in to {agent}", act: () => signIn() };  // the CLI's own browser sign-in
    if (a.state === "missing") return { fix: "Get {agent}", act: () => window.open(a.install, "_blank", "noopener") };  // its install page, in a new tab
    return { fix: "Try again", act: ctx.retry };                                    // ready but silent: a retry may be enough
  };
  const E = {                                                                       // each server error code: message, fix label, action
    agent_unavailable: { msg: a.state === "off" ? "No agent is turned on, so the agent could not do this." :  // the message names why the agent was not usable
      a.state === "signed_out" ? "{agent} is not signed in, so it could not do this." :  // installed, but with no account yet
      a.state === "missing" ? "{agent} is not installed on this PC." : "The agent did not answer.", ...agentFix() },  // the fix matches the same state
    agent_stopped: { msg: "The agent stopped part way. The facts found so far are kept.", fix: "Read the rest", act: ctx.retry },  // a retry reads the part that is left
    profile_invalid: { msg: "This profile file is not in Offerowl's format.", fix: "Remove it", act: ctx.remove },  // an uploaded profile the reader rejected
    name_missing: { msg: "Your name is missing.", fix: "Fill in your details", act: () => openStep(2, "d-name") },  // focus jumps straight to the empty field
    email_missing: { msg: "Your email address is missing.", fix: "Fill in your details", act: () => openStep(2, "d-email") },  // the same, for the email field
    no_roles: { msg: "Keep at least one job you held.", fix: "Confirm facts", act: () => openStep(2) },  // a resume needs at least one employment fact
    needs_translation: { msg: "The English edition needs your profile in English.", fix: "Translate with the agent", act: () => translate() },  // it needs English facts
    engine_not_ready: { msg: "The typesetting tools are not installed yet.", fix: "Install them", act: () => setupEngine() },  // local typesetting needs its own tools
    renderer_missing: { msg: "Typesetting needs Docker on this PC for now.", fix: "Get Docker",  // the renderer runs in a container for now
      act: () => window.open("https://www.docker.com/products/docker-desktop/", "_blank", "noopener") },  // Docker's download page, in a new tab
    build_failed: { msg: "The documents could not be made.", fix: "Try again", act: ctx.retry },  // a typesetting run ended with an error
    setup_failed: { msg: "The typesetting tools could not be installed.", fix: "Try again", act: () => setupEngine() },  // installing the tools again is the only fix
    unexpected: { msg: "Something went wrong inside Offerowl.", fix: "Try again", act: ctx.retry || refresh },  // a server bug; retry what failed, else reload the state
  };
  const e = E[code] || E.unexpected;                                                // unknown codes read as unexpected
  return { ...e, vars: { agent: AGENT_NAME[a.backend === "none" ? (a.found[0] || "claude-code") : a.backend] || "Claude Code" } };  // the agent in use, or the one found
}
function errorBand(code, ctx) {                                                     // the band under a step: what happened, one fix
  const e = errorInfo(code, ctx);                                                   // words and fix
  return h("div", { class: "err", role: "alert" },                                  // an alert, so screen readers announce it at once
    h("p", { text: t(e.msg, e.vars) }),                                             // the message in the panel's language
    e.act ? h("button", { class: "key sm", type: "button", text: t(e.fix, e.vars), onclick: () => e.act() }) : null);  // no button when there is nothing to do
}
function sentLine(kind, text, vars) {                                               // what this step sends to the agent
  return h("p", { class: "sent " + kind },                                          // the class colours agent and local notes apart
    h("b", { text: kind === "agent" ? t("Sent to the agent") : t("Stays on this PC") }), " ", t(text, vars));  // the label, then exactly what leaves or stays
}
function pill(state, text, vars) {                                                  // a status pill: a lamp and a word
  return h("span", { class: "pill", "data-state": state }, h("i", { "aria-hidden": "true" }), t(text, vars));  // the word carries the meaning, the lamp only colours it
}

// ---------------------------------------------------------------- actions

function openStep(n, focusKey) {                                                    // open one step card
  UI.open = n; localStore("offerowl-open", String(n));                              // the choice survives a reload
  render();                                                                         // draw the card open before scrolling to it
  const card = $("step" + n);                                                       // bring it into view
  if (card) card.scrollIntoView({ block: "nearest", behavior: "smooth" });          // no card for -1, which closes them all
  if (focusKey) setTimeout(() => { const f = document.querySelector(`[data-key="${focusKey}"]`); if (f) f.focus(); }, 60);  // after the redraw, focus the named field
}
async function agentOn(retry) {                                                     // turn the agent on, then retry
  await api("/api/settings", { backend: "auto" });                                  // the found agent
  await api("/api/agent/refresh", {});                                              // look at it now
  if (S.agent.state === "ready" && retry) retry();                                  // and do what failed
  else if (S.agent.state === "signed_out") signIn();                                // or sign in first
}
async function signIn() {                                                           // the CLI's own sign-in in the browser
  const r = await api("/api/agent/login", {});                                      // the server starts the CLI's own login
  // the CLI opens the browser itself, unless it is missing
  toast(r.started ? t("Finish signing in in the browser window that opened.") : t("{agent} is not installed on this PC.", { agent: AGENT_NAME[S.agent.backend] || "Claude Code" }));
  schedule();                                                                       // poll fast until the sign-in finishes
}
function readAgain() {                                                              // read the materials that need the agent
  const ids = S.materials.filter((m) => ["needs_agent", "stopped", "error", "new"].includes(m.state)).map((m) => m.id);  // every material still waiting on a full read
  if (ids.length) api("/api/ingest", { ids }).then(schedule);                       // poll fast once the reading starts
}
async function translate() { await api("/api/translate", {}); schedule(); }         // the English profile
async function setupEngine() { await api("/api/engine/setup", {}); schedule(); }    // install the typesetting tools
async function build() {                                                            // make the documents of the job in view
  const j = job(); if (!j) return openStep(3);                                      // no job yet: send the person to step 3
  await api("/api/build", { job: j.id, lang: UI.lang, theme: UI.theme, maxPages: UI.maxPages, cover: UI.cover });  // the choices on the card go with the request
  UI.tab = "resume";                                                                // the notebook shows the result
  schedule();                                                                       // poll each second while it typesets
}
async function exportDocs() {                                                       // copy the PDFs to the Desktop
  const r = await api("/api/export", { job: S.job, lang: UI.lang });                // the server copies, so no path reaches the page
  toast(r.exported.length ? t("Saved to the Desktop: {names}", { names: r.exported.join(", ") }) : t("Make the documents first."));  // nothing to copy before a build
}
async function lockDocs() {                                                         // freeze what was submitted
  if (!confirm(t("Lock this edition as submitted? Exact copies are kept, and it is not made again."))) return;  // locking stops rebuilds, so ask before doing it
  await api("/api/lock", { job: S.job, lang: UI.lang });                            // the server keeps exact copies with the job
  toast(t("Locked. The copies you sent are kept with the job."));                   // say where the sent copies now live
}
async function undo() {                                                             // take the last change back
  const r = await api("/api/undo", {});                                             // the server restores the files of the last change
  toast(r.undone ? t("Undone: {what}", { what: undoText(r.undone) }) : t("Nothing to undo."));  // name what was taken back, or say nothing was
}
function undoText(l) {                                                              // an undo step in words
  const map = { undo_keep: "kept {title}", undo_drop: "dropped {title}", undo_edit: "edited {title}", undo_reset: "put back {title}",  // undo codes as short phrases
    undo_keep_all: "kept {n} facts", undo_typed: "added {title}", undo_details: "your details", undo_add_material: "added material",  // {n}, {title} come from the label
    undo_remove_material: "removed material", undo_add_job: "added the job {company}", undo_board: "moved {company}",  // {company} names the job added or moved
    undo_lock: "the lock", undo_analysis: "the posting analysis" };                 // the lock and the analysis need no name
  return t(map[l.code] || "the last change", { title: l.title || "", n: l.n || 0, company: l.company || "" });  // unknown codes still read as a change
}
const saveDetails = debounce((key, field, value) => {                               // autosave of "Your details"
  api("/api/details", { fields: { [field]: value } }).then(() => {                  // one field per request, as typed
    if (UI.typing[key] === value) delete UI.typing[key];                            // saved as typed
  }).catch(() => toast(t("Not saved: Offerowl's server did not answer.")));         // a failed save is said, never silent
}, 600);                                                                            // wait for a pause in typing
const saveBoard = debounce((jobId, field, value) => {                               // autosave of a board card's fields
  api("/api/board", { job: jobId, [field]: value }).then(() => { delete UI.typing[`b-${jobId}-${field}`]; }).catch(() => {});  // forget the typing once the server has it
}, 600);                                                                            // wait for a pause in typing

// ---------------------------------------------------------------- the bar

function renderBar() {                                                              // redrawn whole on every render
  const bar = $("bar");                                                             // its row
  const u = S.undo;                                                                 // the next undo
  const jobs = S.jobs || [];                                                        // jobs to pick from
  fill(bar,                                                                         // the bar's parts, left to right
    h("a", { class: "brand", href: "/", "aria-label": "offerowl" },                 // the wordmark links home, a plain reload
      h("img", { class: "logo only-light", src: "/brand/logo-light.svg", alt: "offerowl" }),  // one logo per theme; CSS shows the right one
      h("img", { class: "logo only-dark", src: "/brand/logo-dark.svg", alt: "" })), // empty alt: the light logo already names it
    jobs.length ? h("label", { class: "jobpick" }, h("span", { text: t("Job") }),   // the picker only when there are jobs to pick
      h("select", { "data-key": "jobpick", onchange: (e) => api("/api/job/select", { job: e.target.value }) },  // the server keeps the job in view
        // company and role, else the posting's first line
        ...jobs.map((j) => h("option", { value: j.id, selected: j.id === S.job, text: [j.company, j.role].filter(Boolean).join(" · ") || j.posting_head })))) : null,
    h("span", { class: "grow" }),                                                   // pushes the rest to the right edge
    h("span", { class: "saved", id: "saved" }, svg(ICON.check, 14), t("Saved")),    // hidden until flashSaved shows it after a write
    // disabled with nothing to undo; the title says what
    h("button", { class: "key", type: "button", id: "undo", disabled: !u, title: u ? t("Undo: {what}", { what: undoText(u) }) : t("Nothing to undo."),
      onclick: undo }, svg(ICON.undo), h("span", { text: t("Undo") })),             // the icon, then the word for clarity
    h("div", { class: "seg", role: "group", "aria-label": t("Language") },          // the panel's own language, apart from the documents'
      ...[["ko", "한국어"], ["en", "English"]].map(([v, label]) => h("button", { type: "button", class: LANG === v ? "on" : "", lang: v,  // each name in its own language
        text: label, onclick: () => { setLang(v); api("/api/settings", { lang: v }).catch(() => {}); render(); } }))),  // kept here and on the server, then redrawn
    h("button", { class: "key icon", type: "button", id: "themebtn", title: t("Theme: light or dark"), "aria-label": t("Theme: light or dark"),  // flips light and dark
      // kept in this browser, then redrawn with the other icon
      onclick: () => { const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark"; localStore("offerowl-theme", next); applyTheme(next); render(); } },
      svg(document.documentElement.dataset.theme === "dark" ? ICON.sun : ICON.moon)),  // the icon shows the theme the key turns to
    // aria-expanded tells screen readers whether the menu is open
    h("button", { class: "key icon", type: "button", id: "menubtn", title: t("Settings"), "aria-label": t("Settings"), "aria-expanded": String(UI.menu),
      onclick: (e) => { e.stopPropagation(); UI.menu = !UI.menu; render(); } }, svg(ICON.gear)),  // stop the document's click from closing it again
    UI.menu ? renderMenu() : null);                                                 // the sheet hangs under the bar while open
}
function renderMenu() {                                                             // the settings sheet
  const s = S.settings;                                                             // saved settings
  const seg = (label, items, cur, pick) => h("div", { class: "mrow" }, h("span", { text: t(label) }),  // one row: a label, then its choices as a segment
    // the current choice shows pressed
    h("div", { class: "seg" }, ...items.map(([v, word]) => h("button", { type: "button", class: cur === v ? "on" : "", text: t(word), onclick: () => pick(v) }))));
  const choice = document.documentElement.dataset.themeChoice || "auto";            // the theme picked
  return h("div", { class: "menu", id: "menu", onclick: (e) => e.stopPropagation() },  // clicks inside the menu do not close it
    seg("Theme", [["auto", "Auto"], ["light", "Light"], ["dark", "Dark"]], choice,  // auto follows the system
      (v) => { if (v === "auto") { try { localStorage.removeItem("offerowl-theme"); } catch (_) { /* blocked */ } } else localStore("offerowl-theme", v); applyTheme(v); render(); }),
    seg("Language", [["auto", "Auto"], ["en", "English"], ["ko", "한국어"]], langPicked(),  // the same choice as the bar, plus auto
      (v) => { setLang(v); api("/api/settings", { lang: v }).catch(() => {}); render(); }),  // kept here and on the server, then redrawn
    // which agent does the reading and matching
    seg("Agent", [["auto", "Auto"], ["claude-code", "Claude Code"], ["codex", "Codex"], ["openai-compat", "Local model"], ["none", "Off"]], s.backend,
      (v) => api("/api/settings", { backend: v }).then(() => api("/api/agent/refresh", {}))),  // check the new agent at once so its card is right
    s.backend === "openai-compat" ? h("div", { class: "mrow col" },                 // a local model needs its address and name
      h("label", { class: "fld" }, h("span", { text: t("Local server address") }),  // the address of an OpenAI-compatible server
        // saved when the field is left, not per key
        h("input", { "data-key": "llm_url", value: s.llm_url, placeholder: "http://127.0.0.1:11434", onchange: (e) => api("/api/settings", { llm_url: e.target.value }) })),
      h("label", { class: "fld" }, h("span", { text: t("Model name") }),            // the model the local server should run
        h("input", { "data-key": "llm_model", value: s.llm_model, onchange: (e) => api("/api/settings", { llm_model: e.target.value }) }))) : null,  // saved on leaving
    h("hr"),                                                                        // sets the settings apart from the one action
    h("button", { class: "item", type: "button", text: t("Open the workspace folder"),  // a way to the files without knowing their path
      // say so when the PC has no file manager
      onclick: () => api("/api/open", { what: "workspace" }).then((r) => { if (!r.opened) toast(t("This PC has no file manager to open it with.")); }) }));
}
document.addEventListener("click", () => { if (UI.menu) { UI.menu = false; render(); } });  // a click elsewhere closes the menu
document.addEventListener("keydown", (e) => {                                       // Ctrl+Z outside a field is Undo, Esc closes the menu
  if (e.key === "Escape" && UI.menu) { UI.menu = false; render(); }                 // Esc closes the menu wherever the focus is
  const inField = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName || "");  // typing fields keep their own Ctrl+Z
  if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.key.toLowerCase() === "z" && !inField && S && S.undo) { e.preventDefault(); undo(); }  // only when there is an undo
});
let savedTimer = null;                                                              // the "Saved" mark's fade
function flashSaved() {                                                             // called after every write that went through
  const el = $("saved"); if (!el) return;                                           // the bar may not be drawn yet
  el.classList.add("on"); clearTimeout(savedTimer); savedTimer = setTimeout(() => el.classList.remove("on"), 1400);  // restart the fade on each save
}
let toastTimer = null;                                                              // the toast's fade
function toast(text) {                                                              // a short note at the foot of the window
  const el = $("toast"); el.textContent = text; el.classList.add("on");             // as text, so names from files stay plain
  clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove("on"), 4200);  // a new note restarts the fade
}

// ---------------------------------------------------------------- the first-run guide

function guideStep() {                                                              // the next thing to do, or null when done
  // no material yet: the first step
  if (!S.materials.length) return { text: "Start here: add your old resume, portfolio or notes. Offerowl keeps only the facts you confirm.", btn: "Add files", step: 1 };
  // facts waiting for a yes or no
  if (counts().to_confirm) return { text: "Next: confirm {n} facts. Each one shows the line it came from.", btn: "Confirm facts", step: 2, vars: { n: counts().to_confirm } };
  if (S.problems.length) return { text: "Next: fill in your name and email.", btn: "Fill in your details", step: 2 };  // no resume without a name and email
  if (!S.jobs.length) return { text: "Next: paste the posting of a job you want.", btn: "Add a job", step: 3 };  // no job yet: documents need a posting
  // the job in view has no edition yet
  if (!Object.keys((job() || {}).builds || {}).length) return { text: "Next: make your resume and deck for this job.", btn: "Make documents", step: 4 };
  return null;                                                                      // the first run is over
}
function renderGuide() {                                                            // the band under the bar
  const g = $("guide"), next = guideStep();                                         // the band and its step
  if (UI.offline) {                                                                 // the server stopped: the one band that matters
    g.hidden = false;                                                               // shown even if the guide was hidden
    fill(g, h("div", { class: "band bad" }, h("p", { text: t("Offerowl's server is not answering.") }),  // the bad style marks it as a failure
      h("button", { class: "key sm", type: "button", text: t("Try again"), onclick: () => refresh() })));  // a manual refresh; polling also keeps trying
    return;                                                                         // no guide step while offline
  }
  g.hidden = !next || S.guide_hidden;                                               // done, or hidden by the person
  if (g.hidden) return fill(g);                                                     // empty it so no old band lingers
  fill(g, h("div", { class: "band" },                                               // one band: step, words, button, hide
    h("span", { class: "gstep", text: t("Step {n}", { n: next.step }) }),           // which step the guide points at
    h("p", { text: t(next.text, next.vars) }),                                      // what to do next, in words
    // step 1 opens the file picker; the others open their card
    h("button", { class: "key pen sm", type: "button", text: t(next.btn), onclick: () => next.step === 1 ? $("filepick").click() : openStep(next.step) }),
    h("button", { class: "x", type: "button", title: t("Hide the guide"), "aria-label": t("Hide the guide"),  // a way to hide the guide for good
      onclick: () => api("/api/guide", { hidden: true }) }, svg(ICON.close, 14)))); // the server remembers it across reloads
}

// ---------------------------------------------------------------- the rail: the agent card and the steps

function defaultOpen() {                                                            // the step to open when none was picked
  if (S.open) return S.open;                                                        // the entry point's choice (the fact review screen: 2)
  const g = guideStep();                                                            // the guide's next step is the useful one
  return g ? g.step : 4;                                                            // first run over: making documents is the usual work
}
function renderRail() {                                                             // the right column, redrawn on every render
  const rail = $("rail");                                                           // the column
  const open = UI.open || defaultOpen();                                            // the open step
  document.body.dataset.open = String(open);                                        // the layout widens the rail for 2 and 6
  fill(rail, renderAgent(), ...[step1, step2, step3, step4, step5, step6].map((fn, i) => stepCard(i + 1, open === i + 1, fn())));  // the agent card, then a card per step
}
function stepCard(n, isOpen, s) {                                                   // one step: number, title, pill, line, sent, button
  const head = h("button", { class: "shead", type: "button", "aria-expanded": String(isOpen), onclick: () => openStep(isOpen ? -1 : n) },  // toggles; -1 means none open
    h("span", { class: "snum", text: String(n) }), h("span", { class: "stitle", text: t(STEP_TITLES[n - 1]) }), s.pill);  // number, translated title, and the step's pill
  return h("section", { class: "card step" + (isOpen ? " open" : ""), id: "step" + n, "data-step": n },  // the id lets openStep and the tests find it
    head,                                                                           // always shown, open or closed
    s.line ? h("p", { class: "sline" }, ...[].concat(s.line)) : null,               // one summary line, shown open or closed
    isOpen && s.body ? h("div", { class: "sbody" }, ...[].concat(s.body)) : null,   // the full body only on the open card
    s.error || null,                                                                // errors show even on a closed card
    isOpen ? s.sent : null,                                                         // the full note of what is sent
    h("div", { class: "sfoot" }, !isOpen && s.sent ? sentTag(s.sent) : null, ...[].concat(s.extra || []), s.main));  // closed cards show a short tag instead
}
function sentTag(line) {                                                            // a closed step's short note of what it sends
  const agent = line.classList.contains("agent");                                   // to the agent, or nothing
  // the full sentence sits in the tooltip
  return h("span", { class: "senttag " + (agent ? "agent" : "local"), title: line.textContent }, t(agent ? "Sent to the agent" : "Stays on this PC"));
}
function mainBtn(text, onclick, opts = {}) {                                        // the step's one main button
  return h("button", { class: "key pen", type: "button", text: t(text, opts.vars), onclick, disabled: opts.disabled, "data-main": "1" });  // data-main is for the tests
}

function renderAgent() {                                                            // the agent card, as Sidenote's
  const a = S.agent;                                                                // its data
  const name = AGENT_NAME[a.backend] || a.backend;                                  // the agent's name
  const P = { ready: ["ok", "Ready"], signed_out: ["bad", "Not signed in"], missing: ["off", "Not installed"], off: ["off", "Off"],  // each card state as a lamp and word
    checking: ["busy", "Checking"] }[a.state] || ["off", a.state];                  // the pill
  const on = a.backend !== "none";                                                  // the switch
  const usage = a.usage ? ["session", "week"].map((k) => a.usage[k] ? h("div", { class: "urow" },  // a meter row per window the agent reports
    h("span", { class: "ulab", text: t(k === "session" ? "Session" : "Week") }),    // which window the meter counts
    // never shrinks to nothing; the label speaks the share
    h("span", { class: "ubar", role: "img", "aria-label": t("{n}% used", { n: a.usage[k].used }) }, h("i", { style: `width:${Math.max(2, a.usage[k].used)}%` })),
    h("span", { class: "uval" }, h("b", { text: `${Math.round(a.usage[k].used)}%` }), " ", t("used"),  // the share in figures, beside the bar
      a.usage[k].resets ? h("span", { class: "ures", text: " · " + resetsIn(a.usage[k].resets) }) : null)) : null) : [];  // when the window starts over, if known
  // signing in disables the key until it finishes
  const fix = a.state === "signed_out" ? h("button", { class: "key sm", type: "button", text: a.signing_in ? t("Signing in…") : t("Sign in"), disabled: a.signing_in, onclick: signIn })
    // the install page, in a new tab
    : a.state === "missing" ? h("button", { class: "key sm", type: "button", text: t("Get {agent}", { agent: name }), onclick: () => window.open(a.install, "_blank", "noopener") })
    : null;                                                                         // one fix when there is a problem
  return h("section", { class: "card agent", id: "agentcard" },                     // the id lets the tests find the card
    h("div", { class: "shead static" }, h("span", { class: "stitle", text: t("Agent") }), pill(P[0], P[1]),  // a fixed head: this card never folds
      // a switch, so screen readers say on or off
      h("button", { class: "switch", role: "switch", type: "button", "aria-checked": String(on), "aria-label": t("Use an agent"), title: t("Use an agent"),
        onclick: () => api("/api/settings", { backend: on ? "none" : "auto" }).then(() => api("/api/agent/refresh", {})) })),  // off is none, on lets the server find one
    on ? h("div", { class: "who" },                                                 // who the agent is signed in as
      h("span", { class: "ava", text: (a.email || name || "?").slice(0, 1).toUpperCase() }),  // an initial in place of a picture
      h("span", { class: "mail", text: a.email || name }),                          // the account, else the agent's name
      h("span", { class: "how", text: [name, a.plan].filter(Boolean).join(" · ") || name })) :  // the agent and its plan, when known
      h("p", { class: "sline", text: t("Offerowl works without an agent; reading files and matching postings need one.") }),  // off is a real choice; say what it costs
    ...usage,                                                                       // the meters under the account
    fix ? h("div", { class: "sfoot" }, fix) : null);                                // the one fix, in the card's foot
}
function resetsIn(epoch) {                                                          // "resets in 2 h 13 min"
  const s = Math.max(0, epoch - Date.now() / 1000), d = Math.floor(s / 86400), hh = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);  // split the time left
  return d ? t("resets in {d} d", { d }) : hh ? t("resets in {h} h {m} min", { h: hh, m }) : t("resets in {m} min", { m });  // days, else hours and minutes, else minutes
}

// ---- step 1: add material
function step1() {                                                                  // returns the parts stepCard draws
  const ms = S.materials, c = counts(), tk = task("ingest");                        // materials, totals, the reading task
  const reading = tk.state === "running";                                           // reading now
  const failed = ms.filter((m) => ["needs_agent", "stopped"].includes(m.state));    // need the agent
  const p = reading ? pill("busy", "Reading") : !ms.length ? pill("off", "Not started") : failed.length ? pill("bad", "Needs the agent")  // reading, empty, stuck or done
    : pill("ok", "Done");                                                           // every file read as far as it can be
  // found and left to confirm, once a file is in
  const line = ms.length ? [h("b", { text: t("{n} facts found", { n: c.found }) }), t(", "), t("{m} to confirm", { m: c.to_confirm })] : t("Nothing added yet.");
  const zone = h("div", { class: "drop", id: "drop", tabindex: "0", role: "button", "aria-label": t("Add files"),  // a button role so the keyboard can reach it
    // Enter and Space open the picker like a click
    onclick: () => $("filepick").click(), onkeydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("filepick").click(); } } },
    svg(ICON.upload, 20), h("b", { text: t("Drop files here") }),                   // the icon and the main words
    h("span", { text: t("Old resumes, portfolios, reports or notes: PDF, Word, PowerPoint, pictures, text, or an Offerowl profile.") }));  // the kinds the reader accepts
  const rows = ms.map((m) => {                                                      // one row per file
    const st = { new: "Waiting", reading: "Reading…", done: m.facts ? "{n} facts" : "No facts in it", no_text: "No text in it",  // each material state as the words shown
      needs_agent: "Needs the agent", stopped: "Stopped part way", error: "Not readable" }[m.state] || m.state;  // unknown states show their raw name
    return h("li", { class: "mat" }, h("span", { class: "ktag", text: t(KINDFILE[m.kind] || "File") }), h("span", { class: "mname", text: m.name }),  // kind tag and name
      h("span", { class: "msize", text: sizeText(m.size) }), h("span", { class: "mstate s-" + m.state, text: t(st, { n: m.facts }) }),  // its size and its reading state
      h("button", { class: "x", type: "button", title: t("Remove {name}", { name: m.name }), "aria-label": t("Remove {name}", { name: m.name }),  // a label with the name
        onclick: () => api("/api/material/remove", { id: m.id }) }, svg(ICON.close, 13)));  // the server drops it and the facts read from it
  });
  const err = tk.state === "error" && tk.error ? errorBand(tk.error.code, { retry: readAgain }) : null;  // the reading task's failure, with a retry
  const bad = ms.find((m) => m.state === "error" && m.error === "profile_invalid");  // a broken profile file
  return { pill: p, line, body: [zone, rows.length ? h("ul", { class: "mats" }, ...rows) : null],  // the drop zone, then the list once there are files
    error: err || (bad ? errorBand("profile_invalid", { remove: () => api("/api/material/remove", { id: bad.id }) }) : null),  // a task error, else a broken profile file
    // say what leaves this PC and in what size
    sent: sentLine("agent", "the text of each file, in parts of up to 12,000 characters. The files stay on this PC; a profile file is read without the agent."),
    main: mainBtn("Add files", () => $("filepick").click()) };                      // the same picker as the drop zone
}

// ---- step 2: confirm facts
function step2() {                                                                  // returns the parts stepCard draws
  const c = counts(), rows = S.facts.rows;                                          // totals and facts
  // needs you while facts or details are missing
  const p = !c.found ? pill("off", "Waiting") : c.to_confirm ? pill("todo", "Needs you") : S.problems.length ? pill("todo", "Needs you") : pill("ok", "Done");
  // the three totals once anything was found
  const line = c.found ? t("{k} kept, {m} to confirm, {d} dropped", { k: c.kept, m: c.to_confirm, d: c.dropped }) : t("Facts appear here after step 1.");
  const want = { todo: (r) => !r.status, kept: (r) => r.status === "accepted", dropped: (r) => r.status === "rejected", all: () => true }[UI.filter];  // a test per tab
  const shown = rows.filter(want);                                                  // the facts in view
  const tabs = h("div", { class: "seg", role: "group", "aria-label": t("Facts shown") },  // filter tabs over the list
    // each tab with its count
    ...[["todo", "To confirm", c.to_confirm], ["kept", "Kept", c.kept], ["dropped", "Dropped", c.dropped], ["all", "All", c.found]].map(([k, word, n]) =>
      // the count sits beside the word
      h("button", { type: "button", class: UI.filter === k ? "on" : "", onclick: () => { UI.filter = k; render(); } }, t(word), h("span", { class: "n", text: String(n) }))));
  const list = h("ol", { class: "facts" }, ...shown.map(factRow));                  // the list
  // says why the list is empty
  const empty = !shown.length ? h("p", { class: "empty", text: t(c.found ? "No facts here." : "Add material in step 1, or type a fact below.") }) : null;
  const body = [detailsForm(), h("div", { class: "fhead" }, tabs), h("div", { class: "well" }, list, empty), typedForm()];  // details, the facts, then a typed one
  return { pill: p, line, body, sent: sentLine("local", "nothing is sent to the agent."),  // facts are confirmed here without the agent
    main: c.to_confirm ? mainBtn("Keep the {n} left", () => api("/api/facts/keep_all", {}), { vars: { n: c.to_confirm } })  // while facts wait, keep the rest in one go
      : mainBtn("Next: add a job", () => openStep(3), { disabled: !c.kept }) };     // the next step once at least one fact is kept
}
function field(key, label, value, opts = {}) {                                     // a labelled text field with autosave
  const v = key in UI.typing ? UI.typing[key] : (value || "");                      // what was typed wins until it is saved
  // a textarea for long fields; the key restores focus
  const input = h(opts.multi ? "textarea" : "input", { "data-key": key, value: v, placeholder: opts.ph ? t(opts.ph) : null, rows: opts.multi ? 3 : null,
    type: opts.type || null, "aria-invalid": opts.bad ? "true" : null,              // aria-invalid marks a missing required field
    oninput: (e) => { UI.typing[key] = e.target.value; opts.save && opts.save(e.target.value); } });  // remember the typing, then let the caller save it
  return h("label", { class: "fld" + (opts.wide ? " wide" : "") + (opts.bad ? " bad" : "") }, h("span", { text: t(label) }), input);  // a click on the label focuses it
}
function detailsForm() {                                                            // "Your details": the person's own fields
  const d = S.details, bad = new Set(S.problems);                                   // saved values, what is missing
  const f = (k, label, opts = {}) => field("d-" + k, label, d[k], { ...opts, save: (v) => saveDetails("d-" + k, k, v) });  // d- keys keep detail fields apart
  return h("div", { class: "details" },                                             // the person's own fields above the facts
    h("div", { class: "dhead" }, h("b", { text: t("Your details") }),               // a heading with the more or fewer toggle
      // rarely needed fields hide behind this toggle
      h("button", { class: "link", type: "button", text: UI.more ? t("Fewer fields") : t("More fields"), onclick: () => { UI.more = !UI.more; render(); } })),
    h("div", { class: "grid2" },                                                    // two columns of fields
      // name and email are required: marked when missing
      f("name", "Name", { bad: bad.has("name_missing"), ph: "e.g. Han Seoyun" }), f("email", "Email", { bad: bad.has("email_missing"), type: "email", ph: "e.g. you@example.com" }),
      UI.more ? f("name_en", "Name in English", { ph: "e.g. Han, Seoyun" }) : null, UI.more ? f("phone", "Phone") : null,  // optional fields only when more are shown
      UI.more ? f("tagline", "Title line", { ph: "e.g. BACKEND PLATFORM ENGINEER" }) : null,  // the role title line of the resume
      f("headline", "Headline", { wide: true, ph: "One line on what you build and run" }),  // one line that opens the resume
      UI.more ? f("intro", "Introduction", { wide: true, multi: true, ph: "Two or three sentences" }) : null));  // a longer introduction, also optional
}
function factRow(r) {                                                               // one fact: kind, title, where, what, the quote, three keys
  const kc = KCOLOR[r.kind] || "graphite";                                          // its hue
  if (UI.editing === r.cid) return editRow(r);                                      // being edited
  const e = r.edit || {};                                                           // edited fields win
  const val = (k) => (k in e ? e[k] : r[k]) || "";                                  // a shown field
  const meta = [val("org"), val("period")].filter(Boolean).join(" · ");             // where and when
  // where the fact came from, or typed by hand
  const src = r.origin === "typed" ? t("Typed by you") : r.source.name ? t("From {name}", { name: r.source.name }) + (r.source.more ? t(" and {n} more", { n: r.source.more }) : "") : "";
  const quote = r.origin === "typed" ? "" : String(r.quote || "").replace(/==/g, "");  // the line it rests on
  const stmt = val("statement");                                                    // what the fact says
  const showStmt = stmt && stmt !== val("title") && stmt.replace(/==/g, "") !== quote;  // not when it is the quote itself
  const act = (a) => api("/api/fact", { cid: r.cid, action: a });                   // keep or drop
  return h("li", { class: "fact s-" + (r.status || "todo"), "data-cid": r.cid },    // the status class colours kept and dropped facts
    h("div", { class: "ftop" }, h("span", { class: "kchip", style: `--kc: var(--${kc})`, text: t(KIND[r.kind] || "Other") }),  // the kind as a coloured chip
      // the title, else the start of the statement
      h("span", { class: "ft", text: val("title") || val("statement").slice(0, 60) }), r.edited ? h("span", { class: "tag", text: t("edited") }) : null),
    meta ? h("div", { class: "fmeta", text: meta }) : null,                         // where and when, if known
    showStmt ? h("p", { class: "fst" }, ...marked(stmt)) : null,                    // ==phrase== shows highlighted
    // the source line and file, so it can be checked
    quote || src ? h("blockquote", { class: "q" }, quote ? h("span", { class: "qt", text: quote }) : null, src ? h("cite", { text: src }) : null) : null,
    h("div", { class: "facts-acts" },                                               // the three keys
      h("button", { class: "key sm keep" + (r.status === "accepted" ? " on" : ""), type: "button", "aria-pressed": String(r.status === "accepted"),  // pressed when kept
        onclick: () => act(r.status === "accepted" ? "reset" : "keep") }, svg(ICON.check, 13), t("Keep")),  // pressing Keep again puts it back to undecided
      h("button", { class: "key sm", type: "button", onclick: () => { UI.editing = r.cid; render(); } }, svg(ICON.edit, 13), t("Edit")),  // the form replaces the row
      // aria-pressed says whether it is dropped
      h("button", { class: "key sm dropbtn" + (r.status === "rejected" ? " on" : ""), type: "button", "aria-pressed": String(r.status === "rejected"),
        onclick: () => act(r.status === "rejected" ? "reset" : "drop") }, svg(ICON.close, 13), t("Drop"))));  // pressing Drop again puts it back to undecided
}
function editRow(r) {                                                               // the edit form of one fact
  const e = r.edit || {}, v = (k) => (k in e ? e[k] : r[k]) || "";                  // current values
  const keys = { title: `e-${r.cid}-title`, org: `e-${r.cid}-org`, period: `e-${r.cid}-period`, statement: `e-${r.cid}-statement` };  // one typing key per field and fact
  const get = (k) => (keys[k] in UI.typing ? UI.typing[keys[k]] : v(k));            // typed or saved
  const save = () => {                                                              // keep the edited fact
    const fields = Object.fromEntries(Object.keys(keys).map((k) => [k, get(k)]));   // every field, typed or saved
    Object.values(keys).forEach((k) => delete UI.typing[k]);                        // the saved values take over from the typed ones
    UI.editing = null;                                                              // close the form before the redraw
    api("/api/fact", { cid: r.cid, action: "edit", fields });                       // the server keeps an edited fact as well
  };
  return h("li", { class: "fact editing", "data-cid": r.cid },                      // the same row, now a form
    h("div", { class: "grid2" },                                                    // two columns of fields
      // the title, place and period of the fact
      field(keys.title, "Title", v("title"), { wide: true }), field(keys.org, "Company or school", v("org")), field(keys.period, "Period", v("period"), { ph: "2022.03 ~ 2024.06" }),
      field(keys.statement, "What was done", v("statement"), { wide: true, multi: true })),  // the full statement, on its own wide row
    h("div", { class: "facts-acts" },                                               // save or cancel
      h("button", { class: "key sm pen", type: "button", text: t("Save and keep"), onclick: save }),  // saving also keeps the fact
      // cancel drops the typing and closes the form
      h("button", { class: "key sm", type: "button", text: t("Cancel"), onclick: () => { Object.values(keys).forEach((k) => delete UI.typing[k]); UI.editing = null; render(); } })));
}
function typedForm() {                                                              // a fact typed by hand
  // closed: only the link that opens it
  if (!UI.adding) return h("button", { class: "link add", type: "button", text: t("+ Type a fact by hand"), onclick: () => { UI.adding = true; render(); } });
  const g = (k) => UI.typing["n-" + k] || "";                                       // typed values
  return h("div", { class: "typed" },                                               // the form for a fact with no source file
    h("div", { class: "grid2" },                                                    // two columns of fields
      h("label", { class: "fld" }, h("span", { text: t("Kind") }),                  // what kind of fact this is
        h("select", { "data-key": "n-kind", onchange: (e) => { UI.typing["n-kind"] = e.target.value; } },  // kept with the typing until Add
          ...["project", "role", "education", "skill", "certificate", "award", "paper", "patent", "other"].map((k) =>  // the kinds a person would type by hand
            h("option", { value: k, selected: (g("kind") || "project") === k, text: t(KIND[k]) })))),  // project is the default kind
      field("n-title", "Title", ""), field("n-org", "Company or school", ""), field("n-period", "Period", "", { ph: "2022.03 ~ 2024.06" }),  // values live in the typing
      field("n-statement", "What was done", "", { wide: true, multi: true })),      // what was done, on a wide row
    h("div", { class: "facts-acts" },                                               // add or cancel
      h("button", { class: "key sm pen", type: "button", text: t("Add and keep"), onclick: () => {  // a typed fact is kept at once
        const req = { kind: g("kind") || "project", title: g("title"), org: g("org"), period: g("period"), statement: g("statement") };  // defaults to project, as shown
        ["kind", "title", "org", "period", "statement"].forEach((k) => delete UI.typing["n-" + k]);  // clear the form for the next fact
        UI.adding = false;                                                          // close the form before the redraw
        api("/api/fact/add", req).catch(() => toast(t("Write a title or what was done first.")));  // the server refuses a fact with no words
      } }),
      h("button", { class: "key sm", type: "button", text: t("Cancel"), onclick: () => { UI.adding = false; render(); } })));  // closes the form; the typing is kept
}
function marked(text) {                                                             // ==phrase== as the highlighter
  return String(text).split(/(==[^=]+==)/).map((part) => part.startsWith("==") && part.endsWith("==") && part.length > 4  // the capture keeps marked parts apart
    ? h("mark", { class: "hl", text: part.slice(2, -2) }) : part);                  // marked parts as a mark element, the rest as text
}

// ---- step 3: add a job
function step3() {                                                                  // returns the parts stepCard draws
  const j = job(), tk = j ? task("analyze:" + j.id) : {};                           // the job in view and its analysis
  const p = !S.jobs.length ? pill("off", "Not started") : tk.state === "running" ? pill("busy", "Matching") :  // matching runs right after a job is added
    tk.state === "error" ? pill("bad", "Needs the agent") : pill("ok", "Done");     // a failed match needs the agent
  const plan = j ? j.plan : {};                                                     // the analysis result
  // the job's name, and whether it was matched
  const line = j ? [h("b", { text: [j.company, j.role].filter(Boolean).join(" · ") || j.posting_head }), plan.skillsFocus ? " · " + t("matched") : ""] : t("No job yet.");
  const form = UI.form;                                                             // the form being written
  const keep = () => localStore("offerowl-jobform", JSON.stringify(UI.form));       // the form survives a reload
  const inp = (k, label, opts = {}) => h("label", { class: "fld" + (opts.wide ? " wide" : "") }, h("span", { text: t(label) }),  // a form field that saves into UI.form
    // j- keys keep the job form's fields apart
    h(opts.multi ? "textarea" : "input", { "data-key": "j-" + k, value: form[k] || "", placeholder: opts.ph ? t(opts.ph) : null, rows: opts.multi ? 6 : null,
      oninput: (e) => { form[k] = e.target.value; keep(); } }));                    // every key press survives a reload
  const add = async () => {                                                         // make the job
    if ((form.posting || "").trim().length < 20) { toast(t("Paste the posting first.")); return; }  // too short to be a posting; ask for it
    await api("/api/job", { company: form.company || "", role: form.role || "", posting: form.posting || "" });  // the server adds it and starts matching
    UI.form = {}; keep(); UI.newJob = false; schedule(); render();                  // clear and close the form, then poll the matching
  };
  const result = j && plan && (plan.skillsFocus || plan.projectOrder) ? h("dl", { class: "plan" },  // the analysis result once there is one
    plan.skillsFocus ? [h("dt", { text: t("Skills to lead with") }), h("dd", { text: plan.skillsFocus.join(", ") })] : null,  // the skills to put first
    // the first three projects to lead with
    plan.projectOrder ? [h("dt", { text: t("Projects first") }), h("dd", { text: projectTitles(plan.projectOrder).slice(0, 3).join(", ") })] : null) : null;
  const showForm = !S.jobs.length || UI.newJob;                                     // the form: first job, or another one asked for
  // company, role and the whole posting
  const body = [result, showForm ? h("div", { class: "grid2 jobform" }, inp("company", "Company", { ph: "e.g. Gamma Cloud" }), inp("role", "Role", { ph: "e.g. Backend engineer" }),
    inp("posting", "Posting", { wide: true, multi: true, ph: "Paste the whole job posting here" })) : null];  // the posting, on a wide row
  // a failed match retries the analysis only
  return { pill: p, line, body, error: tk.state === "error" ? errorBand(tk.error.code, { retry: () => api("/api/job/analyze", { job: j.id }).then(schedule) }) : null,
    sent: sentLine("agent", "the posting (up to 8,000 characters) and the names of your skill groups, strengths and projects."),  // say what leaves this PC for matching
    main: showForm ? mainBtn("Add the job", add) : mainBtn("Add another job", () => { UI.newJob = true; render(); }) };  // the form adds; otherwise open a new form
}
function projectTitles(ids) {                                                       // project ids as their titles
  const all = {}; for (const r of S.draft.roles) for (const p of r.projects) all[p.id] = p.title;  // every project id to its title, across roles
  return ids.map((id) => all[id]).filter(Boolean);                                  // ids no longer in the profile are skipped
}

// ---- step 4: make documents
function step4() {                                                                  // returns the parts stepCard draws
  const j = job();                                                                  // the job in view
  // no job yet: point back to step 3
  if (!j) return { pill: pill("off", "Waiting"), line: t("Add a job first."), sent: sentLine("local", "nothing is sent to the agent: the documents are typeset on this PC."),
    main: mainBtn("Make documents", () => openStep(3)) };                           // the main key opens step 3 instead
  const tk = task("build:" + j.id), b = j.builds[UI.lang];                          // the build task and the last edition
  const running = tk.state === "running";                                           // the main key waits while it runs
  const steps = { queued: "Starting", typesetting_resume: "Typesetting the resume", printing_deck: "Printing the deck", checking: "Checking",  // the pill word per stage
    previews: "Drawing the pages", writing_cover: "Writing the cover letter" };     // the last two stages of a build
  const issues = b ? b.issues.length : 0;                                           // defects found by the checks
  const p = running ? pill("busy", steps[tk.step] || "Working") : tk.state === "error" ? pill("bad", "Not made") : j.locked ? pill("ok", "Submitted")  // first match wins
    // out of date means the facts changed since
    : !b ? pill("off", "Not made yet") : b.stale ? pill("todo", "Out of date") : issues ? pill("bad", "{n} to fix", { n: issues }) : pill("ok", "Done");
  const line = b ? [h("b", { text: t("Resume {p} pages", { p: b.pages }) }), " · ", t("deck {s} slides", { s: b.slides }), " · ",  // pages, slides and what checks found
    // findings in red; otherwise the checks passed
    issues ? h("span", { class: "red", text: t("{n} check findings", { n: issues }) }) : t("checks passed")] : t("Pick a language and a colour, then make them.");
  const lang = h("div", { class: "seg", role: "group", "aria-label": t("Language of the documents") },  // the documents' language, not the panel's
    ...[["ko", "Korean"], ["en", "English"]].map(([v, w]) => h("button", { type: "button", class: UI.lang === v ? "on" : "", text: t(w),  // each language is built apart
      onclick: () => { UI.lang = v; localStore("offerowl-doclang", v); render(); } })));  // kept in this browser for next time
  const themes = h("div", { class: "swatches", role: "group", "aria-label": t("Colour") },  // the resume's colour packs from the server
    ...S.themes.map((v) => h("button", { type: "button", class: "sw sw-" + v + (UI.theme === v ? " on" : ""), "aria-pressed": String(UI.theme === v),  // swatch per pack
      // named colours, else the pack's own key
      title: t({ navy: "Navy", teal: "Teal", mono: "Grey" }[v] || v), onclick: () => { UI.theme = v; localStore("offerowl-doctheme", v); render(); } },
      h("i"), h("span", { text: t({ navy: "Navy", teal: "Teal", mono: "Grey" }[v] || v) }))));  // the colour dot, then its name
  const pages = h("div", { class: "seg", role: "group", "aria-label": t("Page limit") },  // the page limit the build aims for
    ...[2, 3, 4].map((n) => h("button", { type: "button", class: UI.maxPages === n ? "on" : "", text: t("{n} pages", { n }),  // two to four; the server allows up to six
      onclick: () => { UI.maxPages = n; localStore("offerowl-maxpages", String(n)); render(); } })));  // kept in this browser for next time
  const findings = b && (b.issues.length || b.notes.length) ? h("ul", { class: "findings" },  // a list only when the checks said something
    ...b.issues.map((x) => h("li", { class: "red", text: checkText(x) })), ...b.notes.map((x) => h("li", { text: checkText(x) }))) : null;  // defects in red, notes plain
  const coverSeg = S.features.cover ? h("div", { class: "seg", role: "group", "aria-label": t("Cover letter") },  // only in copies that can make a cover letter
    ...[[true, "Include"], [false, "Leave out"]].map(([v, w]) => h("button", { type: "button", class: UI.cover === v ? "on" : "", text: t(w),  // include or leave it out
      onclick: () => { UI.cover = v; localStore("offerowl-cover", v ? "1" : "0"); render(); } }))) : null;  // kept in this browser for next time
  const cv = b && b.cover;                                                          // the letter of this edition
  const cover = !S.features.cover || !cv ? null : cv.state === "done"               // nothing without the feature or a letter
    ? h("p", { class: "sline" }, h("b", { text: t("Cover letter {n} page", { n: cv.pages }) }), " · ",  // a made letter: its pages and checks
        cv.issues.length ? h("span", { class: "red", text: t("{n} check findings", { n: cv.issues.length }) }) : t("checks passed"))  // red findings, or checks passed
    : cv.state === "needs_agent" ? h("div", { class: "err" }, h("p", { text: t("The cover letter needs the agent to write it.") }),  // the agent writes it; turn it on
        h("button", { class: "key sm", type: "button", text: t("Turn on the agent"), onclick: () => agentOn(build) }))  // turning it on makes the documents again
    : h("p", { class: "sline red", text: t("The cover letter could not be made this time.") });  // any other state: say this run failed
  const body = j.locked ? [findings, cover,                                         // a submitted edition: what was sent, nothing to choose
    h("p", { class: "lockline", text: t("Submitted on {date}. The copies you sent are kept with the job.", { date: j.locked.at }) })] : [  // the lock date, copies kept
    h("div", { class: "opts" }, h("div", { class: "orow" }, h("span", { text: t("Language") }), lang),  // the choices, each in a labelled row
      // the colour and page limit rows
      h("div", { class: "orow" }, h("span", { text: t("Colour") }), themes), h("div", { class: "orow" }, h("span", { text: t("Pages at most") }), pages),
      coverSeg ? h("div", { class: "orow" }, h("span", { text: t("Cover letter") }), coverSeg) : null),  // the cover letter row, if the feature exists
    findings, cover];                                                               // results under the choices
  const err = tk.state === "error" && tk.error ? errorBand(tk.error.code, { retry: build }) : S.engine && !b ? errorBand(S.engine, {}) : null;  // build error or no tools
  const extra = b ? [h("button", { class: "key", type: "button", text: t("Export to Desktop"), onclick: exportDocs }),  // export needs an edition to copy
    j.locked ? null : h("button", { class: "key", type: "button", text: t("Lock when submitted"), onclick: lockDocs })] : [];  // no lock key on a locked edition
  return { pill: p, line, body, error: err, extra,                                  // the parts stepCard places
    sent: sentLine("local", "nothing is sent to the agent: the documents are typeset on this PC."),  // typesetting never leaves this PC
    main: j.locked ? null : mainBtn(b ? "Make them again" : "Make documents", build, { disabled: running }) };  // no remaking a submitted edition; wait while running
}
function checkText(x) {                                                             // a check finding in the panel's language
  if (x === "check_failed") return t("The checks could not run this time.");        // the server could not run its checks
  const rules = [                                                                   // the generic checks' own words (src/check_generic.py)
    [/^회사가 빠졌다: (.+)$/, "A company is missing from the resume: {a}"], [/^과제가 빠졌다: (.+)$/, "A project is missing from the resume: {a}"],  // a missing company or project
    [/^쪽 수 (\d+) > 상한 (\d+)/, "{a} pages, more than the limit of {b}"], [/^마지막 쪽이 거의 비었다/, "The last page is nearly empty."],  // too many pages, or an empty last page
    [/외톨이 줄/, "A line stands alone at the top or foot of a page."], [/^(\d+)장 '([^']*)': (.+)$/, "Slide {a} ({b}): {c}"]];  // a lone line, or a deck slide's own finding
  for (const [re, words] of rules) { const m = String(x).match(re); if (m) return t(words, { a: m[1], b: m[2], c: m[3] }); }  // the first rule that matches wins
  return String(x);                                                                 // as the check wrote it
}

// ---- step 5: prepare the interview
function step5() {                                                                  // returns the parts stepCard draws
  const f = S.features, j = job();                                                  // what this copy has
  if (!f.interview) return { pill: pill("soon", "Coming soon"), line: t("The interview kit comes in a later version."),  // a copy without the kit says it is coming
    sent: sentLine("local", "nothing is sent yet."), main: mainBtn("Coming soon", null, { disabled: true }) };  // a disabled key keeps the card's shape
  const open = async () => {                                                        // open, starting it first when needed
    if (!j) return openStep(3);                                                     // the kit works on a job, so add one first
    if (!f.interview_up) {                                                          // its own server is not running yet
      const r = await api("/api/interview/start", { job: j.id });                   // the server starts the kit for this job
      if (!r.started) { toast(t("The interview kit could not be started.")); return; }  // it could not start; say so and stop
      UI.waitInterview = Date.now(); schedule(); toast(t("Starting the interview kit…")); return;  // poll fast until the kit answers
    }
    window.open(f.interview_url + "?job=" + encodeURIComponent(j.id), "_blank", "noopener");  // the kit opens on this job, in a new tab
  };
  if (UI.waitInterview && (f.interview_up || Date.now() - UI.waitInterview > 60000)) {  // up, or given up on after a minute
    if (!f.interview_up) toast(t("The interview kit could not be started."));      // never came up: say so once
    UI.waitInterview = null;                                                        // the fast polling stops either way
  }
  return { pill: f.interview_up ? pill("ok", "Ready") : pill("off", "Not started"), // ready once its server answers
    line: j ? t("Questions, scripts and practice for {job}.", { job: j.company || j.role || j.posting_head }) : t("Add a job first."),  // the kit's purpose for this job
    sent: sentLine("agent", "what the interview kit lists on its own page when it drafts scenes."),  // the kit lists what it sends on its own page
    main: mainBtn(f.interview_up ? "Open the interview kit" : "Start the interview kit", open, { disabled: !j }) };  // start it first, open it after
}

// ---- step 6: track applications
function step6() {
  const jobs = S.jobs;                                                              // every job
  const sel = jobs.find((j) => j.id === UI.boardSel) || job();                      // the picked card
  const p = jobs.length ? pill("ok", "{n} on the board", { n: jobs.length }) : pill("off", "Waiting");  // how many jobs the board holds
  const col = (stage) => h("div", { class: "col", "data-stage": stage,              // one column per stage, each a drop target
    ondragover: (e) => { e.preventDefault(); e.currentTarget.classList.add("over"); }, ondragleave: (e) => e.currentTarget.classList.remove("over"),  // lit under a drag
    ondrop: (e) => { e.preventDefault(); const id = e.dataTransfer.getData("text/plain"); if (id) api("/api/board", { job: id, stage }); } },  // a drop sets this stage
    h("h4", {}, t(STAGE[stage]), h("span", { class: "n", text: String(jobs.filter((j) => j.stage === stage).length) })),  // the stage name and how many it holds
    ...jobs.filter((j) => j.stage === stage).map((j) => boardCard(j, sel && sel.id === j.id)));  // the stage's cards, the picked one marked
  const nextOf = sel ? S.stages[Math.min(S.stages.indexOf(sel.stage) + 1, S.stages.length - 1)] : null;  // where the button moves it
  return { pill: p, line: jobs.length ? t("{a} preparing, {b} submitted, {c} interviewing, {d} with a result", {  // a count per stage once there are jobs
      a: jobs.filter((j) => j.stage === "preparing").length, b: jobs.filter((j) => j.stage === "submitted").length,
      c: jobs.filter((j) => j.stage === "interview").length, d: jobs.filter((j) => j.stage === "result").length }) : t("Jobs you add appear here."),
    body: jobs.length ? [h("div", { class: "board" }, ...S.stages.map(col)), sel ? boardDetail(sel) : null] : null,  // the board, then the picked card's details
    sent: sentLine("local", "nothing is sent to the agent."),                       // the board stays on this PC
    main: mainBtn(sel && sel.stage !== "result" ? "Move to {stage}" : "Move to the next stage", () => sel && api("/api/board/next", { job: sel.id }),  // one stage onward
      { disabled: !sel || sel.stage === "result", vars: { stage: nextOf ? t(STAGE[nextOf]) : "" } }) };  // disabled at the last stage or with nothing picked
}
function boardCard(j, picked) {                                                     // one application on the board
  const date = (j.dates || {})[j.stage] || "";                                      // the date of its stage
  return h("div", { class: "bcard" + (picked ? " on" : ""), draggable: "true", tabindex: "0", "data-job": j.id, "aria-pressed": String(picked),  // for drag and keyboard
    ondragstart: (e) => e.dataTransfer.setData("text/plain", j.id), onclick: () => { UI.boardSel = j.id; render(); },  // the id travels with the drag; a click picks it
    onkeydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); UI.boardSel = j.id; render(); } } },  // Enter and Space pick it like a click
    h("b", { text: j.company || j.role || j.posting_head }), j.company && j.role ? h("span", { class: "brole", text: j.role }) : null,  // company, else role or posting
    h("span", { class: "bdate", text: date }),                                      // when it reached this stage
    j.next ? h("span", { class: "bnext", text: "→ " + j.next }) : null);            // the next step the person wrote
}
function boardDetail(j) {                                                           // the picked application's date, next step and result
  const date = (j.dates || {})[j.stage] || "";                                      // the date of its stage
  const k = (f) => `b-${j.id}-${f}`;                                                // field keys
  const val = (f, v) => (k(f) in UI.typing ? UI.typing[k(f)] : v);                  // typed or saved
  return h("div", { class: "bdetail" },                                             // the editable details of the picked card
    h("p", { class: "bwho" }, h("b", { text: [j.company, j.role].filter(Boolean).join(" · ") || j.posting_head }), " · ", t(STAGE[j.stage])),  // who it is and its stage
    h("div", { class: "grid3" },                                                    // three columns of fields
      h("label", { class: "fld" }, h("span", { text: t("Date") }), h("input", { type: "date", "data-key": k("date"), value: val("date", date),  // saved when it changes
        onchange: (e) => { UI.typing[k("date")] = e.target.value; saveBoard(j.id, "date", e.target.value); } })),  // remember it, then save after a pause
      // what comes next, saved as it is typed
      h("label", { class: "fld wide2" }, h("span", { text: t("Next step") }), h("input", { "data-key": k("next"), value: val("next", j.next || ""), placeholder: t("e.g. Interview on Friday"),
        oninput: (e) => { UI.typing[k("next")] = e.target.value; saveBoard(j.id, "next", e.target.value); } })),  // remember it, then save after a pause
      // the result field only at the last stage
      j.stage === "result" ? h("label", { class: "fld wide" }, h("span", { text: t("Result") }), h("input", { "data-key": k("result"), value: val("result", j.result || ""),
        // remember it, then save after a pause
        placeholder: t("e.g. Offer"), oninput: (e) => { UI.typing[k("result")] = e.target.value; saveBoard(j.id, "result", e.target.value); } })) : null),
    h("button", { class: "link", type: "button", text: t("Remove from the board"), onclick: () => api("/api/board", { job: j.id, removed: true }) }));  // off the board
}

// ---------------------------------------------------------------- the notebook

function renderNotebook() {                                                         // the left column, redrawn on every render
  const nb = $("notebook"), j = job(), b = j ? j.builds[UI.lang] : null;            // the column, the job, its edition
  const TABS = [["resume", "Resume"], ["deck", "Deck"], ["cover", "Cover letter"], ["interview", "Interview"]];  // the notebook's tabs, in order
  const tabs = h("div", { class: "nbtabs seg", role: "tablist", "aria-label": t("Documents") },  // a tablist so screen readers treat them as tabs
    // aria-selected marks the tab in view
    ...TABS.map(([k, w]) => h("button", { type: "button", role: "tab", class: UI.tab === k ? "on" : "", "aria-selected": String(UI.tab === k), text: t(w),
      onclick: () => { UI.tab = k; render(); } })));                                // switching tabs is local; nothing is saved
  // the tabs, then when the edition was made
  const head = h("div", { class: "nbhead" }, tabs, b ? h("span", { class: "nbmeta", text: t("Made {at}", { at: b.at }) + (b.stale ? " · " + t("out of date") : "") }) : null);
  const base = j ? `/doc/${encodeURIComponent(j.id)}/${UI.lang}/` : "";             // the edition's files
  const imgs = (prefix, n, cls, word) => Array.from({ length: n }, (_, i) => h("figure", { class: cls },  // one figure per page or slide preview
    h("img", { src: `${base}preview/${prefix}-${i + 1}.png?v=${encodeURIComponent(b.at)}`, alt: t(word, { n: i + 1 }), loading: "lazy" })));  // new builds skip the cache
  let sheets;                                                                       // each sheet: its rows of [margin label, content]
  if (UI.tab === "resume") sheets = b ? [[["Resume", h("div", { class: "pages" }, ...imgs("r", b.pages, "page", "Page {n}"))]]] : draftSheets();  // pages, else the draft
  else if (UI.tab === "deck") sheets = [b ? [["Deck", h("div", { class: "slides" }, ...imgs("d", b.slides, "slide", "Slide {n}"))]]  // the deck's slides once made
    : [["Deck", h("p", { class: "empty", text: t("The deck appears here after step 4.") })]]];  // else say when it will appear
  // the letter: coming soon, its pages, or a note
  else if (UI.tab === "cover") sheets = [!S.features.cover ? [["Cover letter", h("p", { class: "empty", text: t("Coming soon: cover letters arrive in a later version.") })]]
    : b && b.cover && b.cover.state === "done" ? [["Cover letter", h("div", { class: "pages" }, ...imgs("c", b.cover.pages, "page", "Page {n}"))]]  // the letter's pages
    : [["Cover letter", h("p", { class: "empty", text: t("The cover letter appears here after step 4.") })]]];  // else say when it will appear
  // the kit lives in its own tab; say where
  else sheets = [[["Interview", h("p", { class: "empty", text: S.features.interview ? t("Open the interview kit from step 5. It opens in its own tab.") : t("Coming soon: the interview kit arrives in a later version.") })]]];
  const stale = b && b.stale && (UI.tab === "resume" || UI.tab === "deck") ? h("div", { class: "stalenote" },  // a note when the facts moved on
    // remake, unless the edition is locked
    h("p", { text: t("The facts changed since these pages were made.") }), j.locked ? null : h("button", { class: "key sm", type: "button", text: t("Make them again"), onclick: build })) : null;
  const sheet = (rows, i) => h("article", { class: "sheet" + (b && b.stale ? " stale" : ""), id: i ? null : "sheet" }, i ? null : stale,  // the id and note on sheet one
    // each row: a margin label, then its content
    ...rows.map(([label, content, red]) => h("div", { class: "nrow" }, h("div", { class: "mg" + (red ? " red" : ""), text: label ? t(label) : "" }), h("div", { class: "nc" }, content))));
  fill(nb, head, h("div", { class: "spread" + (sheets.length > 1 ? " two" : "") }, ...sheets.map(sheet)));  // two sheets side by side when there are two
}
function welcomeRows() {                                                            // the first page: what Offerowl does, the steps, what stays here
  const c = counts();                                                               // facts so far
  const stepRow = (n, title, what, done) => h("li", { class: "wstep" + (done ? " done" : "") },  // one step on the welcome page, ticked when done
    h("span", { class: "box", "aria-hidden": "true" }, done ? svg(ICON.check, 12) : null),  // a tick in the box when done
    h("span", { class: "wt" }, h("b", { text: t(title) }), h("span", { text: t(what) })),  // the step's name and what it covers
    // done, coming soon or not started
    h("span", { class: "ws " + (done ? "ok" : n === 5 && !S.features.interview ? "soon" : ""), text: t(done ? "Done" : n === 5 && !S.features.interview ? "Coming soon" : "Not started") }));
  return [                                                                          // rows: margin label, content, red label
    ["Start", h("div", { class: "welcome" },                                        // the opening: what Offerowl is for
      h("h1", {}, t("From the files you have to "), h("mark", { class: "hl", text: t("an application you can send") })),  // the promise, its last words highlighted
      // one sentence on what it does
      h("p", { class: "sub", text: t("Offerowl reads your old documents, keeps only the facts you confirm, and makes each job's resume and deck from them.") })), true],
    ["Steps", h("ol", { class: "wsteps" },                                          // the six steps with their progress
      stepRow(1, "Add material", "Old resumes, portfolios, reports and notes", S.materials.length > 0),  // done once any file is added
      stepRow(2, "Confirm facts", "Keep, edit or drop each fact, with the line it came from", c.found > 0 && !c.to_confirm),  // done once facts exist and none wait
      stepRow(3, "Add a job", "Paste a posting; it is matched to your facts", S.jobs.length > 0),  // done once a job is added
      stepRow(4, "Make documents", "Resume and portfolio deck, checked, ready to export", false),  // step 4 shows the made documents
      stepRow(5, "Prepare the interview", "Questions, scripts and practice for the job", false),  // the kit's own page tracks this
      stepRow(6, "Track applications", "Where each application stands and what comes next", false))],  // the board in step 6 tracks this
    ["On this PC", h("ul", { class: "legend" },                                     // what stays here and what leaves
      h("li", { class: "local" }, h("b", { text: t("Stays on this PC") }), " ", t("your files, the facts and every document.")),  // files, facts and documents stay local
      h("li", { class: "agent" }, h("b", { text: t("Sent to the agent") }), " ", t("only what a step needs; each step says what.")))]];  // only what a step needs leaves
}
function draftSheets() {                                                            // the profile as it stands, on one or two pages
  const d = S.draft, p = d.person;                                                  // the draft and who
  if (!p.name && !d.roles.length) return [welcomeRows()];                          // nothing yet: the first page
  const a = [], z = [];                                                             // the left page and the right page
  a.push(["Profile", h("div", { class: "who-page" },                                // the person: name, title line, opening lines
    h("h1", {}, p.name || t("Your name"), p.name_en ? h("small", { text: p.name_en }) : null),  // a placeholder name until one is given
    p.tagline ? h("p", { class: "tagline", text: p.tagline }) : null,               // the title line, when set
    d.headline ? h("p", { class: "headline" }, ...marked(d.headline)) : null,       // the headline with its highlights
    d.intro ? h("p", { class: "intro" }, ...marked(d.intro)) : null,                // the introduction with its highlights
    h("p", { class: "sub draftnote", text: t("Draft from the facts you kept. Make documents in step 4 to see the typeset pages.") }))]);  // a draft, not typeset pages
  // the overview cards as term and text
  if (d.cards.length) a.push(["Overview", h("dl", { class: "cards2" }, ...d.cards.map(([k, v]) => h("div", {}, h("dt", { text: k }), h("dd", { text: v || "" }))))]);
  if (d.roles.length) a.push(["Experience", h("div", { class: "roles" }, ...d.roles.map((r) => h("div", { class: "role" },  // each employment with its projects
    h("div", { class: "rhead" }, h("b", { text: r.org || "" }), r.title ? h("span", { text: r.title }) : null,  // the employer and the title held
      h("span", { class: "per", text: [r.start, r.end === null ? t("now") : r.end].filter((x) => x !== undefined && x !== "").join(" ~ ") })),  // a null end reads as now
    // each project's title and period
    ...r.projects.map((pr) => h("div", { class: "proj" }, h("div", { class: "phead" }, h("b", { text: pr.title }), pr.period ? h("span", { class: "per", text: pr.period }) : null),
      pr.summary ? h("p", {}, ...marked(pr.summary)) : null)))))]);                 // the project's summary with its highlights
  if (d.highlights.length) z.push(["Key project", h("div", { class: "hls" }, ...d.highlights.map((x) => h("div", { class: "hlc" },  // key project cards on the right page
    h("div", { class: "phead" }, h("b", { text: x.title }), x.where ? h("span", { class: "per", text: x.where }) : null),  // its title and where it was done
    h("dl", { class: "rows" }, ...x.rows.map(([k, v]) => [h("dt", { text: k }), h("dd", {}, ...marked(v || ""))])))))]);  // its rows, each with highlights
  // strengths as term and text
  if (d.competencies.length) z.push(["Strength", h("dl", { class: "rows" }, ...d.competencies.map(([k, v]) => [h("dt", { text: k }), h("dd", { text: v || "" })]))]);
  // the stack layers as term and text
  if (d.layers.length) z.push(["Stack", h("dl", { class: "rows" }, ...d.layers.map(([k, v]) => [h("dt", { text: k }), h("dd", { text: v || "" })]))]);
  if (d.education.length) z.push(["Education", h("ul", { class: "plain" }, ...d.education.map((e) => h("li", {},  // education, one line each
    // school, major and degree, then the years
    h("b", { text: e.school }), " ", [e.major, e.degree].filter(Boolean).join(" "), h("span", { class: "per", text: [e.start, e.end].filter(Boolean).join(" ~ ") }))))]);
  // skills by category
  if (d.skills.length) z.push(["Skills", h("dl", { class: "skills" }, ...d.skills.map((s) => [h("dt", { text: s.category }), h("dd", { text: s.items.join(", ") })]))]);
  for (const s of d.sections) z.push([s.title || "Other", h("ul", { class: "plain" }, ...s.items.map((it) => h("li", { text: it })))]);  // other profile sections, listed
  // about me as heading and paragraph
  if (d.about.length) z.push(["About me", h("div", { class: "about" }, ...d.about.map(([k, v]) => h("div", {}, h("b", { text: k }), h("p", { text: v || "" }))))]);
  if (d.motivation) z.push(["Motivation", h("p", { class: "intro", text: d.motivation })]);  // why this job, as one paragraph
  return z.length ? [a, z] : [a];                                                   // two pages side by side when wide
}

// ---------------------------------------------------------------- drawing everything, keeping the focus

function render() {                                                                 // draws everything from S and UI
  if (!S) return;                                                                   // nothing to draw before the first state
  const f = document.activeElement, key = f && f.dataset ? f.dataset.key : null;    // the field being typed in
  const sel = key && "selectionStart" in f ? [f.selectionStart, f.selectionEnd] : null;  // the caret, so typing is not interrupted
  const railTop = $("rail").scrollTop, nbTop = $("notebook").scrollTop;              // scroll positions
  const sheetTop = $("sheet") ? $("sheet").scrollTop : 0;                           // the sheet scrolls on its own too
  renderBar(); renderGuide(); renderRail(); renderNotebook();                       // every part
  $("rail").scrollTop = railTop; $("notebook").scrollTop = nbTop; if ($("sheet")) $("sheet").scrollTop = sheetTop;  // put every scroll back where it was
  if (key) {                                                                        // the same field, the same caret
    const g = document.querySelector(`[data-key="${CSS.escape(key)}"]`);            // escaped, since keys hold job and fact ids
    if (g) { g.focus({ preventScroll: true }); if (sel && g.setSelectionRange && g.type !== "email" && g.type !== "date") try { g.setSelectionRange(sel[0], sel[1]); } catch (_) { /* not a text field */ } }
  }
  document.title = (job() ? (job().company || job().role) + " · " : "") + "Offerowl";  // the tab names the job in view
}

// ---------------------------------------------------------------- files dropped anywhere

$("filepick").addEventListener("change", (e) => { const fs = [...e.target.files]; e.target.value = ""; if (fs.length) upload(fs); });  // lets one file be added twice
let dragDepth = 0;                                                                  // nested dragenter/leave
// only file drags dim the page
window.addEventListener("dragenter", (e) => { if ([...(e.dataTransfer?.types || [])].includes("Files")) { dragDepth++; document.body.classList.add("dragging"); } });
window.addEventListener("dragleave", () => { dragDepth = Math.max(0, dragDepth - 1); if (!dragDepth) document.body.classList.remove("dragging"); });  // zero ends the dim
window.addEventListener("dragover", (e) => { if ([...(e.dataTransfer?.types || [])].includes("Files")) e.preventDefault(); });  // allow the drop, but only for files
window.addEventListener("drop", (e) => {                                            // a file dropped on the page goes to step 1
  if (![...(e.dataTransfer?.types || [])].includes("Files")) return;                // not files: let the browser handle it
  e.preventDefault(); dragDepth = 0; document.body.classList.remove("dragging");    // stop the browser opening the file; end the dim
  const fs = [...e.dataTransfer.files]; if (fs.length) { if (UI.open !== 1) openStep(1); upload(fs); }  // show step 1 so the reading is visible
});

refresh();                                                                          // the first state
