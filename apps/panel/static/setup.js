// Offerowl's panel, the setup guide. Five steps over the page: the AI agent that reads the files and writes, the
// tools that typeset the PDFs, how the panel looks, the documents a run makes (which languages, and whether a portfolio deck
// comes with the resume), and a first start (the person's own files, or one of the fictional people).
// Each step says how things stand in the words the panel uses elsewhere (the agent's card, the typesetting's band, the
// settings menu) and holds the one action that fixes what is missing; a step that needs nothing more shows a tick. It opens
// by itself while the workspace says its first run is not done (the state's `onboarding`, kept with the workspace, so every
// browser and every reload agree), and again from the settings menu. Closing it marks the first run done on the server;
// nothing else changes that was not changed in it. A reload in the middle of it opens it again at the step it was on, unless
// it had opened by itself and the first run was done meanwhile (closed in another window).

const SETUP_SEEN = "offerowl-setup-seen";                                          // this browser closed the guide once: read only when the server cannot say
const SETUP_AT = "offerowl-setup-at";                                              // the step open in this tab and how it opened (sessionStorage), for a reload in the middle of the guide
const SETUP_STEPS = [["agent", "AI agent", "agent"], ["typeset", "Typesetting", "typeset"], ["look", "Look", "sun"], ["documents", "Documents", "file"], ["start", "Start", "make"]];   // id, name, sign

function setupState(id) {                                                           // ok (nothing more to do), warn (something to do first) or idle (a choice, optional, or not known yet)
  const a = S.agent || {};                                                          // the agent's card
  if (id === "agent") return a.state === "ready" ? "ok" : a.state === "signed_out" || a.state === "missing" ? "warn" : "idle";   // off is a choice, checking not known yet
  if (id === "typeset") return task("setup").state === "running" ? "idle" : S.engine ? "warn" : "ok";
  if (id === "look" || id === "documents") return "idle";                          // a choice with no state to be ready: its number, never a tick
  return (S.materials || []).length ? "ok" : "idle";                                // files are in
}
function setupKept() {                                                              // { at, self } of the guide this tab had open when it was reloaded, or null
  try {
    const v = JSON.parse(sessionStorage.getItem(SETUP_AT) || "null");               // kept for this tab only: another tab or window starts its own
    return v && Number.isInteger(v.at) && v.at >= 0 && v.at < SETUP_STEPS.length ? { at: v.at, self: v.self === true } : null;   // a step the guide has, and whether it had opened by itself
  } catch (_) { return null; }                                                      // storage refused, or words this page did not write: the guide starts at its first step
}
function keepSetupAt(i) {                                                           // the step in view kept for a reload of this tab; null forgets it as the guide closes
  try { if (i == null) sessionStorage.removeItem(SETUP_AT); else sessionStorage.setItem(SETUP_AT, JSON.stringify({ at: i, self: !!UI.setupSelf })); } catch (_) { /* refused: a reload starts it at its first step */ }
}
function setupDue() {                                                               // whether the guide opens by itself on this page
  const ob = S.onboarding;                                                          // the workspace's record of its first run (apps/api/services/profile/actions.py onboarding)
  if (ob && typeof ob.done === "boolean") return !ob.done;                          // the server says, whatever this browser remembers: with storage refused too
  let seen = true;                                                                  // a state with no word on it: this browser's own flag, for a workspace that holds nothing
  try { seen = !!localStorage.getItem(SETUP_SEEN); } catch (_) { /* storage refused: with nothing to remember it by, it is not opened unasked */ }
  return !seen && !(S.materials || []).length && !((S.facts && S.facts.counts && S.facts.counts.found) || 0);
}
function openSetup(step, self = false) {                                            // from the menu, or by itself (self) while the first run is not done
  UI.setup = typeof step === "number" ? step : 0;                                   // the step shown
  UI.setupSelf = self === true;                                                     // opened by itself: once the first run is done elsewhere, a reload leaves it closed
  UI.menu = false; UI.agentPop = false;                                             // one thing open at a time
  keepSetupAt(UI.setup);                                                            // a reload now comes back here
  render();
  // the keyboard in the guide, on its title: Tab goes on to the close key, Esc closes. On the close key itself, the ring a page
  // draws for a focus it was not clicked to would be the first thing seen, and it would point at the way out
  requestAnimationFrame(() => { const k = document.getElementById("setup-title"); if (k) k.focus({ preventScroll: true }); });
}
function closeSetup() {                                                             // the close key, Esc, the scrim, the last step's Done, or a run started from files
  if (UI.setup == null) return;
  UI.setup = null;
  keepSetupAt(null);                                                                // a reload no longer opens it
  localStore(SETUP_SEEN, "1");                                                      // this browser's own flag, for a server that cannot say
  if (S && S.onboarding && S.onboarding.done === false) act("/api/v1/onboarding", { done: true });   // the first run is done for the workspace: another browser and a reload agree
  render();
  const more = document.getElementById("more"); if (more) more.focus({ preventScroll: true });   // back to where it can be opened again
}
function setupFirst() {                                                             // by itself while the workspace's first run is not done, or again after a reload in the middle of it
  const done = S && S.onboarding ? S.onboarding.done : null;                         // the workspace's record as this state gives it
  if (UI.setupWasDone && done === false) UI.setupChecked = false;                   // done, and now not: a page left open while the data folder was emptied to start over asks again
  if (done != null) UI.setupWasDone = done === true;                                // for the next state
  if (UI.setup != null || UI.setupChecked || !S || !S.agent) return;                // the state first (the agent's step says "checking" while its first look runs)
  UI.setupChecked = true;                                                           // asked once per page load, and once more each time the first run is to make again
  const due = setupDue() && task("autopilot").state !== "running", kept = setupKept();   // a run reading the person's files keeps its sheet in sight
  const back = kept && (due || !kept.self) ? kept : null;                           // this tab's guide before the reload: opened by hand, or by itself while the first run is still not done
  if (!due && !back) { if (kept) keepSetupAt(null); return; }                       // done here or in another window, and not opened by hand in this tab: it stays closed
  if (due && UI.view !== "make") { UI.view = "make"; localStore("offerowl-view", "make"); }   // a workspace before its first run has no view to come back to: the one the guide leads to
  openSetup(back ? back.at : 0, back ? back.self : true);                           // where this tab was, as it had opened; or the first step, by itself
}
// one thing as the panel says it elsewhere: its name, its lamp and words, and what follows
function setupGo(i) {                                                               // another step: shown from its top, with the keyboard kept in the guide
  UI.setup = (i + SETUP_STEPS.length) % SETUP_STEPS.length;                         // the arrows go round
  keepSetupAt(UI.setup);                                                            // a reload comes back to this step
  render();
  const host = document.getElementById("setup");                                   // on a phone the guide scrolls as a whole
  if (!host) return;
  host.scrollTop = 0;                                                               // the redraw kept the last step's place, which is not this one's
  if (!host.contains(document.activeElement)) { const k = host.querySelector('[data-key="setup-next"]'); if (k) k.focus({ preventScroll: true }); }   // the key pressed went away (Back on the first step)
}
function setupCard(name, lamp, words, ...rest) {
  return h("div", { class: "setup-card" }, h("div", { class: "setup-card-top" }, h("b", { text: name }), pill(lamp, t(words))), ...rest);
}
function setupAgent() {                                                             // step 1: the AI agent
  const a = S.agent || {}, s = S.settings || {}, found = a.found || [], [lamp, words] = agentLamp();
  const name = a.backend === "none" || !a.backend ? t("AI agent") : t(AGENT_NAME[a.backend] || a.backend);
  // the one thing that fixes it, as the agent's card does it. Off is the backend "none" (the switch keeps what it turned off,
  // and "on" brings that back); missing names the chosen agent's own install page, which the state carries
  const local = a.backend === "openai-compat";                                       // a server at an address: the fields below are its fix
  const key = a.state === "signed_out" && !local ? h("button", { class: "btn primary", type: "button", "data-key": "setup-signin", onclick: () => act("/api/v1/agent/login", {}) }, icon("agent"), a.signing_in ? t("Signing in…") : t("Sign in"))
    : a.state === "off" ? h("button", { class: "btn primary", type: "button", "data-key": "setup-on", onclick: () => act("/api/v1/settings", { agent: "on" }) }, icon("agent"), t("Turn it on"))
    : a.state === "missing" && a.install ? h("a", { class: "btn primary", "data-key": "setup-get", href: a.install, target: "_blank", rel: "noopener" }, icon("open"), t("How to get {name}", { name }))
    : null;
  // "Find it automatically" with none on this PC: each agent it looked for, with its own install page, side by side and of one
  // weight, so no one of them stands for the agent and none is the sheet's main key; a local model is a choice in the list
  const gets = a.backend === "auto" && a.state === "missing" ? (a.installs || []).map((x) => h("a", { class: "btn", "data-key": "setup-get-" + x.backend, href: x.url, target: "_blank", rel: "noopener" },
    icon("open"), t("How to get {name}", { name: t(AGENT_NAME[x.backend] || x.backend) }))) : [];
  const who = a.state === "ready" ? h("p", { class: "setup-who" }, icon("person", 14), h("span", { text: a.email || t("This PC's sign-in") })) : null;
  const options = AGENT_CHOICES;                                                    // as the menu lists them (core.js)
  const note = a.state === "off" ? t("With no agent on, only an Offerowl profile file is read.")                 // what off means
    : local && a.state === "signed_out" ? t("Nothing answers at this address.") : "";                            // the address below is set, and dead
  return [
    h("p", { class: "setup-lede", text: t("The agent reads your files and writes the documents. Offerowl uses the one this PC is already signed in to.") }),
    h("p", { class: "setup-note", text: t("Claude Code needs a paid Claude plan or a Claude Console account, and Codex a ChatGPT sign-in or an OpenAI API key. A local model needs neither.") }),   // what an agent costs, said before the person looks for one
    setupCard(name, lamp, words, who, note ? h("p", { class: "setup-note", text: note }) : null, key || gets.length ? h("div", { class: "setup-act" }, key, gets) : null),   // what it is, then what fixes it
    h("label", { class: "field" }, h("span", { text: t("Which agent") }),   // the card above is named after the agent: the menu asks which one
      h("select", { "data-key": "s-backend", onchange: (e) => act("/api/v1/settings", { backend: e.target.value }) },
        options.map(([k, w]) => h("option", { value: k, selected: (s.backend || "auto") === k || null, text: t(w) + (found.includes(k) ? ", " + t("on this PC") : "") })))),
    s.backend === "openai-compat" ? h("div", { class: "setup-pair" },
      h("label", { class: "field" }, h("span", { text: t("Local server address") }), h("input", { "data-key": "s-url", value: s.llm_url || "", placeholder: "http://127.0.0.1:11434", onchange: (e) => act("/api/v1/settings", { llm_url: e.target.value }) })),
      h("label", { class: "field" }, h("span", { text: t("Model name") }), h("input", { "data-key": "s-model", value: s.llm_model || "", onchange: (e) => act("/api/v1/settings", { llm_model: e.target.value }) }))) : null,
  ];
}
function setupTypeset() {                                                           // step 2: the tools that make the PDFs
  const busy = task("setup").state === "running";
  const failed = !busy && S.engine === "engine_not_ready" && task("setup").state === "error";   // an install ended without the libraries: said, with its retry
  const info = failed ? errorInfo((task("setup").error || {}).code || "setup_failed") : S.engine ? errorInfo(S.engine) : null;
  const [lamp, words] = busy ? ["busy", "Installing"] : S.engine ? ["warn", S.engine === "engine_not_ready" ? "Not installed" : "Not found"] : ["ok", "Ready"];
  const fix = busy || !info || !info.fix ? null : info.href ? h("a", { class: "btn primary", "data-key": "setup-fix", href: info.href, target: "_blank", rel: "noopener" }, icon("open"), info.fix)
    : h("button", { class: "btn primary", type: "button", "data-key": "setup-fix", onclick: info.go }, icon(failed ? "refresh" : "download"), info.fix);
  return [
    h("p", { class: "setup-lede", text: S.renderer === "html" ? t("These tools make the PDFs with this PC's Chrome or Edge.")   // Windows, and a PC without Docker
      : t("These tools make the PDFs: in Docker where it is installed, otherwise with this PC's Chrome or Edge.") }),
    setupCard(t("Typesetting"), lamp, words,
      h("p", { class: "setup-note", text: busy ? t("Installing once, with the network. It takes a few minutes.") : info ? info.msg : t("The PDFs are made on this PC.") }),
      fix ? h("div", { class: "setup-act" }, fix, S.engine === "renderer_missing" ? h("button", { class: "btn", type: "button", "data-key": "setup-check", onclick: () => refresh() }, icon("refresh"), t("Check again")) : null) : null),
  ];
}
function setupLook() {                                                              // step 3: the language and the theme, as the menu sets them
  const themeNow = document.documentElement.dataset.themeChoice || "auto", langNow = langPicked();
  return [
    h("p", { class: "setup-lede", text: t("How the panel looks. The settings menu changes it any time.") }),
    h("div", { class: "setup-row" }, h("span", { class: "setup-row-name" }, icon("globe", 15), t("Language")),
      h("div", { class: "seg" }, [["auto", "Auto"], ["ko", "한국어"], ["en", "English"]].map(([k, w]) =>
        h("button", { type: "button", "data-key": "setup-lang-" + k, lang: k === "auto" ? null : k, "aria-pressed": langNow === k ? "true" : "false", onclick: () => pickLanguage(k), text: k === "auto" ? t(w) : w })))),
    h("div", { class: "setup-row" }, h("span", { class: "setup-row-name" }, icon("sun", 15), t("Theme")),
      h("div", { class: "seg" }, [["auto", "Auto"], ["light", "Light"], ["dark", "Dark"]].map(([k, w]) =>
        h("button", { type: "button", "data-key": "setup-theme-" + k, "aria-pressed": themeNow === k ? "true" : "false", onclick: () => pickTheme(k), text: t(w) })))),   // by name: both rows have an "Auto"
  ];
}
function editionsShown() {                                                         // the editions the documents step shows pressed: the person's setting, else the page's language
  const l = (S.settings || {}).langs;                                               // ["ko"], ["en"] or both, once chosen
  return Array.isArray(l) && l.length ? l : [LANG === "en" ? "en" : "ko"];           // a first run's default: the language the person reads the panel in
}
function setupDocuments() {                                                         // step 4: the documents a run makes
  const s = S.settings || {}, langs = editionsShown(), now = langs.length > 1 ? "both" : langs[0], deck = s.deck !== false;   // as the server keeps them (no deck setting: a deck)
  // the default shown is kept as it is shown: without this the run would still make both languages while one stood pressed
  if (!Array.isArray(s.langs) && !UI.langsKept) { UI.langsKept = true; act("/api/v1/settings", { langs }); }
  return [
    h("p", { class: "setup-lede", text: t("The documents a run makes. The Style tab in Documents changes them any time.") }),
    h("div", { class: "setup-row" }, h("span", { class: "setup-row-name" }, icon("globe", 15), t("Languages to make")),
      h("div", { class: "seg" }, [["ko", "Korean"], ["en", "English"], ["both", "Both"]].map(([k, w]) =>
        h("button", { type: "button", "data-key": "setup-langs-" + k, "aria-pressed": now === k ? "true" : "false", onclick: () => act("/api/v1/settings", { langs: k === "both" ? ["ko", "en"] : [k] }), text: t(w) })))),
    h("div", { class: "setup-row" }, h("span", { class: "setup-row-name" }, icon("slides", 15), t("Portfolio deck")),
      h("div", { class: "seg" }, [["on", "On"], ["off", "Off"]].map(([k, w]) =>
        h("button", { type: "button", "data-key": "setup-deck-" + k, "aria-pressed": deck === (k === "on") ? "true" : "false", onclick: () => act("/api/v1/settings", { deck: k === "on" }), text: t(w) })))),   // the resume alone, or a deck with it
  ];
}
function setupStart() {                                                             // step 5: the first start
  const n = (S.materials || []).length, running = task("autopilot").state === "running";
  return [
    h("p", { class: "setup-lede", text: t("Bring what you have: an old resume, a transcript, certificates or licences, internship or activity records, a portfolio, notes on what you did. A few files are enough: what no file says, you can add as a fact after the first read.") }),
    h("div", { class: "setup-start" },
      h("button", { class: "btn primary", type: "button", disabled: running || null, onclick: () => { closeSetup(); go("make"); $("filepick").click(); } }, icon("file"), t("Choose files")),
      ownFacts() ? null : exampleKeys("setup-example", running, () => { closeSetup(); seeExample(); })),   // facts kept already: the example would replace them
    n ? h("p", { class: "setup-note" }, pill("ok", tn(n, "{n} file added", "{n} files added"))) : null,
  ];
}
function drawSetup(el) {                                                            // the guide over the page, or nothing
  // the page behind is inert while the guide is open: Tab stays in the guide, and nothing behind it takes a click or the keyboard.
  // The skip link, the bar and the page; never the toast, which still says what a key in the guide did
  lockPage();                                                                       // core.js: the same rule for the panel's own question
  if (UI.setup == null) { el.hidden = true; fill(el); return; }
  el.hidden = false;
  const at = Math.max(0, Math.min(SETUP_STEPS.length - 1, UI.setup)), last = at === SETUP_STEPS.length - 1;
  // the steps as tabs: a click, or the arrow keys from the one in view (the keyboard stays on the steps)
  const move = (e) => { const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0; if (!d) return; e.preventDefault();
    setupGo(at + d); const k = document.querySelector('#setup .setup-step[aria-selected="true"]'); if (k) k.focus(); };
  const steps = h("div", { class: "setup-steps", role: "tablist", "aria-label": t("Setup steps"), onkeydown: move }, SETUP_STEPS.map(([id, name], i) => {
    const st = setupState(id);
    return h("button", { type: "button", role: "tab", class: "setup-step", "data-key": "setup-step-" + id, "data-state": st, "aria-selected": i === at ? "true" : "false", tabindex: i === at ? "0" : "-1",
      onclick: () => setupGo(i) },
      h("span", { class: "n", "aria-hidden": "true" }, st === "ok" ? icon("check", 13) : String(i + 1)), h("span", { class: "name", text: t(name) }));
  }));
  const was = el.querySelector(".setup-body"), keep = was && was.dataset.step === String(at) ? was.scrollTop : 0;   // a redraw of the same step keeps its place (a wide window scrolls the pane)
  const pane = h("div", { class: "setup-body", role: "tabpanel", "aria-labelledby": "setup-title", "data-step": String(at) }, ({ agent: setupAgent, typeset: setupTypeset, look: setupLook, documents: setupDocuments, start: setupStart }[SETUP_STEPS[at][0]])());
  // one main key on the sheet: the step's own (sign in, install, choose files) while it shows one, otherwise Next or Done
  const next = pane.querySelector(".btn.primary") ? "btn" : "btn primary";
  fill(el, h("div", { class: "setup-scrim", onclick: closeSetup }),
    h("section", { class: "setup", role: "dialog", "aria-modal": "true", "aria-labelledby": "setup-title" },
      h("header", { class: "setup-head" },
        h("img", { class: "setup-mark", src: "/brand/icon.svg", alt: "" }),
        h("h2", { id: "setup-title", tabindex: "-1", text: t("Set up Offerowl") }),
        h("button", { class: "btn icon sm setup-close", type: "button", "aria-label": t("Close"), title: t("Close"), onclick: closeSetup }, icon("close"))),
      steps,
      pane,
      h("footer", { class: "setup-foot" },
        at ? h("button", { class: "btn ghost", type: "button", "data-key": "setup-back", onclick: () => setupGo(at - 1) }, icon("back"), t("Back")) : h("span"),
        h("button", { class: next, type: "button", "data-key": "setup-next", onclick: () => { if (last) closeSetup(); else setupGo(at + 1); } },
          last ? t("Done") : t("Next")))));
  pane.scrollTop = keep;                                                            // where the pane was, now that it is laid out
}
