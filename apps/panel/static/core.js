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
  if (key && (tag === "input" || tag === "textarea" || tag === "select") && typeof UI !== "undefined" && UI.typed[key] !== undefined) el.value = UI.typed[key];  // their words, and a choice in a list, survive a redraw
  return el;                                                                        // callers nest it straight into another h()
}
function fill(el, ...kids) {                                                       // replaceChildren without empty entries
  el.replaceChildren(...kids.flat(3).filter((k) => k !== null && k !== undefined && k !== false && k !== ""));  // null would become the text "null"
  return el;                                                                        // lets callers return fill() in one expression
}
// A key an input method is using (Korean, Japanese, Chinese): the Enter that ends a syllable, the Escape that takes a word
// back. It is never the page's: an Enter acted on here sends or closes with the last syllable half typed. Chrome and Firefox
// send such a key inside the composition (isComposing). Safari ends the composition first and sends the key after it, no
// longer composing, with the key code every browser gives a key its input method used (229): both are asked
const imeKey = (e) => e.isComposing || e.keyCode === 229;
// The Latin letter of a shortcut (Ctrl+K, Cmd+Z), lower case: the letter the layout types, else the one printed where the key
// stands, since a Korean or Cyrillic layout names its own letter in e.key
const letterKey = (e) => (/^[a-z]$/i.test(e.key) ? e.key : (/^Key([A-Z])$/.exec(e.code || "") || ["", e.key])[1]).toLowerCase();
// The digit of a shortcut (Alt+1): what the key types, else the one printed on it, since a Mac's Option types another
// character with it ("¡" for Option+1). Not with Ctrl down: that pair is how Windows sends AltGr, which types characters
const digitKey = (e) => (/^\d$/.test(e.key) ? e.key : e.ctrlKey ? "" : (/^Digit(\d)$/.exec(e.code || "") || ["", ""])[1]);
const MAC = /mac|iphone|ipad/i.test((navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "");   // an Apple keyboard
const GROWS = window.CSS && CSS.supports("field-sizing", "content");                // the browser itself keeps a box as tall as its words (Safari from 26.2)
function growBoxes(root) {                                                          // the same where it does not: a long request was typed into a box two lines high, with no handle to pull
  if (GROWS || !root) return;
  const y = window.scrollY;                                                         // a page read at its foot moves while a box is measured
  for (const b of root.querySelectorAll(".ask-input textarea, .field textarea.short")) {   // the boxes skin.css gives field-sizing
    b.style.height = "0";                                                           // measured from its least height, so it shrinks again too
    const tall = b.scrollHeight + b.offsetHeight - b.clientHeight;                  // its words and its borders
    b.style.height = b.offsetHeight ? `${tall}px` : "";                             // the stylesheet's least and most still hold; a box not shown keeps its own
  }
  if (Math.abs(window.scrollY - y) > 1) window.scrollTo({ top: y, behavior: "instant" });   // back where it was
}
addEventListener("input", (e) => { if (e.target.matches && e.target.matches("textarea")) growBoxes(e.target.parentElement); });   // as it is typed
addEventListener("resize", () => growBoxes(document));                              // the words wrap anew
const keyName = (mod, key) => (MAC ? { Ctrl: "\u2318", Alt: "\u2325" }[mod] + key : `${mod}+${key}`);   // a shortcut as this keyboard names it: ⌘K and ⌥1 on a Mac, Ctrl+K and Alt+1 elsewhere
const SVGNS = "http://www.w3.org/2000/svg";                                         // icons are SVG
function icon(name, w) {                                                            // a line icon in Sidenote's hand: a 24 grid, round ends, the text's colour
  const s = document.createElementNS(SVGNS, "svg");                                 // the svg
  const filled = name === "pause";                                                  // the one solid mark
  // drawn on the 24 grid, shown through its middle 21: every mark 14% larger in its box (the median mark used 17 of 24, so a
  // 16 px box drew an 11 px mark), the line kept as thick on screen (1.8 x 21/24)
  for (const [k, v] of Object.entries({ viewBox: "1.5 1.5 21 21", fill: filled ? "currentColor" : "none", stroke: filled ? "none" : "currentColor", "stroke-width": "1.575",
    "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true", focusable: "false" })) s.setAttribute(k, v);  // outline in the text's colour
  s.setAttribute("data-i", name);                                                   // its name, so a key can move its mark the way it points (skin.css)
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
  agent: '<path d="M9.5 6.5c.55 4.2 2.8 6.45 7 7c-4.2.55-6.45 2.8-7 7c-.55-4.2-2.8-6.45-7-7c4.2-.55 6.45-2.8 7-7z"/><path d="M18 2.5c.35 1.85 1.65 3.15 3.5 3.5c-1.85.35-3.15 1.65-3.5 3.5c-.35-1.85-1.65-3.15-3.5-3.5c1.85-.35 3.15-1.65 3.5-3.5z"/>',   // AI: two sparkles, any agent's (the eight-ray star was Claude's mark)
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
  info: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11.2v5"/><path d="M12 7.9v.1"/>',   // a note that tells
  alert: '<path d="M12 4.2l8.6 15H3.4z"/><path d="M12 10v4.2"/><path d="M12 16.9v.1"/>',   // a note that something went wrong
  lock: '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
  panel: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M15 4v16"/>',
  desktop: '<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M9 20.5h6M12 17v3.5"/>',
  person: '<circle cx="12" cy="8.5" r="3.5"/><path d="M5 20a7 7 0 0 1 14 0"/>',
  chat: '<path d="M4.5 5.5h15v10h-9l-4.5 4v-4h-1.5z"/>',
  motion: '<path d="M3 12h4l3-7 4 14 3-7h4"/>',
  back: '<path d="M14.5 5.5 8 12l6.5 6.5"/>',
  layers: '<path d="M12 3.5 21 8l-9 4.5L3 8z"/><path d="m3 12.5 9 4.5 9-4.5M3 16.5 12 21l9-4.5"/>',   // Make: what goes in, stacked into documents
  case: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8.5 7V5.5A1.5 1.5 0 0 1 10 4h4a1.5 1.5 0 0 1 1.5 1.5V7M3 12.5h18"/>',   // an application: a briefcase
  list: '<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="18" r="1"/>',
  columns: '<rect x="3" y="4" width="5" height="16" rx="1"/><rect x="9.5" y="4" width="5" height="11" rx="1"/><rect x="16" y="4" width="5" height="8" rx="1"/>',   // a board of stages
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
  calendar: '<rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M3.5 10h17"/><path d="M8 3v4"/><path d="M16 3v4"/>',   // a month's page: pick a day
  search: '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>',
  slides: '<rect x="3" y="4.5" width="18" height="12" rx="1.5"/><path d="M12 16.5V20M8.5 20h7M7 9h6M7 12h10"/>',   // a deck to print
  map: '<path d="M9 4.5 3.5 6.5v13L9 17.5l6 2 5.5-2v-13L15 6.5z"/><path d="M9 4.5v13M15 6.5v13"/>',   // the question map
  mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/>',   // practice out loud
  plus: '<path d="M12 5v14M5 12h14"/>',
  chart: '<path d="M4 20h16"/><path d="M7 16v-5M12 16V7M17 16v-8"/>',   // the Insights view: columns on a baseline
  trash: '<path d="M4 7h16M9.5 7V4.5h5V7"/><path d="M6.5 7l1 13h9l1-13"/><path d="M10 11v5.5M14 11v5.5"/>',   // deleted for good: a bin, its lid lifted
  restore: '<path d="M4 4v5h5"/><path d="M4.6 15a8 8 0 1 0 .9-7.7L4 9"/>',   // put back: an arrow coming round to where it was
  grid: '<rect x="4" y="4" width="6.5" height="6.5" rx="1"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1"/>',   // the contents: every section at once
  sliders: '<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',   // how a view is shown: its type size and column width
  wide: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',   // the part in view over the whole width
};
// a company's mark: its initials on a square of its own colour, so a list of applications reads by face as well as by name
const MONO_HUES = ["#2f6eba", "#0f766e", "#7c3aed", "#b45309", "#be185d", "#4d7c0f", "#475569", "#9a3412"];   // dark enough for white letters (4.5:1); never the brand navy, which the list itself is
function mono(name, size, stage) {
  const s = String(name || "?").trim();                                             // the company's name
  const lead = s.replace(/^[^\p{L}\p{N}\p{Extended_Pictographic}]+/u, "") || s;      // from its first letter, digit or emoji: "<b>" and quotes are not a name's initial
  const words = lead.split(/[\s,()]+/).filter(Boolean);                            // its words
  const first = (x) => { try { const g = new Intl.Segmenter(undefined, { granularity: "grapheme" }).segment(x)[Symbol.iterator]().next().value; return g ? g.segment : ""; } catch (_) { return [...x][0] || ""; } };   // one whole character as a reader sees it: an emoji with its joiners, never half a pair (slice(0, 1) drew "\ufffd")
  const ini = /^[A-Za-z0-9]/.test(lead) ? (words.length > 1 ? words[0][0] + words[1][0] : lead.slice(0, 2)).toUpperCase() : first(lead);   // two Latin letters, or one Hangul syllable or emoji
  let hsh = 0; for (const ch of s) hsh = (hsh * 31 + ch.codePointAt(0)) >>> 0;       // the same name, the same colour, on every screen
  return h("span", { class: "mono" + (size ? " " + size : ""), "data-stage": stage || null, style: stage ? null : `--mc:${MONO_HUES[hsh % MONO_HUES.length]}`, "aria-hidden": "true", text: ini });   // a stage given: its colour, which means something
}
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
  theme: localStore("offerowl-doctheme") || "mono",                                 // the resume's colour pack, until the server's (settings doc_theme) arrives
  maxPages: Number(localStore("offerowl-maxpages")) || null,                        // the page limit picked in this browser; none: each edition's own
  maxPagesChosen: localStore("offerowl-maxpages") !== null,                          // picked in this browser; else an edition made before keeps its own limit
  changesOpen: null,                                                                // the edition whose picture of changed pages is open ("<id>|<lang>", docs.js changesBand)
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
  boards: {},                                                                       // the last interview board of each job and language, shown while a newer one loads (views.js boardOf)
  pending: {},                                                                      // keys being fetched now
  tagged: {},                                                                       // large documents by kind, with the tag each came with: asked again per revision, a 304 keeps them
  docWait: {},                                                                      // keys asked again only after this time (a busy or unreachable server), getDoc
  docTries: {},                                                                     // how many times in a row each failed, for the wait
  notified: {},                                                                     // reminders already shown as notifications
  typed: {},                                                                        // words typed in forms not sent yet, by field key
  fieldNotes: {},                                                                   // a field whose words were refused: its note and those words, by field key, through a redraw
};
const DRAFT_KEYS = /^(j-|r-|i-|f-|sentence-edit$)/;                                 // forms whose words are kept until sent (the rest save as you type): i- is an interview round
document.addEventListener("input", (e) => {                                         // every keystroke in a kept form
  const k = e.target && e.target.dataset && e.target.dataset.key;                   // its field
  if (k && DRAFT_KEYS.test(k)) UI.typed[k] = e.target.value;                        // kept until the form is sent or closed
});
function forget(prefix) {                                                           // a form was sent or closed: its words and its fields' notes go
  for (const k of Object.keys(UI.typed)) if (k.startsWith(prefix)) delete UI.typed[k];
  for (const k of Object.keys(UI.fieldNotes)) if (k.startsWith(prefix)) delete UI.fieldNotes[k];
}

// ---------------------------------------------------------------- the API

const NOT_SAVED = /^\/api\/v1\/(interview\/start|jobs\/select|open|ask|agent\/[a-z_-]+|onboarding|paths)(\?|$)/;   // writes that keep none of the person's work: the kit started, a job in view, a folder opened, an ask begun, the agent checked, the guide closed, paths looked at
async function api(path, body, tries = 2) {                                         // one request; writes return the new state
  if (path === "/api/v1/jobs/select") UI.ownJob = null;                            // an application chosen in this window: the one the server keeps, as every window has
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
  if (r.status === 503 && j && j.error === "busy" && tries > 0) {                   // every slot of the server was taken (src/ownport.py): the request never reached the API
    const wait = Math.min(5, Math.max(1, parseInt(r.headers.get("Retry-After") || "2", 10) || 2));   // the seconds it asked for, 1 to 5
    await new Promise((done) => setTimeout(done, wait * 1000));                     // then the same request again, which is safe: nothing of it was done
    return api(path, body, tries - 1);
  }
  if (j && j.state) { S = ownJob(j.state); render(); }                              // every write sends the state back (a window on its own application keeps it)
  if (!r.ok) throw Object.assign(new Error(j.error || "unexpected"), { info: j, status: r.status });   // a refused request, with its status (a 503 is the server's load, not a refusal)
  if (body !== undefined && !NOT_SAVED.test(path)) flashSaved();                   // autosave: say it was kept (a request that keeps nothing says nothing)
  return j;                                                                         // callers read extra fields such as started or undone
}
async function postFile(url, file, tries = 2) {                                     // a file sent as its raw bytes and its own name, as every upload goes; a busy server is asked again, as api() asks it
  const cap = /^\/api\/v1\/photo/.test(url) ? 10e6 : /^\/api\/v1\/workspace\/restore/.test(url) ? 4e9 : 60e6;   // the server's own limits (web.py MAX_PHOTO, MAX_BACKUP, MAX_UPLOAD)
  if (file.size > cap) return new Response(JSON.stringify({ error: "too_large" }), { status: 413, headers: { "Content-Type": "application/json" } });   // said here as the server says it: sent, it reset the connection and read as "not answering"
  const r = await fetch(url, { method: "POST", body: file, headers: { "Content-Type": "application/octet-stream", "X-File-Name": enc(file.name) } });
  if (r.status === 503 && tries > 0) {                                              // every slot of the server was taken (src/ownport.py): the file never reached the API
    const j = await r.clone().json().catch(() => ({}));
    if (j.error === "busy") {
      const wait = Math.min(5, Math.max(1, parseInt(r.headers.get("Retry-After") || "2", 10) || 2));   // the seconds it asked for, 1 to 5
      await new Promise((done) => setTimeout(done, wait * 1000));
      return postFile(url, file, tries - 1);                                        // the same file again: nothing of it was kept
    }
  }
  return r;                                                                         // the caller reads it as before
}
async function act(path, body, okText, okKind = "done") {                          // a write from a button: errors become a toast
  try {
    const j = await api(path, body);
    if (okText) toast(okText, okKind === "done" && j && j.step ? { words: t("Undo"), run: () => undoOnly(j.step) } : null, okKind);   // a change made: its Undo on the note (a phone's band covers the bar's)
    schedule(); return j;                                                           // polled while a task runs
  }
  catch (e) { actFailed(path, e); return null; }                                   // the reason in words; a server gone says so too, beside the bar's band
}
function actFailed(path, e) {                                                       // a refused or lost write said in a toast
  if (e.message === "offline" && offlineSaid()) return;                             // the bar's band says it already, in sight: a note saying it again was the same words twice
  toast(e.message === "offline" ? (/^\/api\/v1\/undo/.test(path) ? t("Offerowl is not answering, so nothing was undone.") : t("Offerowl is not answering, so this was not saved.")) : errorText(e), null, "bad");   // an undo is not a save
}
function offlineSaid() {                                                            // the bar's band says the server is not answering, where the person sees it
  const b = UI.offline && document.querySelector("#top .bar-off .band"), r = b && b.getBoundingClientRect();   // drawn as the server went (setOffline draws it first)
  return !!(r && r.height && r.bottom > 0 && r.top < innerHeight);                   // in the window: a phone's bar may have scrolled away with it, and then the note says it
}
// A "next step" box saves the words it started from along with the new ones: a window whose box started from words
// another window has since changed is refused, and shows the other window's words with a note, never overwriting them
async function saveNext(el, jid) {
  const sent = el.value;                                                            // what was typed
  try {
    await api("/api/v1/tracker/edit", { job: jid, next: sent, next_was: el.dataset.was || "" });   // the words it started from
    el.dataset.was = sent;                                                          // saved: the next save starts from these
    schedule();                                                                     // polled while a task runs
  } catch (e) {
    if (!(e.info && e.info.what === "next_changed")) return actFailed("/api/v1/tracker/edit", e);   // anything else is said as any failed write is
    toast(t("The next step was changed in another window, so your words were not saved. Its words are shown."), null, "bad");   // said, never silent
    await refresh();                                                                // the other window's words
    const now = ((S.jobs || []).find((j) => j.id === jid) || {}).next || "";        // what the server holds
    document.querySelectorAll(`[data-job-next="${CSS.escape(jid)}"]`).forEach((b) => { b.value = now; b.dataset.was = now; });   // every box of this card shows them
  }
}
// A window opened on one application's scripts (/?job=<id>&show=scripts, app.js fromAddress) keeps that application: the
// panel's other windows keep theirs, and the server's choice stays the plain panel's. It lasts until an application is
// chosen in this window (api above) or that one is gone
function ownJob(st) {                                                               // a state with this window's own application in view
  if (st && st.system) ON_MAC = st.system === "mac";                               // the computer Offerowl runs on: its words say "this Mac" there
  if (!st || !UI.ownJob) return st;                                                 // a plain window: the server's choice
  if (!(st.jobs || []).some((j) => j.id === UI.ownJob)) { UI.ownJob = null; return st; }   // removed meanwhile: the server's choice again (the note says it went)
  if (st.job !== UI.ownJob && S && S.job === UI.ownJob) st.english = S.english;    // a write's state is the server's view: its translation flag as the last poll gave it for this one
  st.job = UI.ownJob;                                                               // this window's application
  return st;
}
let stateTag = { tag: "", of: null };                                               // the ETag of the state drawn, and that very state object
async function refresh() {                                                          // the state again
  // the tag is sent only while S is still the state it came with: a write, or another read, that put a newer S in place
  // asks for the whole state again, or a 304 could keep that S beside a server that went back to the tagged one
  const tag = stateTag.of === S && S ? stateTag.tag : "";                           // "" asks for the whole state
  const asked = S;                                                                  // the state this question goes out from
  try {
    const r = await fetch("/api/v1/state" + (UI.ownJob ? "?job=" + enc(UI.ownJob) : ""), { cache: "no-store", headers: tag ? { "If-None-Match": tag } : {} });  // no-store: the tag is ours, not the browser cache's; a window on its own application asks for the state as it sees it
    setOffline(false);                                                              // any answer at all means the server is back
    if (r.ok) {                                                                     // a new state (a 304 is not ok: nothing changed, nothing to draw)
      const came = await r.json();                                                  // unpacked by the browser when it came compressed
      if (S !== asked) return refresh();                                            // a write was answered meanwhile, and this may be the state from before it (the guide just closed opened again): asked anew
      const before = S;                                                             // the state drawn until now
      S = ownJob(came);
      stateTag = { tag: r.headers.get("ETag") || "", of: S };                       // for the next poll
      render();                                                                     // drawn
      noteEnded(before, S);                                                         // long work that ended out of sight says so
      if (typeof fromAddress === "function") fromAddress();                         // a window opened on one application's scripts goes there once (app.js)
    }
  } catch (_) { setOffline(true); }                                                 // no server at all: the band says so
  schedule();                                                                       // and again later
}
// Long work that ended while the person was not looking at it says so in a note, with a key that goes to it, as Sidenote's
// notes take one to the answer: a request to the AI with its sheet closed, a run that made the documents with another view
// open. Work seen ending on its own screen needs no note
function noteEnded(before, now) {
  const was = (k) => ((before && before.tasks) || {})[k] || {}, is = (k) => ((now && now.tasks) || {})[k] || {};
  const ended = (k) => was(k).state === "running" && is(k).state && is(k).state !== "running" && is(k).run === was(k).run;   // this very run, no longer running
  if (ended("ask") && !UI.askOpen) {                                                // the answer is in the sheet, which is closed
    const ok = is("ask").state === "done";
    toast(ok ? t("The AI answered your request.") : t("The AI's request did not finish."), { words: t("See the answer"), run: () => askToggle(true) }, ok ? "done" : "bad");
  }
  const shown = before && before.job ? (before.jobs || []).find((j) => j.id === before.job) : null;   // the application in view before this poll
  if (shown && !(now.jobs || []).some((j) => j.id === shown.id) && ["jobs", "documents"].includes(UI.view))   // gone since, and not by this window (a write here draws its own state first)
    toast(t("{name} was removed in another window. It may be in the Trash.", { name: [shown.company, shown.role].filter(Boolean).join(", ") || shown.id }), null, "info");
  for (const k of Object.keys((now && now.tasks) || {})) {                          // PDFs that could not be made: said in a note as well as in the band, and a switch that went back says why
    if (!k.startsWith("build:") || !ended(k) || is(k).state !== "error" || !is(k).error) continue;
    const e = is(k).error, words = errorInfo(e.code, { detail: e.detail }).msg;     // the band's own words
    const asked = !!(UI.blindAsk && String(UI.blindAsk.key || "").startsWith(k.slice(6) + "|"));   // the blind edition's switch was pressed for it: it shows the PDFs as they were again
    toast(asked ? t("The blind edition's switch went back: {why}", { why: words }) : words, null, "bad");
    if (asked) UI.blindAsk = null;                                                  // said once
  }
  if (ended("autopilot") && UI.view !== "make") {                                   // the run's result is on Make
    const ok = is("autopilot").state === "done";
    toast(ok ? t("The documents are made.") : t("Making the documents stopped."), { words: t("Open"), run: () => go("make") }, ok ? "done" : "bad");
  }
}
let pollTimer = null;                                                               // the next refresh
function schedule() {                                                               // fast while something runs
  clearTimeout(pollTimer);                                                          // one pending refresh at a time, never a pile
  // a hidden tab does not poll: it asks once when it is shown again (below). Only with notifications on does it keep a slow
  // poll, so a reminder that falls due still shows while the tab is in the background (views.js notifyDue)
  const notes = typeof Notification !== "undefined" && Notification.permission === "granted";   // reminders can show as notifications
  if (document.hidden && !notes) return;                                            // nothing to show anyone until the tab is back
  const running = S && (Object.values(S.tasks || {}).some((x) => x.state === "running") || S.agent.state === "checking" || S.agent.signing_in);  // anything in progress
  pollTimer = setTimeout(refresh, document.hidden ? 60000 : running ? 900 : 8000);  // a minute in the background, else a second or eight
  document.documentElement.dataset.working = running ? "on" : "";                    // the owl's eyes glow while something is made (skin.css)
  const hr = new Date().getHours();                                                 // the hour on this PC
  document.documentElement.dataset.hour = hr >= 20 || hr < 6 ? "night" : "day";     // after dark the desk's lamp is on (skin.css)
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });   // shown again: the state now, then the poll goes on
const docFailed = (prefix) => Object.keys(UI.docTries || {}).some((k) => k.startsWith(prefix));   // a document of this family was asked for and did not come (the server is down, or busy)
function setOffline(off) {                                                          // the band that says the server is gone
  if (UI.offline === off) return;                                                   // no redraw when nothing changed
  UI.offline = off;                                                                 // the views read this flag
  if (!off) UI.docWait = {};                                                        // the server is back: a document that failed meanwhile is asked for at once, not after its wait
  if (S) render();                                                                  // nothing to draw before the first state arrives
}
async function getDoc(key, path, fam) {                                             // a fetched document, cached by key; fam: the same document under its other keys (interview.js)
  if (UI.docs[key] || UI.pending[key]) return UI.docs[key] || null;                 // cached, or on its way
  if ((UI.docWait[key] || 0) > Date.now()) return null;                             // the server was busy or out of reach: asked again after a while (below)
  UI.pending[key] = true;                                                           // one fetch per key
  const held = fam ? UI.tagged[fam] : null;                                         // the copy held under an earlier key, with the tag the server gave it
  let passing = false;                                                              // a failure that passes (busy, a server error, no connection): never kept as the answer
  try {
    const r = await fetch(path, { cache: "no-store", headers: held ? { "If-None-Match": held.tag } : {} });   // no-store: the tag is ours, not the browser cache's
    if (r.status === 304 && held) UI.docs[key] = held.doc;                          // unchanged: the copy held, not megabytes again
    else if (r.status >= 500) passing = true;                                       // 503 busy and the like: asked again, never drawn as "could not be read" for good
    else {
      UI.docs[key] = await r.json();                                                // the answer, a refusal (4xx) included: it says why
      const tag = r.headers.get("ETag");                                            // what the server named it
      if (fam && r.ok && tag) UI.tagged[fam] = { tag, doc: UI.docs[key] };          // held for the next revision's question
    }
  }
  catch (_) { passing = true; }                                                     // no connection, or an answer that was not JSON
  delete UI.pending[key];                                                           // done
  if (passing) {                                                                    // asked again: after 2 s, then 4, 8, 16, at most every 30 s, while the page still draws it
    const n = (UI.docTries[key] || 0) + 1; UI.docTries[key] = n;
    const wait = Math.min(30000, 1000 * 2 ** Math.min(n, 5));
    UI.docWait[key] = Date.now() + wait;
    setTimeout(() => { if (!UI.docs[key]) { UI.docsVer++; render(); } }, wait + 50);   // drawn again then: the part that wants it asks again
    return null;
  }
  delete UI.docTries[key]; delete UI.docWait[key];                                  // a good answer: the next failure starts again at 2 s
  UI.docsVer++;                                                                     // something new arrived
  render();                                                                         // drawn with it
  return UI.docs[key];                                                              // for callers that wait
}

// ---------------------------------------------------------------- words shared by several places

const KIND = { role: "Employment", project: "Project", education: "Education", skill: "Skills", paper: "Paper", patent: "Patent",  // fact kinds; t() translates them
  award: "Award", certificate: "Certificate", other: "Other", card: "Overview", highlight: "Key project", layer: "Tools",
  competency: "Strength", about: "About me", motivation: "Motivation", typed: "Typed by you", profile: "Profile" };
const STAGE = { preparing: "Preparing", submitted: "Submitted", interview: "Interview", result: "Result" };  // the tracker's columns
function newestFirst(list) {                                                        // applications the newest first: by the day each was added, then by when on that day (one day's stood oldest first)
  const at = new Map(list.map((j, i) => [j.id, i]));                                // the server's own order: by day, then by its count
  return (a, b) => String(b.created || "").localeCompare(String(a.created || "")) || (b.seq || 0) - (a.seq || 0) || (at.get(b.id) ?? 0) - (at.get(a.id) ?? 0);
}
const RATING = { strong: "Met", weak: "In part", none: "Not met" };                 // how well a posting line is covered: the words Insights uses
const RATING_CLS = { strong: "rate strong", weak: "rate weak", none: "rate none", draft: "ai" };   // its lamp: met, in part, not met, as the figures colour them
const CATEGORY = { asked: "Asked before", posting: "Posting lines", resume: "Resume lines", portfolio: "Portfolio pages", term: "Terms", behavioral: "Behavioral",  // the question map's kinds
  company: "Company", opening: "Opening", scenario: "Situations", case: "Case questions", technical: "Job knowledge", logistics: "Pay and timing", offer: "After the offer" };
const AGENT_NAME = { "claude-code": "Claude Code", codex: "Codex", "openai-compat": "Local model", none: "No agent", standin: "Stand-in", auto: "AI agent" };  // names a person knows; "auto" is the card while "Find it automatically" has found none
const AGENT_CHOICES = [["auto", "Find it automatically"], ["claude-code", "Claude Code"], ["codex", "Codex"], ["openai-compat", "Local model"], ["none", "Off"]];   // the settings menu's and the guide's list; no agent reads as the state it leaves, the card's own word
const VIEWS = [["make", "Make"], ["profile", "Profile"], ["jobs", "Applications"], ["documents", "Documents"], ["insights", "Insights"], ["library", "Library"]];   // an application holds its fit, questions, interview and progress  // the navigation, in order: making first
const ISSUE = { number: "a number the evidence does not have: {w}", number_word: "a counted word the evidence does not have: {w}",  // why a sentence is stopped
  latin: "a tool or name the evidence does not have: {w}", org: "a company the evidence does not have: {w}", no_evidence: "no fact backs this sentence",
  claim: "it says {w}, the evidence says {said}", other: "something the evidence does not say: {w}" };
const GENERAL = "-general";                                                         // the edition with no job (apps/api/app.py has the same name)
const job = () => (S.jobs || []).find((j) => j.id === S.job) || null;               // the job in view (none while the general edition is)
const named = () => (S.editions || []).find((e) => e.id === S.job) || null;       // the named general edition in view, if one is
const jobId = () => (job() || named() ? S.job : undefined);                         // the job or named edition a request names: none for the general edition
const edition = () => job() || named() || S.general || null;                        // what PDFs are made for: the job in view, a named edition, else the general edition
const sentAway = () => !!(job() && job().locked);                                   // the job in view was submitted and locked: its documents stay as they went
const task = (key) => (S.tasks || {})[key] || {};                                   // one task's state
const docLang = () => UI.docLang || (typeof job === "function" && job() && job().locked && job().locked.lang) || S.profile_lang || "ko";   // the document's language: chosen, else what a submitted application went out in
const pagesAsked = () => (UI.maxPagesChosen && UI.maxPages) || null;               // the page limit sent with a build: the one picked in this browser, else none (each edition's own, src/market.py)
const lookOf = (lang) => (S.looks && S.looks[lang]) || {};                          // what an edition prints now: the market's defaults with the person's choices (state "looks")
const markCls = () => ({ none: "hl hl-none", bold: "hl hl-bold" })[lookOf(S.profile_lang || "ko").highlight] || "hl";   // marked words drawn as the profile's edition prints them
const taskMarks = () => Object.entries(S.tasks || {}).map(([k, v]) => [k, Object.entries(v || {}).filter(([f]) => f !== "t")]);   // the tasks without their clocks
const rev = () => [S.history, S.undo_id, (S.facts || {}).counts && JSON.stringify(S.facts.counts), (S.facts || {}).rev,  // what changes when the profile changes (rev: any fact's rows; undo_id: a new or rewritten step)
  JSON.stringify((S.jobs || []).map((j) => [j.id, j.plan && j.plan.at, j.plan && (j.plan.projectOrder || []).join(), j.kit])),
  JSON.stringify(taskMarks())].join("|");                                          // each task as it reads, not
// its clock: the clock moves at every report of a run, and a redraw for it (the canvas, the documents fetched again) stalled the
// page for a tenth of a second or more; a step, a result, a run's steps and every write's undo step still count

const PARTS = { browser: "Chrome or Edge", node: "Node.js", pillow: "Pillow for Python", node_modules: "the typesetting libraries" };   // what PDFs need without Docker
function partWords(needs) {                                                         // those parts in words, each once (fonts are named one by one)
  return [...new Set((needs || []).map((n) => t(PARTS[n] || (String(n).startsWith("fonts:") ? "the font files" : n))))].join(", ") || t(PARTS.browser);
}
function errorInfo(code, ctx = {}) {                                                // what went wrong, in words, and the one fix for it
  const agent = t(AGENT_NAME[(S && S.agent && S.agent.backend) || "claude-code"]);  // the agent's name, in the page's language
  const E = {
    agent_unavailable: { msg: t("No agent is turned on, so the agent could not do this."), fix: t("Turn on the agent"), go: () => openAgentMenu() },
    agent_stopped: { msg: t("The agent stopped part way."), fix: t("Try again"), go: ctx.retry },
    talk_failed: { msg: t("The talk could not be made. Check the brief's topics and that this job has a resume made."), fix: t("Try again"), go: ctx.retry },
    needs_draft: { msg: t("The slides use the resume's sentences. Write the resume first."), fix: t("Write the resume"), go: () => { const ed = edition(); if (ed) writeResume(ed.id); } },
    needs_translation: { msg: t("The English edition needs your profile in English."), fix: t("Translate with the agent"), sent: t("Translating sends the words of your profile that a draft does not hold to the agent."), go: () => act("/api/v1/translate", { job: jobId() }) },
    own_lang: { msg: t("The resume you brought in for this one has no edition in this language."), fix: null },   // an own edition, in its languages only
    own_file_type: { msg: t("Bring in a PDF or a Word file for a resume or a cover letter, and a PDF for a portfolio."), fix: null },   // what an own file may be
    name_missing: { msg: t("Your name is missing."), fix: t("Fill in your details"), go: () => go("profile") },
    email_missing: { msg: t("Your email address is missing."), fix: t("Fill in your details"), go: () => go("profile") },
    no_roles: { msg: t("Keep at least one job you held."), fix: t("Open your profile"), go: () => go("profile") },
    no_record: { msg: t("Add a resume, a transcript, project or activity notes."), fix: t("Open your profile"), go: () => go("profile") },   // no role, school, project or activity kept yet
    engine_not_ready: { msg: t("The typesetting tools are not installed yet."), fix: t("Install them"), go: () => act("/api/v1/engine/setup", {}) },
    renderer_missing: { msg: (S.engine_needs || []).length ? t("Making PDFs needs Docker on this PC. Without it they need: {parts}. The live canvas shows the same document.", { parts: partWords(S.engine_needs) })
      : t("Making PDFs needs Docker on this PC for now. The live canvas shows the same document."), fix: t("Get Docker"), href: "https://docs.docker.com/get-docker/" },
    browser_missing: { msg: t("Making PDFs on this PC needs: {parts}. The live canvas shows the same document.", { parts: partWords(S.engine_needs) }),   // Windows and the desktop app: no Docker path
      ...((S.engine_needs || []).includes("browser") ? { fix: t("Get Chrome"), href: "https://www.google.com/chrome/" } : { fix: t("Check again"), go: () => refresh() }) },   // a Mac comes with Safari alone
    locked: { msg: t("This sentence is locked. Unlock it to change it."), fix: null },
    regen_rejected: { msg: t("The agent's new words said something the evidence does not, so they were not used."), fix: t("Try again"), go: ctx.retry },
    no_evidence: { msg: t("There is no evidence to write from."), fix: null },
    no_answers: { msg: t("No question has an answer yet, so there is nothing to send."), fix: null },   // 0.17.0: the answers' mail is set from them
    build_failed: { msg: t("The documents could not be made.") + (buildCause(ctx.detail) ? " " + buildCause(ctx.detail) : ""), hover: ctx.detail || null, fix: t("Try again"), go: ctx.retry },   // a known cause in words; the engine's own on hover
    blind_table: { msg: t("Your table for the blind edition cannot be read. Pick it again in the inspector's Style tab."), fix: t("Open the Style tab"),   // a table changed by hand since it was kept
      go: () => { UI.tab = "style"; UI.drawer = true; render(); } },
    setup_failed: { msg: t("The typesetting tools could not be installed."), fix: t("Try again"), go: () => act("/api/v1/engine/setup", {}) },
    unexpected: { msg: t("Something went wrong on this PC's side. It is written in the log."), fix: t("Try again"), go: ctx.retry },
  };
  return E[code] || E.unexpected;                                                   // an unknown code is a general error
}
// A failed build's reason in the person's words, for the causes a PC is known to give; the engine's own line stays on the
// band's hover (the band read "서류를 만들지 못했습니다. Cannot find module 'docx'", English after the Korean sentence)
const BUILD_CAUSES = [[/no LibreOffice/, "A Word file of your own needs LibreOffice on this PC. Install it, or bring the file in as a PDF."],
  [/Cannot find module|MODULE_NOT_FOUND/i, "A part of the typesetting tools is missing on this PC."],
  [/Failed to launch|browser process|Target closed|Protocol error|Navigation failed/i, "The browser that typesets the PDFs stopped."],
  [/timed? ?out|Timeout|ETIMEDOUT/i, "Typesetting took too long and was stopped."],
  [/heap out of memory|ENOMEM|Allocation failed/i, "This PC ran out of memory while typesetting."],
  [/ENOSPC|no space left/i, "There is not enough free space on this PC's disk."],
  [/EACCES|EPERM|permission denied|access is denied/i, "This PC did not let a file of the documents be written."]];
function buildCause(detail) {                                                       // the cause in words, or "" for one not known
  const hit = BUILD_CAUSES.find(([re]) => re.test(String(detail || "")));
  return hit ? t(hit[1]) : "";
}
function refusedWords(why) {                                                        // why a Word or PowerPoint file stayed home while its PDF went, in words
  const [code, a, b] = String(why || "").split(":");                                // word_pages:7:6, ppt_slides:12:13, or a code alone
  if (code === "word_pages") return t("Word file not exported: Word gives it {word} pages, the PDF has {pdf}.", { word: a, pdf: b });   // Word breaks the pages elsewhere
  if (code === "ppt_slides") return t("PowerPoint file not exported: PowerPoint gives it {slides} slides, the PDF has {pages} pages.", { slides: a, pages: b });
  const W = { word_unopened: t("Word file not exported: Word did not open it."), docx_unready: t("Word file not exported: it could not be made ready for Word."),
    ppt_unopened: t("PowerPoint file not exported: PowerPoint did not open it."), pptx_unmade: t("PowerPoint file not exported: it could not be made from the PDF.") };
  return W[code] || "";                                                             // another code: nothing to add
}
function shutWords(code) {                                                          // a folder this PC's system did not let Offerowl use: which, and where to allow it
  const read = code === "paths_refused";                                            // what the person pointed at, else the Desktop
  if (MAC) return read ? t("macOS did not let Offerowl read what is there. Allow it in System Settings, Privacy & Security, Files & Folders, or drop the files here.")
    : t("macOS did not let Offerowl use the Desktop, so nothing was saved there. Allow it in System Settings, Privacy & Security, Files & Folders, then try again.");
  return read ? t("This PC did not let Offerowl read what is there. Allow reading it, or drop the files here.")
    : t("This PC did not let Offerowl use the Desktop, so nothing was saved there. Allow writing to that folder, then try again.");
}
function errorText(e) {                                                             // a refused request as one sentence
  const what = (e.info && e.info.what) || e.message || "";                          // the server's own word
  if (/^unsupported:(\d+)/.test(what)) return tn(what.split(":")[1], "{n} sentence has no evidence. Fix it before exporting.", "{n} sentences have no evidence. Fix them before exporting.");
  if (/^blind_leak:(\d+)/.test(what)) return tn(what.split(":")[1], "{n} pattern of your table still shows in the blind edition, so nothing was exported. Add it to what the table covers and make the PDFs again.",   // a covered name in a PDF's text, title or link
    "{n} patterns of your table still show in the blind edition, so nothing was exported. Add them to what the table covers and make the PDFs again.");
  if (/^parity:(\d+)$/.test(what)) return tn(what.split(":")[1], "This edition says {n} thing otherwise than the edition in the language your facts are written in, so nothing was exported. Make both editions' PDFs again to see where.",   // a translation held to its source (apps/api/services/documents/task_compare.py)
    "This edition says {n} things otherwise than the edition in the language your facts are written in, so nothing was exported. Make both editions' PDFs again to see where.");
  if (what === "parity_unchecked") return t("The two languages' editions could not be compared, so nothing was exported. Make the PDFs again.");   // a check that did not run is never taken for passed
  if (/^blind_pattern:\w+:\d+$/.test(what)) { const [, list, n] = what.split(":"); return t("Pattern {n} of {list} in that table cannot be used. Fix it and pick the file again.", { n, list }); }   // the first pattern Python or JavaScript would read otherwise
  if (what === "busy" && e.status === 503) return t("Offerowl is answering many requests at once. Try again in a moment.");   // every slot still taken after two tries (src/ownport.py)
  if (what === "desktop_refused" || what === "paths_refused") return shutWords(what);   // the system's own refusal
  const words = {
    posting: t("Paste the whole posting: it is too short to read."), bad_link: t("That link cannot be read. Paste the posting's text instead."),
    unreachable: t("The page did not answer. Paste the posting's text instead."), not_text: t("That link is not a web page. Paste the posting's text instead."),
    empty: t("That page has no text Offerowl can read. Paste the posting's text instead."), too_large: t("That page is too large. Paste the posting's text instead."),
    not_built: t("Make the PDFs first."), locked: t("This application was submitted and locked."), edit_in_korean: t("Edit the Korean sentence, then translate again."),
    no_fact: t("Change this part in your profile."), at: t("Pick a date for the reminder."), date: t("Pick a real date."), text: t("Write what to be reminded of."), sentence: t("That sentence changed. Pick it again."),
    style: t("That file is not a rules file."), photo: t("Use a JPEG or PNG photo."), answers_need_attention: t("An answer still needs your fix. Its problems are under it."),
    questions: t("Write the question first."), no_questions: t("No question was found in it. Paste the form's questions as they appear."), question: t("That question changed. Open the job again."),
    checks_failed: t("These documents did not pass their checks, so they stay here. The list above the document says what failed."),
    changed: t("The PDFs changed after they were checked. Make the PDFs again."), copy_unreadable: t("The copy on the Desktop did not read back, so it was taken away. Try again."),
    material_changed: t("This file changed after you added it, so no copy was made."), material: t("That file is no longer in the list. Open the job again."),
    next_changed: t("The next step was changed in another window, so your words were not saved. Its words are shown."),
    round_changed: t("This round was changed in another window, so your changes were not saved. It is shown as it is now."),   // the round's form drawn again from it
    removed: t("That was put back or deleted already. The list shows how things are now."), busy: t("Wait until the work in progress ends, then try again."),
    delete_failed: t("Some of its files could not be deleted: another program may have them open. Close it and try again."),
    blind_table: t("That file is not a mask table."), blind_unread: t("The blind edition's text could not be read, so nothing was exported. Make the PDFs again."),
    no_files: t("Add your old resume, portfolio or notes first: there is nothing yet to make the documents from."),
    too_many: t("This application holds as many as it can keep. Remove an old one first."),
    job: t("That application is not there any more. It may be in the Trash."),
    // 0.10.0: an edition started from another one's words (apps/api/services/documents/editions.py)
    from: t("The edition you picked is not there any more. It may be in the Trash."), no_edition: t("That edition has no words of its own to start from."),
    same_edition: t("An edition cannot start from itself."), own_exists: t("It got an edition of its own meanwhile. Start it again to see what would be replaced."),
    // 0.11.0: the depth review's findings (apps/api/services/documents/depth.py) and the rules kept from the person's corrections
    depth_no_rewrite: t("That finding has no words to use, or they were used already."), depth_changed: t("The item was written again since the review. Review it again."),
    depth_unsupported: t("The item's evidence does not hold those words, so they were not used. Answer its question instead."),
    depth_finding: t("That finding is not in the review any more. Open the review again."), depth_none: t("This edition has no review yet."),
    depth_no_project: t("That answer names no project, so it was not kept: an answer never prints by itself. Pick the project the page is about."),
    rule: t("That rule is not in the shape your writing rules keep."),
    // 0.15.1: refusals said before anything changes
    example_over_own: t("Your own facts are kept, so the example was not added: it would replace your profile."),
    fact_empty: t("Write a title or what it says first."),
    // 0.16.2: what the person types, refused whole rather than kept wrong or cut short (apps/api/services/profile/actions.py)
    email: t("That is not an email address, so it was not saved."),
    fact_title_long: t("A fact's title holds up to 200 characters, so it was not saved."),
    fact_statement_long: t("What a fact says holds up to 20,000 characters, so it was not saved."),
    talk_minutes: t("A talk lasts 5 to 120 minutes, in whole minutes."),
    bad_brief: t("Write at least one topic the interviewers asked for."),
    already_carried: t("Its scripts were brought in already. Undo the earlier one first to bring them again."),
    questions_moved: t("The questions changed in another window, so nothing was saved here. Open the application again."),
    json: t("That request could not be read. Open the page again and try once more."), shape: t("That request could not be read. Open the page again and try once more."),   // the server's own body refusals
    length: t("That request could not be read. Open the page again and try once more."),
    timeout: t("The request stopped coming part way, so nothing was done. Try again."),   // 0.16.2: a body that paused for 10 s
    disk_full: t("There is not enough free space on this PC's disk. Free some space and try again."),   // 0.16.2: a backup or a restore that would fill the disk
    kit_unreachable: t("The interview kit did not answer."),
    body_too_large: t("That is too long to send in one piece. Shorten it, or add it as a file."),
    program: t("Programs are not added. Add documents, pictures or notes."),
    not_that_kind: t("That file is not what its name says, so it was not added."),
    fields: t("That could not be done. Open the page again and try once more."),
    no_kit: t("That application has no interview kit yet."),
    scenes_kind: t("That file is not .md or .txt."),   // 0.16.2: scenes come as the kit's markdown or plain text
    scenes_many: t("That file holds more than 1,000 scenes."), scene_long: t("That file has a scene longer than 50,000 characters."),   // 0.16.5: what one file of scenes holds
    no_files_at_paths: t("Nothing readable was found at those paths."),
    paths_in_icloud: t("Those files are in iCloud and not on this Mac yet. Download them in the Finder, then try again."),
    needs_agent_files: t("The agent is off, so these files cannot be read yet. Turn it on, then add them again."),
    needs_agent_posting: t("No AI agent is ready, so the posting was not read."),   // 0.16.1: a posting refused before a run made an application of nothing
    agent_off: t("Requests need an AI agent, switched on and signed in."),          // the command bar's refusals (ask.js askNeed): no agent's name stands for all of them
    needs_tool_agent: t("A local model cannot act through Offerowl's tools, so it cannot answer here."),
    // 0.16.5: refusals the server says that had no words of their own (each fell to "open the page again")
    not_kept: t("The file did not read back as it came, so it was not kept. Try again."),   // a material's copy on disk
    no_file: t("That file is not there any more. Open the Library again."),   // a Library row whose file went
    no_panel: t("Requests to the agent need the panel running."),             // an ask from a process with no server of its own
    id_taken: t("Another application has that id. Pick another one."),       // a job renamed to an id in use
    bad_ids: t("Those questions are not in the question map any more. Open the interview kit again."),   // scripts asked for by the map's ids
    deck_max_mb: t("A portfolio's size limit is a number of megabytes above 0, up to 1000."),
    llm_url: t("The local server's address starts with http:// or https://."),
    too_long: t("That is too long to send at once. Shorten it and try again."),
    // 0.17.0: the editions a run makes, and the fictional person "Try an example" reads
    langs: t("The documents are made in Korean, English or both."),               // a stale page's choice of editions
    person: t("That example person is not in the list any more. Open the page again."),   // an id the server's people.json no longer has
    // 0.17.0: a posting or an offer letter brought in as a file, the offer's terms and the mails (apps/api/services/applications)
    file_kind: t("Use a picture, a PDF, or a Word, HWP or HWPX file."),
    file_empty: t("That file has no text Offerowl can read. Paste its text instead."),
    heic: t("Only a Mac reads a HEIC picture. Save it as JPEG or PNG, then add that."),   // an iPhone's picture, where the system has no converter of its own (src/intake.py)
    heic_unreadable: t("This Mac could not read that HEIC picture. Save it as JPEG or PNG, then add that."),
    hwp_office: t("Reading an HWP file needs LibreOffice on this PC. Save it as HWPX or PDF, or paste its text."),
    hwp_unreadable: t("LibreOffice could not read that HWP file. Save it as HWPX or PDF, or paste its text."),
    offer: t("Those terms could not be kept. Open the application again."),
    offer_long: t("A term holds up to 300 characters and the notes up to 2,000, so it was not saved."),
    mail: t("That mail is not there any more. Draft it again."), mail_kind: t("That kind of mail is not offered."),
    mail_long: t("A subject holds up to 200 characters and a mail up to 12,000, so it was not saved."),
    mail_needs_attention: t("The mail still needs your fix. Its problems are under it.") };
  if (words[what]) return words[what];                                            // a known refusal
  if (e.status >= 400 && e.status < 500 && what !== "bad_request") return t("That could not be done. Open the page again and try once more.");   // a refusal with no words of its own: never "a problem on this PC"
  return errorInfo(e.message === "bad_request" ? "unexpected" : e.message).msg;    // the general words
}

// ---------------------------------------------------------------- small shared pieces

// ---------------------------------------------------------------- addresses in words a person or the agent wrote
// A meeting's link, a booking page, a posting's address: written into a next step, a round's notes, a reminder or a file
// the person added, each shows as a link that opens in a new tab, named for its service (Google Meet, Zoom, Calendly) or
// its site, the whole address on hover. Only http and https; nothing of this page is passed on (noopener, noreferrer).
const LINK_RE = /\bhttps?:\/\/[A-Za-z0-9\-._~:/?#[\]@!$&*+,;=%()]+/gi;            // an address in the characters an address holds: a word glued to it (a Korean ending, a CJK stop) is not part of it
const LINK_NAMES = [[/(^|\.)meet\.google\.com$/, "Google Meet"], [/(^|\.)zoom\.(us|com)$/, "Zoom"], [/(^|\.)teams\.(microsoft|live)\.com$/, "Microsoft Teams"],
  [/(^|\.)webex\.com$/, "Webex"], [/(^|\.)calendly\.com$/, "Calendly"], [/^cal\.com$/, "Cal.com"], [/^calendar\.(google\.com|app\.google)$/, "Google Calendar"],
  [/^forms\.gle$/, "Google Forms"]];                                                // the services a meeting or a booking usually comes through
function trimLink(u) {                                                              // the stop or bracket that ends a sentence, not the address
  for (;;) {
    const last = u.slice(-1);
    if (/[.,;:!?\]}*]/.test(last)) { u = u.slice(0, -1); continue; }               // "...meet.google.com/abc." ends before the stop
    if (last === ")" && (u.match(/\(/g) || []).length < (u.match(/\)/g) || []).length) { u = u.slice(0, -1); continue; }   // "(https://x.com/a)" ends before its bracket; "wiki/Foo_(bar)" keeps its own
    return u;
  }
}
function linksIn(text) {                                                            // each address in the words: [start, end, address]
  const s = String(text || ""), out = [];
  for (const m of s.matchAll(LINK_RE)) {
    let at = m.index;
    for (const piece of m[0].split(/(?=https?:\/\/)/i)) {                           // two addresses written together are two links
      const u = trimLink(piece);
      if (u.length > 10) out.push([at, at + u.length, u]);                          // "http://" alone is not an address
      at += piece.length;
    }
  }
  return out;
}
function linkName(u) {                                                              // what a link is called: its service, else its site
  let host = ""; try { host = new URL(u).hostname.replace(/^www\./, ""); } catch (_) { return u; }
  const known = LINK_NAMES.find(([re]) => re.test(host));
  return known ? known[1] : host;
}
function linkKey(u) {                                                               // one link: its name and the mark of a new tab, the address on hover
  return h("a", { class: "xlink", href: u, target: "_blank", rel: "noopener noreferrer", title: u, draggable: "false",
    onclick: (e) => e.stopPropagation() }, linkName(u), icon("open"));              // a click opens it, not the card it is on
}
function linked(text) {                                                             // words with their addresses as links
  const s = String(text || ""), out = []; let at = 0;
  for (const [a, b, u] of linksIn(s)) { if (a > at) out.push(s.slice(at, a)); out.push(linkKey(u)); at = b; }
  if (at < s.length) out.push(s.slice(at));
  return out;
}
function unlinked(text) {                                                           // the words with each address as its name: inside a key, where a link cannot be
  const s = String(text || ""); let out = "", at = 0;
  for (const [a, b, u] of linksIn(s)) { out += s.slice(at, a) + linkName(u); at = b; }
  return out + s.slice(at);
}
function linkKeys(text) {                                                           // the links alone, to stand beside a key that holds the words
  const ls = linksIn(text);
  return ls.length ? h("span", { class: "xlinks" }, ls.map(([, , u]) => linkKey(u))) : null;
}
// A note never lies across a box, and never over the bar's views, its chip or its keys. On a wide window it
// shows in the bar, in the room between the views and the keys, when its words fit there in two lines. Else, and always on a
// phone, it is a band in the bar's own glass along the bar's foot (the window's top once a phone's bar has scrolled away):
// the head grown for a moment, which the page passes under as it passes under the bar. A sheet at the window's edge keeps
// its edge: the band ends there, and where the sheet takes the whole width (a phone) the band hangs under the sheet's own
// head. Over the guide's or a question's card, which can reach a phone's bar, it stands at the window's foot instead.
function placeToast(el) {
  document.querySelectorAll(".under-toast").forEach((x) => x.classList.remove("under-toast"));   // what the last note covered shows again
  el.classList.remove("inbar", "barfoot", "winfoot");                                     // laid out anew
  const bar = document.querySelector("#top .bar-in");                              // the sticky bar
  if (!bar) return;
  if (matchMedia("(min-width: 861px)").matches && toastInBar(el, bar)) return;     // a wide window: in the bar, when the words fit its room
  toastBand(el);                                                                    // else under the bar
}
function toastInBar(el, bar) {                                                      // the room between the views and the keys, in two lines at most; false when the words need more
  const keys = [...bar.children].filter((x) => x.matches(".barchip, .barpop, .actions") && x.getBoundingClientRect().width);   // the bar's own keys, at its right
  if (!keys.length) return false;                                                   // a bar still being drawn
  const k = keys[0].getBoundingClientRect(), mid = k.top + k.height / 2;            // the first key, and the middle of the keys' row
  let from = 0;                                                                     // where the room starts: after the last part of the bar on that row
  for (const [sel, gap] of [[".brand", 16], [".brand-ver", 16], [".views", 12], [".jobpick", 12]]) {   // the wordmark, its version, the views, the job in view
    const r = bar.querySelector(sel)?.getBoundingClientRect();
    if (r && r.width && Math.abs(r.top + r.height / 2 - mid) < 8) from = Math.max(from, r.right + gap);   // only what shares the keys' row (two rows: the views are below it)
  }
  const to = k.left - 12, W = document.documentElement.clientWidth;                 // up to the first key, with the bar's own gap; the page's width, its scroll bar left out
  if (to - from < 200) return false;                                                // too narrow for a note's words
  el.classList.add("inbar");                                                        // laid out in the bar's row (skin.css)
  el.style.setProperty("--toast-max", `${Math.round(to - from)}px`);                // the room's width, at most
  el.style.setProperty("--toast-right", `${Math.round(W - to)}px`);                 // against the room's right end while it is measured
  const wid = el.offsetWidth, hgt = el.offsetHeight;                                // its size in that room
  if (hgt > k.height + 12) { el.classList.remove("inbar"); return false; }          // three lines or more: under the bar instead, never over the keys
  el.style.setProperty("--toast-right", `${Math.round(W - (from + to) / 2 - wid / 2)}px`);   // centred in its room, as Sidenote's notes stand
  el.style.setProperty("--toast-top", `${Math.max(4, Math.round(mid - hgt / 2))}px`);   // its middle on the keys' row, never above the window
  stepAside(el, bar, ".saved");                                                     // only the "Saved" flash it may lie over: the note says as much
  return true;
}
function toastBand(el) {                                                            // a band along the bar's foot, in the bar's glass
  const W = document.documentElement.clientWidth;                                   // the page's width, its scroll bar left out
  const shown = (s) => { const x = document.querySelector(s), r = x && x.getBoundingClientRect(); return r && r.width && r.height ? x : null; };   // a layer that shows now
  const sheet = shown("#menu") || shown(".barpop .pop") || shown("#askpanel") || shown("#depthpanel");   // a sheet at the window's edge
  const bar = $("top").getBoundingClientRect();                                     // the bar, its band of a server gone with it
  const brand = document.querySelector("#top .brand")?.getBoundingClientRect(), acts = document.querySelector("#top .actions")?.getBoundingClientRect();
  let top = Math.max(0, bar.bottom), left = 0, right = W;                           // the bar's foot, across the window
  let pl = brand && brand.width ? brand.left : 12, pr = acts && acts.width ? W - acts.right : 12;   // its words in line with the bar's: from the wordmark to the settings key
  if (sheet && W - sheet.offsetWidth > 40) { right = W - sheet.offsetWidth; pr = 16; }   // a sheet beside the page, docked at the right edge: the band ends at its edge (its width, never where its slide in has it)
  else if (sheet) {                                                                 // a sheet that takes the width (a phone): under its own head, across it
    const head = [...sheet.querySelectorAll(".menu-head, .ask-head, .depth-head")].find((x) => x.getBoundingClientRect().height), sr = sheet.getBoundingClientRect();
    top = head ? head.getBoundingClientRect().bottom : sr.top; left = sr.left; right = sr.right; pl = pr = 14;   // the sheet's own head and padding
  }
  el.classList.add("barfoot");                                                      // the bar's glass, square, a rule at its foot (skin.css; never the class "band", whose red dot and wrapping are a refusal's)
  for (const [k, v] of [["top", top], ["left", left], ["right", W - right], ["pl", pl], ["pr", pr]]) el.style.setProperty("--toast-" + k, `${Math.round(v)}px`);
  const card = shown("#setup > .setup") || shown("#confirm .confirm"), cr = card && card.getBoundingClientRect();   // the guide's card or a question's, over the page
  if (cr && cr.top < top + el.offsetHeight && cr.bottom > top) {                    // the band would lie across it (a phone's guide covers its bar)
    el.classList.add("winfoot");                                                    // the window's foot instead, where nothing of theirs is
    el.style.setProperty("--toast-left", "0px"); el.style.setProperty("--toast-right", "0px");
  }
  // a sheet still sliding in was measured where it stands now: the note takes its place again once the sheet stands still
  const moving = [sheet, card].filter((x) => x && x.getAnimations).flatMap((x) => x.getAnimations()).filter((a) => a.playState === "running");
  if (moving.length) Promise.all(moving.map((a) => a.finished.catch(() => null))).then(() => { if (el.classList.contains("show") && el.classList.contains("barfoot")) placeToast(el); });
}
function stepAside(el, bar, what) {                                                 // what of the bar the note lies over steps aside while it shows (its glass would show it blurred)
  const t = { left: el.offsetLeft, top: el.offsetTop, right: el.offsetLeft + el.offsetWidth, bottom: el.offsetTop + el.offsetHeight };   // where it comes to rest (laid out now), not where its slide in has it
  for (const x of bar.querySelectorAll(what)) {                                     // at once: a frame later could come after the note had gone (a hidden tab) and hide them for good
    const r = x.getBoundingClientRect();
    if (r.width && r.right > t.left - 6 && r.left < t.right + 6 && r.bottom > t.top && r.top < t.bottom) x.classList.add("under-toast");
  }
}
function toastWords(text) {                                                         // "what happened: about what", as Sidenote's notes say it: the first part in bold, the rest plain
  const s = String(text || ""); let cut = -1, sep = "", depth = 0;                  // where the first part ends, outside brackets ("(CUDA error: out of memory)" is the reason, not the end)
  for (let i = 0; i < s.length && cut < 0; i++) {
    const c = s[i];
    if (c === "(" || c === "[") depth++;
    else if ((c === ")" || c === "]") && depth) depth--;
    else if (!depth && (s.startsWith(": ", i) || s.startsWith(" · ", i))) { cut = i; sep = s.startsWith(": ", i) ? ": " : " · "; }
  }
  return cut < 0 ? [h("b", { text: s })] : [h("b", { text: s.slice(0, cut) + (sep === ": " ? ":" : "") }), (sep === ": " ? " " : " · ") + s.slice(cut + sep.length)];   // set as text, never as HTML; the colon and the dot stay (without them "되살렸습니다 이력서 사진" read run together)
}
for (const ev of ["scroll", "resize"]) window.addEventListener(ev, () => {          // a band follows a phone's bar as it scrolls away, up to the window's top
  const n = $("toast"); if (n && n.classList.contains("show") && !n.classList.contains("inbar")) placeToast(n);
}, { passive: true });
function toast(text, key, kind) {                                                   // a short note in the bar, or a band under it; key {words, run, icon}: one key in it (Undo)
  const el = $("toast");                                                            // the one toast
  clearTimeout(toast.tm);                                                           // the newest note decides how long
  const hide = () => { el.classList.remove("show", "keyed"); document.querySelectorAll(".under-toast").forEach((x) => x.classList.remove("under-toast")); };   // gone, no longer in the way of a click, and what it covered back
  const k = kind || (key ? "done" : "info");                                        // what kind of note: done (it can be undone), warn (it held back), bad (it failed), or info
  el.dataset.kind = k;                                                              // its mark's colour (skin.css)
  fill(el, h("span", { class: "toast-mark", "aria-hidden": "true" }, icon({ done: "check", bad: "alert", warn: "alert" }[k] || "info")),   // the kind at a glance, its words say the rest
    h("span", { class: "toast-w" }, toastWords(text)),                              // what happened in bold, then about what
    key ? h("button", { class: "btn small toast-key", type: "button", onclick: () => { clearTimeout(toast.tm); hide(); key.run(); } }, key.words) : null);   // a key in the note's colour, its words alone (as Sidenote's)
  el.classList.toggle("keyed", !!key);                                              // a note with a key takes clicks (skin.css); the others let them through
  placeToast(el);                                                                   // inside the bar when its words fit there, else a band along the bar's foot
  el.classList.add("show");                                                         // shown
  const words = String(text || "").split(/\s+/).length;                            // a long message, an error's reason and its fix, needs the time to be read
  const undo = !!key && (key.undo || key.words === t("Undo"));                      // a change that can be taken back: its key needs the time to be reached
  // a band under the bar (a phone's every note) lies over the page's title (two lines hid "Documents" for 8 s and more):
  // a tap on it closes it, and a note with no Undo leaves once it is read; in the bar's own row a note covers nothing
  const banded = el.classList.contains("barfoot");
  el.onclick = banded ? (e) => { if (!e.target.closest(".toast-key")) { clearTimeout(toast.tm); hide(); } } : null;   // the tap closes it; its key does its own thing
  const stay = banded && !undo ? Math.min(6000, Math.max(key ? 4500 : 3000, words * 300)) : key ? 10000 : Math.min(12000, Math.max(3600, words * 350));   // a key needs the time to be reached as well
  const later = () => { toast.tm = setTimeout(() => {                               // gone after it can be read, but never under the pointer or the keyboard
    if ((el.matches(":hover") && matchMedia("(hover: hover)").matches) || el.contains(document.activeElement)) later(); else hide(); }, stay); };   // a touch screen's hover sticks where the finger last was: it holds nothing
  later();
}
async function removeAct(path, body, words) {                                       // a removal: done at once, and its note holds Undo (it asks nothing first: it comes back)
  try {
    const j = await api(path, body);                                                // done; the new state is drawn
    schedule();                                                                     // polled while a task runs, as act() does
    toast(words, j.step ? { words: t("Undo"), run: () => undoOnly(j.step) } : null);   // the step the answer names: this change, never one another writer made just after it
    // the key pressed went with its row: the keyboard lands on the note's Undo, never on the page's top (the body), so a
    // keyboard user can take it back or go on from there
    const k = $("toast").querySelector(".toast-key");
    if (k) k.focus({ preventScroll: true });                                        // always: a redraw put the keyboard on the next row's key of the same words, and a second Enter removed that one too
    return j;
  } catch (e) { actFailed(path, e); return null; }                                  // the reason in words; a server gone is said once, by the bar's band when it is in sight
}
async function undoOnly(id) {                                                       // a note's Undo: the change it named, only while it is still the newest
  const r = await act("/api/v1/undo", { only: id });                                // the server compares the names under its lock
  if (r) toast(r.moved ? t("A later change came first, so nothing was undone. The history lists both.")
    : r.undone ? t("Undone: {what}", { what: undoLabel(r.undone) }) : t("Nothing to undo."), null, r.moved ? "warn" : r.undone ? "done" : "info");   // as the bar's Undo says it
  requestAnimationFrame(() => requestAnimationFrame(() => {                          // after the page drew what came back (the key that was pressed is gone with its toast)
    if (document.activeElement && document.activeElement !== document.body) return;  // focus is somewhere already
    const w = $("work"); if (w) { w.setAttribute("tabindex", "-1"); w.focus({ preventScroll: true }); }   // the keyboard goes on from the work area, never from the page's top
  }));
}

// ---------------------------------------------------------------- the panel's own question
// Asked before what cannot be taken back (deleting for good, emptying the Removed list, restoring a backup, undoing several
// changes at once), on the panel's own sheet instead of the browser's grey box: its title says what happens, its lines what
// stays. The safe key holds the keyboard: Enter on it, Esc and a click beside the sheet all say no. With no cancel it is a
// notice to read (in place of alert()). Resolves true for its main key. With choices ([{value, title, hint, group}], each a
// row the person picks, under its group's name) the main key waits for a pick and the answer is the value picked, else false.
function askFirst({ title, text, lines, ok, danger, cancel = true, choices }) {
  return new Promise((resolve) => {
    const host = $("confirm"), back = document.activeElement;                       // the sheet's place, and the key that asked
    let picked = null;                                                              // the choice made, when the question offers some
    const keys = (e) => {                                                           // the keyboard while it is open, before any other handler
      if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); close(false); return; }   // no
      if (e.key !== "Tab") return;                                                  // Enter is the focused key's own
      const ks = [...host.querySelectorAll("button:not([disabled])")], i = ks.indexOf(document.activeElement);   // the keyboard goes round the sheet's keys only (a key that waits for a pick takes none)
      e.preventDefault(); if (ks.length) ks[(i + (e.shiftKey ? ks.length - 1 : 1)) % ks.length].focus();
    };
    const close = (yes) => {                                                        // answered: the sheet goes, the keyboard goes back to the key that asked
      document.removeEventListener("keydown", keys, true);
      UI.confirm = null; lockPage(); host.hidden = true; fill(host);
      const again = back && !back.isConnected && back.dataset && back.dataset.key ? document.querySelector(`[data-key="${CSS.escape(back.dataset.key)}"]`) : null;   // a poll drew that key anew meanwhile
      const to = back && back.isConnected ? back : again;
      if (to && to.focus) to.focus({ preventScroll: true });
      resolve(yes && choices ? picked : yes);                                       // the value picked, when it asked for one
    };
    const no = cancel ? h("button", { class: "btn", type: "button", "data-key": "confirm-no", onclick: () => close(false) }, t("Cancel")) : null;
    const yes = h("button", { class: "btn " + (danger ? "danger-solid" : "primary"), type: "button", "data-key": "confirm-yes", disabled: !!choices || null, onclick: () => close(true) },
      danger ? icon("trash") : null, ok || t("OK"));                                // what it does, in the words of the action; with choices, once one is picked
    const pick = (c, row) => {                                                      // a row picked: it alone is marked, and the main key may answer
      picked = c.value;
      for (const r of host.querySelectorAll(".choice")) r.setAttribute("aria-checked", r === row ? "true" : "false");
      yes.disabled = false;
    };
    const list = (choices || []).length ? h("div", { class: "confirm-choices", role: "radiogroup", "aria-label": title }, choices.map((c, i) => [   // one row per choice, each group under its name
      c.group && c.group !== (choices[i - 1] || {}).group ? h("p", { class: "choice-group", text: c.group }) : null,
      h("button", { class: "choice", type: "button", role: "radio", "aria-checked": "false", "data-key": "confirm-choice-" + i, onclick: (e) => pick(c, e.currentTarget) },
        h("span", { class: "choice-t", text: c.title }), c.hint ? h("span", { class: "choice-h", text: c.hint }) : null)])) : null;   // its name, then what tells it apart
    UI.confirm = true; lockPage();                                                  // the page behind takes nothing
    fill(host, h("div", { class: "confirm-scrim", onclick: () => close(false) }),
      h("section", { class: "confirm" + (danger ? " danger" : "") + (list ? " picks" : ""), role: cancel ? "alertdialog" : "dialog", "aria-modal": "true", "aria-labelledby": "confirm-title", "aria-describedby": "confirm-text" },
        h("h2", { id: "confirm-title", text: title }),
        h("div", { id: "confirm-text", class: "confirm-text" }, text ? h("p", { text }) : null, list,
          (lines || []).length ? h("ul", { class: "confirm-lines" }, lines.map((l) => h("li", {}, icon("check", 14), h("span", { text: l })))) : null),
        h("footer", { class: "confirm-keys" }, no, yes)));
    host.hidden = false;
    document.addEventListener("keydown", keys, true);                               // first: Esc here never also closes what lies behind
    ((list && host.querySelector(".choice")) || no || yes).focus({ preventScroll: true });   // the first choice, else the safe key, so a quick Enter never says yes
  });
}
function lockPage() {                                                               // the page behind a sheet takes no click and no key: the setup guide, or a question over all
  const sheet = UI.setup != null || UI.confirm != null;                             // a sheet is open
  for (const id of ["skip", "top", "work", "askbar"]) { const n = document.getElementById(id); if (n) n.inert = sheet; }   // never the toast, which says what a key did
  const guide = document.getElementById("setup"); if (guide) guide.inert = UI.confirm != null;   // a question over the guide: the guide waits too
}
function flashSaved() {                                                             // "Saved" in the bar for a moment
  const el = document.querySelector(".saved");                                      // drawn by the bar
  if (!el) return;                                                                  // not drawn yet
  el.classList.add("show");                                                         // shown
  clearTimeout(flashSaved.tm);                                                      // the newest save decides
  flashSaved.tm = setTimeout(() => el.classList.remove("show"), 1600);              // faded
}
function pill(cls, text) { return h("span", { class: "pill " + cls, text }); }      // a lamp and a word
const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), summary, [tabindex]:not([tabindex="-1"])';
function sheetKeys(box) {                                                           // the keys of an open sheet a keyboard can reach, in order
  return box ? [...box.querySelectorAll(FOCUSABLE)].filter((k) => k.tabIndex >= 0 && k.getClientRects().length && getComputedStyle(k).visibility !== "hidden"
    && !(k.matches("summary") ? k.parentElement.parentElement : k).closest("details:not([open])")) : [];   // what is folded away takes no key, its line does
}
function trapTab(e, box) {                                                          // Tab and Shift+Tab go round inside an open sheet: the page behind it is dimmed and out of reach
  if (e.key !== "Tab" || !box || e.ctrlKey || e.metaKey) return;                    // Ctrl+Tab is the browser's own
  const ks = sheetKeys(box); if (!ks.length) return;                                // nothing to go round
  const i = ks.indexOf(document.activeElement);                                     // where the keyboard is (-1: outside the sheet)
  if (MAC) {                                                                        // a Mac's browsers may give Tab to the text boxes alone (Safari as it comes): from a sheet's key the next box was one behind the sheet. Each key in turn, here
    const k = ks[(i + (e.shiftKey ? ks.length - (i < 0 ? 0 : 1) : 1)) % ks.length];
    e.preventDefault(); k.focus(); if (k.matches("input") && k.select) k.select();  // a box is entered with its words selected, as Tab does
    return;
  }
  if (e.shiftKey && i <= 0) { e.preventDefault(); ks[ks.length - 1].focus(); }      // back from the first: the last
  else if (!e.shiftKey && (i === -1 || i === ks.length - 1)) { e.preventDefault(); ks[0].focus(); }   // on from the last, or from outside: the first
}
function focusSheet(sel) {                                                          // a sheet just opened: the keyboard goes into it, not left on the key that opened it
  requestAnimationFrame(() => { const k = sheetKeys(document.querySelector(sel))[0]; if (k) k.focus({ preventScroll: true }); });
}
// A task's error band says what is still true: a build that ended on a missing name kept saying so after the example
// filled it in. Where the state says the cause itself (the details' and the profile's problems, the typesetting tools, the
// agent), the band shows only while it holds; any other code is the last try's own reason and stays until the next try
function causeHolds(code) {
  if (["name_missing", "email_missing"].includes(code)) return (S.problems || []).includes(code);   // the person's details, one for every edition, as they are now
  if (code === "no_roles" || code === "no_record") { const ed = typeof edition === "function" ? edition() : null;   // the record: the profile's, unless the edition in view has words of its own
    return ed && (ed.own || []).length ? true : (S.problems || []).includes(code); }
  if (["engine_not_ready", "renderer_missing", "browser_missing"].includes(code)) return !!S.engine;   // the typesetting tools as they are now
  if (["agent_unavailable", "needs_agent"].includes(code)) return !agentOn();       // the agent as it is now
  return true;                                                                      // the last try's own reason
}
function band(code, ctx) {                                                          // an error band with its one fix
  const e = errorInfo(code, ctx);                                                   // the words
  return h("div", { class: "band", role: "alert" }, h("p", { text: e.msg, title: e.hover || null }), e.sent ? sendNote(e.sent) : null,   // the engine's own words on hover, when it gave some
    e.fix ? (e.href ? h("a", { class: "btn small", href: e.href, target: "_blank", rel: "noopener", text: e.fix })
      : h("button", { class: "btn small" + (e.sent ? " agent" : ""), onclick: () => e.go && e.go(), text: e.fix })) : null);   // a fix that sends to the agent is orange
}
function agentOn() { return !!(S && S.agent && S.agent.state === "ready"); }         // an agent that would answer now: the only case in which anything is sent
function sendNote(what) {                                                           // the line beside a button that asks the agent: what goes to it
  return agentOn() ? h("p", { class: "hint" }, sentLine(true), " ", what) : null;    // with no agent nothing is sent, so there is nothing to say
}
function sentLine(sent, why) {                                                      // what an action sends to the agent, or that nothing leaves the PC; its sentence on hover
  return sent ? h("span", { class: "chip ai", title: why || null, text: t("Goes to the agent") }) : h("span", { class: "chip pc", title: why || null, text: t("Stays on this PC") });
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

// ---------------------------------------------------------------- pages of a long list
function pager(page, pages, turn, info) {                                           // where the list stands on the left; on the right one key back, the page with its list, one key on
  if (pages <= 1) return info ? h("div", { class: "pgr" }, h("span", { class: "pgr-info", text: info })) : null;
  const pick = h("select", { class: "pgr-pick", "aria-label": t("Go to page"), onchange: (e) => turn(Number(e.target.value)) },   // the panel's own dropdown (combo.js): "3 / 14" on its key, every page in its list
    Array.from({ length: pages }, (_, p) => h("option", { value: String(p), selected: p === page, "data-short": `${p + 1} / ${pages}`, text: t("Page {n}", { n: p + 1 }) })));
  return h("nav", { class: "pgr", "aria-label": t("Pages") }, h("span", { class: "pgr-info", text: info || "" }),
    h("div", { class: "pgr-keys" },
      h("button", { type: "button", class: "pgr-step prev", disabled: page <= 0, title: t("Previous page"), "aria-label": t("Previous page"), onclick: () => turn(page - 1) }, icon("back")),
      pick,
      h("button", { type: "button", class: "pgr-step next", disabled: page >= pages - 1, title: t("Next page"), "aria-label": t("Next page"), onclick: () => turn(page + 1) }, icon("back"))));
}
function readFromTop(sel) {                                                          // a list's new page read from its top: after the redraw has put the window back where it was
  requestAnimationFrame(() => requestAnimationFrame(() => { const s = document.querySelector("#canvas " + sel); if (s) s.scrollIntoView({ block: "start" }); }));
}
function moreRow(words, go) {                                                       // under a list: a key on a hairline when there is a way on ("N more in ..."), quiet words on it when there is only a count
  if (!go) return h("div", { class: "more-row" }, h("span", { class: "more-note", text: words }));
  return h("div", { class: "more-row" }, h("button", { type: "button", class: "more-key" + (go.on ? " on" : ""), onclick: go.run || go }, h("span", { text: words }), icon("back")));
}

// ---------------------------------------------------------------- days and times, written one way across the panel
// A day reads 2026-11-09, a month and day 11-09 and a time 19:00 wherever the panel shows one, so the fields where one is
// typed show it the same way, never the browser's own pattern (11/09/2026 on one PC, 2026. 11. 09. on another, a 12-hour
// clock on a third). The browser's calendar and clock are still a key away: a hidden native field opens and hands its
// value back. Typed days are read in the usual ways (2026.11.9, 2026/11/09, 20261109, 2026년 11월 9일) and shown back as one.
function isoDay(text) {                                                             // the day as YYYY-MM-DD; "" for nothing; null for what is no day
  const s = String(text || "").trim();
  if (!s) return "";
  const m = /^(\d{4})\s*[-./년]\s*(\d{1,2})\s*[-./월]\s*(\d{1,2})\s*[.일]?$/.exec(s) || /^(\d{4})(\d{2})(\d{2})$/.exec(s);
  if (!m) return null;
  const y = +m[1], mo = +m[2], d = +m[3], dt = new Date(y, mo - 1, d);
  if (dt.getFullYear() !== y || dt.getMonth() !== mo - 1 || dt.getDate() !== d) return null;   // 2026-02-30 is no day
  return `${y}-${String(mo).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
}
function isoTime(text) {                                                            // the time as HH:MM on a 24-hour clock; "" for nothing; null for what is no time
  const s = String(text || "").trim().toLowerCase();
  if (!s) return "";
  const pm = /pm|오후/.test(s), am = /am|오전/.test(s);                             // a 12-hour time says which half
  const digits = s.replace(/pm|am|오후|오전/g, "").trim();
  const m = /^(\d{1,2})\s*(?:[:.시 ]\s*(?:(\d{1,2})\s*분?)?)?$/.exec(digits) || /^(\d{2})(\d{2})$/.exec(digits);   // 19:00, 19.00, 19시, 19시 30분, 1900, 7
  if (!m) return null;
  let hh = +m[1];
  const mm = +(m[2] || 0);
  if (pm && hh < 12) hh += 12;                                                      // 7 pm is 19
  if (am && hh === 12) hh = 0;                                                      // 12 am is midnight
  if (hh > 23 || mm > 59) return null;
  return `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
}
const shortDay = (day) => String(day || "").slice(5, 10);                           // 2026-11-09 as 11-09: a month and a day on a card or an axis
// An application whose posting named no company says so where its company shows, its role on a line of its own as any
// other's (the role stood as the name, and nothing said what was missing); the Progress tab's company field is where it is written
const noCompany = (j) => !String((j && j.company) || "").trim();
const companyOf = (j) => (noCompany(j) ? t("No company name") : String(j.company).trim());
function fillCompany(jid) {                                                         // the missing name pressed: the field that takes it, in sight and in hand
  openApplication(jid, "progress"); UI.view = "jobs";                               // its Progress tab
  render();
  requestAnimationFrame(() => { const f = document.querySelector(`[data-key="p-${CSS.escape(jid)}-company"]`); if (f) { f.scrollIntoView({ block: "center" }); f.focus({ preventScroll: true }); } });
}
// a job in one line of words: its company, and when another job has the same company (two roles at one firm), its role
// too, so a timeline, a "next" line or a chart's row says which of the two it is
function jobName(j) {
  if (!j) return "";                                                                 // nothing to name
  if (noCompany(j)) return [companyOf(j), j.role].filter(Boolean).join(" · ");     // said as missing, with the role that tells it apart
  const name = j.company || j.role || j.id;                                         // as cards name it
  return j.company && j.role && (S.jobs || []).some((o) => o.id !== j.id && o.company === j.company) ? `${j.company} · ${j.role}` : name;
}
const jobNameOf = (id, fallback = "") => jobName((S.jobs || []).find((j) => j.id === id)) || fallback;   // by its id, as a row from the server carries it
// a file name that may wrap at its own joins (Resume_Alex_Doe.pdf breaks after an underscore, never before its last letter):
// the text with a break chance after each _ - and before the extension's dot; a part longer than a line still wraps anywhere
const fileWords = (name) => String(name || "").replace(/[_-]|\.(?=[^.]+$)/g, (c) => (c === "." ? "\u0000." : c + "\u0000")).split(/\u0000+/).filter(Boolean).flatMap((part, i) => (i ? [h("wbr"), part] : [part]));
// a row that slides sideways says which way more of it lies: its edge fades on that side, so a word cut at the edge reads
// as the row going on, not as a word cut short
function fadeRow(row) { requestAnimationFrame(() => edgeFade(row)); return row; }   // a row made now that may slide sideways: its fades follow it from the start (edgeFade watches its size)
function edgeFade(row) {
  const more = row.scrollWidth - row.clientWidth;                                   // how far it can slide
  row.classList.toggle("fade-l", more > 1 && row.scrollLeft > 1);
  row.classList.toggle("fade-r", more > 1 && row.scrollLeft < more - 1);
  if (!row.fadeOn) {                                                                // kept as it slides, and as it is laid out or resized
    row.fadeOn = true; row.addEventListener("scroll", () => edgeFade(row), { passive: true });
    if (typeof ResizeObserver === "function") new ResizeObserver(() => edgeFade(row)).observe(row);   // measured before it was on the page (0 wide), it showed no fade until a scroll
  }
}
const hourOf = (at) => (String(at || "").match(/[T ](\d{2}:\d{2})/) || ["", ""])[1];   // 2026-11-09 14:32 (or T14:32:05) as 14:32; "" for a day alone
const pad2 = (n) => String(n).padStart(2, "0");
const dayTime = (d) => `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())} ${pad2(d.getHours())}:${pad2(d.getMinutes())}`;   // a Date as 2026-11-10 04:37, this PC's time
// A field whose words were refused says why under it, in the panel's own line (never the browser's bubble, whose complaint
// stayed on the field and kept its form from being sent again): the rim turns the problem's colour, the keyboard goes back
// to it, and the next keystroke takes the note away. A field's note is drawn again with it, and with the words it refused
// (a day typed wrong in the days table lost its note to the first poll's redraw while its words stayed).
function fieldNote(box, words) {
  const key = box.dataset.key || "";                                                // the field's name in the form
  const host = box.closest(".field, .dt-cell") || box.parentElement;                // the field's own box: the note goes under the field
  const old = host && [...host.children].find((x) => x.classList.contains("fnote"));   // the note it shows now
  if (key) { if (words) UI.fieldNotes[key] = { words, text: box.value }; else delete UI.fieldNotes[key]; }   // kept with the words it refused, through a redraw, for every named field
  if (!words) {                                                                     // put right: the note and the mark go
    if (old) old.remove();
    box.removeAttribute("aria-invalid"); box.removeAttribute("aria-describedby");
    return;
  }
  const id = "fn-" + (key || Math.random().toString(36).slice(2));                  // the note's name, which the field points to
  const note = old || h("span", { class: "fnote", id, role: "alert" });             // said once as it appears, for a reader that cannot see it
  note.textContent = words;
  if (!old && host) host.append(note);                                              // under the field
  box.setAttribute("aria-invalid", "true"); box.setAttribute("aria-describedby", note.id);   // the field says what is wrong with it
  box.addEventListener("input", () => fieldNote(box, ""), { once: true });           // a new try takes the note away
  box.focus({ preventScroll: true });                                               // back on the field to put it right
}
function noteOf(box) {                                                              // the note a field drawn again still has (its words were refused), to stand under it; null for none
  const key = box.dataset.key, kept = key && UI.fieldNotes[key];
  if (!kept) return null;                                                           // nothing refused
  if (box.value !== kept.text) box.value = kept.text;                               // the words it refused, not the saved value the redraw drew: the note stays with them until a new try
  box.setAttribute("aria-invalid", "true"); box.setAttribute("aria-describedby", "fn-" + key);   // marked as when it was said
  box.addEventListener("input", () => fieldNote(box, ""), { once: true });           // a new try takes it away
  return h("span", { class: "fnote", id: "fn-" + key, text: kept.words });         // already said once: drawn again without a second announcement
}
function pickField(kind, attrs, value, onValue) {                                   // a day or a time typed the panel's way, or picked from the browser's own
  const read = kind === "date" ? isoDay : isoTime;
  const box = h("input", Object.assign({ type: "text", inputmode: "decimal", autocomplete: "off", spellcheck: "false", maxlength: 16,
    placeholder: kind === "date" ? "YYYY-MM-DD" : "HH:MM", value: read(value) || "" }, attrs));   // the words a person types (or kept from a redraw: h restores them)
  const key = attrs && attrs["data-key"];                                           // a kept form's field remembers what was typed (UI.typed)
  const show = (v, chosen) => {                                                     // one value, written the panel's way, everywhere it is kept
    box.value = v; pick.value = v;
    if (chosen && key && DRAFT_KEYS.test(key)) UI.typed[key] = v;                   // typed or picked in a kept form: a redraw brings it back (picking types nothing)
  };
  const pick = h("input", { type: kind, class: "pick", tabindex: "-1", "aria-hidden": "true",   // the browser's calendar or clock, never seen itself
    onchange: (e) => { show(e.target.value, true); fieldNote(box, ""); if (onValue) onValue(e.target.value); } });   // its answer, written the panel's way: a note on the typed words goes
  const now = read(box.value);                                                      // what the field holds now, read
  if (now !== null) show(now);                                                      // a kept 2026/11/12 comes back as 2026-11-12
  box.addEventListener("change", () => {                                            // typed: read in any common way
    const v = read(box.value);
    if (v === null) { fieldNote(box, t(kind === "date" ? "Write the day as 2026-11-09." : "Write the time as 19:00.")); return; }   // said under the field, in the panel's words
    fieldNote(box, ""); show(v, true);                                               // shown back as the panel writes it
    if (onValue) onValue(v);
  });
  const word = kind === "date" ? t("Pick a day") : t("Pick a time");
  const opener = h("button", { type: "button", class: "btn icon pick-key", title: word, "aria-label": word,
    onclick: () => { try { pick.showPicker(); } catch (_) { pick.focus(); } } }, icon(kind === "date" ? "calendar" : "clock"));   // opens the browser's own
  return [h("span", { class: "pickfield" }, box, opener, pick), noteOf(box)];       // the field, and under it the note its kept words still have
}
const dayField = (attrs, value, onDay) => pickField("date", attrs, value, onDay);   // a day: 2026-11-09
const timeField = (attrs, value, onTime) => pickField("time", attrs, value, onTime);   // a time: 19:00
