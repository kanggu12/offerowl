// Offerowl's panel, the command bar: a key at the bottom right of every view opens a bar where the person writes to the
// AI agent as they would in Claude Code ("Gamma Cloud's first call is done, write it down", "make a resume for this
// posting: ..."). The agent acts through Offerowl's own tools (POST /api/v1/ask, apps/api/ask.py) and its answer comes
// back here with the tools that ran. Ctrl+K or Cmd+K opens and closes it; Enter sends, Shift+Enter starts a new line.
"use strict";                                                                       // catches undeclared names and silent writes early

const ASK_WORDS = {                                                                // the answers that are the panel's own words, not the agent's
  needs_tool_agent: "The command bar needs Claude Code or Codex: a local model cannot act through Offerowl's tools.",
  ask_timeout: "The agent took more than 15 minutes and was stopped. Nothing it had not finished was kept.",
  ask_no_start: "The agent's command would not start on this PC. The agent's card says what it needs.",
  ask_failed: "The agent stopped without an answer. Try again, or look at the agent's card.",
};

function inline(text) {                                                             // **bold** and `code` inside a line, as elements (never HTML from the answer)
  const out = [];
  for (const part of String(text).split(/(\*\*[^*]+\*\*|`[^`]+`)/)) {
    if (!part) continue;
    if (part.startsWith("**") && part.endsWith("**")) out.push(h("b", { text: part.slice(2, -2) }));
    else if (part.startsWith("`") && part.endsWith("`")) out.push(h("code", { text: part.slice(1, -1) }));
    else out.push(part);
  }
  return out;
}
function answerView(text) {                                                         // an answer in Markdown as the agent writes it: paragraphs, lists, tables
  const blocks = [], lines = String(text).split("\n");
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (/^\s*\|.*\|\s*$/.test(line)) {                                             // a table: its rows until the first line that is not one
      const rows = [];
      while (i < lines.length && /^\s*\|.*\|\s*$/.test(lines[i])) { rows.push(lines[i]); i++; }
      i--;
      const cells = rows.filter((r) => !/^\s*\|[\s:|-]+\|\s*$/.test(r)).map((r) => r.trim().slice(1, -1).split("|").map((c) => c.trim()));
      if (cells.length) blocks.push(h("table", { class: "ask-table" }, h("thead", {}, h("tr", {}, cells[0].map((c) => h("th", {}, inline(c))))),
        h("tbody", {}, cells.slice(1).map((r) => h("tr", {}, r.map((c) => h("td", { class: c.length <= 16 ? "nw" : null }, inline(c))))))));   // a date or a number never broken at its hyphen
    } else if (/^\s*[-*] /.test(line)) {                                             // a list
      const items = [];
      while (i < lines.length && /^\s*[-*] /.test(lines[i])) { items.push(lines[i].replace(/^\s*[-*] /, "")); i++; }
      i--;
      blocks.push(h("ul", {}, items.map((x) => h("li", {}, inline(x)))));
    } else if (line.trim()) blocks.push(h("p", {}, inline(line.replace(/^#+\s*/, ""))));   // a paragraph (a heading reads as one)
  }
  return blocks;
}

function askDoc() {                                                                 // the history, fetched again when an ask starts or ends
  const tk = task("ask");                                                           // the ask now
  const key = "ask|" + [tk.state || "", tk.t || "", tk.run || ""].join(":");
  if (!UI.docs[key]) { for (const k of Object.keys(UI.docs)) if (k.startsWith("ask|") && k !== key && k !== UI.askKey) delete UI.docs[k]; getDoc(key, "/api/v1/ask"); }
  if (UI.docs[key] && !UI.docs[key].error) UI.askKey = key;
  return UI.docs[key] || (UI.askKey && UI.docs[UI.askKey]) || { history: [] };     // the last one while a new one loads
}

async function askSend(box) {                                                       // the words to the agent
  const text = box.value.trim();
  if (!text || task("ask").state === "running") return;                            // nothing to send, or one is still working
  const r = await act("/api/v1/ask", { text });                                     // started, or refused with its reason
  if (r && r.started) { UI.askDraft = ""; box.value = ""; }                         // sent: the box is free again (a refused ask keeps its words)
  else if (r && r.started === false) toast(t("The agent is still working on the last request."));
}

async function askClear() {                                                         // the history emptied, once the person agrees: it cannot come back
  const n = (askDoc().history || []).length;                                        // what goes
  if (!(await askFirst({ title: t("Clear the command bar's history?"), ok: t("Clear"), danger: true,
    text: tn(n, "{n} request and its answer are deleted. What the agent did through Offerowl stays, and undo still takes it back.", "{n} requests and their answers are deleted. What the agent did through Offerowl stays, and undo still takes it back.") }))) return;
  const r = await act("/api/v1/ask/clear", {});                                     // refused while an ask runs
  if (r) { for (const k of Object.keys(UI.docs)) if (k.startsWith("ask|")) delete UI.docs[k]; UI.askKey = null; drawAsk(); toast(t("The command bar's history was cleared.")); }
}

function drawAsk() {                                                                // the key and, when open, the bar
  let host = document.getElementById("askbar");
  if (!host) { host = document.createElement("div"); host.id = "askbar"; document.body.append(host); }
  if (typeof S === "undefined" || !S) return;                                       // the state comes first
  const tk = task("ask"), working = tk.state === "running";
  const lamp = agentLamp(), name = S.agent.backend === "none" ? t("AI agent") : t(AGENT_NAME[S.agent.backend] || S.agent.backend);
  const hist = UI.askOpen ? (askDoc().history || []) : [];                           // asked first, so a history that just arrived draws the bar again
  const last = hist.length ? hist[hist.length - 1] : {};                            // the newest ask: a new answer changes its time, words or outcome
  const key = JSON.stringify([UI.askOpen, working, tk.t, hist.length, last.at, last.text, last.seconds, last.ok, String(last.answer || "").length, LANG, lamp, name]);
  if (host._key === key) return;                                                    // nothing new: the words being typed stay
  host._key = key;
  const keyBtn = h("button", { class: "ask-fab" + (working ? " working" : ""), type: "button", "data-lamp": working ? "busy" : lamp[0], "aria-expanded": UI.askOpen ? "true" : "false", "aria-controls": "askpanel",   // its lamp drawn in its corner (skin.css)
    title: t("Ask the agent (Ctrl+K)"), onclick: () => { UI.askOpen = !UI.askOpen; drawAsk(); if (UI.askOpen) setTimeout(() => { const b = document.getElementById("askbox"); if (b) b.focus(); }, 30); } },
    icon("chat"), h("span", { class: "sr", text: t("Ask the agent") }));           // a conversation's sign (the bar's agent lamp keeps the agent's mark); its name for a screen reader
  if (!UI.askOpen) return fill(host, keyBtn);
  const items = hist.slice(-12);                                                    // the last asks, oldest first
  const log = h("div", { class: "ask-log", role: "log", "aria-live": "polite" },
    items.length ? items.map((it) => h("div", { class: "ask-item" },
      h("p", { class: "ask-me", text: it.text }),
      h("div", { class: "ask-ans" + (it.ok ? "" : " bad") },
        ASK_WORDS[it.answer] || !it.answer ? h("p", { text: t(ASK_WORDS[it.answer] || "No answer came back.") }) : answerView(it.answer),
        (it.tools || []).length ? h("div", { class: "ask-tools" }, [...new Set(it.tools)].map((x) => h("span", { class: "pill on", text: x }))) : null,
        h("small", { text: [it.at, it.backend, it.seconds ? t("{n} s", { n: it.seconds }) : ""].filter(Boolean).join(" · ") }))))
      : h("p", { class: "ask-empty", text: t("Write what you would ask Claude Code: an interview's result to record, a posting to make a resume for, a question about your applications.") }),
    working ? h("div", { class: "ask-item" }, h("p", { class: "ask-me", text: UI.askLast || "" }), h("div", { class: "ask-ans" }, pill("busy", t("Working with Offerowl's tools…")))) : null);
  const box = h("textarea", { id: "askbox", "data-key": "ask-text", rows: 2, placeholder: t("Ask the agent"), value: UI.askDraft || "", "aria-label": t("Ask the agent"),
    oninput: (e) => { UI.askDraft = e.target.value; },
    onkeydown: (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); UI.askLast = e.target.value.trim(); askSend(e.target); } else if (e.key === "Escape") { UI.askOpen = false; drawAsk(); } } });
  const panel = h("section", { id: "askpanel", class: "ask-panel", role: "dialog", "aria-label": t("Ask the agent") },
    h("header", { class: "ask-head" }, icon("agent"), h("b", { text: name }), h("span", { class: "lit " + (working ? "busy" : lamp[0]), "aria-hidden": "true" }),
      h("span", { class: "ask-sub", text: t(lamp[1]) }), h("span", { class: "grow" }),
      hist.length ? h("button", { class: "btn icon small", type: "button", "data-key": "ask-clear", title: t("Clear this history"), "aria-label": t("Clear this history"),
        disabled: working || null, onclick: askClear }, icon("trash")) : null,   // the asks and answers kept in the workspace, emptied
      h("button", { class: "btn icon small", type: "button", "aria-label": t("Close"), onclick: () => { UI.askOpen = false; drawAsk(); } }, icon("close"))),
    log,
    h("div", { class: "ask-input" }, box,
      h("button", { class: "btn primary", type: "button", disabled: working || null, "aria-label": t("Send"), onclick: () => { UI.askLast = box.value.trim(); askSend(box); } }, icon("send"))),
    h("p", { class: "ask-hint", text: t("Enter sends, Shift+Enter a new line. Sent to the agent, which acts only through Offerowl's tools.") }));
  fill(host, panel, keyBtn);
  requestAnimationFrame(() => { log.scrollTop = log.scrollHeight; });             // the newest in view
}

addEventListener("keydown", (e) => {                                               // Ctrl+K or Cmd+K: the bar, from anywhere
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k" && UI.confirm == null) {   // never from behind the panel's question
    e.preventDefault(); UI.askOpen = !UI.askOpen; drawAsk();
    if (UI.askOpen) setTimeout(() => { const b = document.getElementById("askbox"); if (b) b.focus(); }, 30);
  }
});
const renderBeforeAsk = render;                                                     // the page's own drawing, then the bar's
render = function () { renderBeforeAsk(); try { drawAsk(); } catch (_) { /* the bar never stops the page */ } };   // eslint-disable-line no-global-assign
