// Offerowl's panel, part 6: the bar (the wordmark, the views, the agent's lamp, the run's lamp, undo and the settings
// menu), the agent's control panel (shown on the make view and from the bar's lamp), the drawing of the panes, the
// keyboard and the start. A control card holds a name, a lit pill and a switch, then name and value pairs and its
// figures. A pane is drawn again only when what it shows changed, so typing, focus
// and scrolling survive the state's polling.
"use strict";                                                                       // catches undeclared names and silent writes early

// ---------------------------------------------------------------- the bar

function drawBar(el) {                                                              // wordmark, views, job, lamps, undo, settings
  const jobs = S.jobs || [];                                                        // the jobs
  const eds = S.editions || [];                                                     // the named general editions
  const pickJob = (jobs.length || eds.length) && UI.view === "documents" ? h("label", { class: "jobpick" }, h("span", { class: "sr", text: t("Job") }),  // where a job matters
    h("select", { "aria-label": t("Job in view"), "data-key": "jobpick", onchange: (e) => act("/api/v1/jobs/select", { job: e.target.value }) },
      h("optgroup", { label: t("General editions") },                               // the documents with no posting, first
        h("option", { value: GENERAL, selected: (!job() && !named()) || null, text: t("General edition") }),
        eds.map((e) => h("option", { value: e.id, selected: e.id === S.job || null, text: e.name }))),   // each named one, by its name
      jobs.length ? h("optgroup", { label: t("Applications") },                     // then each application
        jobs.map((j) => h("option", { value: j.id, selected: j.id === S.job || null, "data-short": j.company && j.role ? j.company : null, text: [companyOf(j), j.role].filter(Boolean).join(", ") }))) : null)) : null;   // closed, the bar shows the company: the role is in the list and in the page's own heading
  const trashLast = trashUndoNow();                                                  // a removal to the Trash after the last undo step: the key puts it back
  const undoText = trashLast ? trashLast.what : S.undo ? undoLabel(S.undo) : "";     // what undo takes back
  const views = h("nav", { class: "views", "aria-label": t("Navigation") }, VIEWS.map(([k, w]) => {  // the views, as keys of one choice
    const n = viewCount(k);                                                         // a number that asks for attention
    return h("button", { "aria-current": UI.view === k ? "page" : null, onclick: () => go(k), "aria-label": n ? `${t(w)}, ${n[1]}` : t(w) },
      icon(VIEW_ICON[k] || "file"), h("span", { text: t(w) }), n ? h("span", { class: "chip count " + n[2], "aria-hidden": "true", text: String(n[0]) }) : null);
  }));
  fill(el,
    h("div", { class: "bar-in" },
      h("a", { class: "brand", href: "/", "aria-label": "offerowl", onclick: (e) => { e.preventDefault(); go("make"); } },
        h("img", { class: "logo-light", src: "/brand/logo-light.svg", alt: "" }), h("img", { class: "logo-dark", src: "/brand/logo-dark.svg", alt: "" })),
      S.version && S.version !== "0" ? h("span", { class: "brand-ver", title: t("Offerowl version {v}", { v: S.version }), text: "v" + S.version }) : null,   // the version, beside the wordmark
      views, pickJob, h("span", { class: "grow" }), h("span", { class: "saved", "aria-hidden": "true", text: t("Saved") }),
      runChip(), agentChip(),
      h("div", { class: "actions" },
        h("button", { class: "btn icon", id: "undo", disabled: !(S.undo || trashLast) || null, title: undoText ? t("Undo: {what}", { what: undoText }) : t("Nothing to undo."),
          "aria-label": undoText ? t("Undo: {what}", { what: undoText }) : t("Nothing to undo."), onclick: undo }, icon("undo")),
        h("button", { class: "btn icon", id: "more", title: t("Settings"), "aria-label": t("Settings"), "aria-expanded": UI.menu ? "true" : "false", "aria-controls": "menu",
          onclick: () => { UI.menu = !UI.menu; UI.agentPop = false; render(); if (UI.menu) focusSheet("#menu"); } }, icon("gear")),
        UI.menu ? drawMenu() : null)),
    UI.offline ? h("div", { class: "bar-off" }, h("div", { class: "band", role: "alert" },   // the server is gone: said once, under the bar, whatever the view
      h("p", { text: t("Offerowl's server is not answering. What you change now is not saved.") }),
      h("button", { class: "btn small", type: "button", onclick: () => refresh() }, icon("refresh"), t("Connect again")))) : null);   // asks now, instead of waiting for the next poll
  fitBar(el.querySelector(".bar-in"));                                              // one row, or the views on a row of their own
  const note = document.getElementById("toast"); if (note && note.classList.contains("show")) placeToast(note);   // a note showing keeps its place in the bar drawn anew, and what it covers aside
}
function fitBar(bar) {                                                              // the bar on one row when it all fits; when not, the views go down whole
  if (!bar) return;                                                                 // and the wordmark, the lamps, undo and the settings keep the first row,
  bar.classList.remove("two", "tight", "tighter");                                  // never split off to the left of a second one. Measured as one row first,
  const oneRow = (els) => {                                                         // since the labels' widths depend on the language and the PC's own type
    const mids = els.filter((e) => e.offsetWidth).map((e) => e.offsetTop + e.offsetHeight / 2);   // each shown item's middle
    return !mids.length || Math.max(...mids) - Math.min(...mids) <= 10;             // items of one row share a middle (align-items: center)
  };
  if (PHONE.matches) {                                                              // a phone: the views have rows of their own; the wordmark, the version and
    const first = () => [...bar.children].filter((e) => !e.matches(".views, .jobpick, .grow"));   // the keys share the first. A window with a scroll bar
    if (!oneRow(first())) bar.classList.add("tight");                               // that takes room (Windows) has less than its width says: a smaller wordmark,
    if (!oneRow(first())) bar.classList.add("tighter");                             // then the version left to the settings' foot
    return;
  }
  if (!oneRow([...bar.children])) bar.classList.add("two");
}
const VIEW_ICON = { make: "layers", profile: "person", jobs: "case", documents: "file", insights: "chart", library: "folder" };   // each view's mark on the bar
function agentLamp() {                                                              // [lamp, words] of the agent's state
  // A local model is a server at an address: the state says "missing" while no address is set and "signed_out" while nothing
  // answers there (apps/api/services/agent/agent.py, local_status), and neither is a thing to install or sign in to
  if (S.agent.backend === "openai-compat" && S.agent.state === "missing") return ["off", "No address"];
  if (S.agent.backend === "openai-compat" && S.agent.state === "signed_out") return ["warn", "Not answering"];
  if (S.agent.backend === "auto" && S.agent.state === "missing") return ["off", "Not found"];   // "Find it automatically" found none on this PC: the choice's own word, with no one agent's name standing for all of them
  return { ready: ["ok", "Ready"], signed_out: ["warn", "Not signed in"], missing: ["off", "Not installed"], off: ["off", "Off"], checking: ["busy", "Checking"] }[S.agent.state] || ["off", "Off"];
}
function agentChip() {                                                              // the agent's lamp in the bar; its control panel opens under it
  const a = S.agent, lamp = agentLamp();                                            // the card and its lamp
  const name = a.backend === "none" ? t("AI agent") : t(AGENT_NAME[a.backend] || a.backend);  // its name, in the page's language (a local model is named, the two CLIs are names)
  return h("div", { class: "barpop" },
    h("button", { class: "barchip", "aria-expanded": UI.agentPop ? "true" : "false", "aria-haspopup": "dialog", title: `${name}: ${t(lamp[1])}`, "aria-label": `${name}: ${t(lamp[1])}`,   // its name and state, said on the hover too: a narrow bar shows its lamp alone
      onclick: () => { UI.agentPop = !UI.agentPop; UI.menu = false; render(); if (UI.agentPop) focusSheet(".barpop .pop"); } }, h("span", { class: "barchip-i", "aria-hidden": "true" }, icon("agent")), h("span", { class: "lit " + lamp[0], "aria-hidden": "true" }), h("span", { class: "barchip-w", text: name })),
    UI.agentPop ? h("div", { class: "pop", role: "dialog", "aria-modal": "true", "aria-label": t("AI agent") }, agentPanel(true)) : null);
}
function runChip() {                                                                // the run's lamp in the bar, away from the make view
  const r = task("autopilot");                                                      // the run
  if (r.state !== "running" || UI.view === "make") return null;                     // only while it runs, and where its sheet is not in view
  const steps = r.steps || [], done = steps.filter((s) => s.state === "done").length;  // how far
  return h("button", { class: "barchip", onclick: () => go("make"), title: t("This run") },
    h("span", { class: "lit busy", "aria-hidden": "true" }), h("span", { class: "barchip-w", text: t("Making {done} / {total}", { done, total: steps.length || "…" }) }));
}
function viewCount(k) {                                                             // [number, words, chip colour] beside a view's name, or null
  const c = S.facts.counts, due = (S.due || []).length;                             // facts to confirm, reminders due
  if (k === "profile" && c.to_confirm) return [c.to_confirm, t("{n} to confirm", { n: c.to_confirm }), "warn"];
  if (k === "jobs" && due) return [due, t("{n} due", { n: due }), "pc"];
  return null;                                                                      // nothing to count
}
// The theme, the language and the motion are the person's settings, kept by the server (settings.theme, settings.lang,
// settings.motion) as every other setting is: a pick in the menu, the setup guide or the inspector is sent there, and every
// browser and tab follows it. This browser keeps a copy only to paint the next page in it before the state comes (theme.js,
// i18n.js). Until a choice is made somewhere, the server holds none and each browser keeps its own
function keepTheme(c) {                                                             // the theme on this page, and its copy for the next first paint
  try { if (c === "auto") localStorage.removeItem("offerowl-theme"); else localStorage.setItem("offerowl-theme", c); } catch (_) { /* blocked: this page only */ }
  applyTheme(c);
}
function pickTheme(c) { keepTheme(c); act("/api/v1/settings", { theme: c }); redrawAll(); }   // the theme, as the menu, the setup guide and the inspector pick it
function pickLanguage(k) { setLang(k); act("/api/v1/settings", { lang: k }); redrawAll(); }   // the language: the choice itself, so Auto stays Auto in the other browsers
function keepMotion(m) {                                                            // the motion on this page, and its copy for the next first paint
  try { localStorage.setItem("offerowl-motion", m); } catch (_) { /* blocked: this page only */ }
  applyMotion(m);
}
function pickMotion(m) { keepMotion(m); act("/api/v1/settings", { motion: m }); redrawAll(); }   // the motion: the person's, as the theme (it was this browser's alone)
let lookHeld = null;                                                                // the theme and language the server held at the last state drawn ("" where none)
function followLook() {                                                             // a choice made in another browser or tab is taken here
  const s = S.settings || {}, held = `${s.theme || ""}|${s.lang || ""}|${s.motion || ""}|${s.doc_theme || ""}`;   // as the server holds them now
  if (held === lookHeld) return;                                                    // nothing new there: an answer older than this page's own pick, still on its way, never undoes it
  lookHeld = held;
  if (["auto", "light", "dark"].includes(s.theme) && s.theme !== (document.documentElement.dataset.themeChoice || "auto")) keepTheme(s.theme);   // the panes redraw: their keys hold the look
  if (["auto", "ko", "en"].includes(s.lang) && !LANG_ASKED && s.lang !== langPicked()) setLang(s.lang);   // an address's ?lang= wins for its page (i18n.js)
  if (["auto", "on", "off"].includes(s.motion) && s.motion !== (document.documentElement.dataset.motionChoice || "on")) keepMotion(s.motion);   // the motion, as the theme
  if (s.doc_theme && (S.themes || []).includes(s.doc_theme) && s.doc_theme !== UI.theme) { UI.theme = s.doc_theme; localStore("offerowl-doctheme", s.doc_theme); }   // the documents' colour picked in another browser
}
function editionsBlock() {                                                          // what each edition prints: the market's defaults (state "looks"), the person's choice per edition saved in settings "editions"
  const lang = UI.edLang || (S.profile_lang === "en" ? "en" : "ko"), look = lookOf(lang);   // the edition shown: picked here, else the profile's own
  const save = (key, v) => act("/api/v1/settings", { editions: { [lang]: { [key]: v } } }).then(typesetFollows);   // one key of one edition; the typeset PDFs are said to follow when made again
  const flag = (key, label) => h("label", { class: "toggle" }, h("input", { type: "checkbox", "data-key": `m-ed-${lang}-${key}`, checked: !!look[key], onchange: (e) => save(key, e.target.checked) }),
    h("span", { class: "track" }), t(label));                                        // printed or left out
  const pick = (key, label, list) => [h("h3", { text: t(label) }), h("div", { class: "seg" }, list.map(([v, w]) =>
    h("button", { type: "button", "data-key": `m-ed-${lang}-${key}-${v}`, "aria-pressed": look[key] === v ? "true" : "false", onclick: () => save(key, v), text: typeof w === "number" ? String(w) : t(w) })))];   // one of a few; a count is its own figure
  return [h("h3", {}, icon("file"), t("Editions")),
    h("div", { class: "seg" }, [["ko", "Korean edition"], ["en", "English edition"]].map(([k, w]) =>
      h("button", { type: "button", "data-key": "m-ed-" + k, "aria-pressed": lang === k ? "true" : "false", onclick: () => { UI.edLang = k; render(); }, text: t(w) }))),   // which edition the keys below change
    h("div", { class: "ed-flags" }, flag("photo", "Photo"), flag("about", "About me and motivation"), flag("service", "Military service")),
    pick("highlight", "Marked words", [["none", "Plain"], ["bold", "Bold"], ["yellow", "Yellow"]]),
    pick("max_pages", "Pages at most", [[1, 1], [2, 2], [3, 3], [4, 4], [5, 5]]),   // the figures alone: five keys with "pages" each ran out of their boxes in English
    pick("date_style", "Date style", [["2022.03", "2022.03"], ["Mar 2022", "Mar 2022"]]),
    pick("paper", "Paper size", [["a4", "A4"], ["letter", "Letter"]])];
}
function drawMenu() {                                                               // theme, language, the agent, the workspace's files
  const s = S.settings || {}, found = (S.agent && S.agent.found) || [];             // the settings and the CLIs this PC has
  const options = AGENT_CHOICES;                                                    // the backends (core.js), as the guide lists them
  const themeNow = document.documentElement.dataset.themeChoice || "auto";          // the theme's choice
  const langNow = langPicked();                                                     // the language's choice
  const motionNow = document.documentElement.dataset.motionChoice || "on";          // the motion's choice
  return h("div", { class: "menu", id: "menu", role: "dialog", "aria-modal": "true", "aria-label": t("Settings") },
    h("div", { class: "menu-head" }, h("h2", { text: t("Settings") }), h("button", { class: "btn icon ghost", type: "button", "data-key": "menu-close", "aria-label": t("Close"), title: t("Close"), onclick: () => { UI.menu = false; render(); } }, icon("close"))),   // its name, and a key that closes it (Esc and a click outside close it too)
    h("button", { class: "item", type: "button", onclick: () => openSetup(0) }, icon("list"), t("Setup guide")),   // the four steps again (setup.js); a list of steps, not a tick a menu reads as "chosen"
    h("hr"),
    h("h3", {}, icon("sun"), t("Theme")),
    h("div", { class: "seg" }, [["auto", "Auto"], ["light", "Light"], ["dark", "Dark"]].map(([k, w]) =>
      h("button", { type: "button", "data-key": "m-theme-" + k, "aria-pressed": themeNow === k ? "true" : "false", onclick: () => pickTheme(k), text: t(w) }))),   // found again by its key: three rows have an "Auto"
    h("h3", {}, icon("motion"), t("Motion")),
    h("div", { class: "seg", id: "motion-seg" }, [["auto", "Auto"], ["on", "On"], ["off", "Off"]].map(([k, w]) =>   // auto first, as the theme and the language; on by default
      h("button", { type: "button", "data-key": "m-motion-" + k, "aria-pressed": motionNow === k ? "true" : "false", onclick: () => pickMotion(k), text: t(w) }))),
    h("h3", {}, icon("globe"), t("Language")),
    h("div", { class: "seg" }, [["auto", "Auto"], ["ko", "한국어"], ["en", "English"]].map(([k, w]) =>
      h("button", { type: "button", "data-key": "m-lang-" + k, lang: k === "auto" ? null : k, "aria-pressed": langNow === k ? "true" : "false",
        onclick: () => pickLanguage(k), text: k === "auto" ? t(w) : w }))),
    h("h3", {}, icon("agent"), t("AI agent")),
    h("div", { class: "field" }, h("select", { "aria-label": t("AI agent"), "data-key": "m-backend", onchange: (e) => act("/api/v1/settings", { backend: e.target.value }) },
      options.map(([k, w]) => h("option", { value: k, selected: (s.backend || "auto") === k || null, text: t(w) + (found.includes(k) ? ", " + t("on this PC") : "") })))),
    s.backend === "openai-compat" ? [h("label", { class: "field" }, h("span", { text: t("Local server address") }), h("input", { "data-key": "m-url", value: s.llm_url || "", placeholder: "http://127.0.0.1:11434",
      onchange: (e) => act("/api/v1/settings", { llm_url: e.target.value }) })), h("label", { class: "field" }, h("span", { text: t("Model name") }), h("input", { "data-key": "m-model", value: s.llm_model || "",
        onchange: (e) => act("/api/v1/settings", { llm_model: e.target.value }) }))] : null,
    h("hr"),
    editionsBlock(),                                                                 // what each edition prints
    h("hr"),
    h("button", { class: "item", type: "button", onclick: async () => { const r = await act("/api/v1/open", { what: "workspace" }); if (r && !r.opened) toast(t("This PC has no file manager to open it with."), null, "warn"); } }, icon("folder"), t("Open the workspace folder")),
    h("a", { class: "item", href: "/api/v1/workspace/backup", download: "", onclick: saveBackup }, icon("download"), t("Back up my files")),  // the browser saves it, in every way Offerowl runs
    h("label", { class: "item" }, icon("upload"), t("Restore a backup"), h("input", { type: "file", accept: ".zip", hidden: true, onchange: (e) => { const f = e.target.files[0]; e.target.value = ""; restoreBackup(f); } })),   // emptied: the same file can be picked again
    S.version && S.version !== "0" ? [h("hr"), h("p", { class: "menu-ver", text: t("Offerowl version {v}", { v: S.version }) })] : null);   // the version, also here: the bar's narrowest width has no room for it  // a label is the input's key
}
async function saveBackup(e) {                                                      // a backup key: the disk's room asked first, so a full disk is said in words, never a download that fails with no word
  e.preventDefault();                                                               // not before the answer
  try { await api("/api/v1/workspace/backup?check=1"); }                            // room for the zip beside the workspace?
  catch (err) { actFailed("/api/v1/workspace/backup", err); return; }               // no: why, in words; nothing was made
  const a = h("a", { href: "/api/v1/workspace/backup", download: "", hidden: true });   // yes: the download, from a link of its own (a redraw meanwhile may have replaced the key)
  document.body.append(a); a.click(); a.remove();                                   // the browser saves it under the name the answer gives
}
async function restoreBackup(file) {                                               // a backup in the workspace's place, once the person agrees
  if (!file) return;                                                                // nothing picked
  if (file.size > 4e9) { toast(t("This file is too large to be a backup."), null, "bad"); return; }   // over the server's limit (web.py MAX_BACKUP): said before it is sent
  if (!(await askFirst({ title: t("Restore this backup?"), ok: t("Restore"),         // nothing is sent without a yes
    text: t("Your files are replaced by the backup's. The ones you have now are not deleted: they stay in a folder beside your workspace, listed in the Library's trash.") }))) return;
  let r;                                                                            // the answer
  try {
    r = await postFile("/api/v1/workspace/restore", file);  // the raw file
  } catch (_) { toast(t("The backup could not be restored."), null, "bad"); return; }            // the server is gone: said, not silent
  const j = await r.json().catch(() => ({}));                                       // a refusal answers with its reason
  if (r.ok) {                                                                       // where the old files are, then the page reads the restored ones
    await askFirst({ title: t("Restored"), cancel: false, text: t("The files you had are in the folder {name}, beside your workspace. The Library's trash lists it, and can delete it once you no longer need it.", { name: j.kept }) });
    location.reload(); return;
  }
  toast(t({ not_a_backup: "This file is not an Offerowl backup.", busy: "Wait until the work in progress ends, then try again.", too_large: "This file is too large to be a backup.",
    disk_full: "There is not enough free space on this PC's disk. Free some space and try again." }[j.what || j.error] || "The backup could not be restored."), null, "bad");  // why, in words (a refusal names it in what, a cap in error)
}
function openAgentMenu() { UI.agentPop = true; UI.menu = false; render(); window.scrollTo({ top: 0 }); focusSheet(".barpop .pop"); }  // the agent's panel opens from the bar, the keyboard in it
function trashUndoNow() {                                                           // the last removal to the Trash (a photo has no undo step), while no undo step came after it
  const tu = UI.trashUndo;
  return tu && (S.undo_id || null) === tu.step ? tu : null;
}
async function undo() {                                                             // the bar's undo: the latest change, a removal to the Trash too
  const tu = trashUndoNow();
  if (tu) { UI.trashUndo = null; await act("/api/v1/removed/restore", { id: tu.id }, tu.done); return; }   // put back from the Trash, as its note's key does
  const r = await act("/api/v1/undo", {});                                          // the files back
  if (r) toast(r.undone ? t("Undone: {what}", { what: undoLabel(r.undone) }) : t("Nothing to undo."), null, r.undone ? "done" : "info");
}

// ---------------------------------------------------------------- the agent's control panel

function facts(pairs, one) {                                                        // name and value pairs, two to a row (one to a row for long values)
  return h("dl", { class: "facts" + (one ? " one" : "") }, pairs.filter(Boolean).map(([k, v, cls]) =>
    h("div", { class: "fact", title: `${k}: ${typeof v === "string" ? v : ""}` }, h("dt", { text: k }), h("dd", { class: cls || null }, v))));
}
function kilo(n) { return n >= 10000 ? `${(n / 1000).toFixed(n >= 100000 ? 0 : 1)}k` : String(n || 0); }   // 26110 as 26.1k
function agentPanel(sheet = false) {                                                // the agent: who it is, whether it answers, what it did today (sheet: opened from the bar, with its name and a close key)
  const a = S.agent, c = S.agent_calls || {}, lamp = agentLamp();                   // the card, the day's calls, its lamp
  const name = a.backend === "none" ? t("AI agent") : t(AGENT_NAME[a.backend] || a.backend);  // its name, in the page's language (a local model is named, the two CLIs are names)
  const on = a.backend !== "none" && a.state !== "off";                             // the switch
  const local = a.backend === "openai-compat";                                       // a server at an address, with no sign-in
  const key = a.state === "signed_out" && !local ? h("button", { class: "btn sm go", onclick: () => act("/api/v1/agent/login", {}), text: a.signing_in ? t("Signing in…") : t("Sign in") })
    : h("button", { class: "switch", role: "switch", "aria-checked": on ? "true" : "false", "aria-label": t("Use the agent"), onclick: () => act("/api/v1/settings", { agent: on ? "off" : "on" }) });
  const who = a.state === "ready" ? h("div", { class: "who-box" }, h("span", { class: "ava", "aria-hidden": "true", text: (a.email || name).trim().charAt(0).toUpperCase() }),
    h("span", { class: "mail", text: a.email || t("This PC's sign-in") }), h("span", { class: "how", text: [a.plan, a.backend === "codex" ? "Codex CLI" : a.backend === "openai-compat" ? t("Local model") : "Claude Code CLI"].filter(Boolean).join(", ") })) : null;
  const help = local && (a.state === "missing" || a.state === "signed_out") ? h("p", { class: "usage-none", style: "margin-top:8px",   // the address is the fix
      text: a.state === "missing" ? t("Set the local server's address in the settings menu.") : t("Nothing answers at the local server's address. Check it in the settings menu.") })
    : a.state === "missing" && a.backend !== "auto" ? h("p", { class: "usage-none", style: "margin-top:8px" }, t("Reading your files needs an AI agent such as Claude Code or Codex."), " ",   // an agent chosen and not on this PC; "Find it automatically" with none found says its state alone
    a.install ? h("a", { href: a.install, target: "_blank", rel: "noopener", text: t("How to get {name}", { name }) }) : null)   // the chosen agent's own page, as the state names it
    : a.state === "missing" && (a.installs || []).length ? h("div", { class: "ag-get" }, a.installs.map((x) => h("a", { class: "btn sm", href: x.url, target: "_blank", rel: "noopener",   // none found on "Find it automatically": each agent's own page, side by side and of one weight
      "data-key": "ag-get-" + x.backend }, icon("open"), t("How to get {name}", { name: t(AGENT_NAME[x.backend] || x.backend) }))))
    : null;   // signed out or off: the state and its key say it (no explanation in the product: the docs hold it)
  const sec = (v) => (v == null ? "–" : t("{n} s", { n: v }));                      // seconds in the page's words ("14.2초"); an en dash where there is no figure yet
  const ERR_WORDS = { timeout: "Timed out", rate_limited: "Too many requests", unavailable: "Not answering", signed_out: "Signed out" };   // the agent's last error, in words
  const longest = Math.max(0, ...(c.bars || []).map((b) => b.sec || 0));
  const stats = a.state === "ready" || c.calls ? h("div", { class: "usage" },   // the day's requests, while it answers or once it has answered today (switched off since, they are still today's)
    h("div", { class: "usage-top" },
      h("span", { class: "stat" }, h("b", { text: String(c.calls || 0) }), h("span", { class: "k", text: t("Requests today") })),
      h("span", { class: "stat" }, h("b", { text: sec(c.median) }), h("span", { class: "k", text: t("Median response") }))),
    h("details", { class: "ag-more", open: UI.agentMore || null, ontoggle: (e) => { UI.agentMore = e.target.open; } },   // a developer's figures, folded: a person needs the two above; open stays open across redraws
      h("summary", { text: t("Details") }),
      h("div", { class: "usage-top" },
        h("span", { class: "stat" }, h("b", { text: sec(c.ttft_avg) }), h("span", { class: "k", text: t("Time to first token") })),
        h("span", { class: "stat" }, h("b", { text: c.tps_avg == null ? "–" : String(c.tps_avg) }), h("span", { class: "k", text: t("Tokens per second") }))),
    (c.bars || []).length ? h("figure", { class: "ag-chart" },                       // the day's requests: waiting for the first token, then writing
      h("figcaption", { class: "ag-cap" }, h("span", { text: t("Each request today") }), h("span", { class: "ag-max", text: t("Longest {t}", { t: sec(longest) }) })),
      h("div", { class: "ag-bars", role: "img", "aria-label": t("{n} requests today, the longest {t}", { n: c.bars.length, t: sec(longest) }) },
        c.bars.map((b, i) => h("i", { style: `height:${Math.max(6, (b.sec / Math.max(longest, 1)) * 100)}%`,   // a bar's height is its time against the longest
          title: t("Request {i}: {s}, first token {f}", { i: i + 1, s: sec(b.sec), f: sec(b.ttft || 0) }) },   // its figures on the hover
          b.ttft ? h("b", { style: `height:${Math.min(100, (b.ttft / b.sec) * 100)}%` }) : null))),
      h("div", { class: "ag-key", "aria-hidden": "true" }, h("span", {}, h("i", { class: "wait" }), t("Until the first token")), h("span", {}, h("i", { class: "write" }), t("Writing")))) : null,
    h("p", { class: "usage-sub" },
      h("span", {}, t("In {i}, out {o} tokens", { i: kilo(c.tok_in), o: kilo(c.tok_out) })),
      c.cost != null ? h("b", { text: `$${Number(c.cost).toFixed(2)}` }) : h("span", { text: t("Only Offerowl's own requests") }))),
    c.errors ? h("p", { class: "ag-err", text: t("{n} errors, last {code}", { n: c.errors, code: (c.last_error && (ERR_WORDS[c.last_error.code] ? t(ERR_WORDS[c.last_error.code]) : c.last_error.code)) || "" }) }) : null) : null;
  return h("section", { class: "card conn agentcard", "aria-label": t("AI agent") },
    sheet ? h("div", { class: "menu-head" }, h("h2", { text: t("AI agent") }), h("button", { class: "btn icon ghost", type: "button", "data-key": "agent-close", "aria-label": t("Close"), title: t("Close"), onclick: () => { UI.agentPop = false; render(); } }, icon("close"))) : null,   // as the settings sheet: its name, and a key that closes it
    h("div", { class: "src", "data-state": lamp[0] },
      h("div", { class: "src-top" }, sheet && (a.backend === "none" || a.backend === "auto") ? null : h("span", { class: "src-name" }, icon("agent"), h("span", { text: name })), pill(lamp[0], t(lamp[1])), key),   // the sheet's head names it already: a row with no agent chosen, or none found, says only its state
      who, help,
      a.state === "ready" ? facts([[t("Model"), c.model || t("The agent's default")], [t("Effort"), c.effort || t("The agent's default")]]) : null,
      stats));
}
function clock(sec) { const s = Math.max(0, Math.round(sec)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; }  // minutes:seconds
async function openDesktop() {                                                      // the Desktop folder in the file manager
  const r = await act("/api/v1/open", { what: "desktop" });                         // the server opens it
  if (r && !r.opened) toast(t("This PC has no file manager to open it with."), null, "warn");     // a server without one
}

// ---------------------------------------------------------------- drawing

function kitFramed() {                                                              // a kit's scripts (kit.js), its deck or its practice (interview.js) stand on the canvas: a redraw for nothing they show would cost the board its place
  return UI.view === "jobs" && !!document.querySelector("#canvas :is(.kit, .ivdeck, .ivprac)");
}
function kitFrameDocs() {                                                           // what the canvas reads from fetched documents while one is up: the job's fit, its board, and an opened material's preview
  const has = (k) => (UI.docs[k] ? 1 : 0);                                           // arrived or not: a key holds one answer for good
  const jid = (openJob() || {}).id;                                                 // the application drawn (with an edition in view, not S.job)
  return ["framed", has(`fit|${jid}|${rev()}`), has(`iv|${jid}|${docLang()}|${rev()}`), has(`ivv|${jid}|${LANG}|${rev()}`), has(`ivd|${jid}|${LANG}|${rev()}`), UI.matOpen ? UI.docsVer : 0];   // the scripts' and the deck's own data too
}
function paneKey(name) {                                                            // what a pane shows; it is drawn again only when this changes
  const look = [LANG, document.documentElement.dataset.theme, document.documentElement.dataset.themeChoice, UI.offline];   // the page's language and look
  const base = [...look, rev()];                                                    // shared by the panes that show the workspace
  if (name === "bar") return JSON.stringify([...base, UI.view, S.job, S.undo, (trashUndoNow() || {}).id, UI.menu, UI.agentPop, S.settings, S.agent, S.agent_calls, (S.jobs || []).map((j) => [j.id, j.company, j.role]),
    S.facts.counts, S.due, task("autopilot").state, (task("autopilot").steps || []).map((s) => s.state).join()]);
  // the setup guide shows none of the workspace's history or the tasks' clocks, which change at every poll while a run goes:
  // a redraw then would close an open list and drop an address being typed
  if (name === "setup") return JSON.stringify([...look, UI.setup, S.agent, S.settings, S.engine, S.engine_needs, S.renderer, task("setup").state, task("setup").error, task("autopilot").state, (S.materials || []).length, langPicked(),
    !!UI.docs[examplesKey()], (S.facts && S.facts.counts && S.facts.counts.kept) || 0]);   // the people to try arrived; facts kept take the example away
  if (name === "insp") return JSON.stringify([...base, UI.view, UI.tab, UI.sel, UI.editing, UI.drawer, UI.docLang, UI.theme, S.settings, UI.maxPages, UI.cover, UI.typeset, S.job,
    UI.docsVer, S.engine, S.english, S.styles, task("regen:" + UI.sel),
    UI.doc, UI.mode, sentAway(), S.agent && S.agent.state]);                       // the cover tab showed the resume's evidence until another change came
  const framed = kitFramed();                                                       // a kit's page is in its frame
  return JSON.stringify([...base, UI.view, UI.doc, UI.mode, !!UI.docOpts, UI.view === "documents" ? "" : UI.sel, UI.editing, UI.docLang, UI.theme, S.settings && S.settings.form, S.settings && S.settings.deck_style, S.settings && S.settings.corners, S.job, UI.filter, UI.factEdit, UI.factAdd, UI.editDetails, UI.jobPhone, UI.pathOpen, UI.adding, UI.jobsMode, UI.editDays, UI.tlPage, UI.dtPage, todayMarks(), UI.nextEdit, UI.jobTab, UI.ivPart, UI.ivWide, UI.roundEdit, UI.fitFilter, UI.lineOpen, UI.factQuery, UI.factKind, UI.factPage, UI.factOpen, UI.scriptOpen, UI.mapAll,
    UI.matOpen, UI.matSending, UI.libGroup, UI.libOwner, UI.libQuery, UI.libPage, (S.jobs || []).map((j) => (j.materials || []).map((m) => m.id).join()),
    (S.jobs || []).map((j) => [j.id, j.stage, j.result, j.next]),
    UI.postingSending, UI.mailKind, (S.jobs || []).map((j) => [j.closes, j.offer, j.offer_file, j.mails]),   // a posting file being read; a mail drafted or a letter checked keeps no undo step, so the revision stays the same                     // a card moved on the board, or its next step changed: drawn at once   // a job's materials: one added or taken off, one opened, an upload going
    // the form's questions: removed, a new limit, an answer edited or checked again. These writes keep no undo step, so the
    // workspace's revision stays the same and the card kept showing the old list until something else changed
    (S.jobs || []).map((j) => (j.questions || []).map((q) => [q.id, q.text, q.limit, q.unit, q.answer, q.state, (q.issues || []).join(), q.at])),
    // with a kit's frame up, a document fetched for another view (Insights arrives three seconds after the page) and a window
    // dragged 40 px wider no longer count: each drew the canvas again, and the frame's page with it, emptying its search box
    framed ? kitFrameDocs() : UI.docsVer, S.materials, S.photo, S.engine, S.engine_needs, S.due, typeof Notification === "undefined" ? "" : Notification.permission, PHONE.matches,
    framed ? 0 : Math.round(($("canvas").clientWidth || 0) / 40), taskMarks(), S.runs, S.agent, S.agent_calls,
    UI.sending, UI.changesOpen, UI.depthOpen,                                       // a run's clock moves in place (make.js data-since), not by a redraw; the picture of changed pages opened or closed; the depth sheet's key says it is open
    UI.kitBusy,                                                                     // a long kit action began or ended: its key says so at once (views.js kitWork)
    S.settings && S.settings.langs, S.settings && S.settings.deck]);                // the editions a run makes: Make's words and the people offered follow them
}
function drawPane(el, name, fn) {                                                   // one pane, kept when nothing changed
  const key = paneKey(name);                                                        // what it would show
  if (el._key === key) return;                                                      // the same: typing and focus stay
  if (UI.inplace && el.id === "canvas") return;
  if (UI.dragging && el.id === "canvas") return;                                    // a card is held on the board: a redraw would drop it from the hand                                     // a sentence is being typed on the page: drawn again when it ends
  if (composingIn(el)) return;                                                      // a Korean syllable is being put together here: a new box would break it
  if (window.comboOpenIn && window.comboOpenIn(el)) { UI.redrawAfterList = true; return; }   // a dropdown's list is open in this pane: drawn once it closes (combo.js), never shut under the pointer
  const focus = document.activeElement && el.contains(document.activeElement) ? keyOf(document.activeElement) : null;  // where the keyboard was
  const scroll = el.scrollTop;                                                      // where a scrolling pane was
  // the canvas scrolls with the page, and a resume's pages are laid out a frame after it is drawn: the same view drawn again
  // keeps its old height for that frame and the window's place, or a reader on the last page is thrown back to the top
  const same = el.id === "canvas" && el._at === `${UI.view}|${UI.doc}`;
  const winY = window.scrollY;                                                      // where the reader was
  if (same) el.style.minHeight = `${el.offsetHeight}px`;                            // held until the pages land
  fn(el);                                                                           // drawn
  if (window.comboDress) window.comboDress(el);                                     // its dropdowns dressed now (combo.js), so the keyboard can go back to one
  growBoxes(el);                                                                    // its boxes as tall as their words, in a browser that does not see to it
  el._key = el.id === "canvas" && kitFramed() ? paneKey(name) : key;                // remembered; with a kit's frame just placed, as the key reads with the frame up, so the next poll finds nothing changed
  if (el.id === "canvas") el._at = `${UI.view}|${UI.doc}`;                          // what it shows, for the next draw
  afterDraw(el, name);                                                              // what is new in it moves, once (motion.js)
  el.scrollTop = scroll;                                                            // the pane stays where it was
  const back = focus ? restoreFocus(el, focus) : true;                              // the keyboard stays where it was
  if (same || !back) requestAnimationFrame(() => requestAnimationFrame(() => {      // once the pages drawn a frame later are there
    if (same) { el.style.minHeight = ""; if (Math.abs(window.scrollY - winY) > 1) window.scrollTo({ top: winY, behavior: "instant" }); }
    if (!back && !el.contains(document.activeElement)) restoreFocus(el, focus);     // a sentence those pages hold
  }));
}
function keyOf(a) {                                                                 // how to find a focused element again after a redraw
  return { id: a.id || null,                                                        // an id names it alone: the settings key and Undo are signs with no words to match by
    key: a.dataset && (a.dataset.key || a.dataset.sid) ? (a.dataset.key ? `[data-key="${a.dataset.key}"]` : `[data-sid="${CSS.escape(a.dataset.sid)}"]`) : null,
    text: a.textContent, tag: a.tagName, start: a.selectionStart, end: a.selectionEnd, value: /^(INPUT|TEXTAREA)$/.test(a.tagName) ? a.value : undefined };
}
function restoreFocus(el, f) {                                                      // the same element, or a button with the same words; true when found
  let n = f.id ? el.querySelector("#" + CSS.escape(f.id)) : null;                   // by its id
  if (!n && f.key) n = el.querySelector(f.key);                                     // by its key
  if (!n && !f.key) {                                                               // by its words, only when no other key has them: two "Drop" keys, or checkboxes with no words, would send the keyboard to the wrong one
    const same = [...el.querySelectorAll(f.tag || "button")].filter((x) => x.textContent === f.text);
    if (same.length === 1) n = same[0];
  }
  if (!n) return false;                                                             // gone
  if (f.value !== undefined && /^(INPUT|TEXTAREA)$/.test(n.tagName) && n.value !== f.value) n.value = f.value;  // the words being typed stay
  n.focus({ preventScroll: true });                                                 // back
  if (typeof f.start === "number" && n.setSelectionRange) try { n.setSelectionRange(f.start, f.end); } catch (_) { /* not a text field */ }   // the caret where it was, not at the end
  return true;
}
let renderDepth = 0, renderAgain = 0;                                               // a draw under way, and the draws asked for while it was
function render() {                                                                 // the whole page from S and UI, never one draw inside another
  if (renderDepth) { renderAgain += 1; return; }                                    // asked while a pane is being replaced (a field's blur as it leaves the page): done once this draw ends
  renderDepth = 1;
  try { renderNow(); } finally { renderDepth = 0; }
  if (renderAgain) { renderAgain = 0; render(); }                                  // the page as it stands after them: the global render, with the bar's and the sheet's drawing (ask.js, depth.js)
}
function renderNow() {                                                              // one draw of the page
  if (!S) return;                                                                   // nothing yet
  followLook();                                                                     // the theme and the language as the server holds them, before anything is drawn
  document.title = "Offerowl";                                                      // the tab's name
  if (S.open === 2 && !UI.opened) { UI.opened = true; UI.view = "profile"; }       // the fact review screen (apps/panel/review.py) opens on the profile
  if (UI.view === "interview" || UI.view === "tracker") go(UI.view);                // a view remembered from before: now a part of the applications
  if (!VIEWS.some(([k]) => k === UI.view)) UI.view = "make";                       // a view this page no longer has
  setupFirst();                                                                     // the guide by itself while the first run is not done (setup.js): before the panes, so a view remembered from an earlier workspace is never drawn, or fetched for, under it
  drawPane($("top"), "bar", drawBar);                                               // the bar
  drawPane($("canvas"), "canvas", (el) => ({ make: viewMake, profile: viewProfile, jobs: viewJobs, documents: viewDocuments, insights: viewInsights, library: viewLibrary }[UI.view] || viewMake)(el));
  $("canvas").setAttribute("aria-label", t(VIEWS.find(([k]) => k === UI.view)?.[1] || "Make"));  // the main area's name
  $("canvas").dataset.view = UI.view;                                               // the layout reads which view it is
  $("work").dataset.view = UI.view;                                                 // only a document has an inspector beside it
  const bare = UI.view === "documents" && !!UI.docsBare;                            // Documents with no document at all (docs.js): one column, no inspector
  $("work").dataset.bare = bare ? "1" : "";                                         // its one column (skin.css)
  $("side").hidden = UI.view !== "documents" || bare;                               // the inspector's column
  $("dochead").hidden = UI.view !== "documents";                                    // the documents' head, over both columns
  if (UI.view === "documents" && !bare) drawPane($("inspector"), "insp", drawInspector);   // drawn when it shows
  if (UI.view === "documents") markSelected();                                      // the selected sentence marked where it stands: the canvas is not drawn again for a click
  $("scrim").classList.toggle("open", UI.drawer && UI.view === "documents" && !bare);   // the shade behind an open drawer
  $("skip").textContent = t("Skip to the document");                                // the first key on the page
  drawPane($("setup"), "setup", drawSetup);                                         // the setup guide over the page, when open (setup.js)
  keepAddress();                                                                    // /?job=…&show=scripts only while it is what the page shows
  notifyDue();                                                                      // due reminders as notifications
}

// ---------------------------------------------------------------- the keyboard and the start

document.addEventListener("keydown", (e) => {                                       // keys that work everywhere
  if (UI.confirm != null) return;                                                   // the panel's question is answered first (core.js askFirst holds its keys)
  if (imeKey(e)) return;                                                            // a syllable being put together in a field: its Escape closes no sheet behind it
  if (e.key === "Tab" && UI.setup != null) { trapTab(e, document.querySelector("#setup .setup")); if (e.defaultPrevented) return; }   // the guide: Tab and Shift+Tab go round in it, never out to the page behind
  if (e.key === "Tab" && UI.menu) { trapTab(e, document.getElementById("menu")); if (e.defaultPrevented) return; }   // the settings: the page behind is dimmed
  if (e.key === "Tab" && UI.agentPop) { trapTab(e, document.querySelector(".barpop .pop")); if (e.defaultPrevented) return; }   // the agent's panel too
  if (e.key === "Tab" && (UI.askOpen || UI.depthOpen) && document.activeElement === document.body) { trapTab(e, document.getElementById(UI.askOpen ? "askpanel" : "depthpanel")); if (e.defaultPrevented) return; }   // a click on the Ask or the depth sheet left the keyboard nowhere: Tab goes into it, as it goes round in it
  const field = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.target.isContentEditable;  // typing in a field
  if (e.key === "Escape") {                                                         // close what is open
    if (UI.setup != null) { closeSetup(); return; }                                 // the setup guide, first: it lies over everything
    // each closes and gives the keyboard back to the key that opened it, not to the top of the page
    if (UI.menu || UI.agentPop) { const menu = UI.menu; UI.menu = false; UI.agentPop = false; render();   // the bar is drawn anew: its keys are found after
      const k = menu ? $("more") : document.querySelector(".barchip"); if (k) k.focus({ preventScroll: true }); return; }
    if (UI.askOpen && typeof askToggle === "function") { askToggle(false); return; }   // the command bar, wherever the keyboard is: it closes into its key, which takes the focus
    if (UI.depthOpen && typeof depthClose === "function") { depthClose(); return; }  // the depth review's sheet, the same way
    if (UI.adding && UI.view === "jobs" && (S.jobs || []).length) { UI.adding = false; render();   // the posting's form (with no job yet it is the page itself, and stays)
      const k = document.querySelector('[data-key="jobs-add"]'); if (k) k.focus({ preventScroll: true }); return; }
    if (UI.editing) { UI.editing = false; render(); const s = UI.sel && document.querySelector(`[data-sid="${CSS.escape(UI.sel)}"]`); if (s) s.focus({ preventScroll: true }); return; }   // the sentence
    if (UI.drawer) { UI.drawer = false; render(); const k = document.querySelector(".insp-toggle"); if (k) k.focus({ preventScroll: true }); return; }   // the drawer's key
    if (UI.docOpts && document.getElementById("docopts")) { UI.docOpts = false; render(); const k = document.querySelector("[data-key=doc-options]"); if (k) k.focus({ preventScroll: true }); return; }   // a phone's Options panel, into its key
    if (UI.view === "profile" && !field && UI.editDetails) { closeDetails(); return; }   // the details' fields, Esc pressed on the page rather than in them: closed as from inside, the words kept
    if (UI.view === "profile" && !field && UI.factAdd) { closeFactForm(); return; }   // the add form the same way: its words wait in its boxes (a fact's edit closes from inside only: there Esc is Cancel)
    if (UI.sel) { UI.sel = null; render(); return; }                                // the selection
  }
  if (UI.setup != null) return;                                                     // the guide is modal: no undo or view change behind it, unseen
  if (e.defaultPrevented) return;                                                   // a part of the page took the key as its own (the scripts' Alt+1 to Alt+3 choose their language)
  if (!field && (e.ctrlKey || e.metaKey) && letterKey(e) === "z" && !e.shiftKey) { e.preventDefault(); undo(); return; }  // undo outside a field
  const at = !field && e.altKey ? Number(digitKey(e)) : 0;                         // Alt+1 and on (a Mac's Option+1): the views
  if (at >= 1 && at <= VIEWS.length) { e.preventDefault(); go(VIEWS[at - 1][0]); }
});
document.addEventListener("click", (e) => {                                         // a click outside an open dropdown closes it
  if (UI.menu && !e.target.closest("#menu") && !e.target.closest("#more")) { UI.menu = false; render(); }
  if (UI.agentPop && !e.target.closest(".barpop")) { UI.agentPop = false; render(); }
});
$("scrim").addEventListener("click", () => { UI.drawer = false; if (UI.askOpen) askToggle(false); UI.depthOpen = null; render(); });   // a tap beside the drawer, the open command bar or the depth sheet closes it
$("filepick").addEventListener("change", (e) => { const f = [...e.target.files]; e.target.value = ""; if (f.length) makeFrom({ files: f }); });  // picked files start a run
$("scenepick").addEventListener("change", async (e) => {                         // interview scenes written before, into the job in view
  const files = [...e.target.files]; e.target.value = ""; const jid = UI.scenesFor; if (!files.length || !jid) return;
  let scenes = 0, step = null; const renamed = [];                                  // what came in, the step its Undo takes back, the numbers that changed
  const why = { already_there: 0, scenes_kind: 0, empty: 0, too_large: 0, scenes_many: 0, scene_long: 0, not_scenes: 0, other: 0 };   // the files refused, by the server's reason
  const ran = await kitWork(jid, "scenes", async () => {                            // the key busy from the pick until the last answer: a second pick waits
    for (const f of files) {                                                        // one request each, every later one joining the first's step: one Undo takes the pick back
      try {
        const r = await postFile(`/api/v1/interview/scenes?job=${enc(jid)}` + (step ? `&join=${enc(step)}` : ""), f);
        const j = await r.json().catch(() => ({}));                                 // its answer
        if (r.ok) { scenes += j.scenes || 0; step = j.step || step; renamed.push(...(j.renamed || [])); }   // counted; the step the toast's Undo takes back, and a number the kit had already
        else { const code = j.what || j.error; why[code in why ? code : "other"]++; }   // the reason, as the server gives it (an upload names it in what): an empty or too large file was said as one with no scenes
      } catch (_) { why.other++; }
    }
    return true;                                                                    // the pick was sent
  });
  if (!ran) return;                                                                 // another kit action of this application ran: nothing was sent
  const refused = Object.values(why).reduce((a, n) => a + n, 0);                   // the files that did not come in
  const RENAMES_SHOWN = 3;                                                          // the numbers named in the note: 2,000 of them filled the screen
  const list = renamed.slice(0, RENAMES_SHOWN).map(([a, b]) => `${a} → ${b}`).join(", ") + (renamed.length > RENAMES_SHOWN ? " " + t("and {n} more", { n: renamed.length - RENAMES_SHOWN }) : "");
  const said = [scenes || !refused ? tn(scenes, "{n} scene added.", "{n} scenes added.") : "",
    renamed.length ? t("Numbers changed so that none is used twice: {list}.", { list }) : "",   // the first numbers that changed, and how many more
    why.already_there ? tn(why.already_there, "{n} file was in the kit already.", "{n} files were in the kit already.") : "",
    why.scenes_kind ? tn(why.scenes_kind, "{n} file is not .md or .txt.", "{n} files are not .md or .txt.") : "",
    why.empty ? tn(why.empty, "{n} file was empty.", "{n} files were empty.") : "",
    why.too_large ? tn(why.too_large, "{n} file is larger than 60 MB.", "{n} files are larger than 60 MB.") : "",
    why.scenes_many ? tn(why.scenes_many, "{n} file holds more than 1,000 scenes.", "{n} files hold more than 1,000 scenes.") : "",
    why.scene_long ? tn(why.scene_long, "{n} file has a scene longer than 50,000 characters.", "{n} files have a scene longer than 50,000 characters.") : "",
    why.not_scenes ? tn(why.not_scenes, "{n} file held no scenes.", "{n} files held no scenes.") : "",
    why.other ? tn(why.other, "{n} file could not be added.", "{n} files could not be added.") : ""].filter(Boolean).join(" ");   // each reason on its own
  toast(said, step ? { words: t("Undo"), run: () => undoOnly(step) } : null, refused ? "warn" : "done");   // every file of the pick in one step: its Undo on the note
  if (typeof boardReload === "function") boardReload(jid);                          // the board reads them again
  refresh();
});
$("formpick").addEventListener("change", (e) => {                                 // a screenshot or a file of a form: its questions
  const f = e.target.files[0]; e.target.value = ""; if (f && UI.formFor) questionsFromFile(UI.formFor, f);
});
$("postingpick").addEventListener("change", (e) => {                              // a posting as a picture, a PDF, a Word, HWP or HWPX file
  const f = e.target.files[0]; e.target.value = ""; if (f) postingFromFile(f);
});
$("letterpick").addEventListener("change", (e) => {                               // the offer letter of the application in view
  const f = e.target.files[0]; e.target.value = ""; if (f && UI.letterFor) letterFromFile(UI.letterFor, f);
});
$("matpick").addEventListener("change", (e) => {                                  // decks, notes and briefs for the job whose interview is open
  const f = [...e.target.files]; e.target.value = ""; if (f.length && UI.matFor) addMaterials(UI.matFor, f);
});
async function questionsFromFile(jid, f) {                                          // read on the server (OCR for a picture), then added
  toast(t("Reading the questions..."));                                             // OCR takes a moment
  try {
    const r = await postFile(`/api/v1/jobs/questions/file?job=${enc(jid)}`, f);
    const j = await r.json().catch(() => ({}));                                     // its answer
    if (r.ok) questionsSaid(j); else toast(/^heic/.test(j.what || "") ? errorText({ message: j.what }) : t("No question was found in it. Paste the form's questions as they appear."), null, "bad");   // counted as a paste is (views.js)
  } catch (_) { toast(t("No question was found in it. Paste the form's questions as they appear."), null, "bad"); }
  refresh();                                                                        // the card shows them
}
$("photopick").addEventListener("change", async (e) => {                         // the resume's photo
  const f = e.target.files[0]; e.target.value = ""; if (!f) return;                 // one picture
  try {
    const r = await postFile("/api/v1/photo", f);
    const j = await r.json().catch(() => ({}));                                    // the old photo's place in the Trash, if there was one, or why not
    if (!r.ok) { toast(r.status === 413 ? t("That picture is too large.") : /^heic/.test(j.what || "") ? errorText({ message: j.what }) : t("Use a JPEG or PNG photo."), null, "bad"); return; }   // refused
    if (j.replaced) {                                                               // changed: the one before waits in the Trash, and Undo puts it back
      UI.trashUndo = { id: j.replaced, step: S.undo_id || null, what: t("Your photo"), done: t("Photo put back.") };
      toast(t("The photo was changed. The old one is in the Trash."), { words: t("Undo"), run: () => { UI.trashUndo = null; return act("/api/v1/removed/restore", { id: j.replaced }, t("Photo put back.")); } }, "done");
    } else toast(t("The photo goes on the resume."), null, "done");
    refresh();                                                                      // kept, and drawn
  } catch (_) { /* the server stopped: the band says so */ }
});
$("stylepick").addEventListener("change", async (e) => {                         // a person's own writing rules
  const f = e.target.files[0]; e.target.value = ""; if (!f) return;                 // one file
  let pack = null;                                                                  // its rules
  try { pack = JSON.parse(await f.text()); } catch (_) { /* not JSON */ }
  if (!pack || typeof pack !== "object" || Array.isArray(pack)) { toast(t("That file is not a rules file."), null, "bad"); return; }
  const name = f.name.normalize("NFC").replace(/\.json$/i, "");                      // the name it is kept under, as the server makes it: a Mac names files with each Korean syllable as its letters
  const kept = name.replace(/[^\p{L}\p{N}_.-]+/gu, "-").slice(0, 60).replace(/^[-.]+|[-.]+$/g, "") || "mine";   // a safe file name, "mine" when nothing is left
  const there = (S.styles || []).find((s) => s.toLowerCase() === (kept === "default" ? "mine" : kept).toLowerCase());   // one kept already, in any case: a Mac's disk and Windows' hold them as one file
  if (there && !await askFirst({ title: t("Replace the rules {name}?", { name: there }), text: t("The rules kept under that name are replaced by this file. Undo brings them back."), ok: t("Replace") })) return;   // a pack of that name is there: asked first
  const r = await act("/api/v1/style", { name, pack });                            // checked and kept, then in use
  if (r) toast(t("The rules {name} are in use.", { name: r.style }), null, "done");
});
$("blindpick").addEventListener("change", async (e) => {                         // a person's own table for the blind edition
  const f = e.target.files[0]; e.target.value = ""; if (!f) return;                 // one file
  let table = null;                                                                 // its patterns
  try { table = JSON.parse((await f.text()).replace(/^\uFEFF/, "")); } catch (_) { /* not JSON */ }   // a byte-order mark from a Windows editor is not part of it
  if (!table || typeof table !== "object" || Array.isArray(table)) { toast(t("That file is not a mask table."), null, "bad"); return; }
  const r = await act("/api/v1/blind", { table });                                  // checked on the server, then kept in the workspace
  if (r && r.blind) toast(tn(r.blind.counts.mask, "Your table is in use: {n} pattern to cover.", "Your table is in use: {n} patterns to cover."), null, "done");
});
$("folderpick").addEventListener("change", (e) => { const f = [...e.target.files]; e.target.value = ""; if (f.length) makeFrom({ files: f }); });  // a picked folder, every file in it
window.addEventListener("resize", debounce(redrawAll, 200));                       // the pages are laid out for the new width
PHONE.addEventListener?.("change", () => { UI.boardLeft = null; $("canvas")._key = null; render(); });  // the phone layout turned on or off: the board starts from its open column again, not at the desktop's scroll
const underBar = () => $("top").classList.toggle("under", window.scrollY > 4);    // the bar takes its glass once the page slides under it
window.addEventListener("scroll", underBar, { passive: true });                    // as the page scrolls,
window.addEventListener("resize", underBar);                                       // and when a new window size moves the page without a scroll event (WebKit, measured)
let barFrame = 0;                                                                   // one arranging per frame, however many changes asked for it
if (window.ResizeObserver) new ResizeObserver(() => {                              // what sits under the bar starts below it, however many rows the bar takes
  if (barFrame) return;                                                             // already asked for this frame
  barFrame = requestAnimationFrame(() => {                                          // a frame later: resizing the bar inside its own observer is a loop WebKit reports as an error
    barFrame = 0;
    fitBar($("top").querySelector(".bar-in"));                                       // a bar that wrapped (its face loaded, a chip appeared) is arranged again first
    const h = $("top").offsetHeight; if (h) document.documentElement.style.setProperty("--bar-h", `${h}px`);
  });
}).observe($("top"));
if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => fitBar($("top").querySelector(".bar-in")));   // measured again with the bar's own face, wider than the stand-in
document.addEventListener("dragover", (e) => { if (e.dataTransfer && [...e.dataTransfer.types].includes("Files")) e.preventDefault(); });  // files may be dropped anywhere
document.addEventListener("drop", async (e) => {                                    // files or folders dropped anywhere start a run
  if (e.target.closest && e.target.closest(".drop")) return;                        // the drop zone handles its own
  if (!e.dataTransfer || !e.dataTransfer.files.length) return;                      // not files
  e.preventDefault();                                                               // the browser would open the file
  makeFrom({ files: await droppedFiles(e.dataTransfer) });                          // folders walked, then the run
});

document.addEventListener("compositionstart", (e) => { UI.composing = e.target; }, true);   // an input method starts a syllable: the box it is typed in
document.addEventListener("compositionend", () => { UI.composing = null; setTimeout(render, 0); }, true);   // done: what waited is drawn
// Safari says nothing of a composition with macOS's own Korean input method: each key of a syllable comes with the code of a key
// an input method used, no longer composing, and the box already holds the syllable so far. A box drawn anew before the next
// letter would split it (하, then ㄴ, for 한). So there the box is held from such a key until another kind of key, a click or
// the keyboard's leaving, which all end the syllable
if (/^Apple/.test(navigator.vendor || "")) {
  const ended = () => { if (UI.composing) { UI.composing = null; setTimeout(render, 0); } };   // what waited is drawn
  document.addEventListener("keydown", (e) => {
    if (e.isComposing) return;                                                      // another input method, whose own events say when it ends
    if (e.keyCode !== 229) ended(); else if (e.key.length === 1) UI.composing = e.target;   // a letter of the syllable (its Enter is sent as any Enter)
  }, true);
  for (const on of ["pointerdown", "focusout"]) document.addEventListener(on, ended, true);
}
function composingIn(el) {                                                          // a syllable is being put together in a box of this part, now
  const box = UI.composing;                                                         // the box it began in: one that left the page, or lost the keyboard, has no syllable (its end is never heard)
  return !!(box && box.isConnected && el.contains(box) && box.contains(document.activeElement));
}
let addressRead = false;                                                            // the window's own address is read once, with the first state
function fromAddress() {                                                            // /?job=<id>&show=scripts: a window opened from an application's Interview tab, on its scripts over the whole width
  if (addressRead) return;
  addressRead = true;
  const q = new URLSearchParams(location.search), jid = q.get("job");
  if (!jid || q.get("show") !== "scripts") return;                                  // any other address: the view this browser was on
  if (!(S.jobs || []).some((j) => j.id === jid)) {                                   // an application that is gone: said, and the address is the panel's own again
    history.replaceState(null, "", location.pathname);
    if (!(S.onboarding && S.onboarding.done === false)) toast(t("That application is not there any more. It may be in the Trash."), null, "info");   // a workspace before its first run never had it: the address is an earlier workspace's, dropped with no note
    return;
  }
  const part = { "#practice": "practice", "#deck": "deck", "#map": "map", "#talk": "talk" }[location.hash] || "search";   // an old link to a part of the kit (/kit/<id>/#practice) opens that part
  const ask = (q.get("q") || "").trim().slice(0, 200);                              // an old search link's question (/kit/<id>/?q=, web.py passes it on): asked in the scripts
  UI.ivWide = true; UI.ivPart = part; UI.jobsMode = "list"; UI.jobPhone = true;     // its scripts, the list folded away, and on a phone the application alone (this window only: the choice kept in the browser is the other window's)
  if (ask) UI.kitAsk = ask;                                                         // the search view asks it once it is drawn (views.js ivKit)
  UI.ownJob = jid; S.job = jid;                                                     // this window's own application: the server's choice, and with it the panel's other windows, stay as they are
  if (location.hash || ask) history.replaceState(null, "", `/?job=${enc(jid)}&show=scripts`);   // read once: the address is the scripts' own again
  go("interview"); UI.addressJob = jid;                                             // the address stays while the person stays there: a reload lands on the same scripts
}
function keepAddress() {                                                            // the scripts' address is dropped once the person leaves them (another view, tab or application)
  if (UI.addressJob && (UI.view !== "jobs" || UI.jobTab !== "interview" || S.job !== UI.addressJob)) { history.replaceState(null, "", location.pathname); UI.addressJob = null; }
}
function redrawAll() {                                                              // every pane again (a new size or look)
  for (const id of ["top", "canvas", "inspector"]) if (!(id === "canvas" && kitFramed())) $(id)._key = null;   // but a canvas that holds a kit's frame: the frame's page lays itself out, and a new look still redraws it by its key
  render();
}
setTimeout(() => {                                                                  // a first state that takes over a second (a large workspace on a slow disk) is said, never a bare desk
  if (!S && !$("canvas").firstChild) fill($("canvas"), h("div", { class: "empty glass", role: "status" }, h("p", { text: t("Opening your workspace…") })));   // the first draw replaces it
}, 1000);
refresh();                                                                          // the first state, then polling
