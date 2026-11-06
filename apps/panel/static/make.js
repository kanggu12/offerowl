// Offerowl's panel, part 5: making. The person drops files or folders anywhere on the page, or pastes their paths, and
// may give a posting (a link or its text). The run (apps/api/autopilot.py) reads them, keeps the facts whose quotes are
// found, writes, translates, typesets and puts the PDFs on the Desktop, with nothing to click in between. A posting
// given later is tailored from the facts already kept. The view is the work itself, in three columns read from left to
// right: your files go in, the owl (the AI agent) works on them, your documents come out.
"use strict";                                                                       // catches undeclared names and silent writes early

const READABLE = /\.(pdf|docx|pptx|txt|md|json|csv|ya?ml|png|jpe?g|tiff?|bmp|webp)$/i;   // what the readers take: the server's own list
const SKIP_DIRS = new Set(["node_modules", "__pycache__", "venv", "site-packages", "dist", "build", "target", "out", "tmp", "temp", "cache", "caches"]);  // folders that hold no career
const MAX_FILES = 80;                                                               // files one run reads, as the server caps it
const MAX_BYTES = 60 * 1024 * 1024;                                                 // one file's bytes, as an upload is capped
const PATHLIKE = /^\s*("?)(?:[A-Za-z]:[\\/]|\\\\|\/|~\/)[^\n]*\1\s*$/;              // a line that is a path: C:\..., \\wsl..., /..., ~/...

function wanted(f) {                                                                // a file worth sending: a kind the readers know, not hidden, not in a code folder
  const path = (f.webkitRelativePath || f._path || f.name || "").split("/");        // its folders, when it came with a folder
  if (path.some((p, i) => p.startsWith(".") || (i < path.length - 1 && SKIP_DIRS.has(p.toLowerCase())))) return false;  // hidden, or under node_modules and the like
  if (f.name.startsWith("~$")) return false;                                        // an Office lock file
  return READABLE.test(f.name) && f.size > 0 && f.size <= MAX_BYTES;                // readable and of a size an upload takes
}
async function droppedFiles(dt) {                                                   // the files of a drop, with every file inside a dropped folder
  const entries = [...(dt.items || [])].map((i) => (i.webkitGetAsEntry ? i.webkitGetAsEntry() : null)).filter(Boolean);  // files and folders
  if (!entries.length) return [...dt.files];                                        // a browser without folders: the files as they are
  const out = [];                                                                   // what is found
  const walk = async (e, path, depth) => {                                          // one entry, and what is under it
    if (out.length >= MAX_FILES * 2 || depth > 12) return;                          // enough, or a folder too deep to be a career's
    if (e.isFile) { const f = await new Promise((ok) => e.file(ok, () => ok(null))); if (f) { f._path = path + f.name; out.push(f); } return; }  // a file, with its folders
    if (!e.isDirectory || e.name.startsWith(".") || SKIP_DIRS.has(e.name.toLowerCase())) return;   // hidden and code folders are skipped
    const reader = e.createReader();                                                // the folder's list comes in batches
    for (;;) {                                                                      // until a batch is empty
      const batch = await new Promise((ok) => reader.readEntries(ok, () => ok([])));  // the next batch
      if (!batch.length) break;                                                     // the folder is read
      for (const x of batch) await walk(x, path + e.name + "/", depth + 1);         // each, in turn
    }
  };
  for (const e of entries) await walk(e, "", 0);                                    // each dropped thing
  return out;                                                                       // filtered by makeFrom
}
async function sendFiles(files) {                                                   // the files into the workspace, one request each; their ids
  const ids = [];                                                                   // the new materials
  UI.sending = { done: 0, total: files.length }; render();                          // the sheet says how far
  for (const f of files) {                                                          // in order
    try {
      const r = await fetch("/api/v1/materials", { method: "POST", body: f,         // the raw file and its own name
        headers: { "Content-Type": "application/octet-stream", "X-File-Name": enc(f.name) } });
      const j = await r.json().catch(() => ({}));                                   // a refused upload may not answer with JSON
      if (r.ok && j.material) ids.push(j.material.id);                              // kept
    } catch (_) { /* the server stopped: the band says so */ }
    UI.sending.done++; $("canvas")._key = null; render();                           // one more
  }
  UI.sending = null;                                                                // done
  return ids;                                                                       // for the run
}
function postingParts(text) {                                                       // a posting as the person gave it: a link, or its words
  const s = String(text || "").trim();                                              // without stray space
  return /^https?:\/\/\S+$/.test(s) ? { url: s, posting: "" } : { url: "", posting: s };  // one line that is a link is a link
}
async function makeFrom({ files = [], paths = [], posting } = {}) {                 // one run from what the person gave
  if (UI.sending) { toast(t("Wait until the files are sent.")); return; }           // one send at a time
  const take = files.filter(wanted).slice(0, MAX_FILES);                            // the files worth reading
  const left = files.length - take.length;                                          // the ones skipped
  const given = posting === undefined ? (UI.typed["mk-posting"] || "") : posting;   // a posting typed in its box goes with the files
  if (!take.length && !paths.length && !given.trim()) {                             // nothing to read
    toast(files.length ? t("None of these files can be read. Use PDF, Word, PowerPoint, pictures or text.") : t("Drop files or folders, or paste their paths."));
    return;
  }
  if (UI.view !== "make") go("make");                                               // the run is followed here
  const ids = take.length ? await sendFiles(take) : [];                             // sent first
  const r = await act("/api/v1/autopilot", { ids, paths, ...postingParts(given), theme: UI.theme, max_pages: UI.maxPages });  // then the run, in the colour and length picked on the canvas
  if (!r) return;                                                                   // refused: the toast said why
  const typing = document.activeElement;                                            // a box still holding what was sent
  if (typing && typing.dataset && /^mk-/.test(typing.dataset.key || "")) typing.blur();   // or its words would come back with the redraw
  forget("mk-");                                                                    // the boxes are empty again
  UI.lastStart = { files: r.files, skipped: left + (r.skipped || []).length };      // what the sheet says about this start
  toast(r.queued ? t("It starts when the run in progress ends.") : t("Started. About {m} min, nothing to click until it ends.", { m: r.estimate.minutes }));
  $("canvas")._key = null; render();                                                // the boxes empty on screen
}
function problemWords(code) {                                                       // one step's reason in words (an error code, or a count)
  if (!code || /^\d+$/.test(code)) return "";                                      // nothing to say
  if (["no_files", "agent_unavailable", "no_roles"].includes(code)) return runError(code).short;   // the run's own reasons
  const info = errorInfo(code);                                                     // the panel's reasons (name_missing, renderer_missing ...)
  return info === errorInfo("unexpected") && code !== "unexpected" ? t("Did not work") : info.msg;   // a known one in words, else plainly
}
function runError(code) {                                                           // why a run stopped, in words, and the one fix
  const E = {
    no_files: { short: t("No file to read"), msg: t("None of these files can be read. Use PDF, Word, PowerPoint, pictures or text.") },
    agent_unavailable: { short: t("No AI agent"), msg: t("The AI agent is off, so the files could not be read."), fix: t("Turn on the agent"), go: () => act("/api/v1/settings", { agent: "on" }) },
    no_roles: { short: t("No job found"), msg: t("No job you held was found in these files. Add an old resume or notes about your work.") },
  };
  return E[code] || { short: t("Stopped"), msg: errorInfo("unexpected").msg };       // anything else: the general words
}

// ---------------------------------------------------------------- the view: files in, the owl at work, documents out

const RUN_STEPS = { collect: "Gather", read: "Read", keep: "Keep facts", contact: "Name and contact", analyze: "Read the posting", write: "Write", english: "English edition",  // a run's steps, in the person's words
  figures: "Figures", typeset: "PDFs", interview: "Interview scripts", export: "To the Desktop" };
function viewMake(host) {                                                           // the three columns
  const r = task("autopilot"), runs = (S.runs || []).filter((x) => x.state === "done");  // the run, the ones that finished
  fill(host, h("div", { class: "flow" },
    h("div", { class: "flow-col" }, colHead(1, t("Your files"), t("It starts the moment they land")), inCard(r.state === "running"), materialsCard()),
    h("div", { class: "flow-col" }, colHead(2, t("The owl at work"), t("Your AI agent reads and writes")), agentPanel(), runPanel(r)),
    h("div", { class: "flow-col" }, colHead(3, t("Your documents"), t("PDFs on your Desktop")), runs.length ? resultCard(runs[0]) : emptyOut(), runs.length > 1 ? olderRuns(runs.slice(1, 5)) : null)));
}
function colHead(n, title, sub) {                                                   // a column's number, name and one line
  return h("div", { class: "colhead" }, h("span", { class: "colno", "aria-hidden": "true", text: String(n) }), h("div", {}, h("h2", { text: title }), h("p", { text: sub })));
}
function inCard(running) {                                                          // the place to put things in
  const sending = UI.sending;                                                       // files on their way to the server
  const zone = h("div", { class: "drop", role: "group", "aria-label": t("Add files or folders") },
    icon("upload", 30), h("strong", { text: sending ? t("Sending {done} of {total} files…", sending) : t("Drop files or folders here") }),
    h("span", { class: "hint", text: t("Old resumes, portfolios, notes about your work, pictures of pages") }),
    h("div", { class: "drop-keys" },
      h("button", { class: "btn primary", disabled: !!sending || null, onclick: () => $("filepick").click() }, icon("file"), t("Choose files")),
      h("button", { class: "btn", disabled: !!sending || null, onclick: () => $("folderpick").click() }, icon("folder"), t("Choose a folder"))));
  zone.addEventListener("dragover", (e) => { e.preventDefault(); zone.classList.add("over"); });   // a file held over it
  zone.addEventListener("dragleave", () => zone.classList.remove("over"));          // moved away
  zone.addEventListener("drop", async (e) => { e.preventDefault(); zone.classList.remove("over"); makeFrom({ files: await droppedFiles(e.dataTransfer) }); });  // dropped
  const sendPaths = () => {                                                         // the paths in the box, one a line
    const lines = String(UI.typed["mk-paths"] || "").split(/\r?\n/).map((x) => x.trim()).filter(Boolean);
    if (lines.length) makeFrom({ paths: lines });                                    // a run from them
  };
  const paths = field("mk-paths", t("Or paste the path of a folder or a file"), sendPaths, (text) => {  // a pasted path starts at once
    const lines = text.split(/\r?\n/).map((x) => x.trim()).filter(Boolean);         // the pasted lines
    if (lines.length && lines.every((x) => PATHLIKE.test(x))) { UI.typed["mk-paths"] = lines.join("\n"); sendPaths(); return true; }  // every line is a path
    return false;                                                                   // words: typed into the box as usual
  });
  const career = S.facts.counts.kept > 0;                                           // a career is kept: a posting alone can be tailored
  const sendPosting = () => { const p = String(UI.typed["mk-posting"] || "").trim(); if (!p) return; if (career) makeFrom({ posting: p }); else toast(t("Kept. It goes with the files you drop next.")); };
  const posting = field("mk-posting", t("A posting to apply to: its link or its text (optional)"), sendPosting, (text) => {   // a pasted link starts at once
    if (career && /^https?:\/\/\S+$/.test(text.trim())) { UI.typed["mk-posting"] = text.trim(); sendPosting(); return true; }
    return false;                                                                   // text: the person sends it when it is all there
  }, true);
  return h("section", { class: "card make-in", "aria-label": t("Add files or folders") }, zone,
    h("label", { class: "mk-label", text: t("Path") }), paths,
    h("label", { class: "mk-label", text: t("Posting") }), posting,
    h("p", { class: "hint", style: "margin-top:6px", text: career ? t("With a posting: the resume tailored to it, a cover letter and interview scripts.") : t("Optional. It goes with the files you drop.") }),
    h("div", { class: "sentrow" }, sentLine(true), h("span", { class: "hint", text: t("The text of your files and the posting go to your AI agent.") })),
    h("button", { class: "btn sm ghost", style: "justify-self:start", disabled: running || null, onclick: seeExample }, icon("person"), t("See an example person")));
}
async function seeExample() {                                                       // the fictional person, read and kept, then their resume
  if (!(await act("/api/v1/example", { lang: LANG }))) return;                      // read as a profile file: no agent
  for (let i = 0; i < 120; i++) {                                                   // a profile reads in a moment
    try { S = await api("/api/v1/state"); } catch (_) { return; }                   // the state now
    if (task("ingest").state !== "running") break;                                  // read
    await new Promise((ok) => setTimeout(ok, 250));                                 // a quarter of a second
  }
  if (S.facts.counts.to_confirm) await act("/api/v1/facts/keep-all", {});           // every fact kept: one undo takes them back
  UI.doc = "resume"; UI.mode = "live"; go("documents");                             // its resume on the canvas
}
function field(key, placeholder, send, onPaste, tall) {                             // a text box with its start key
  const box = h("textarea", { "data-key": key, rows: tall ? 3 : 1, placeholder, "aria-label": placeholder,
    onkeydown: (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); } },   // Enter sends, Shift+Enter is a new line
    onpaste: (e) => { const text = (e.clipboardData || window.clipboardData).getData("text"); if (onPaste && onPaste(text)) e.preventDefault(); } });  // some pastes start at once
  box.value = UI.typed[key] || "";                                                  // the words survive a redraw
  box.addEventListener("input", () => { UI.typed[key] = box.value; });              // kept as they are typed
  return h("div", { class: "sendbox" + (tall ? " tall" : "") }, box, h("button", { class: "btn icon", type: "button", "aria-label": t("Start"), title: t("Start"), onclick: send }, icon("send")));
}
function materialsCard() {                                                          // the files already in, with what each gave
  const mats = (S.materials || []).filter((m) => !m.removed);                       // the files kept
  const c = S.facts.counts;                                                         // the facts
  return h("section", { class: "card", "aria-label": t("Files read") },
    h("h2", {}, icon("file"), t("Files read"), h("span", { class: "n", text: String(mats.length) })),
    mats.length ? h("ul", { class: "matlist" }, mats.slice(0, 8).map((m) => h("li", {}, h("span", { class: "nm", text: m.name, title: m.name }),
      m.state === "reading" ? pill("busy", t("Reading")) : h("span", { class: "chip" + (m.state === "done" ? " ok" : ""), text: materialState(m) }))),
      mats.length > 8 ? h("li", { class: "more" }, h("button", { class: "btn sm ghost", onclick: () => go("profile"), text: t("{n} more in your profile", { n: mats.length - 8 }) })) : null)
      : h("p", { class: "usage-none", text: t("Nothing read yet.") }),
    c.kept ? h("p", { class: "usage-sub" }, h("span", { text: t("{n} facts kept, each with the words of its file", { n: c.kept }) }), h("button", { class: "btn sm", onclick: () => go("profile"), text: t("Profile") })) : null);
}
function runPanel(r) {                                                              // the run as it goes: its steps, its clock, its stop
  const steps = r.steps || [];                                                      // its steps
  const running = r.state === "running";                                            // in progress
  const done = steps.filter((s) => s.state === "done").length;                      // finished steps
  const err = r.state === "error" ? runError((r.error || {}).code) : null;          // why it stopped
  const lamp = running ? ["busy", t("Working")] : err ? ["bad", t("Stopped")] : steps.length ? ["ok", t("Done")] : ["off", t("Waiting")];
  const stop = running ? h("button", { class: "btn sm", onclick: () => act("/api/v1/autopilot/stop", {}, t("It stops after the step in progress.")) }, icon("stop"), t("Stop")) : null;
  const word = { running: t("Working"), done: t("Done"), failed: t("Did not work"), skipped: t("Skipped"), waiting: t("Waiting") };   // a step's state
  const detail = (s) => (s.state === "done" && /^\d+$/.test(s.detail || "") ? s.detail : s.state === "failed" && s.detail ? problemWords(s.detail) || runError(s.detail).short : "");  // its number or reason
  const lampOf = { running: "busy", done: "ok", failed: "bad", skipped: "skip", waiting: "" };   // its lamp
  const pct = steps.length ? Math.round((100 * done) / steps.length) : 0;           // how far
  const head = h("div", { class: "src-top" }, h("span", { class: "src-name" }, icon("make"), h("span", { text: t("Automatic run") })), pill(lamp[0], lamp[1]), stop);
  if (!steps.length && !err) return h("section", { class: "card conn", "aria-label": t("Automatic run") }, h("div", { class: "src", "data-state": lamp[0] }, head,
    h("p", { class: "usage-none", style: "margin-top:8px", text: t("Drop files and the run shows here, step by step.") })));
  const secs = running ? Date.now() / 1000 - (r.started || r.t || Date.now() / 1000) : (r.result || {}).seconds || 0;   // its time
  return h("section", { class: "card conn", "aria-label": t("Automatic run") }, h("div", { class: "src", "data-state": lamp[0] }, head,
    err ? h("div", { class: "band", role: "alert", style: "margin-top:8px" }, h("p", { text: err.msg }), err.fix ? h("button", { class: "btn small", onclick: err.go, text: err.fix }) : null) : null,
    h("div", { class: "meter", role: "progressbar", "aria-valuemin": "0", "aria-valuemax": "100", "aria-valuenow": String(pct), "aria-label": t("Steps") }, h("i", { style: `width:${pct}%` })),
    h("ol", { class: "stepper" }, steps.map((s) => h("li", { class: "lit " + (lampOf[s.state] || ""), "aria-current": s.state === "running" ? "step" : null },
      h("b", { text: t(RUN_STEPS[s.id] || s.id) }), h("span", { text: [word[s.state] || "", detail(s)].filter(Boolean).join(" · ") })))),
    h("div", { class: "usage" }, h("div", { class: "usage-top" },
      h("span", { class: "stat" }, h("b", { text: clock(secs) }), h("span", { class: "k", text: t("Time") })),
      h("span", { class: "stat" }, h("b", { text: `${done} / ${steps.length}` }), h("span", { class: "k", text: t("Steps") })),
      h("span", { class: "stat" }, h("b", { text: String(((r.result || {}).files || []).length) }), h("span", { class: "k", text: t("On the Desktop") }))),
      h("p", { class: "usage-sub" }, h("span", { text: running ? t("Nothing to click until it ends") : t("Ended") })))));
}
function docTiles(run) {                                                            // a tile per document the run made, with its first page
  const general = run.job === "-general";                                           // no posting
  const j = general ? S.general : (S.jobs || []).find((x) => x.id === run.job);     // the edition it made
  const tiles = [];                                                                 // [href, picture, what, language]
  for (const lang of ["ko", "en"]) {                                                // both editions
    const b = j && j.builds && j.builds[lang];                                      // its record
    if (!b) continue;                                                               // not made
    const p = b.previews || {}, base = `/api/v1/jobs/${enc(run.job)}/files/${lang}/`, v = `?v=${enc(b.at || "")}`;   // its files, and a stamp so a new run's pictures show
    const L = lang === "ko" ? t("Korean") : t("English");                           // the language's name
    if (p.r) tiles.push([base + "resume.pdf", base + "preview/r-1.png" + v, t("Resume"), L]);
    if (p.d) tiles.push([base + "deck.pdf", base + "preview/d-1.png" + v, t("Portfolio"), L]);
    if (p.c) tiles.push([base + "cover.pdf", base + "preview/c-1.png" + v, t("Cover letter"), L]);
  }
  return tiles;                                                                     // in order: Korean first
}
function resultCard(run) {                                                          // the last run: its documents and where the copies are
  const general = run.job === "-general";                                           // no posting
  const j = general ? S.general : (S.jobs || []).find((x) => x.id === run.job);     // the edition it made
  const name = general ? t("General edition") : j ? [j.company, j.role].filter(Boolean).join(" · ") || j.id : run.job;  // its name
  const at = new Date((run.at || 0) * 1000);                                        // when it ended
  const tiles = docTiles(run);                                                      // the PDFs
  const files = run.files || [];                                                    // the copies on the Desktop
  const probs = (run.problems || []).filter((p) => p.step !== "export");            // what went wrong, the copying aside (it follows the PDFs)
  const needs = [...new Set(probs.map((p) => p.why).filter((w) => w === "name_missing" || w === "email_missing"))];   // fields a PDF cannot do without
  const det = S.details || {};                                                      // what "Your details" holds now
  const fix = needs.length && run === (S.runs || []).filter((x) => x.state === "done")[0] ? h("form", { class: "fixform", onsubmit: async (e) => {   // the missing fields, then the PDFs again
    e.preventDefault();
    const fields = {}; for (const k of needs) fields[k.replace("_missing", "")] = String(UI.typed["mk-fix-" + k] || "").trim();
    if (Object.values(fields).some((v) => !v)) { toast(t("Fill in both.")); return; }
    await act("/api/v1/details", { fields }); forget("mk-fix-");
    await act("/api/v1/autopilot", { again: run.job, theme: UI.theme, max_pages: UI.maxPages }, t("Making the PDFs again."));
  } },
    h("p", { class: "hint", style: "grid-column:1/-1", text: t("The files do not write these. Fill them in and the PDFs are made again.") }),
    needs.includes("name_missing") ? h("label", { class: "field" }, h("span", { text: t("Your name") }), h("input", { "data-key": "mk-fix-name_missing", value: det.name || "", autocomplete: "name",
      oninput: (e) => { UI.typed["mk-fix-name_missing"] = e.target.value; } })) : null,
    needs.includes("email_missing") ? h("label", { class: "field" }, h("span", { text: t("Email") }), h("input", { "data-key": "mk-fix-email_missing", type: "email", value: det.email || "", autocomplete: "email",
      oninput: (e) => { UI.typed["mk-fix-email_missing"] = e.target.value; } })) : null,
    h("button", { class: "btn primary", type: "submit" }, icon("refresh"), t("Make the PDFs again"))) : null;
  const ivDone = !general && (run.problems || []).every((p) => p.step !== "interview");   // the scripts were written
  return h("section", { class: "card", "aria-label": t("Your documents") },
    h("h2", {}, icon("check"), t("Made"), h("span", { class: "n", text: at.toLocaleString(LANG === "ko" ? "ko-KR" : "en-US", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) })),
    h("p", { class: "jobline", text: name, title: name }),                          // which edition: a job's name, or the general one
    fix,
    tiles.length ? h("div", { class: "tiles" }, tiles.map(([href, pic, what, L]) => h("a", { class: "tile", href, target: "_blank", rel: "noopener", title: `${what} (${L})` },
      h("span", { class: "thumb" }, h("img", { src: pic, alt: "", loading: "lazy" })), h("b", { text: what }), h("span", { class: "sub", text: L }))),
      ivDone ? h("button", { class: "tile tile-iv", onclick: () => { act("/api/v1/jobs/select", { job: run.job }); go("interview"); } },
        h("span", { class: "thumb" }, icon("chat", 34)), h("b", { text: t("Interview scripts") }), h("span", { class: "sub", text: t("Search and practice") })) : null)
      : h("p", { class: "usage-none", text: t("No PDF was made.") }),
    probs.length && !needs.length ? h("ul", { class: "problist" }, probs.map((p) => h("li", { class: "lit bad", text: [t(RUN_STEPS[p.step] || p.step), p.lang ? (p.lang === "ko" ? t("Korean") : t("English")) : "", problemWords(p.why)].filter(Boolean).join(" · ") }))) : null,
    h("div", { class: "usage-sub" }, h("span", { text: files.length ? t("{n} files on your Desktop", { n: files.length }) : t("Nothing was copied.") }),
      files.length ? h("button", { class: "btn sm", onclick: openDesktop }, icon("folder"), t("Open the Desktop folder")) : null),
    h("div", { class: "nextkeys" }, h("button", { class: "btn", onclick: () => { if (!general) act("/api/v1/jobs/select", { job: run.job }); go("documents"); } }, icon("file"), t("Read and change the documents"))));
}
function emptyOut() {                                                               // before the first run: what will come out
  return h("section", { class: "card", "aria-label": t("Your documents") },
    h("h2", {}, icon("file"), t("Nothing made yet")),
    h("div", { class: "tiles ghost" }, [["file", "Resume"], ["desktop", "Portfolio"], ["send", "Cover letter"], ["chat", "Interview scripts"]].map(([ic, w]) =>
      h("div", { class: "tile" }, h("span", { class: "thumb" }, icon(ic, 28)), h("b", { text: t(w) })))),
    h("p", { class: "usage-none", text: t("A resume and a portfolio in Korean and English; with a posting, a cover letter and interview scripts too.") }));
}
function olderRuns(runs) {                                                          // the runs before, one line each
  return h("section", { class: "card", "aria-label": t("Earlier runs") },
    h("h2", {}, icon("refresh"), t("Earlier runs")),
    h("ul", { class: "matlist" }, runs.map((x) => {
      const j = x.job === "-general" ? null : (S.jobs || []).find((y) => y.id === x.job);   // its job
      return h("li", {}, h("span", { class: "nm", text: x.job === "-general" ? t("General edition") : j ? [j.company, j.role].filter(Boolean).join(" · ") : x.job }),
        h("span", { class: "chip", text: t("{n} files", { n: (x.files || []).length }) }));
    })));
}
