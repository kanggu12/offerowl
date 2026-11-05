// Offerowl's panel, part 5: the first run. Five steps, none of which asks for a path, a key or a command:
// welcome, the language, the AI agent (found by itself, one click to use it), your files (dropped or picked, or the
// example person), then the first resume on the canvas.
"use strict";                                                                       // catches undeclared names and silent writes early

const OB_STEPS = [["welcome", "Welcome"], ["language", "Language"], ["agent", "AI"], ["files", "Your files"], ["preview", "Your resume"]];  // in order

function obStep() { return (S.onboarding || {}).step || "welcome"; }               // where the first run stands
function obGo(step) { act("/api/v1/onboarding", { step }); }                        // the next step, kept with the workspace
function drawOnboarding(el) {                                                       // the first run's card on the desk
  const step = obStep();                                                            // the open step
  const i = OB_STEPS.findIndex(([k]) => k === step);                                // its position
  const steps = h("ol", { class: "ob-steps", "aria-label": t("Steps") }, OB_STEPS.map(([k, w], n) =>
    h("li", { class: n < i ? "done" : null, "aria-current": n === i ? "step" : null, text: t(w) })));
  const card = h("section", { class: "ob-card paper", role: "dialog", "aria-modal": "true", "aria-labelledby": "ob-title" },
    h("span", { class: "ribbon", "aria-hidden": "true" }), steps, ({ welcome: obWelcome, language: obLanguage, agent: obAgent, files: obFiles, preview: obFiles }[step] || obWelcome)());
  fill(el, card);                                                                   // drawn
}
function obWelcome() {                                                              // the first screen
  return [h("img", { src: document.documentElement.dataset.theme === "dark" ? "/brand/logo-dark.svg" : "/brand/logo-light.svg", alt: "offerowl", style: "height:30px;width:auto;justify-self:start" }),
    h("h1", { id: "ob-title", text: t("Your applications, from the files you already have") }),
    h("p", { class: "lead", text: t("Offerowl reads your old resume, portfolio and notes, keeps the facts you confirm, and makes a resume, a cover letter and an interview kit for each job. Every sentence shows the evidence it came from.") }),
    h("p", { class: "hint", text: t("It runs on this PC. Only what is marked as sent goes to your AI agent.") }),
    h("div", { class: "ob-actions" }, h("button", { class: "btn quiet", onclick: () => act("/api/v1/onboarding", { done: true }), text: t("Skip the tour") }),
      h("button", { class: "btn primary big", "data-ob": "start", onclick: () => obGo("language"), text: t("Start") }))];
}
function obLanguage() {                                                             // the language of the app and the documents
  const pick = (lang) => { setLang(lang); UI.docLang = lang; localStore("offerowl-doclang", lang); act("/api/v1/settings", { lang }); render(); };  // both at once
  return [h("h1", { id: "ob-title", text: t("Which language?") }),
    h("p", { class: "lead", text: t("For this app and for your documents. You can change either later.") }),
    h("div", { class: "ob-choices" },
      h("button", { class: "choice", lang: "ko", "aria-pressed": LANG === "ko" ? "true" : "false", "data-ob": "lang-ko", onclick: () => pick("ko") }, h("b", { text: "한국어" }), h("span", { text: "화면과 문서를 한국어로" })),
      h("button", { class: "choice", lang: "en", "aria-pressed": LANG === "en" ? "true" : "false", "data-ob": "lang-en", onclick: () => pick("en") }, h("b", { text: "English" }), h("span", { text: "The app and the documents in English" }))),
    h("div", { class: "ob-actions" }, h("button", { class: "btn quiet", onclick: () => obGo("welcome"), text: t("Back") }),
      h("button", { class: "btn primary big", "data-ob": "next", onclick: () => obGo("agent"), text: t("Next") }))];
}
function obAgent() {                                                                // the AI agent: found by itself, one click to use it
  const a = S.agent, name = AGENT_NAME[a.backend] || a.backend;                     // the card and its name
  const found = (a.found || []).length > 0 || a.backend === "standin";              // a CLI is on this PC
  let body;                                                                         // what the card says
  if (a.state === "checking") body = [pill("busy", t("Looking for an AI agent on this PC…"))];  // the first look runs
  else if (a.state === "ready") body = [h("div", { class: "card-h" }, h("h3", { text: name }), pill("ok", t("Ready"))),
    h("p", { class: "hint", text: [a.email, a.plan].filter(Boolean).join(" · ") || t("Signed in") })];
  else if (a.state === "signed_out") body = [h("div", { class: "card-h" }, h("h3", { text: name }), pill("warn", t("Not signed in"))),
    h("p", { class: "hint", text: t("It is installed but not signed in. Signing in opens its own page in your browser.") }),
    h("div", {}, h("button", { class: "btn", onclick: () => act("/api/v1/agent/login", {}), text: a.signing_in ? t("Signing in…") : t("Sign in to {agent}", { agent: name }) }))];
  else if (a.state === "off") body = [h("div", { class: "card-h" }, h("h3", { text: t("The AI agent is turned off") }), pill("off", t("Off"))),
    h("p", { class: "hint", text: t("Offerowl still makes your documents from a profile file. Turn the agent on to read other files and write cover letters.") }),
    h("div", {}, h("button", { class: "btn", onclick: () => act("/api/v1/settings", { agent: "on" }), text: t("Turn on the agent") }))];
  else body = [h("div", { class: "card-h" }, h("h3", { text: t("No AI agent found") }), pill("off", t("Off"))),
    h("p", { class: "hint", text: t("Offerowl still makes your documents from a profile file. Reading other files and writing cover letters need an agent such as Claude Code.") }),
    h("a", { href: "https://docs.claude.com/en/docs/claude-code/setup", target: "_blank", rel: "noopener", text: t("How to get Claude Code") })];
  const ready = a.state === "ready";                                                // one click uses it
  return [h("h1", { id: "ob-title", text: t("Your AI agent") }),
    h("p", { class: "lead", text: t("Offerowl uses the AI you are already signed in to. No key to paste.") }),
    h("div", { class: "ob-agent glass" }, body),
    h("p", { class: "hint" }, sentLine(true), " ", t("Only the text of the files you add and the postings you paste go to it, and the panel marks each one.")),
    h("div", { class: "ob-actions" }, h("button", { class: "btn quiet", onclick: () => obGo("language"), text: t("Back") }),
      h("div", { class: "left" },
        !found ? null : h("button", { class: "btn", onclick: () => { act("/api/v1/settings", { agent: "off" }); obGo("files"); }, text: t("Continue without AI") }),  // signed in or not, nobody has to send anything
        ready ? h("button", { class: "btn primary big", "data-ob": "use-agent", onclick: () => { act("/api/v1/settings", { backend: a.backend === "standin" ? "auto" : a.backend }); obGo("files"); }, text: t("Use {agent}", { agent: name }) })
          : h("button", { class: "btn primary big", "data-ob": "no-agent", onclick: () => obGo("files"), text: found ? t("Continue") : t("Continue without AI") })))];
}
function obFiles() {                                                                // your files, read at once, then the first resume
  const reading = task("ingest").state === "running";                               // a reading runs
  const c = S.facts.counts;                                                         // what was found
  const done = !reading && c.found > 0;                                             // facts to show
  return [h("h1", { id: "ob-title", text: done ? tn(c.found, "{n} fact found", "{n} facts found") : t("Add your files") }),
    h("p", { class: "lead", text: done ? t("Keep them all to see your resume now; you can drop or change any of them later, one by one.") :
      t("An old resume, a portfolio, notes or an Offerowl profile.") }),
    done ? null : h("p", { class: "hint" }, sentLine(agentOn()), " ", agentOn() ? t("The text of each file goes to the agent to find facts; a profile file is read without it.") : t("With no agent on, only an Offerowl profile file is read.")),
    done ? null : dropZone(reading),
    S.materials.length ? h("div", { class: "ob-files rows" }, S.materials.map((m) => h("div", { class: "ob-file" }, h("b", { text: m.name }),
      m.state === "reading" ? pill("busy", t("Reading")) : h("span", { class: "hint", text: materialState(m) })))) : null,
    task("ingest").state === "error" ? band(task("ingest").error.code, { retry: () => act("/api/v1/materials/read", { ids: S.materials.map((m) => m.id) }) }) : null,
    h("div", { class: "ob-actions" }, h("button", { class: "btn quiet", onclick: () => obGo("agent"), text: t("Back") }),
      h("div", { class: "left" }, done ? h("button", { class: "btn", onclick: () => finishOnboarding(false), text: t("Review them first") }) : null,
        h("button", { class: "btn primary big", "data-ob": "show-resume", disabled: !done || null, onclick: () => finishOnboarding(true), text: t("Keep all and show my resume") })))];
}
async function finishOnboarding(keepAll) {                                          // the first resume, on the canvas
  if (keepAll && S.facts.counts.to_confirm) await act("/api/v1/facts/keep-all", {});  // one undo takes them back
  await act("/api/v1/onboarding", { step: "preview", done: true });                 // the workspace from now on
  UI.doc = "resume"; UI.mode = "live";                                              // the live resume
  go(keepAll ? "documents" : "profile");                                            // the canvas, or the facts to review
  if (keepAll) toast(t("This is your resume. Click any sentence to see where it came from."));  // the one thing to know
}
