// Offerowl's panel, part 6: the bar, the navigation with the agent card, the drawing of the three panes, the menu,
// the keyboard and the start. A pane is drawn again only when what it shows changed, so typing, focus and scrolling
// survive the state's polling.
"use strict";                                                                       // catches undeclared names and silent writes early

// ---------------------------------------------------------------- the bar

function drawBar(el) {                                                              // wordmark, job, saved, undo, language, theme, menu
  const jobs = S.jobs || [];                                                        // the jobs
  const pickJob = jobs.length ? h("label", { class: "jobpick" }, h("span", { text: t("Job") }),
    h("select", { "aria-label": t("Job in view"), "data-key": "jobpick", onchange: (e) => act("/api/v1/jobs/select", { job: e.target.value }) },
      jobs.map((j) => h("option", { value: j.id, selected: j.id === S.job || null, text: [j.company, j.role].filter(Boolean).join(" · ").slice(0, 60) || j.id })))) : null;
  const undoText = S.undo ? undoLabel(S.undo) : "";                                 // what undo takes back
  const dark = document.documentElement.dataset.theme === "dark";                   // the theme now
  fill(el,
    h("a", { class: "brand", href: "/", "aria-label": "offerowl" }, h("img", { class: "logo-light", src: "/brand/logo-light.svg", alt: "" }), h("img", { class: "logo-dark", src: "/brand/logo-dark.svg", alt: "" })),
    pickJob, h("span", { class: "spacer" }), h("span", { class: "saved", "aria-hidden": "true", text: t("Saved") }),
    h("button", { class: "btn", id: "undo", disabled: !S.undo || null, "aria-label": S.undo ? t("Undo: {what}", { what: undoText }) : t("Nothing to undo."), onclick: undo }, icon("undo"), h("span", { class: "undo-word", text: t("Undo") })),
    h("div", { class: "seg lang-seg", "aria-label": t("Language") }, [["ko", "한국어"], ["en", "English"]].map(([k, w]) =>
      h("button", { lang: k, "aria-pressed": LANG === k ? "true" : "false", onclick: () => { setLang(k); act("/api/v1/settings", { lang: k }); render(); }, text: w }))),
    h("button", { class: "btn iconbtn", "aria-label": t("Theme: light or dark"), onclick: () => { const n = dark ? "light" : "dark"; localStore("offerowl-theme", n); applyTheme(n); render(); } }, icon(dark ? "sun" : "moon")),
    h("button", { class: "btn iconbtn", "aria-label": t("Settings"), "aria-expanded": UI.menu ? "true" : "false", onclick: () => { UI.menu = !UI.menu; render(); } }, icon("gear")),
    UI.menu ? drawMenu() : null);
}
function drawMenu() {                                                               // settings: the agent, the language, the workspace folder
  const s = S.settings || {}, found = (S.agent && S.agent.found) || [];             // the settings and the CLIs this PC has
  const options = [["auto", "Find it by itself"], ["claude-code", "Claude Code"], ["codex", "Codex"], ["openai-compat", "Local model"], ["none", "No agent"]];  // the backends
  return h("div", { class: "menu glass", role: "dialog", "aria-label": t("Settings") },
    h("label", { class: "field" }, h("span", { text: t("AI agent") }), h("select", { "data-key": "m-backend", onchange: (e) => act("/api/v1/settings", { backend: e.target.value }) },
      options.map(([k, w]) => h("option", { value: k, selected: (s.backend || "auto") === k || null, text: t(w) + (found.includes(k) ? " · " + t("on this PC") : "") })))),
    s.backend === "openai-compat" ? [h("label", { class: "field" }, h("span", { text: t("Local server address") }), h("input", { "data-key": "m-url", value: s.llm_url || "", placeholder: "http://127.0.0.1:11434",
      onchange: (e) => act("/api/v1/settings", { llm_url: e.target.value }) })), h("label", { class: "field" }, h("span", { text: t("Model name") }), h("input", { "data-key": "m-model", value: s.llm_model || "",
        onchange: (e) => act("/api/v1/settings", { llm_model: e.target.value }) }))] : null,
    h("div", { class: "field" }, h("span", { text: t("Language") }), h("div", { class: "seg" }, [["ko", "한국어"], ["en", "English"]].map(([k, w]) =>
      h("button", { lang: k, "aria-pressed": LANG === k ? "true" : "false", onclick: () => { setLang(k); act("/api/v1/settings", { lang: k }); render(); }, text: w })))),
    h("div", { style: "display:flex;flex-wrap:wrap;gap:8px" }, h("button", { class: "btn small", onclick: async () => { const r = await act("/api/v1/open", { what: "workspace" }); if (r && !r.opened) toast(t("This PC has no file manager to open it with.")); }, text: t("Open the workspace folder") }),
      h("a", { class: "btn small", href: "/api/v1/workspace/backup", download: "", text: t("Back up my files") }),  // the browser saves it, in every way Offerowl runs
      h("label", { class: "btn small" }, t("Restore a backup"), h("input", { type: "file", accept: ".zip", hidden: true, onchange: (e) => restoreBackup(e.target.files[0]) })),  // a label is the input's key, so no second button
      h("button", { class: "btn small", onclick: () => { UI.menu = false; act("/api/v1/onboarding", { step: "welcome", done: false }); }, text: t("Show the first-run tour") })));
}
async function restoreBackup(file) {                                               // a backup in the workspace's place, once the person agrees
  if (!file || !confirm(t("Replace your files with this backup? The ones you have now stay in a folder beside them."))) return;  // nothing is sent without that
  const r = await fetch("/api/v1/workspace/restore", { method: "POST", body: file, headers: { "Content-Type": "application/octet-stream", "X-File-Name": enc(file.name) } });  // the raw file
  const j = await r.json().catch(() => ({}));                                       // a refusal answers with its reason
  if (r.ok) { alert(t("Restored. The files you had are in the folder {name}, beside your workspace.", { name: j.kept })); location.reload(); return; }  // where the old files are, then the page reads the restored ones
  toast(t({ not_a_backup: "This file is not an Offerowl backup.", busy: "Wait until the work in progress ends, then try again.", too_large: "This file is too large to be a backup." }[j.error] || "The backup could not be restored."));  // why, in words
}
function openAgentMenu() { UI.menu = true; render(); window.scrollTo({ top: 0 }); }  // the agent choice lives in the menu
async function undo() {                                                             // the bar's undo
  const r = await act("/api/v1/undo", {});                                          // the files back
  if (r) toast(r.undone ? t("Undone: {what}", { what: undoLabel(r.undone) }) : t("Nothing to undo."));
}

// ---------------------------------------------------------------- the navigation and the agent card

function drawNav(el) {                                                              // five views and the agent
  const c = S.facts.counts;                                                         // fact totals
  const counts = { profile: c.to_confirm ? [c.to_confirm, "warn", t("{n} to confirm", { n: c.to_confirm })] : [c.kept, "", t("{n} kept", { n: c.kept })],
    jobs: [(S.jobs || []).length, "", ""], documents: [null], interview: [null], tracker: [(S.due || []).length || null, "pc", t("{n} due", { n: (S.due || []).length })] };
  const a = S.agent, name = AGENT_NAME[a.backend] || a.backend;                     // the agent's card
  const lamp = { ready: ["ok", "Ready"], signed_out: ["warn", "Not signed in"], missing: ["off", "Not installed"], off: ["off", "Off"], checking: ["busy", "Checking"] }[a.state] || ["off", ""];
  fill(el,
    h("div", { class: "navlist glass", role: "list" }, VIEWS.map(([k, w]) => h("button", { role: "listitem", "aria-current": UI.view === k ? "page" : null, onclick: () => go(k),
      "aria-label": counts[k][2] ? `${t(w)}, ${counts[k][2]}` : t(w) },
      h("span", { text: t(w) }), counts[k][0] ? h("span", { class: "chip count " + (counts[k][1] || ""), "aria-hidden": "true", text: String(counts[k][0]) }) : null))),
    h("section", { class: "agentmini glass", "aria-label": t("AI agent") },
      h("div", { class: "card-h" }, h("span", { class: "who", text: a.backend === "none" ? t("No agent") : name }), pill(lamp[0], t(lamp[1]))),
      a.email || a.plan ? h("span", { class: "acct", text: [a.email, a.plan].filter(Boolean).join(" · ") }) : null,
      h("label", { class: "toggle" }, h("input", { type: "checkbox", checked: a.backend !== "none", onchange: (e) => act("/api/v1/settings", { agent: e.target.checked ? "on" : "off" }) }),
        h("span", { class: "track" }), t("Use the agent")),
      a.state === "signed_out" ? h("button", { class: "btn small", onclick: () => act("/api/v1/agent/login", {}), text: a.signing_in ? t("Signing in…") : t("Sign in") }) : null));
}

// ---------------------------------------------------------------- drawing

function paneKey(name) {                                                            // what a pane shows; it is drawn again only when this changes
  const base = [LANG, document.documentElement.dataset.theme, document.documentElement.dataset.themeChoice, UI.offline, rev()];   // shared by all panes
  if (name === "bar") return JSON.stringify([...base, S.job, S.undo, UI.menu, S.settings, S.agent && S.agent.found, (S.jobs || []).map((j) => [j.id, j.company, j.role])]);
  if (name === "nav") return JSON.stringify([...base, UI.view, S.facts.counts, (S.jobs || []).length, S.due, S.agent]);
  if (name === "insp") return JSON.stringify([...base, UI.tab, UI.sel, UI.editing, UI.drawer, UI.docLang, UI.theme, S.settings, UI.maxPages, UI.cover, UI.typeset, S.job,
    UI.docsVer, S.engine, S.english, task("regen:" + UI.sel)]);
  return JSON.stringify([...base, UI.view, UI.doc, UI.mode, UI.sel, UI.docLang, UI.theme, S.settings && S.settings.form, S.settings && S.settings.deck_style, S.job, UI.filter, UI.factEdit, UI.factAdd, UI.jobOpen, UI.adding, UI.trackMode,
    UI.docsVer, S.materials, S.engine, S.due, typeof Notification === "undefined" ? "" : Notification.permission, PHONE.matches, Math.round(($("canvas").clientWidth || 0) / 40), S.tasks, S.agent.state]);
}
function drawPane(el, name, fn) {                                                   // one pane, kept when nothing changed
  const key = paneKey(name);                                                        // what it would show
  if (el._key === key) return;                                                      // the same: typing and focus stay
  if (UI.inplace && el.id === "canvas") return;                                     // a sentence is being typed on the page: drawn again when it ends
  const focus = document.activeElement && el.contains(document.activeElement) ? keyOf(document.activeElement) : null;  // where the keyboard was
  const scroll = el.scrollTop;                                                      // where a scrolling pane was
  fn(el);                                                                           // drawn
  el._key = key;                                                                    // remembered
  el.scrollTop = scroll;                                                            // the pane stays where it was
  if (focus) restoreFocus(el, focus);                                               // the keyboard stays where it was
}
function keyOf(a) {                                                                 // how to find a focused element again after a redraw
  return { key: a.dataset && (a.dataset.key || a.dataset.sid) ? (a.dataset.key ? `[data-key="${a.dataset.key}"]` : `[data-sid="${CSS.escape(a.dataset.sid)}"]`) : null,
    text: a.textContent, tag: a.tagName, start: a.selectionStart, end: a.selectionEnd, value: /^(INPUT|TEXTAREA)$/.test(a.tagName) ? a.value : undefined };
}
function restoreFocus(el, f) {                                                      // the same element, or a button with the same words
  let n = f.key ? el.querySelector(f.key) : null;                                   // by its key
  if (!n) n = [...el.querySelectorAll(f.tag || "button")].find((x) => x.textContent === f.text);  // by its words
  if (!n) return;                                                                   // gone
  if (f.value !== undefined && /^(INPUT|TEXTAREA)$/.test(n.tagName) && n.value !== f.value) n.value = f.value;  // the words being typed stay
  n.focus({ preventScroll: true });                                                 // back
  if (typeof f.start === "number" && n.setSelectionRange) try { n.setSelectionRange(f.start, f.end); } catch (_) { /* not a text field */ }
}
function render() {                                                                 // the whole page from S and UI
  if (!S) return;                                                                   // nothing yet
  document.title = "Offerowl";                                                      // the tab's name
  if (S.open === 2 && !UI.opened) { UI.opened = true; UI.view = "profile"; }       // the fact review screen (src/ui) opens on the profile
  const first = !(S.onboarding || {}).done && S.open !== 2;                         // the first run (the fact review screen skips it)
  const ob = $("onboard");                                                          // its overlay
  ob.hidden = !first;                                                               // shown until the first resume
  $("work").inert = first;                                                          // the workspace waits behind it
  $("top").inert = first;                                                           // and the bar
  if (first) { const k = JSON.stringify([LANG, rev(), obStep(), S.agent, S.materials, task("ingest"), document.documentElement.dataset.theme]); if (ob._key !== k) { drawOnboarding(ob); ob._key = k; } }
  drawPane($("top"), "bar", drawBar);                                               // the bar
  drawPane($("nav"), "nav", drawNav);                                               // the navigation
  $("nav").setAttribute("aria-label", t("Navigation"));                             // named for screen readers
  drawPane($("canvas"), "canvas", (el) => ({ profile: viewProfile, jobs: viewJobs, documents: viewDocuments, interview: viewInterview, tracker: viewTracker }[UI.view] || viewDocuments)(el));
  $("canvas").setAttribute("aria-label", t(VIEWS.find(([k]) => k === UI.view)?.[1] || "Documents"));  // the main area's name
  $("canvas").dataset.view = UI.view;                                               // the layout reads which view it is
  $("work").dataset.view = UI.view;                                                 // only a document has an inspector: its sentences, style and theme
  drawPane($("inspector"), "insp", drawInspector);                                  // the inspector
  $("scrim").classList.toggle("open", UI.drawer);                                   // the shade behind an open drawer
  $("skip").textContent = t("Skip to the document");                                // the first key on the page
  notifyDue();                                                                      // due reminders as notifications
}

// ---------------------------------------------------------------- the keyboard and the start

document.addEventListener("keydown", (e) => {                                       // keys that work everywhere
  const field = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.target.isContentEditable;  // typing in a field
  if (e.key === "Escape") {                                                         // close what is open
    if (UI.menu) { UI.menu = false; render(); return; }                             // the menu
    if (UI.editing) { UI.editing = false; render(); return; }                       // an edit
    if (UI.drawer) { UI.drawer = false; render(); return; }                         // the drawer
    if (UI.sel) { UI.sel = null; render(); return; }                                // the selection
  }
  if (!field && (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && !e.shiftKey) { e.preventDefault(); undo(); return; }  // undo outside a field
  if (!field && e.altKey && /^[1-5]$/.test(e.key)) { e.preventDefault(); go(VIEWS[Number(e.key) - 1][0]); }  // Alt+1 to Alt+5: the views
});
$("scrim").addEventListener("click", () => { UI.drawer = false; render(); });       // a tap beside the drawer closes it
$("filepick").addEventListener("change", (e) => { const f = [...e.target.files]; e.target.value = ""; if (f.length) upload(f); });  // picked files
window.addEventListener("resize", debounce(redrawAll, 200));                       // the pages are laid out for the new width
PHONE.addEventListener?.("change", () => { $("canvas")._key = null; render(); });  // the phone layout turned on or off
document.addEventListener("dragover", (e) => { if (e.dataTransfer && [...e.dataTransfer.types].includes("Files")) e.preventDefault(); });  // files may be dropped anywhere
document.addEventListener("drop", (e) => { if (e.target.closest && e.target.closest(".drop")) return; if (e.dataTransfer && e.dataTransfer.files.length) { e.preventDefault(); upload([...e.dataTransfer.files]); } });

function redrawAll() { for (const id of ["top", "nav", "canvas", "inspector", "onboard"]) $(id)._key = null; render(); }  // every pane again (a new size or look)
refresh();                                                                          // the first state, then polling
