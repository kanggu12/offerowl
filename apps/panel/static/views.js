// Offerowl's panel, part 3: the views of the navigation besides the documents: the profile (your details, your files
// and the facts read from them) and the applications. An application is one job with everything it asks for, in tabs:
// its fit line by line, its documents, the form's questions, the interview (the question board and the scripts) and its
// progress (its stage, the next step and reminders on this PC). Every application at once is a list, a board by stage
// or a timeline.
"use strict";                                                                       // catches undeclared names and silent writes early

// ---------------------------------------------------------------- the profile

// typing saves on a pause; the fields typed in meanwhile go together (one pause, every field), or a quick second field would drop the first
let pendingDetails = {};
const sendDetails = debounce(() => { const fields = pendingDetails; pendingDetails = {}; act("/api/v1/details", { fields }); }, 700);
function saveDetails(fields) { Object.assign(pendingDetails, fields); sendDetails(); }
// the facts' rows: the state carries only their counts and a stamp (rev), so the poll stays small; the rows are read from
// /api/v1/facts when the stamp changes, and the ones read before are drawn until they arrive
let factCache = { rev: null, rows: [], asked: null };                               // the rows read, their stamp, and the stamp asked for
function factRows() {
  const want = S.facts.rev;                                                         // the rows the state stands for now
  if (factCache.rev !== want && factCache.asked !== want) {                         // not read yet, and not on its way
    factCache.asked = want;                                                         // one request per stamp
    fetch("/api/v1/facts", { cache: "no-store" }).then((r) => r.ok ? r.json() : Promise.reject(r.status))
      .then((j) => { if (factCache.asked === want) { factCache = { rev: want, rows: j.rows || [], asked: null }; UI.docsVer++; render(); } })   // docsVer: the canvas draws again with them
      .catch(() => { if (factCache.asked === want) factCache.asked = null; });     // failed: the next draw asks again
  }
  return factCache.rows;                                                            // the rows read last (none before the first answer)
}
const trashHere = () => ((S.removed || {}).sources || 0) + ((S.removed || {}).photo || 0);   // the profile's files and photo in the Trash
const trashWordsHere = () => { const r = S.removed || {};                          // "휴지통: 내 파일 2개, 사진 3장"
  return t("In the trash: {what}", { what: [r.sources ? tn(r.sources, "{n} file", "{n} files") : "", r.photo ? tn(r.photo, "{n} photo", "{n} photos") : ""].filter(Boolean).join(", ") }); };
function viewProfile(host) {                                                        // your details, your files, the facts
  const c = S.facts.counts, d = S.details || {};                                    // the totals and the person's own fields
  if (!UI.filter) UI.filter = c.to_confirm ? "todo" : "kept";                       // nothing to confirm: the facts kept, not an empty list
  const reading = task("ingest").state === "running";                               // a reading runs now
  const rows = factRows().filter((r) => UI.filter === "all" || (UI.filter === "todo" ? !r.status : UI.filter === "kept" ? r.status === "accepted" : r.status === "rejected"));
  fill(host,
    h("div", { class: "viewhead" }, h("h1", { text: t("Profile") })),               // the counts are said once, by the facts' tabs (a line under the title said them again)
    h("div", { class: "split" }, h("div", { class: "split-side" },                    // details and files beside the facts on a wide screen
    detailsSheet(d),
    h("section", { class: "glass viewsheet", "aria-label": t("Your files") },
      h("div", { class: "card-h" }, h("h3", { text: t("Your files") }), sentLine(agentOn(), agentOn() ? t("The text of each file goes to the agent to find facts; a profile file is read without it.") : t("With no agent on, only an Offerowl profile file is read."))),
      dropZone(reading, !c.to_confirm && !UI.factAdd && !UI.factEdit),   // its key is the main one when nothing else waits
      S.materials.length ? h("div", { class: "rows" }, S.materials.map((m) => h("div", { class: "ob-file" },
        h("span", {}, h("b", { text: m.name }), " ", h("span", { class: "hint", text: materialState(m) })),
        h("button", { class: "btn small quiet danger", "data-key": "mat-remove-" + m.id, onclick: () => removeAct("/api/v1/materials/remove", { id: m.id }, t("Removed {name}.", { name: m.name })), text: t("Remove") })))) : null,   // its facts go with it; the note's Undo, or the Trash, brings both back
      trashLine(trashHere(), trashWordsHere()),   // what was removed here, a key away: files and photos counted apart (three photos read as "five of your files")
      task("ingest").state === "error" ? band(task("ingest").error.code, { retry: () => act("/api/v1/materials/read", { ids: S.materials.map((m) => m.id) }) }) : null)),
    factsSheet(rows, c)));
}
const isMail = (v) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(v || "").trim());   // an address as the server reads one (profile/actions.py EMAIL): words, an @, a dot after it
function closeDetails() {                                                           // Done, or Esc from the fields or from the page: every word was kept as it was typed
  UI.editDetails = false; render();                                                 // read as they print again; an email that is no address waits for the next Edit, marked
  const k = document.querySelector('[data-key="details-edit"]'); if (k) k.focus({ preventScroll: true });   // the keyboard back on Edit
}
// your details, read as they will print, so nothing waits to be typed; the fields open only on Edit. What is kept with marks
// (==highlight==) is shown drawn, never as typed marks, and the editor shows how it reads
function detailsSheet(d) {
  const any = ["name", "email", "name_en", "phone", "location", "links", "headline", "intro"].some((k) => String(d[k] || "").trim());   // anything to read yet
  const editing = UI.editDetails || !any;                                           // nothing yet: the fields at once
  const head = h("div", { class: "card-h" }, h("h3", { text: t("Your details") }), sentLine(false), h("span", { class: "grow" }),
    any ? h("button", { class: "btn sm", type: "button", "data-key": "details-edit", "aria-pressed": editing ? "true" : "false", onclick: () => { UI.editDetails = !editing; render(); } },
      icon(editing ? "check" : "edit"), editing ? t("Done") : t("Edit")) : null);   // Edit opens the fields, Done closes them (each word is saved as it is typed)
  // where each field came from (a file a run read, or the person's typing), numbered as the documents number their evidence;
  // the file's words on hover
  const src = (d._src && typeof d._src === "object") ? d._src : {};                // field -> its source
  const keyOf = (w) => w.typed ? "\u0000typed" : String(w.file || "");             // a file, or the person's own typing
  const files = [];                                                                 // the sources, in the order the fields show them
  for (const k of ["name", "name_en", "email", "phone", "location", "links", "headline", "intro"]) {   // the order they are read in
    const w = src[k];
    if (w && String(d[k] || "").trim() && !files.some((f) => f.key === keyOf(w))) files.push({ key: keyOf(w), file: w.file, typed: !!w.typed });
  }
  const many = files.length > 1;                                                    // one source says nothing new after every field: the line under them names it
  const cite = (k) => {                                                             // the number after a field's value
    const w = src[k];
    if (!w || !many) return null;                                                   // no record (filled before sources were kept), or one source only
    return h("sup", { class: "dcite", title: w.typed ? t("Typed by you") : (w.quote ? `${w.file}: ${unmarked(w.quote)}` : w.file) },
      String(files.findIndex((f) => f.key === keyOf(w)) + 1));
  };
  if (!editing) {
    const name = h("div", { class: "dr-name" }, h("b", {}, d.name || "", cite("name")), d.name_en ? h("span", {}, d.name_en, cite("name_en")) : null);   // the name, and its English beside it
    const contact = h("div", { class: "dr-contact" }, d.email ? h("span", {}, icon("mail", 15), d.email, cite("email")) : null, d.phone ? h("span", {}, icon("phone", 15), d.phone, cite("phone")) : null,
      d.location ? h("span", {}, icon("map", 15), d.location, cite("location")) : null,   // where the person lives or works
      ...String(d.links || "").split("\n").map((x) => x.trim()).filter(Boolean).slice(0, 4).map((x, i) => h("span", {}, icon("link", 15), x, i ? null : cite("links"))));   // each link as typed, the header's four at most
    const headline = d.headline ? h("p", { class: "dr-headline" }, marks(d.headline, markCls()), cite("headline")) : null;   // the headline, its highlights drawn
    const intro = d.intro ? h("p", { class: "dr-intro" }, marks(d.intro, markCls()), cite("intro")) : null;   // the introduction, its highlights drawn
    return h("section", { class: "paper viewsheet", "aria-label": t("Your details") }, head,
      h("div", { class: "details-wrap" }, photoCell(),                              // the photo beside them, as the resume's header puts it
        h("div", { class: "details-read" }, name, contact, headline, intro,
          files.length ? h("div", { class: "dr-src", "aria-label": t("Where these came from") }, files.map((f, i) => h("span", {},   // the numbers' sources, one line
            many ? h("span", { class: "evn", text: String(i + 1) }) : null, f.typed ? [icon("edit", 12), t("Typed by you")] : [icon("file", 12), f.file]))) : null)));
  }
  const badMail = (v) => !!String(v || "").trim() && !isMail(v);                    // words that are no address: marked, and never sent (typing passes "name@" on its way)
  const field = (key, label, opt = {}) => {                                         // a one-line field
    const value = key === "email" && UI.typed["d-email"] !== undefined ? UI.typed["d-email"] : d[key];   // an email that is no address waits in the page, the saved one stays saved
    const bad = key === "email" ? h("span", { class: "field-bad", id: "d-email-bad", hidden: !badMail(value) || null, text: t("Not an email address") }) : null;   // the email's state in words, under it
    const mark = (box, on) => { if (on) box.setAttribute("aria-invalid", "true"); else box.removeAttribute("aria-invalid"); bad.hidden = !on; };   // the rim and the words together
    return h("label", { class: "field" }, h("span", { text: t(label) }),
      h("input", { "data-key": "d-" + key, type: opt.type || "text", inputmode: opt.mode || null, value: value || "", autocomplete: opt.auto || "off", "aria-invalid": bad && badMail(value) ? "true" : null, "aria-describedby": bad ? "d-email-bad" : null,
        oninput: (e) => { const v = e.target.value;                                 // saved as typed, the email only once it reads as an address or is emptied
          if (bad && badMail(v)) { UI.typed["d-email"] = v; delete pendingDetails.email; return; }   // kept here through a redraw, and an address typed a moment before is not sent in its place
          if (bad) { delete UI.typed["d-email"]; mark(e.target, false); }           // an address again: the mark goes
          saveDetails({ [key]: v }); },
        onchange: (e) => { if (bad) mark(e.target, badMail(e.target.value)); } }), bad);   // the mark comes when the person leaves the field with words that are none
  };
  const lines = (key, label) => h("label", { class: "field wide" }, h("span", { text: t(label) }),   // a few lines of plain words, saved as typed
    h("textarea", { "data-key": "d-" + key, rows: 3, class: "short", oninput: (e) => saveDetails({ [key]: e.target.value }) }, d[key] || ""));
  const choose = (key, label, list) => h("label", { class: "field" }, h("span", { text: t(label) }),   // one of a few, or none said
    h("select", { "data-key": "d-" + key, onchange: (e) => saveDetails({ [key]: e.target.value }) },
      [["", "Not said"], ...list].map(([v, w]) => h("option", { value: v, selected: (d[key] || "") === v || null, text: t(w) }))));
  const langs = (S.settings && S.settings.langs) || ["ko", "en"];                  // the editions made (settings langs, both when none was picked)
  const nameEn = !!String(d.name_en || "").trim() || (langs.includes("en") && S.profile_lang !== "en");   // asked only where an English edition prints it beside a name in another script
  const rich = (key, label, rows) => {                                              // a field that carries highlights: the words, a key, and how they read
    const none = !String(d[key] || "").trim();                                      // nothing to read yet: no preview (an empty one was a lone thin rule under its label)
    const view = h("p", { class: "md-preview", "aria-live": "polite", hidden: none }, marks(d[key] || "", markCls()));   // drawn as the documents draw it
    const said = h("span", { class: "md-label", text: t("How it reads"), hidden: none });   // its label, with it
    const box = h("textarea", { "data-key": "d-" + key, rows, class: "short", "aria-label": t(label),
      oninput: (e) => { saveDetails({ [key]: e.target.value }); view.replaceChildren(...marks(e.target.value, markCls())); view.hidden = said.hidden = !e.target.value.trim(); } }, d[key] || "");
    const mark = h("button", { class: "btn sm quiet", type: "button", title: t("Emphasize the chosen words"), onclick: () => {   // marks the chosen words, so no mark is typed
      const a = box.selectionStart, b = box.selectionEnd;                           // the chosen words
      if (a === b) { toast(t("Choose the words to emphasize first.")); return; }    // nothing chosen
      box.value = box.value.slice(0, a) + "==" + box.value.slice(a, b) + "==" + box.value.slice(b);   // wrapped as the documents keep it
      box.dispatchEvent(new Event("input")); box.focus();                           // saved and drawn
    } }, t("Emphasize"));
    return h("div", { class: "field wide" }, h("span", { class: "rich-head" }, h("span", { text: t(label) }), mark), box, said, view);
  };
  const closeOnEsc = (e) => { if (e.key !== "Escape" || !any || imeKey(e)) return;   // Esc is Done, as in a fact's edit form (with nothing to read yet the fields are the card)
    e.stopPropagation(); closeDetails(); };                                         // each word is saved as it is typed: nothing waits
  return h("section", { class: "paper viewsheet", "aria-label": t("Your details"), onkeydown: closeOnEsc }, head,
    h("div", { class: "details-wrap" }, photoCell(),
      h("div", { class: "details" }, field("name", "Name", { auto: "name" }), field("email", "Email", { type: "email", auto: "email" }),
        nameEn ? field("name_en", "Name in English") : null, field("phone", "Phone", { type: "tel", auto: "tel" }),
        field("location", "Location", { auto: "address-level2" }), lines("links", "Links, one a line"),
        rich("headline", "Headline: the work you do, in one line", 2), rich("intro", "Introduction", 4),
        h("h3", { class: "details-sub", text: t("What you want from an offer") }),   // the interview's logistics questions and the offer check read these
        field("pref_salary_min", "Salary from", { mode: "decimal" }), field("pref_salary_max", "Salary up to", { mode: "decimal" }),
        field("pref_currency", "Currency"), choose("pref_basis", "Salary per", [["year", "Year"], ["month", "Month"], ["hour", "Hour"]]),
        field("pref_start", "Can start"), field("pref_notice", "Notice period"),
        field("pref_work_authorization", "Work authorization"), field("pref_locations", "Places to work"),
        choose("pref_remote", "Way of working", [["onsite", "On site"], ["hybrid", "Hybrid"], ["remote", "Remote"]]))));
}
const KIND_COLOR = { role: "var(--band-ink, var(--ink))", project: "var(--blue-bar)", education: "var(--green-bar)", skill: "var(--violet-bar)", layer: "var(--rose-bar)", competency: "var(--teal-bar)",   // a kind's colour, as its chip: the big kinds each their own
  paper: "var(--amber-bar)", patent: "var(--amber-bar)", award: "var(--amber-bar)", certificate: "var(--amber-bar)", card: "var(--orange-bar)", highlight: "var(--orange-bar)", about: "var(--orange-bar)",
  motivation: "var(--orange-bar)", profile: "var(--orange-bar)", typed: "var(--ink-2)", other: "var(--ink-3)" };   // the bars' colours (marks with no words on them), each a kind's own
const FACT_PAGE = 12;                                                               // rows on one page of facts: a long list reads in pages, never as one scroll
function factsSheet(rows, c) {                                                      // the facts: their state, a search, the kinds, one page of rows
  const q = String(UI.factQuery || "").trim().toLowerCase();                        // the words searched for
  const words = (r) => { const v = { ...r, ...(r.edit || {}) }; return [v.title, v.org, v.period, v.statement, r.quote].filter(Boolean).join(" ").toLowerCase(); };  // what a search reads
  const byKind = {};                                                                // how many of each kind the state filter leaves
  const kindOf = (r) => (r.edit && r.edit.kind) || r.kind;                          // a fact's kind as the person set it
  for (const r of rows) byKind[kindOf(r)] = (byKind[kindOf(r)] || 0) + 1;           // counted
  const kind = byKind[UI.factKind] ? UI.factKind : "";                              // a kind no longer here shows them all
  const found = rows.filter((r) => (!kind || kindOf(r) === kind) && (!q || words(r).includes(q)));   // the kind and the search
  if (UI.factJump) {                                                                // a fact just added: its page, opened, once its row has come from the server
    const at = found.findIndex((r) => r.cid === UI.factJump);
    if (at >= 0) {
      const cid = UI.factJump; UI.factJump = null; UI.factPage = Math.floor(at / FACT_PAGE); UI.factOpen = cid;   // the list was on page one, sorted by kind: the new row could be pages away
      setTimeout(() => { render();                                                   // drawn with its page and its row open, then shown and marked for a moment
        const k = document.querySelector(`[data-key="fact-keep-${CSS.escape(cid)}"]`), row = k && k.closest(".fact");
        if (row) { row.scrollIntoView({ block: "center", behavior: "smooth" }); row.classList.add("flash"); } }, 0);
    }
  }
  const pages = Math.max(1, Math.ceil(found.length / FACT_PAGE));                   // how many pages
  const page = Math.min(UI.factPage || 0, pages - 1);                               // the page shown, within range
  const shown = found.slice(page * FACT_PAGE, (page + 1) * FACT_PAGE);              // its rows
  const turn = (p) => { UI.factPage = p; render(); readFromTop(".facts-sheet"); };  // a page, read from its top
  const named = Object.entries(byKind).filter(([k]) => KIND[k] && KIND[k] !== "Other").sort((a, b) => b[1] - a[1]);   // the kinds with a name, the most first
  const rest = rows.length - named.slice(0, 5).reduce((s, [, n]) => s + n, 0);       // every other fact, the unnamed kinds with them: one "Other", never two
  return h("section", { class: "paper facts-sheet", "aria-label": t("Facts") },
    rows.length ? h("div", { class: "facts-viz" }, segBar([...named.slice(0, 5).map(([k, n]) => ({ n, words: t(KIND[k]), color: KIND_COLOR[k] || "var(--ink-3)" })),   // the five biggest named kinds, then the rest together
      ...(rest > 0 ? [{ n: rest, words: t("The rest"), color: "var(--ink-3)" }] : [])],   // "the rest" as Make and Insights draw it: never the kind "Other" of the list's picker (line-2 was 1.5:1)
      { label: t("Facts by kind"), id: "kinds" })) : null,
    h("div", { class: "facts-tools" },
      c.found ? fadeRow(h("div", { class: "seg fact-tabs", "aria-label": t("Show") }, [["todo", "To confirm", c.to_confirm], ["kept", "Kept", c.kept], ["dropped", "Dropped", c.dropped], ["all", "All", c.found]].map(([k, w, n]) =>
        h("button", { "aria-pressed": UI.filter === k ? "true" : "false", onclick: () => { UI.filter = k; UI.factPage = 0; render(); } }, t(w), " ", h("span", { class: "chip count", text: String(n) }))))) : null,   // fadeRow: on a phone the row slides, its fades say so; no fact yet: no four tabs of zeros over an empty list
      h("span", { class: "grow" }),
      h("button", { class: "btn", "data-key": "fact-add", "aria-expanded": UI.factAdd ? "true" : "false", onclick: () => { UI.factAdd = !UI.factAdd; render(); }, text: UI.factAdd ? t("Close the form") : t("Add a fact") }),   // found again after a redraw (Esc in the form)
      c.to_confirm ? h("button", { class: "btn" + (UI.factAdd || UI.factEdit ? "" : " primary"), onclick: () => act("/api/v1/facts/keep-all", {}, t("Kept. Undo takes them back.")), text: t("Keep the remaining {n}", { n: c.to_confirm }) }) : null),
    rows.length > FACT_PAGE || q || kind ? h("div", { class: "facts-tools" },              // a search and the kinds, once there are more facts than one page holds
      h("input", { class: "input fq", type: "search", "data-key": "fq", value: UI.factQuery || "", placeholder: t("Search your facts"), "aria-label": t("Search your facts"),
        oninput: (e) => { UI.factQuery = e.target.value; UI.factPage = 0; render(); } }),
      h("select", { class: "input fk", "aria-label": t("Kind"), onchange: (e) => { UI.factKind = e.target.value; UI.factPage = 0; render(); } },
        h("option", { value: "", text: t("All kinds") }),
        Object.keys(byKind).map((k) => h("option", { value: k, selected: kind === k || null, text: `${t(KIND[k] || "Other")} ${byKind[k]}` }))),
      null) : null,                                                                // where the list is: said once, by the pager under it
    UI.factAdd ? factForm(kind) : null,                                              // on the kind the list shows
    h("div", { class: "factlist" }, shown.length ? shown.map(factRow)                 // one page of rows
      : h("p", { class: "empty", text: q || kind ? t("No fact matches.") : UI.filter === "todo" ? t("Nothing left to confirm.") : t("No facts here yet.") })),
    pager(page, pages, turn, found.length ? t("{a}–{b} of {n}", { a: page * FACT_PAGE + 1, b: page * FACT_PAGE + shown.length, n: found.length }) : ""));   // the pages, numbered
}
function factForm(shown) {                                                         // a fact typed by the person: its own evidence, kept at once (shown: the kind the list is filtered to)
  const kinds = ["role", "project", "education", "skill", "certificate", "award", "paper", "patent", "other"];  // the kinds the profile knows
  const form = h("form", { class: "add-fact", "aria-label": t("Add a fact"), onkeydown: (e) => { if (e.key === "Escape" && !imeKey(e)) { e.stopPropagation(); closeFactForm(); } },   // Esc closes it, as its key does (its words wait in the boxes, as they do then)
    onsubmit: (e) => { e.preventDefault(); const f = e.target.elements;
    if (!f.title.value.trim() && !f.statement.value.trim()) { toast(t("Write a title or what it says first."), null, "info"); f.title.focus(); return; }   // a fact needs words: said here, never a request refused
    act("/api/v1/facts/add", { kind: f.kind.value, title: f.title.value, org: f.org.value, period: f.period.value, statement: f.statement.value }, t("Added. Undo takes it back."))
      .then((r) => { if (r) { UI.factAdd = false; forget("f-add-");                   // the form closes
        if (UI.filter !== "all") UI.filter = "kept";                                   // a typed fact is kept at once: shown where it now is
        UI.factQuery = ""; UI.factKind = ""; UI.factJump = r.cid; render(); } }); } },   // no search or kind hides it; factsSheet takes the list to its row
    h("div", { class: "details" },
      h("label", { class: "field" }, h("span", { text: t("Kind") }), h("select", { name: "kind", "data-key": "f-add-kind" }, kinds.map((k) => h("option", { value: k, selected: k === (kinds.includes(shown) ? shown : kinds[0]) || null, text: t(KIND[k]) })))),   // the kind the list shows, else the first: "Other", the last, stood over fields shaped for a job
      h("label", { class: "field" }, h("span", { text: t("Title") }), h("input", { name: "title", "data-key": "f-add-title", maxlength: 200 })),
      h("label", { class: "field" }, h("span", { text: t("Company or place") }), h("input", { name: "org", "data-key": "f-add-org" })),
      h("label", { class: "field" }, h("span", { text: t("Period") }), h("input", { name: "period", "data-key": "f-add-period", placeholder: "2023.01 ~ 2023.09" })),
      h("label", { class: "field wide" }, h("span", { text: t("What it says") }), h("textarea", { name: "statement", "data-key": "f-add-statement", rows: 3, maxlength: 20000 }))),
    h("div", {}, h("button", { class: "btn" + (UI.factEdit ? "" : " primary"), type: "submit", text: t("Add the fact") })));   // a fact's own Save leads while it is edited
  return form;                                                                      // under the filters
}
function closeFactForm() {                                                         // the add form closed by Esc: the keyboard back on the key that opened it
  UI.factAdd = false; render();
  const k = document.querySelector('[data-key="fact-add"]'); if (k) k.focus({ preventScroll: true });
}
function photoCell() {                                                              // the resume's photo: a 3:4 cell, its keys and whether it is printed
  const ph = S.photo;                                                               // {at, on} or null
  return h("div", { class: "photo-cell" },
    ph ? h("img", { src: `/api/v1/photo?v=${ph.at}&w=240`, alt: t("Your photo") }) : h("span", { class: "photo-none", "aria-hidden": "true" }, icon("person", 30)),   // w=240: a small copy, drawn about 120 px wide (twice that on a sharp screen)
    h("div", { class: "photo-keys" },                                               // its keys on one row: change it, or take it away (as every removal, a red sign)
      h("button", { class: "btn small", onclick: () => $("photopick").click(), text: ph ? t("Change") : t("Add a photo") }),
      ph ? h("button", { class: "btn small danger", onclick: async () => {   // said in words, as every removal key; kept in the Trash: its note puts it back from there (a picture has no undo step)
        const j = await act("/api/v1/photo/remove", {});                            // the answer names it in the Trash
        if (j && j.removed) { UI.trashUndo = { id: j.removed, step: S.undo_id || null, what: t("Your photo"), done: t("Photo put back.") }; render(); }   // the bar's undo puts it back too, until another change: drawn now, not at the next poll
        if (j) toast(t("Photo removed."), j.removed ? { words: t("Undo"), run: () => { UI.trashUndo = null; return act("/api/v1/removed/restore", { id: j.removed }, t("Photo put back.")); } } : null);
      } }, icon("trash"), t("Remove the photo")) : null),
    ph ? h("label", { class: "toggle" }, h("input", { type: "checkbox", "data-key": "t-photo", checked: ph.on, onchange: (e) => act("/api/v1/settings", { photo: e.target.checked }) }), h("span", { class: "track" }), t("On the resume")) : null);
}
function materialState(m) {                                                         // a file's reading state in words
  return { new: t("Waiting"), reading: t("Reading"), done: tn(m.facts || 0, "{n} fact", "{n} facts"), no_text: t("No text in this file"),
    needs_agent: t("Needs the agent to read"), stopped: t("Stopped part way"), error: t("Not an Offerowl profile") }[m.state] || "";
}
function dropZone(reading, lead = true) {                                           // the place to drop files (lead: its key is the view's main one)
  const z = h("div", { class: "drop ai", role: "group", "aria-label": t("Add files") },   // the files the agent reads: the rainbow rim
    h("strong", { text: reading ? t("Reading your files…") : t("Drop your old resume, certificates or notes here") }),
    h("div", { style: "display:flex;gap:8px;flex-wrap:wrap;justify-content:center" },
      h("button", { class: "btn" + (lead ? " primary" : ""), disabled: reading || null, onclick: () => $("filepick").click(), text: t("Choose files") }),
      ((S.facts && S.facts.counts && S.facts.counts.kept) || 0) ? null   // facts kept already: the example would only mix a fictional person into them
        : exampleKeys("profile-example", reading || task("autopilot").state === "running")),   // not while a run reads the person's own
    exampleLine());                                                                 // the example's facts: said where "Try an example" was offered, with the key that takes it out
  z.addEventListener("dragover", (e) => { e.preventDefault(); z.classList.add("over"); });   // a file held over it
  z.addEventListener("dragleave", () => z.classList.remove("over"));                // moved away
  z.addEventListener("drop", async (e) => { e.preventDefault(); z.classList.remove("over"); makeFrom({ files: await droppedFiles(e.dataTransfer) }); });  // dropped: one run, as on Make
  return z;                                                                         // in the view
}
function factRow(r) {                                                               // one fact on the notebook page
  const editing = UI.factEdit === r.cid;                                            // its edit form is open
  const v = { ...r, ...(r.edit || {}) };                                            // with the person's edits
  const kept = r.status === "accepted", dropped = r.status === "rejected";          // its state
  const named = unmarked(v.title || v.statement || "").trim(), shortTitle = named.length > 40 ? named.slice(0, 39) + "…" : named;   // the fact as a note names it: its title, short
  // the edit form, laid out as the add form is: the same fields two by two, the words across, keys of the same size. Its kind
  // too, for a fact read from a file or typed (the profile files them by kind); an item imported from a profile file keeps
  // its place in that profile, so its kind is not offered
  const kinds = ["role", "project", "education", "skill", "certificate", "award", "paper", "patent", "other"];
  const body = editing ? h("div", { class: "add-fact", onkeydown: (e) => { if (e.key === "Escape" && !imeKey(e)) { e.stopPropagation(); UI.factEdit = null; forget("f-"); render(); } } },   // Esc closes it, as Cancel
    h("div", { class: "details" },
      r.origin !== "profile" ? h("label", { class: "field" }, h("span", { text: t("Kind") }), h("select", { "data-key": "f-kind" },
        kinds.map((k) => h("option", { value: k, selected: (v.kind || "other") === k || null, text: t(KIND[k]) })))) : null,
      h("label", { class: "field" }, h("span", { text: t("Title") }), h("input", { "data-key": "f-title", value: v.title || "", maxlength: 200 })),
      h("label", { class: "field" }, h("span", { text: t("Company or place") }), h("input", { "data-key": "f-org", value: v.org || "" })),
      h("label", { class: "field" }, h("span", { text: t("Period") }), h("input", { "data-key": "f-period", value: v.period || "", placeholder: "2023.01 ~ 2023.09" })),
      h("label", { class: "field wide" }, h("span", { text: t("What it says") }), h("textarea", { "data-key": "f-statement", rows: 3, maxlength: 20000 }, v.statement || ""))),
    h("div", { class: "acts" }, h("button", { class: "btn primary", onclick: () => saveFact(r.cid), text: t("Save") }),
      h("button", { class: "btn", onclick: () => { UI.factEdit = null; forget("f-"); render(); }, text: t("Cancel") })))
    : null;
  const open = !editing && UI.factOpen === r.cid;                                   // its words and source shown
  const plain = (x) => unmarked(x).replace(/…$/, "").trim();                         // a text without marks, for comparing and for showing
  const same = (a, b) => { const x = plain(a || ""), y = plain(b || ""); return !!x && !!y && (x === y || x.includes(y) || y.includes(x)); };   // one holds the other: the same words twice
  const under = open && !!v.statement && plain(v.statement) !== plain(v.title);     // the row open shows its own words under it
  const said = r.quote && !same(r.quote, v.title || v.statement) && !(under && plain(r.quote) === plain(v.statement)) ? plain(r.quote) : "";   // the source's words, unless the title or the words under it say them already (a typed fact's quote is its words: they showed twice)
  // closed, the source's words in sight as a retrieval interface shows them, but never cut mid-way with an ellipsis: whole
  // when short, else their first sentence whole and a word that says there is more (a sentence too long to stop early stays
  // whole up to a long paragraph's length, past every quote a file has given; a typed text past that stops at a word near its
  // start, as a long title does: 5000 characters ran the whole list); the row opens all of them
  const cut = (x, n) => { const s = x.slice(0, n), sp = s.search(/\s\S*$/); return (sp > n * 0.6 ? s.slice(0, sp) : s).trimEnd(); };   // up to n characters, at the last space in them when it comes late enough
  const lead = (x) => { if (x.length <= 140) return [x, false]; const first = (/^.*?[.!?。](?=\s)/.exec(x) || [x])[0];   // up to the first stop, no lookbehind (Safari before 16.4 could not read the file)
    return first.length < x.length && first.length <= 160 ? [first, true] : x.length <= 1200 ? [x, false] : [cut(x, 160), true]; };
  const heading = plain(v.title || v.statement), [titleShown, titleMore] = open || heading.length <= 140 ? [heading, false] : [cut(heading, 120), true];   // a title of two or three lines whole; a longer one its start and the word for more, as the words under it
  return h("article", { class: "fact" + (dropped ? " dropped" : "") + (open || editing ? " open" : ""), "aria-label": `${t(KIND[v.kind] || "Other")}: ${v.title || ""}` },
    h("button", { class: "fact-row", type: "button", "aria-expanded": open ? "true" : "false", disabled: editing || null,   // the row opens its words
      onclick: () => { UI.factOpen = open ? null : r.cid; render(); } },
      h("span", { class: "kind", "data-kind": v.kind || "other", text: t(KIND[v.kind] || "Other") }),   // its kind as the person set it
      h("span", { class: "fact-main" }, h("b", { class: "fact-t", title: titleMore ? heading : null }, titleShown, titleMore ? h("span", { class: "ev-more", text: t("Read all") }) : null),   // the whole title on hover too
        (v.org || v.period) ? h("span", { class: "meta", text: [v.org, v.period].filter(Boolean).join(", ") }) : null,
        // its evidence in sight, as a retrieval interface shows a claim with its source: the source's own words and the file,
        // under every fact; before, they waited behind a click
        h("span", { class: "fact-ev" }, said ? (() => { const [shown, more] = open ? [said, false] : lead(said);   // all of them on hover too
          return h("q", { title: more ? said : null }, shown, more ? h("span", { class: "ev-more", text: t("Read all") }) : null); })() : null,   // the word for more at the end of the line, not a line of its own
          h("span", { class: "fact-src" }, icon("file", 12), r.source && r.source.name ? r.source.name : t("Typed by you")))),
      r.edited ? h("span", { class: "chip", text: t("Edited") }) : null),
    editing ? null : h("div", { class: "acts" },
      h("button", { class: "btn small go", "data-key": "fact-keep-" + r.cid, "aria-pressed": kept ? "true" : "false", title: kept ? t("Back to confirm") : null,   // pressed again, it goes back to the facts to confirm: said on hover
        onclick: () => act("/api/v1/facts/decide", { cid: r.cid, action: kept ? "reset" : "keep" }, (kept ? t("Back to confirm: {what}", { what: shortTitle }) : t("Kept: {what}", { what: shortTitle }))) }, kept ? [icon("check"), t("Kept")] : t("Keep")),   // done: green with a tick; still to do: a plain key
      h("button", { class: "btn small", "data-key": "fact-edit-" + r.cid, onclick: () => { UI.factEdit = r.cid; render(); }, text: t("Edit") }),
      h("button", { class: "btn small" + (dropped ? "" : " danger"), "data-key": "fact-drop-" + r.cid, "aria-pressed": dropped ? "true" : "false", title: dropped ? t("Back to confirm") : null,
        onclick: () => act("/api/v1/facts/decide", { cid: r.cid, action: dropped ? "reset" : "drop" }, dropped ? t("Back to confirm: {what}", { what: shortTitle }) : t("Dropped: {what}", { what: shortTitle })), text: dropped ? t("Dropped") : t("Drop") })),
    editing ? h("div", { class: "fact-body" }, body)                                 // the edit form under its row
      : under ? h("div", { class: "fact-body" }, h("p", {}, marks(v.statement, "hl")))   // its own words when they say more than its title (the source is on its row)
      : null);
}
function saveFact(cid) {                                                            // the edit form's fields to the server
  const val = (k) => (document.querySelector(`[data-key="f-${k}"]`) || {}).value;  // one field's value
  if (!String(val("title") || "").trim() && !String(val("statement") || "").trim()) { toast(t("Write a title or what it says first."), null, "info"); return; }   // a blank fact is never saved: the form stays
  UI.factEdit = null; forget("f-");                                                 // the form closes
  const fields = { title: val("title"), org: val("org"), period: val("period"), statement: val("statement") };   // the shown fields
  if (val("kind")) fields.kind = val("kind");                                       // and its kind, where the form offers it
  act("/api/v1/facts/decide", { cid, action: "edit", fields }, t("Saved. Undo takes it back."));
}

// ---------------------------------------------------------------- jobs

function fitOf(jid) {                                                               // a job's fit, fetched once per revision
  const key = `fit|${jid}|${rev()}`;                                                // per revision
  if (!UI.docs[key]) getDoc(key, `/api/v1/jobs/${enc(jid)}/fit`);                   // fetched once
  return UI.docs[key] || null;                                                      // null while it loads
}
function openJob() {                                                                // the application the applications view draws: the one in view, or while an edition is in view the first one still going
  const jobs = S.jobs || [];                                                        // the jobs, oldest first
  return jobs.find((j) => j.id === S.job) || jobs.find((j) => j.stage !== "result") || jobs[0] || null;
}
function askResult(jid) {                                                          // a card moved to its result: the note asks how it ended, its key opens the choice
  toast(t("Moved to {stage}", { stage: t(STAGE.result) }) + " " + t("How did it end?"), { words: t("Write the result"), run: () => { openApplication(jid, "progress"); go("jobs"); } }, "info");
}
function editNext(jid) {                                                            // a card's next step, typed in its own box
  UI.nextOrig = ((S.jobs || []).find((j) => j.id === jid) || {}).next || "";       // the words before, for Esc
  UI.nextEdit = jid; render();
  requestAnimationFrame(() => { const i = document.querySelector(`[data-key="b-${CSS.escape(jid)}-next"]`); if (i) i.focus(); });
}
function viewJobs(host) {                                                           // every application: the list beside the one open, or all of them by stage or by date
  const jobs = S.jobs || [];                                                        // the jobs, oldest first
  const open = openJob();                                                           // the one in view
  const mode = ["list", "board", "timeline"].includes(UI.jobsMode) ? UI.jobsMode : "list";   // how they are shown
  const phone = PHONE.matches;                                                      // a phone shows the list or one application, never both squeezed
  const wide = !phone && !!open && mode === "list" && UI.jobTab === "interview" && ivWide();   // the interview over the whole width, by its own key: the list comes back with the back key
  const alone = (phone && UI.jobPhone && !!open) || wide;
  const modes = jobs.length ? h("div", { class: "seg modes", "aria-label": t("View") }, [["list", "List", "list"], ["board", "Board", "columns"], ["timeline", "Timeline", "clock"]].map(([k, w, ic]) =>
    h("button", { "aria-pressed": mode === k ? "true" : "false", onclick: () => { UI.jobsMode = k; UI.jobPhone = false; render(); } }, icon(ic), t(w)))) : null;
  const order = { interview: 0, submitted: 1, preparing: 2 };                       // what needs the person first, as Make lists them
  const newest = newestFirst(jobs);                                                 // the newest first, a day's own too
  const rows = [...jobs].sort((a, b) => jobEnded(a) - jobEnded(b) || (order[a.stage] ?? 3) - (order[b.stage] ?? 3)
    || newest(a, b));                                                               // the open ones on top (an offer not yet answered with them), the newest first; the ended ones under their line
  // the list is one Tab stop, as the application's tabs are: the open application's row (else the first) takes Tab, the
  // arrows, Home and End move along the rows, Enter opens one (29 Tab stops stood before the open application's tabs)
  const stop = open && rows.some((j) => j.id === open.id) ? open.id : (rows[0] || {}).id;   // the row Tab lands on
  const rove = (e) => {                                                             // the arrows move the keyboard along the rows, opening none
    if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(e.key)) return;
    const all = [...e.currentTarget.querySelectorAll(".jobrow")], i = all.indexOf(document.activeElement);
    if (i < 0) return;                                                              // the keyboard is not on a row
    e.preventDefault();                                                             // the list itself does not scroll by the key
    const to = all[e.key === "Home" ? 0 : e.key === "End" ? all.length - 1 : Math.max(0, Math.min(all.length - 1, i + (e.key === "ArrowDown" ? 1 : -1)))];
    all.forEach((b) => { b.tabIndex = b === to ? 0 : -1; });                        // Tab comes back to the row last moved to
    to.focus();
  };
  const list = !jobs.length || mode !== "list" || alone ? null : h("nav", { class: "joblist paper", "aria-label": t("Applications"), onkeydown: rove,   // the list beside the open one
    onscroll: () => { UI.jobListTop = list.scrollTop; } },                          // where it is scrolled, kept through a redraw
    rows.map((j, i) => [jobEnded(j) && (i === 0 || !jobEnded(rows[i - 1])) ? h("div", { class: "jl-sep", role: "presentation" }, h("span", { text: t("Ended") }), h("span", { class: "chip count", text: String(jobs.filter(jobEnded).length) })) : null,
      h("button", { class: "jobrow", "data-stage": j.stage, "data-key": "jl-" + j.id, tabindex: j.id === stop ? "0" : "-1", "aria-current": open && open.id === j.id ? "true" : "false", onclick: () => openApplication(j.id) },   // one Tab stop; its key brings the keyboard back to it after a redraw
      mono(j.company || "", "", j.stage), h("span", { class: "co" + (noCompany(j) ? " missing" : ""), text: companyOf(j) }), j.role ? h("span", { class: "ro", text: j.role }) : null,   // no company: said so, the role under it
      h("span", { class: "fitcount" }, stagePill(j), j.fit && j.fit.score ? h("span", { class: "fitnum", text: t("Fit {n}", { n: j.fit.score }) }) : null))]));
  fill(host,
    alone ? null : h("div", { class: "viewhead" }, h("h1", { text: t("Applications") }),   // a phone's one application starts at its own head (its back key)
      h("span", { class: "sub", text: jobs.length ? tn(jobs.length, "{n} application", "{n} applications") : t("Paste a posting to see how your profile fits it") }),
      trashLine((S.removed || {}).jobs, tn((S.removed || {}).jobs, "{n} application in the trash", "{n} applications in the trash")),   // removed ones, a key away
      h("span", { class: "grow" }), modes,
      mode === "timeline" && jobs.length ? h("button", { class: "btn", type: "button", "aria-pressed": UI.editDays ? "true" : "false", onclick: () => { UI.editDays = !UI.editDays; if (!UI.editDays) forget("dt-"); render(); } },   // Done: words a day field refused go with the table, as a closed form's do
        icon(UI.editDays ? "check" : "calendar"), UI.editDays ? t("Done") : t("Edit the days")) : null,   // every application's days in one table
      jobs.length ? h("button", { class: "btn", "data-key": "jobs-add", "aria-expanded": UI.adding ? "true" : "false", onclick: () => { UI.adding = !UI.adding; render(); } }, icon(UI.adding ? "close" : "plus"), UI.adding ? t("Close the form") : t("Add a job")) : null),
    jobs.length && mode !== "board" && !alone ? h("div", { class: "jobs-viz" }, stageBar(jobs)) : null,   // every application by stage, at a glance
    (S.due || []).length ? dueBand() : null,                                          // the reminders whose time has come
    (UI.adding || !jobs.length) ? jobForm() : null,
    !jobs.length ? null : mode === "board" ? trackBoard(jobs) : mode === "timeline" ? (UI.editDays ? daysTable(jobs) : trackTimeline()) : h("div", { class: "jobsplit" + (list ? "" : " alone") },   // the jobs on the left, the one open on the right; alone, the whole width
      list, phone && !alone ? null : jobDetail(open, phone || wide)));
  if (list) keepListPlace(list, open);                                              // where the person left the list, with the open one in sight
}
const DUE_SHOWN = 3;                                                                 // reminders the band names: more filled the first screen and pushed the list under it
function dueBand() {                                                                // the reminders whose time has come: whose, then what, its address a named link
  const due = S.due || [], more = due.length - DUE_SHOWN;                           // the rest are a key away
  // no live region: the band is drawn again with the page, and a screen reader would read the whole list out each time; the
  // bar's Applications key already says how many are due ("지원, 할 일 2")
  // one row per reminder (one paragraph ran names, texts and keys together, "·" at line ends, 262 px on a phone):
  // the name and what to do on the left, its key at the row's end, rows under the band's title
  return h("div", { class: "band info due" }, h("b", { class: "due-h", text: t("Due now") }),
    h("ul", { class: "due-rows" }, due.slice(0, DUE_SHOWN).map((d) => h("li", {},
      h("span", { class: "due-what" }, h("button", { class: "due-name", type: "button", title: t("Open the application"), onclick: () => { openApplication(d.job, "progress"); go("jobs"); }, text: d.name }), " ", linked(remText(d))),   // whose, then what: the name opens the application
      h("button", { class: "btn small due-done", type: "button", onclick: () => act("/api/v1/reminders", { job: d.job, id: d.id, done: true }, t("Marked done. Undo takes it back.")) }, t("Mark done"))))),   // dealt with, from here
    more > 0 ? h("button", { class: "btn small due-more", type: "button", onclick: () => { UI.jobsMode = "timeline"; UI.editDays = false; render(); } },   // every reminder is on the timeline, by day
      tn(more, "{n} more on the timeline", "{n} more on the timeline")) : null);
}
function keepListPlace(list, open) {                                                // a redraw builds the list anew, at its top
  list.scrollTop = UI.jobListTop || 0;                                              // back where it was scrolled
  const cur = list.querySelector('[aria-current="true"]');                          // the open application
  if (!cur || !open || UI.jobListShown === open.id || !list.clientHeight) return;   // brought into sight once already (the person's scrolling wins), or not laid out
  UI.jobListShown = open.id;                                                        // once per application opened
  const r = cur.getBoundingClientRect(), box = list.getBoundingClientRect();        // where it is, and the list (a phone's list does not scroll)
  const top = Math.max(box.top, 0), bottom = Math.min(box.bottom, innerHeight);     // the part of the list the window shows: its foot can sit below the window
  if (r.top < top || r.bottom > bottom) { list.scrollTop += (r.top + r.bottom) / 2 - (top + bottom) / 2; UI.jobListTop = list.scrollTop; }   // to that part's middle, as far as the list scrolls
  if (!PHONE.matches) requestAnimationFrame(() => {                                 // after go() has put the window at the top; a phone reads its list from the top
    const at = cur.isConnected ? cur.getBoundingClientRect() : null;                // where the row ended up
    if (at && (at.top < 0 || at.bottom > innerHeight)) cur.scrollIntoView({ block: "nearest" });   // the last rows under the window's edge: the page moves the rest
  });
}
const WHERE = { skills: "Skills", summary: "Overview", strengths: "Strengths", education: "Education", lists: "Lists" };  // the profile's parts a fit line may cite
const RESULT = { offer: "Offer", accepted: "Accepted", declined: "Declined", rejected: "Rejected", withdrawn: "Withdrawn", closed: "Closed" };   // how an application ended, once it reached its result: every word its badge can say
const RESULT_CLS = { offer: "ok", accepted: "ok", declined: "on", rejected: "on", withdrawn: "on", closed: "on" };   // its lamp once chosen: an offer and its acceptance light green, an ended one a filled grey dot (an unchosen key keeps the hollow ring)
const OFFER_RESULTS = ["offer", "accepted", "declined"];                            // a card whose offer came: its terms and its letter are kept on it
const jobEnded = (j) => j.stage === "result" && j.result !== "offer";                  // an application that asks nothing more: an offer is no end until it is accepted or declined (tracker.ended)
const DAY_WORDS = { closes: "Applications close on {day}", reply_by: "Reply to the offer by {day}" };   // a reminder a card's own day made, worded by the page (tracker.DAY_WORDS)
const remText = (r) => (r.for && DAY_WORDS[r.for] ? t(DAY_WORDS[r.for], { day: r.day || String(r.at).slice(0, 10) }) : r.text);   // its words in the page's language
function ownResult(j) { return j.stage === "result" && j.result && !RESULT[j.result] ? j.result : ""; }   // a result written in the person's own words
function resultDay(j) {                                                             // the day a result in words starts with, when the card says another
  const m = /^(\d{4}-\d{2}-\d{2})/.exec(ownResult(j));
  return m && isoDay(m[1]) === m[1] && m[1] !== (j.dates || {}).result ? m[1] : "";
}
function resultOn(j, k) {                                                           // the result key that stands for how it ended: chosen, or read from the person's words
  if (j.result === k) return true;                                                  // (the badge reads them the same way)
  const own = ownResult(j);
  return !!own && resultKind(own) === k;                                            // words that read as one of the keys press it
}
function resultKind(words) {                                                       // how an application ended, read from the person's words as the Insights read them (apps/api/services/insights/insights.py)
  const w = String(words || "");
  if (/오퍼\s*수락|입사\s*(?:확정|결정)|accepted (?:the |their )?offer/i.test(w)) return "accepted";   // the person took the offer (Insights counts it as an offer reached)
  if (/오퍼\s*(?:거절|고사|사양)|입사\s*포기|(?:declined|turned down) (?:the |their )?offer/i.test(w)) return "declined";   // the person turned it down
  if (/탈락|불합격|미합격|불합|합격\s*(?:하지\s*)?(?:못|안\s*됨|아님)|오퍼\s*(?:없|무산|취소)|reject|declin|not selected|no offer|not (?:moving|proceed)|hired (?:someone|another)/i.test(w)) return "rejected";
  if (/철회|포기|withdr/i.test(w)) return "withdrawn";                              // the person stepped back (Insights counts it with the closed ones)
  if (/종료|정리|마감|취소|closed|ended|cancel/i.test(w)) return "closed";             // the opening ended with no decision
  if (/합격|오퍼|입사|offer|accepted|hired/i.test(w)) return "offer";
  return "none";                                                                    // ended with no words for how
}
function stageWords(j) {                                                            // where it stands, in one word the same on every screen
  if (j.stage === "result" && RESULT[j.result]) return t(RESULT[j.result]);         // one of the three
  if (j.stage === "result") return t({ rejected: "Rejected", withdrawn: "Withdrawn", closed: "Closed", offer: "Offer", accepted: "Accepted", declined: "Declined", none: "No result written" }[resultKind(ownResult(j))]);   // the person's own words stay on the hover
  return t(STAGE[j.stage] || "Preparing");
}
function stagePill(j) {                                                            // where it stands: the stage's dot and its word (an offer in green), all of the person's words on hover
  return h("span", { class: "st-tag", "data-stage": j.stage, "data-result": j.stage === "result" ? (RESULT[j.result] ? j.result : resultKind(ownResult(j))) : null, title: ownResult(j) || null, text: stageWords(j) });
}
function jobForm() {                                                                // paste a posting or a link
  // a place to paste, not a page to type in: two rows, and a pasted link adds the job at once
  const box = h("textarea", { name: "posting", "data-key": "j-posting", rows: 2, class: "short", placeholder: t("Paste the posting's text or its link"),
    ondragover: (e) => e.preventDefault(), ondrop: (e) => { const f = e.dataTransfer.files[0]; if (f) { e.preventDefault(); e.stopPropagation(); postingFromFile(f); } },   // a file dropped here is a posting, and only here: the page's own drop would start a run with it
    onpaste: (e) => { const v = (e.clipboardData || window.clipboardData).getData("text").trim(); if (/^https?:\/\/\S+$/i.test(v)) { e.preventDefault(); e.target.value = v; form.requestSubmit(); } } });
  const form = h("form", { class: "paper viewsheet", "aria-label": t("Add a job"), onsubmit: (e) => { e.preventDefault(); addJob(form); } },
    h("div", { class: "card-h" }, h("h3", { text: t("Add a job") }), sentLine(false)),   // what goes where is the line's own chip and its hover (B-17)
    h("label", { class: "field" }, h("span", { text: t("The posting, or a link to it") }), box, noteOf(box)),   // and under it the note its words still have through a redraw
    h("div", { class: "part-keys" }, h("button", { class: "btn primary", type: "submit", text: t("Add the job") }),
      h("button", { class: "btn", type: "button", disabled: UI.postingSending || null, onclick: () => $("postingpick").click() }, icon("upload"), UI.postingSending ? t("Reading the file…") : t("Add from a file"))));   // a picture, a PDF, a Word, HWP or HWPX file
  return form;                                                                      // in the view
}
async function makeForJob(jid) {                                                    // the automatic run for a job already added, followed on Make
  if (UI.makingFor) return;                                                         // a second press while the first is on its way queues nothing
  UI.makingFor = jid;                                                               // asked once
  try {
    const r = await act("/api/v1/autopilot", { job: jid, theme: UI.theme, max_pages: pagesAsked() });   // its documents from the facts kept
    if (!r) return;                                                                 // refused: act said why
    toast(r.queued ? t("It starts when the run in progress ends.") : r.started ? t("Started. About {m} min, nothing to click until it ends.", { m: r.estimate.minutes }) : t("It did not start. Try again."), null, r.queued || r.started ? "info" : "bad");   // as Make says it
    if (r.queued || r.started) go("make");                                          // where the run shows
  } finally { UI.makingFor = null; }
}
async function addJob(form) {                                                       // the form to the server
  // a posting that cannot be added is said in one place, the note under its box: empty, too short, or a link that does
  // not open (it was a toast, a note and a toast with a refused request, gone in about 4 s)
  const box = form.elements.posting, v = box.value.trim();                          // the one box: a link or the posting
  if (!v) { fieldNote(box, t("Paste the posting, or a link to it.")); return; }     // nothing to add: said here, never sent to be refused
  const link = /^https?:\/\/\S+$/i.test(v);                                        // a link alone is read by the server
  if (!link && v.length < 20) { fieldNote(box, t("Too short for a posting: paste its whole text, or a link to it.")); return; }   // the server's own bound (jobs.py), said under the box instead of a refusal
  let body = { posting: v };                                                        // the posting as pasted
  if (link) {                                                                       // read first (GET /api/v1/posting): a link that does not open is said, never refused
    const key = form.querySelector('button[type="submit"]'), words = key ? key.textContent : "";
    if (key) { key.disabled = true; key.textContent = t("Reading the link…"); }      // a busy key says so in its words
    let got; try { got = await api("/api/v1/posting?url=" + enc(v)); } catch (e) { actFailed("/api/v1/posting", e); return; }
    finally { if (key) { key.disabled = false; key.textContent = words; } }
    if (got.why) { fieldNote(box, errorText({ message: got.why, info: { what: got.why } })); return; }   // why, in the words a refusal had
    body = { url: v, posting: got.text };                                           // its text with its link: the server fetches nothing again
  }
  const r = await act("/api/v1/jobs", body, t("Added. Its fit is open."));
  if (r && r.job) { UI.adding = false; forget("j-"); openApplication(r.job, "fit"); }   // the new job opens on its fit (the server put it in view)
}
async function postingFromFile(f) {                                                 // a posting that came as a file: read on the server (OCR for a picture), added as a paste is
  if (UI.postingSending) return;                                                    // one at a time
  UI.postingSending = true; render();                                               // the key says it is reading
  try {
    const r = await postFile(`/api/v1/jobs/upload?lang=${LANG}`, f);                // the raw file and its own name
    const j = await r.json().catch(() => ({}));                                     // a refusal names its reason in what
    if (!r.ok) { const box = document.querySelector('[data-key="j-posting"]'), why = errorText({ message: j.what || j.error || "unexpected", info: j, status: r.status });
      if (box) fieldNote(box, why); else toast(why, null, "bad"); return; }         // said under the box, as a paste's refusal is
    UI.adding = false; forget("j-"); toast(t("Added. Its fit is open."), null, "done"); openApplication(j.job, "fit");   // the new job opens on its fit
  } catch (_) { toast(t("The file could not be sent. Try again."), null, "bad"); }
  finally { UI.postingSending = false; refresh(); }
}
// ---------------------------------------------------------------- the application's own questions (apps/api/services/applications/answers.py)
const qCount = (text, unit) => (unit === "words" ? String(text || "").trim().split(/\s+/).filter(Boolean).length : [...String(text || "").trim()].length);   // as the form counts, and as the server does (apps/api/services/applications/answers.py count): characters, not UTF-16 halves
const qUnit = (q) => (q.unit === "words" ? t("words") : t("characters"));       // the limit's unit
const qCountText = (n, q) => { const u = qUnit(q); return `${n} / ${q.limit}${/^[가-힣]/.test(u) ? "" : " "}${u}`; };   // "756 / 1000자", "120 / 150 words": a Korean unit sits on its number
function factWords(rest) {                                                          // what the fact check found, in the panel's language (src/factcheck.py words it in the server's)
  const FC = [[/^number not in the evidence: (.*)$/s, "A number not in your facts: {x}"], [/^counted word not in the evidence: (.*)$/s, "A counted word not in your facts: {x}"],
    [/^Latin word not in the evidence: (.*)$/s, "An English word not in your facts: {x}"], [/^organisation not in the evidence: (.*)$/s, "A company or body not in your facts: {x}"]];
  for (const [re, w] of FC) { const m = re.exec(rest || ""); if (m) return t(w, { x: m[1] }); }
  return /^근거에 없는/.test(rest || "") ? rest : t("Not in your facts: {what}", { what: rest });   // the Korean words already say it
}
function issueWords(code) {                                                         // one problem of an answer, in words
  const [k, rest] = String(code).split(/:(.*)/s);                                   // its kind, and what it names
  const [n, lim] = String(rest || "").split("/");                                   // a length and its limit
  return { too_long: t("Over the limit: {n} of {limit}", { n, limit: lim }), too_short: t("Under a third of the limit: {n} of {limit}", { n, limit: lim }),
    near_limit: t("Close to the limit: {n} of {limit}", { n, limit: lim }),         // a note: the person may want room of their own
    unsupported: factWords(rest), style: rest || t("Against your rules"), empty: t("Empty"), markup: t("Marks such as ** or # show as they are in a form's box."), agent_stopped: t("The agent stopped part way."),
    placeholder: t("Still a blank to fill in: {what}", { what: rest }), name_twice: t("Your name is written a second way: {what}", { what: rest }) }[k] || code;   // a mail names the person one way   // a slot left in the answer (<link>, TODO, ○○): a form would send it as it is
}
async function saveQuestions(j, list, done) {                                       // the job's questions, in order (done: the words of the note, with its Undo)
  return act("/api/v1/jobs/questions", { job: j.id, seen: (j.questions || []).map((q) => q.id), questions: list.map((q) => ({ text: q.text, limit: q.limit, unit: q.unit })) }, done);   // seen: the list this page had, so another window's question is never written over
}
const holdsBack = (i) => !/^(too_short|near_limit)/.test(String(i)) && String(i) !== "markup";   // a problem the export refuses for (task_answers.export): a short answer, one near its limit or a mark goes as it is
function answerRow(j, q) {                                                          // one question: its answer, its length, its problems, its facts
  const sent = !!j.locked;                                                          // submitted: the answers went out as they are, read only
  const key = `qa-${j.id}-${q.id}`;                                                 // the answer box
  const n = UI.typed[key] !== undefined ? qCount(UI.typed[key], q.unit) : q.count;  // its length as typed
  const counter = h("span", { class: "chip" + (n > q.limit ? " bad" : ""), text: qCountText(n, q) });
  const limits = [...new Set([...(q.unit === "words" ? [100, 150, 200, 250, 300, 500] : [300, 500, 700, 800, 1000, 1500, 2000]), q.limit])].sort((a, b) => a - b);   // a limit is chosen, never typed
  const limitPick = h("select", { class: "sel sm", "aria-label": t("Limit"), onchange: (e) => saveQuestions(j, (j.questions || []).map((x) => (x.id === q.id ? { ...x, limit: Number(e.target.value) } : x))) },
    limits.map((l) => h("option", { value: String(l), selected: l === q.limit || null, text: String(l) })));   // the number alone: the count beside it names the unit
  const box = h("textarea", { "data-key": key, rows: 6, readonly: sent || null, placeholder: t("The answer appears here. You can also write it yourself."),
    oninput: (e) => { counter.textContent = qCountText(qCount(e.target.value, q.unit), q); counter.classList.toggle("bad", qCount(e.target.value, q.unit) > q.limit); },   // the count as it is typed
    onchange: (e) => act("/api/v1/jobs/questions/edit", { job: j.id, id: q.id, answer: e.target.value }).then(() => forget(key)) });   // saved and checked when the box is left
  box.value = UI.typed[key] !== undefined ? UI.typed[key] : q.answer || "";         // the words survive a redraw
  return h("article", { class: "qa" },
    h("div", { class: "qa-head" }, h("b", { text: q.text }), counter, sent ? null : limitPick,
      sent ? null : h("button", { class: "btn sm quiet", type: "button", onclick: () => saveQuestions(j, (j.questions || []).filter((x) => x.id !== q.id), t("Question removed.")) }, icon("close", 15), t("Remove the question"))),   // said in words; one undo step: its note's Undo brings it back with its answer
    box,
    (q.issues || []).length ? h("ul", { class: "problist" }, q.issues.map((i) => h("li", { class: "lit " + (holdsBack(i) ? "bad" : "warn"), text: issueWords(i) }))) : null,   // what keeps it home in red; a short answer or a mark, a note
    (q.cited || []).length ? h("p", { class: "hint", text: t("From your facts: {names}", { names: q.cited.map((c) => c.title).filter(Boolean).join(", ") }) }) : null,
    h("div", { class: "qa-keys" },
      sent ? null : h("button", { class: "btn sm", disabled: !agentOn() || task("answers:" + j.id).state === "running" || null, onclick: () => act("/api/v1/jobs/questions/write", { job: j.id, ids: [q.id] }) }, icon("refresh"), t("Write this one again")),
      q.answer ? h("button", { class: "btn sm", onclick: () => navigator.clipboard.writeText(q.answer).then(() => toast(t("Copied."), null, "done")) }, icon("copy"), t("Copy")) : null));
}
function questionsSaid(r) {                                                         // what a paste or a file of a form's questions brought, in its own tone (questions all there said "0 questions added." as a success)
  if (!r.added) { toast(tn(r.there || 0, "This question is there already.", "These questions are there already."), null, "info"); return; }   // nothing new: a state, not a success
  const words = [tn(r.added, "{n} question added.", "{n} questions added."),        // what came in
    r.there ? tn(r.there, "{n} was there already.", "{n} were there already.") : "",   // and what the job held already
    r.assumed ? tn(r.assumed, "{n} had no limit: set to the usual one, change it beside the count.", "{n} had no limit: set to the usual one, change it beside each count.") : ""];
  toast(words.filter(Boolean).join(" "), r.step ? { words: t("Undo"), run: () => undoOnly(r.step) } : null, "done");   // one undo step, as every write's note offers it
}
function questionsCard(j) {                                                         // the questions a form asks, with their limits, answered from the facts
  const qs = j.questions || [], tk = task("answers:" + j.id), busy = tk.state === "running";   // the questions, their task
  const add = h("form", { class: "qa-add", onsubmit: async (e) => { e.preventDefault();       // the form's questions, pasted as it shows them
    const text = String(UI.typed["qa-new"] || "").trim(); if (!text) { toast(t("Paste the questions first.")); return; }
    const r = await act("/api/v1/jobs/questions/paste", { job: j.id, text });          // read with their limits by the server
    if (r) { forget("qa-"); questionsSaid(r); } } },                               // what came in, what was there already, a limit the form did not show
    h("label", { class: "field wide" }, h("span", { text: t("The form's questions, as it shows them") }),
      h("textarea", { "data-key": "qa-new", rows: 3, placeholder: t("1. Why this company? (700 characters)"), oninput: (e) => { UI.typed["qa-new"] = e.target.value; },
        ondragover: (e) => e.preventDefault(), ondrop: (e) => { const f = e.dataTransfer.files[0]; if (f) { e.preventDefault(); e.stopPropagation(); questionsFromFile(j.id, f); } } })),   // a screenshot dropped on the box, and only here: the page's own drop would start a run with it
    h("div", { class: "qa-keys" }, h("button", { class: "btn", type: "submit" }, icon("check"), t("Read the questions")),
      h("button", { class: "btn", type: "button", onclick: () => { UI.formFor = j.id; $("formpick").click(); } }, icon("upload"), t("Read from a screenshot or a file")),
      !qs.length && /[가-힣]/.test(`${j.posting_head || ""}${j.role || ""}`) ? h("button", { class: "btn", type: "button",   // a Korean posting that lists no questions: the ones a Korean form asks most
        onclick: async () => { const r = await act("/api/v1/jobs/questions/paste", { job: j.id, usual: true }); if (r) questionsSaid(r); } }, icon("plus"), t("Add the usual questions")) : null));   // its API twin: questions/paste with usual
  return h("section", { class: "qcard", "aria-label": t("Application questions") },   // inside the job's tab: no box of its own
    h("div", { class: "card-h" }, h("h3", { text: qs.length ? tn(qs.length, "{n} question", "{n} questions") : t("No questions yet") }), sentLine(agentOn()),   // a name before the chip that says where they go
      busy ? pill("busy", t("Writing {done} of {total}", { done: (tk.done || 0) + 1, total: tk.total || qs.length })) : null),
    qs.map((q) => answerRow(j, q)), j.locked ? null : add,                         // a submitted application takes no new question
    qs.length && !agentOn() && !j.locked ? h("div", { class: "band info" }, h("p", { text: t("Writing the answers needs the agent. You can write them yourself in the boxes.") }),   // why the writing keys wait
      h("button", { class: "btn small", onclick: () => openAgentMenu(), text: t("Turn on the agent") })) : null,
    qs.length ? h("div", { class: "nextkeys" },
      j.locked ? null : h("button", { class: "btn primary", disabled: busy || !agentOn() || null, onclick: () => act("/api/v1/jobs/questions/write", { job: j.id }) }, icon("edit"), qs.some((q) => q.answer) ? t("Write every answer again") : t("Write the answers")),
      qs.some((q) => q.answer) ? h("button", { class: "btn", onclick: () => navigator.clipboard.writeText(qs.filter((q) => q.answer).map((q, i) => `${i + 1}. ${q.text}\n\n${q.answer}`).join("\n\n")).then(() => toast(t("Copied."))) }, icon("copy"), t("Copy all")) : null,
      qs.some((q) => q.answer) ? h("button", { class: "btn", disabled: qs.some((q) => (q.issues || []).some(holdsBack)) || null, title: qs.some((q) => (q.issues || []).some(holdsBack)) ? t("An answer still needs your fix. Its problems are under it.") : null, onclick: async () => { const r = await act("/api/v1/jobs/questions/export", { job: j.id }); if (r && r.exported && r.exported.length) toast(t("Saved to the Desktop: {name}", { name: r.exported[0] }), null, "done"); } }, icon("download"), t("Save to the Desktop")) : null) : null,   // refused while an answer has a problem: the key says so by waiting
    tk.state === "error" ? band(tk.error.code, { retry: () => act("/api/v1/jobs/questions/write", { job: j.id }) }) : null);
}
function jobDetail(j, phone) {                                                      // one application: its head, its tabs and the part open (on a phone, the way back to the list)
  const f = fitOf(j.id);                                                            // its fit
  const tk = task("tailor:" + j.id);                                                // the tailor task
  const run = task("autopilot").state === "running";                                // a whole run goes now
  const noCareer = (S.problems || []).includes("no_record");                         // no role, school, project or activity among the facts: a run for this job is refused (autopilot.start)
  const tab = ["fit", "docs", "questions", "interview", "progress"].includes(UI.jobTab) ? UI.jobTab : "fit";  // the part shown
  const parts = [["fit", "Fit", 0], ["docs", "Documents", 0], ["questions", "Application questions", (j.questions || []).length], ["interview", "Interview", 0],
    ["progress", "Progress", (j.reminders || []).filter((r) => !r.done).length]];   // the job's parts, with a count where one asks for attention
  const keys = (e) => {                                                             // arrows, Home and End move between the parts, as the inspector's tabs do
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
    e.preventDefault();
    const i = parts.findIndex(([k]) => k === tab), n = parts.length;
    UI.jobTab = parts[e.key === "Home" ? 0 : e.key === "End" ? n - 1 : (i + (e.key === "ArrowRight" ? 1 : n - 1)) % n][0]; render();
    const b = $("jtab-" + UI.jobTab); if (b) b.focus();                             // the keyboard follows
  };
  const tabs = h("div", { class: "tabs jtabs", role: "tablist", "aria-label": t("This job"), onkeydown: keys }, parts.map(([k, w, n]) =>
    h("button", { role: "tab", id: "jtab-" + k, "aria-controls": "jpane", "aria-selected": tab === k ? "true" : "false", tabindex: tab === k ? "0" : "-1",
      onclick: () => { UI.jobTab = k; render(); } }, icon(JOB_TAB_ICON[k] || "file"),
      k === "questions" ? [h("span", { class: "w-l", text: t(w) }), h("span", { class: "w-s", text: t("Questions") })] : t(w),   // a phone shows the short name: five tabs on one row
      n ? h("span", { class: "chip count", text: String(n) }) : null)));
  return h("section", { class: "jobdetail paper", "aria-label": t("Fit to {job}", { job: jobName(j) }) },
    phone ? h("div", { class: "jd-back" }, h("button", { class: "btn sm quiet", type: "button", onclick: () => { UI.jobPhone = false; UI.ivWide = false; localStore("offerowl-ivwide", ""); render(); } }, icon("back"), t("All applications"))) : null,   // back to the list: a phone's, or the wide view's
    h("header", { class: "jd-head" },
      mono(j.company || "", "lg", j.stage),                                          // the company's mark, in its stage's colour ("?" with none)
      h("div", { class: "jd-title" },
        h("div", { class: "jd-name" }, h("h2", {}, noCompany(j) ? h("button", { class: "linkish missing", type: "button", "data-key": "jd-company", onclick: () => fillCompany(j.id), text: companyOf(j) }) : companyOf(j)),   // the name, and on its line where it stands and how it fits: never pushed off by a long role; a missing one opens its field
          h("button", { class: "pillkey", type: "button", onclick: () => { UI.jobTab = "progress"; render(); }, title: t("Progress") }, stagePill(j)),   // where it stands, opening its progress
          f && !(f.lines || []).length ? null                                        // no line of the posting could be rated: no score to show (the Fit tab says why)
            : h("div", { class: "jd-score", role: "img", "aria-label": t("Fit {n} of 100", { n: f ? f.score : 0 }) }, h("span", { class: "hint", text: t("Fit") }),
              h("b", { text: String(f ? f.score : "…") }), h("small", { text: "/ 100" }))),
        j.role ? h("span", { class: "ro", text: j.role }) : null),
      h("span", { class: "grow" }),
      h("div", { class: "jd-acts" },
        // with no job held among the facts the run is refused (it was sent, refused 400 and said in a toast): the key waits,
        // its reason beside it, and nothing is sent
        !j.locked && noCareer ? h("span", { class: "hint docwhy", "data-key": "job-make-why", text: ((S.facts || {}).counts || {}).kept ? t("No job you held is kept yet") : t("No facts kept yet") }) : null,
        j.locked ? h("button", { class: "btn", type: "button", onclick: () => { UI.doc = "resume"; if (j.locked.lang) UI.docLang = j.locked.lang; go("documents"); }, text: t("See what was sent") })   // in the language it went in   // submitted: its documents are the sent copies, kept as they went
        : h("button", { class: j.stage === "result" || tab === "interview" || tab === "progress" || noCareer ? "btn" : "btn primary", "data-act": "job-make", disabled: tk.state === "running" || run || noCareer || null, onclick: () => makeForJob(j.id),   // the main key, unless the tab has its own (Practice, Remind me) or the application ended: one main key in sight
          text: run ? t("A run is going") : t("Make this job's documents") }))),
    todayBand(j, tab),                                                              // a round today: its hour, the time left, its call's link; once it ends, the questions to write down
    tabs,
    h("div", { class: "jd-body", role: "tabpanel", id: "jpane", "aria-labelledby": "jtab-" + tab }, tab === "fit" ? fitPart(j, f) : tab === "docs" ? docsPart(j, tk) : tab === "questions" ? questionsCard(j)
      : tab === "interview" ? interviewPart(j) : progressPart(j)));
}
function fitPart(j, f) {                                                            // the posting line by line: a row each, its evidence when opened
  if (!f || f.error) return h("p", { class: "hint", text: t("Working out the fit…") });   // loading, or refused for now (asked again with the next revision)
  const again = !f.lines.length ? h("textarea", { name: "posting", "data-key": `fit-posting-${j.id}`, rows: 5, class: "short", placeholder: t("Paste the part of the posting with its duties and requirements.") }) : null;   // the box, made first so its note can stand under it
  if (!f.lines.length) return h("form", { class: "posting-again", novalidate: true, onsubmit: async (e) => { e.preventDefault();   // no line found: the part with the duties pasted here, read again at once
      const box = e.target.elements.posting, v = box.value.trim();
      if (v.length < 20) { fieldNote(box, t("Paste the part of the posting with its duties and requirements.")); return; }   // said under the box, in the panel's words
      if (await act("/api/v1/jobs/posting", { job: j.id, posting: v }, t("The posting is read again."))) forget(`fit-posting-${j.id}`); } },
    h("p", { class: "hint", text: t("Offerowl found no duty or requirement lines in this posting. Paste the part with the duties and requirements.") }),
    h("label", { class: "field" }, h("span", { text: t("The posting's duties and requirements") }), again, noteOf(again)),   // and under it the note its words still have through a redraw
    h("div", { class: "part-keys" }, h("button", { class: "btn primary", type: "submit", text: t("Read the posting again") }), sentLine(false)));
  const want = ["strong", "weak", "none"].includes(UI.fitFilter) ? UI.fitFilter : "all";   // the rating shown
  const lines = f.lines.map((ln, i) => ({ ln, i })).filter(({ ln }) => want === "all" || ln.rating === want);   // the lines of that rating, with their place
  const groups = [];                                                                // the posting's own sections, in its order
  for (const x of lines) { const g = groups[groups.length - 1]; if (g && g.sec === (x.ln.section || "")) g.items.push(x); else groups.push({ sec: x.ln.section || "", items: [x] }); }
  return h("div", { class: "fitpart" },
    h("div", { class: "fit-viz" },                                                  // the posting's lines by how well the evidence answers them (the score is in the head)
      segBar(["strong", "weak", "none"].map((k) => ({ n: f.counts[k] || 0, words: t(RATING_WORD[k]), color: RATING_COLOR[k] })), { label: t("The posting's lines"), id: "fit-" + j.id })),
    h("div", { class: "fit-tools" },
      h("div", { class: "seg", "aria-label": t("Show") }, [["all", t("All {n}", { n: f.lines.length })], ...["strong", "weak", "none"].map((k) => [k, t(RATING_COUNT[k], { n: f.counts[k] })])].map(([k, w]) =>
        h("button", { "aria-pressed": want === k ? "true" : "false", onclick: () => { UI.fitFilter = k; render(); } }, k !== "all" ? h("span", { class: "lit " + RATING_CLS[k], "aria-hidden": "true" }) : null, w))),
      sentLine(false, t("Each line of the posting, rated by the evidence in your profile. Worked out on this PC by words; no agent is asked."))),   // worked out here: the state as the other parts mark it, its sentence on the hover
    groups.map((g) => h("section", { class: "fl-group", "aria-label": g.sec || t("The posting, line by line") },
      g.sec ? h("h3", { class: "fl-sec", text: g.sec }) : null,
      h("ul", { class: "fl-rows" }, g.items.map(({ ln, i }) => fitLine(j, ln, i))))),
    lines.length ? null : h("p", { class: "hint", text: t("No line of this kind.") }),
    f.gaps.length && want !== "strong" ? h("div", { class: "band gaps" }, h("b", {}, h("span", { class: "lit bad", "aria-hidden": "true" }), t("Gaps")),
      f.gaps.some((g) => /\s/.test(g)) ? h("ul", {}, f.gaps.filter((g) => /\s/.test(g)).map((g) => h("li", { text: g }))) : null,   // a requirement in words, one a line
      f.gaps.some((g) => !/\s/.test(g)) ? h("div", { class: "gap-words" }, f.gaps.filter((g) => !/\s/.test(g)).map((g) => h("span", { class: "chip", text: g }))) : null) : null);   // a single term (UNIX, gcc): side by side; no advice under them (B-17)
}
function fitLine(j, ln, i) {                                                        // one line of the posting: its rating and words; its evidence when opened
  const key = `${j.id}|${i}`, open = UI.lineOpen === key;                          // which line is open
  const n = ln.evidence.length;                                                     // how much evidence speaks to it
  return h("li", { class: "fl" + (open ? " open" : "") },
    h("button", { class: "fl-row", type: "button", "aria-expanded": open ? "true" : "false", onclick: () => { UI.lineOpen = open ? null : key; render(); } },
      pill(RATING_CLS[ln.rating], t(RATING[ln.rating])), h("span", { class: "fl-txt", text: ln.text }),
      h("span", { class: "fl-n", text: !n ? t("No evidence") : ln.rating === "none" ? tn(n, "{n} source, not enough", "{n} sources, not enough") : tn(n, "{n} source", "{n} sources") })),   // a line not met says its sources fall short
    open ? h("div", { class: "fl-ev" }, n ? ln.evidence.slice(0, 3).map((e) => h("div", { class: "note" }, h("q", { text: unmarked(e.quote) }),
      h("span", { class: "from", text: [WHERE[e.where] ? t(WHERE[e.where]) : e.where, e.file ? t("From {file}", { file: e.file }) : ""].filter(Boolean).join(", ") })))
      : h("p", { class: "hint", text: t("No evidence in your profile covers this line.") }),
      ln.missing && ln.missing.length ? h("p", { class: "hint", text: t("Not shown anywhere: {words}", { words: ln.missing.join(", ") }) }) : null) : null);
}
function docsPart(j, tk) {                                                          // this application's documents: what each one holds now, and the key that opens it
  const ap = task("autopilot"), making = ap.state === "running" && ap.job === j.id;   // a run makes them now
  const iv = boardOf(j.id);                                                         // the interview kit's board (null while it loads)
  const qs = j.questions || [], answered = qs.filter((q) => q.answer).length;       // the form's questions and the answers written
  const built = (lang) => (j.builds || {})[lang] || {};                             // an edition's record, or nothing before its first PDFs
  const made = (n, one, many) => (n ? h("span", { class: "dp-v", text: tn(n, one, many) }) : h("span", { class: "dp-v none", text: t("Not made yet") }));   // a count, or that there is none
  const openDoc = (doc) => { UI.doc = doc; UI.sel = null; if (j.locked && j.locked.lang) UI.docLang = j.locked.lang;   // a submitted application opens in the language it went out in
    if (S.job !== j.id) { S.job = j.id; act("/api/v1/jobs/select", { job: j.id }); } go("documents"); };   // on the canvas, this job's edition
  const key = (fn, words) => h("button", { class: "btn sm", type: "button", onclick: fn, text: t(words || "Open") });   // a row's key: what it does, "Open" when there is something to open
  const row = (name, cells, fn, words) => h("div", { class: "dp", role: "row" }, h("b", { role: "rowheader", text: name }), cells, key(fn, words));   // one document: its name, a cell per language or one across, its key
  const langs = [["ko", t("Korean")], ["en", t("English")]];                        // the editions' columns
  const lk = j.locked && typeof j.locked === "object" ? j.locked : null;            // submitted and locked: the copies that went out
  const SENT_NAMES = { "resume.pdf": t("Resume"), "deck.pdf": t("Portfolio deck"), "cover.pdf": t("Cover letter") };
  if (lk) return h("div", { class: "docpart" },                                     // what went out, and the key that shows it
    h("div", { class: "band info", role: "status" }, h("p", { text: t("Submitted on {date} in {lang}: {names}. The copies are kept as they went.", { date: lk.at || "",
      lang: lk.lang === "en" ? t("English") : t("Korean"), names: Object.keys(lk.files || {}).filter((f) => SENT_NAMES[f]).map((f) => (lk.brought && lk.name && f === "deck.pdf" ? lk.name : SENT_NAMES[f])).join(", ") || t("no file") }) })),   // the documents that went out, by name: the workings kept beside them (.docx, .json) are not sent   // the head's key shows them
    h("div", { class: "docparts", role: "table", "aria-label": t("Documents") },   // what the application still has to do: its answers and its interview
      row(t("Application questions"), h("span", { class: "dp-v across" + (qs.length ? "" : " none"), text: qs.length ? t("{a} of {n} answered", { a: answered, n: qs.length }) : t("No questions yet") }),
        () => { UI.jobTab = "questions"; render(); }, qs.length ? "" : "Add questions"),
      row(t("Interview kit"), h("span", { class: "dp-v across" + (iv && iv.ready ? "" : " none"), text: !iv ? t("Reading the interview kit…") : iv.ready ? t("{q} questions, {s} scripts", { q: iv.counts.questions, s: iv.counts.scripts }) : t("Not made yet") }),
        () => { UI.jobTab = "interview"; render(); }, iv && !iv.ready ? "Make the kit" : "")));
  return h("div", { class: "docpart" },
    making ? h("div", { class: "band info", role: "status" }, pill("busy", t("A run is making these documents")),
      h("button", { class: "btn small", onclick: () => go("make"), text: t("Follow it on Make") })) : null,
    tk.state === "running" ? h("div", { class: "band info", role: "status" }, pill("busy", t(STEP_WORDS[tk.step] || "Working"))) : null,   // tailored from the cover letter's tab
    h("div", { class: "docparts", role: "table", "aria-label": t("Documents") },
      h("div", { class: "dp head", role: "row" }, h("span", { role: "columnheader", text: t("Document") }), langs.map(([, w]) => h("span", { role: "columnheader", text: w })), h("span", { "aria-hidden": "true" })),
      row(t("Resume"), langs.map(([l]) => made(built(l).pages, "{n} page", "{n} pages")), () => openDoc("resume")),
      row(t("Portfolio deck"), langs.map(([l]) => made(built(l).slides, "{n} slide", "{n} slides")), () => openDoc("deck")),
      row(t("Cover letter"), langs.map(([l]) => made((built(l).cover || {}).pages, "{n} page", "{n} pages")), () => openDoc("cover"),
        langs.some(([l]) => (built(l).cover || {}).pages) ? null : "Write it"),   // not made yet: the key says what it leads to
      row(t("Application questions"), h("span", { class: "dp-v across" + (qs.length ? "" : " none"), text: qs.length ? t("{a} of {n} answered", { a: answered, n: qs.length }) : t("No questions yet") }),
        () => { UI.jobTab = "questions"; render(); }, qs.length ? "" : "Add questions"),
      row(t("Interview kit"), h("span", { class: "dp-v across" + (iv && iv.ready ? "" : " none"), text: !iv ? t("Reading the interview kit…") : iv.ready ? t("{q} questions, {s} scripts", { q: iv.counts.questions, s: iv.counts.scripts }) : t("Not made yet") }),
        () => { UI.jobTab = "interview"; render(); }, iv && !iv.ready ? "Make the kit" : "")),
    tk.state === "error" ? band(tk.error.code, { retry: () => tailorJob(j.id) }) : null,
    tk.state === "done" && tk.result && (tk.result.stopped || []).length ? band("agent_stopped", { retry: () => tailorJob(j.id) }) : null);  // part of it did not come back: the same band, with a retry
}
const STEP_WORDS = { queued: "Starting", waiting_turn: "Waiting for the task before it to finish", writing_resume: "Writing the resume from your evidence", reviewing_depth: "Reviewing each item's depth", drawing_figures: "Drawing the figures from your evidence", analysis: "Ordering the resume for this job", asking_agent: "Asking the agent", matching_words: "Matching the posting by its words",  // what a running task is doing now
  typesetting_resume: "Typesetting the resume", writing_cover: "Writing the cover letter", typesetting_cover: "Typesetting the cover letter", interview_kit: "Making the interview questions",
  printing_deck: "Printing the portfolio deck", checking: "Checking the pages", previews: "Drawing the pages' pictures" };   // a build's last steps, said in the room its notes take (docs.js polishBand)
// A long kit action (the map made again, scenes added, a kit carried, scripts asked of the agent) takes seconds: its key says
// it is working from the click until the answer and takes no second click, and the application's other kit keys wait with it
// (three clicks sent three requests and made three undo steps). Kept in UI, not on the key: a poll draws the
// tab again meanwhile, and the key drawn anew is still busy.
const kitBusy = (jid) => (UI.kitBusy || {})[jid] || "";                            // what of the application's kit runs now ("" for nothing)
const kitBusyWords = (what) => ({ map: t("Making…"), scenes: t("Adding…"), carry: t("Bringing…"), scripts: t("Writing…") })[what] || "";   // a busy key's words, shorter than its own: the key keeps its width (kitKey)
async function kitWork(jid, what, run) {                                            // one long kit action of an application at a time; null when one runs already
  UI.kitBusy = UI.kitBusy || {};                                                    // per application
  if (UI.kitBusy[jid]) return null;                                                 // a second click while the first runs: nothing more is sent
  UI.kitBusy[jid] = what; render();                                                 // the key in its busy words at once
  try { return await run(); } finally { delete UI.kitBusy[jid]; render(); }        // free again, whatever the answer
}
function kitKey(jid, what, attrs, mark, words) {                                    // a kit action's key: its busy words while it runs, held while another of the application's runs
  const busy = kitBusy(jid), on = busy === what;                                    // what runs now, if anything; whether it is this key's own
  // its mark with its words, and its mark with the working words, in one cell, the other one unseen: the key keeps its idle
  // width while it works and the one in sight stays on its middle (the longer working words pushed the keys after it 22 to
  // 38 px along their row, or onto another row on a phone)
  return h("button", { ...attrs, disabled: busy || attrs.disabled || null, "aria-busy": on ? "true" : null },
    h("span", { class: "kk-words" }, h("span", { class: on ? "" : "on" }, icon(mark), words), h("span", { class: on ? "on" : "" }, icon(mark), kitBusyWords(what))));   // its own words, or the working ones
}
async function carryKit(jid) {                                                     // another application's kit brought in whole (src/interview/carry.py): one request a click, its Undo on the note
  const from = (UI.carryFrom || {})[jid];                                           // the application picked
  if (!from) return;                                                                // none picked: the key waits
  const r = await kitWork(jid, "carry", () => act("/api/v1/interview/carry", { job: jid, from }));
  if (!r) return;                                                                   // refused (the note says why: carried from there already, no kit), or a carry on its way already
  delete UI.carryFrom[jid];                                                         // brought: the picker starts empty again
  const n = (r.files || []).reduce((a, f) => a + (f.scenes || 0), 0), left = (r.left || []).length, same = r.same || 0;   // what came, what stayed behind, what was here before
  toast([tn(n, "Brought in {n} scene.", "Brought in {n} scenes."), left ? t("{n} about that company stayed there.", { n: left }) : "",   // what came, what stayed, what was here: a count of none is not said
    same ? tn(same, "{n} was here already.", "{n} were here already.") : ""].filter(Boolean).join(" "), r.step ? { words: t("Undo"), run: () => undoOnly(r.step) } : null, "done");   // with its Undo
  if (typeof boardReload === "function") boardReload(jid);                          // the board reads them
  render();                                                                         // the map with its new scripts
}
async function makeMap(jid, go) {                                                   // the question map made (again) from the documents: an undo step of its own, and what was made said
  const r = await kitWork(jid, "map", () => act("/api/v1/interview/kit", { job: jid, lang: docLang() }));
  if (!r) return;                                                                   // refused (the note says why), or a map on its way already
  if (go) { UI.jobTab = "interview"; UI.ivPart = "map"; }                           // the map itself, where it was made for
  toast(tn(r.questions, "Made the question map: {n} question.", "Made the question map: {n} questions."), r.step ? { words: t("Undo"), run: () => undoOnly(r.step) } : null, "done");
  if (typeof boardReload === "function") boardReload(jid);                          // the board reads it
  render();
}
function tailorJob(jid) {                                                           // one action for all three documents
  return act("/api/v1/jobs/tailor", { job: jid, lang: docLang(), theme: UI.theme, maxPages: pagesAsked(), cover: UI.cover, typeset: UI.typeset && !S.engine });
}

// ---------------------------------------------------------------- the interview studio's entry

function boardOf(jid) {                                                             // the studio's board of a job, per revision; the last one stands while a newer one loads
  const fam = `iv|${jid}|${docLang()}`, key = `${fam}|${rev()}`;                    // per revision: any task's step or autosave makes a new one
  UI.boards = UI.boards || {};                                                      // the last board of each job and language
  if (UI.docs[key] && !UI.docs[key].error) UI.boards[fam] = UI.docs[key];           // kept as the one to show next time
  if (!UI.docs[key]) {                                                              // fetched once per revision; the older revisions' copies go
    for (const k of Object.keys(UI.docs)) if (k.startsWith(fam + "|") && k !== key) delete UI.docs[k];
    getDoc(key, `/api/v1/jobs/${enc(jid)}/interview?lang=${docLang()}`);
  }
  return UI.docs[key] || UI.boards[fam] || null;                                    // null only the first time: a part on screen never gives way to "Reading…" for a newer board
}
function speech(text) {                                                             // a scripted line with its speech marks drawn as the interview view draws them
  const thought = (part) => {                                                       // one thought: stress, the key phrase and breaths
    const out = [];                                                                 // nodes
    const marks = /\s\/\s|==[^=]+==|\*\*[^*]+\*\*|`[^`]+`|\([^()A-Za-z]*[\uac00-\ud7a3][^()A-Za-z]*\)/g, cut = [];   // breath, key phrase, stress, code, a stage note (no Latin)
    let at = 0;                                                                     // how far the line is cut
    for (let m; (m = marks.exec(part));) {
      if (m[0][0] === "(" && m.index && !/\s/.test(part[m.index - 1])) { marks.lastIndex = m.index + 1; continue; }   // a gloss joined to its word is said, as kit.js reads it. Asked here: a pattern that looks behind stops the whole script in Safari before 16.4
      cut.push(part.slice(at, m.index), m[0]); at = marks.lastIndex;                // the words before it, then the mark
    }
    cut.push(part.slice(at));                                                       // the words after the last one
    cut.forEach((p) => {
      if (p === " / ") out.push(" ", h("span", { class: "br", "aria-hidden": "true", text: "/" }), " ");  // a short breath: a faint slash
      else if (/^==[^=]+==$/.test(p)) out.push(h("mark", { class: "hl" }, thought(p.slice(2, -2))));   // the key phrase: its stress and breaths drawn too, never its marks
      else if (/^\*\*[^*]+\*\*$/.test(p)) out.push(h("strong", { text: p.slice(2, -2) }));         // stress
      else if (/^`[^`]+`$/.test(p)) out.push(h("code", { text: p.slice(1, -1) }));                  // a command or a file name, in its own letters
      else if (/^\([^()A-Za-z]*[\uac00-\ud7a3][^()A-Za-z]*\)$/.test(p)) out.push(h("span", { class: "dir", text: p }));   // a stage note in Korean brackets: not spoken, in grey as the kit draws it
      else if (p) out.push(document.createTextNode(p));                             // plain words
    });
    return out;                                                                     // for the thought's line
  };
  const parts = String(text || "").split(/\s+\/\/\s*/).filter((p) => p.trim());     // ' // ' ends a thought
  return parts.length > 1 ? parts.map((p) => h("span", { class: "th" }, thought(p))) : thought(parts[0] || "");  // a line per thought
}
const JOB_TAB_ICON = { fit: "check", docs: "file", questions: "edit", interview: "chat", progress: "clock" };   // each tab of an application, its mark
const RATING_WORD = { strong: "Met", weak: "In part", none: "Not met" };           // a rating in words, for the figures' legends (as Insights says it)
const RATING_COLOR = { strong: "var(--met-strong)", weak: "var(--met-weak)", none: "var(--met-none)" };   // its colour, as its lamp
const COVERAGE = { strong: "A script answers it", weak: "A script answers part of it", none: "No script yet", draft: "A draft by the agent answers it" };  // a question's lamp, in words
const COVERAGE_CLS = { strong: "ok", weak: "warn", none: "off", draft: "ai" };     // its lamp: a question with no script yet is still to do, not stopped
function roundSoon(j) {                                                             // a round less than a day away, or under way (src/interview/plan.py within_day): what is left is to practise
  const now = Date.now();
  return (j.rounds || []).some((r) => {
    const at = String(r.at || ""), when = Date.parse(at.includes("T") ? at : at + "T09:00");   // a day alone: a morning round
    return Number.isFinite(when) && when >= now - 3 * 36e5 && when <= now + 24 * 36e5;
  });
}
function interviewPart(j) {                                                         // an application's interview: its question board, then its scripts beside the one read, then the person's own materials
  const b = boardOf(j.id);                                                          // its board
  const practice = !!(b && b.ready && b.practice && b.practice.available);       // practice can start: the tab's main key
  const soon = roundSoon(j);                                                        // the round is within a day: practice leads, writing more steps back
  // the keys of the part in view only: the wide view and a window beside the search, the deck's print beside the deck, the
  // cue cards and scenes beside the scripts; Practice, the tab's main key, on every part but the practice and the talk.
  // Every part is drawn in the panel (kit.js, interview.js); only the print keys open the kit's printable pages
  const wideKeys = PHONE.matches ? null : [                                            // a phone shows one application alone already
    h("button", { class: "btn", type: "button", "data-key": "iv-wide", "aria-pressed": ivWide() ? "true" : "false", onclick: () => { UI.ivWide = !ivWide(); localStore("offerowl-ivwide", UI.ivWide ? "1" : ""); render(); } }, icon("wide"), t("Wide view")),
    h("button", { class: "btn", type: "button", onclick: () => window.open(`/?job=${enc(j.id)}&show=scripts`, "_blank", "noopener") }, icon("open"), t("Open in a window"))];   // the panel itself, on the scripts
  const keysFor = (part) => {                                                       // the part's keys; none at all when it has none (an empty row kept its gap)
    const ks = [b && b.ready && part === "search" ? wideKeys : null,                 // the scripts over the whole width, and in a window of their own: both stay in the panel
      b && b.ready && part === "deck" && b.deck && b.deck.available ? h("button", { class: "btn", onclick: () => openKit(j.id, "deck?lang=" + LANG) }, icon("slides"), t("Interview deck to print")) : null,   // the deck's printable pages in the panel's language
      b && b.ready && part === "map" && b.cue && b.cue.available ? h("button", { class: "btn", onclick: () => openKit(j.id, "cue") }, icon("copy"), t("Cue cards to print")) : null,
      b && b.ready && part === "map" ? kitKey(j.id, "map", { class: "btn", type: "button", "data-key": "iv-remake", onclick: () => makeMap(j.id, false) }, "map", t("Make the question map again")) : null,   // a map made before a fix keeps its old questions: made again from the documents
      b && b.ready && part === "map" && soon && S.agent.state === "ready" && b.counts.uncovered > 0 && task("scripts:" + j.id).state !== "running"   // within a day of the round: one plain key among the others
        ? kitKey(j.id, "scripts", { class: "btn", type: "button", "data-key": "iv-more", onclick: () => kitWork(j.id, "scripts", () => act("/api/v1/interview/scripts", { job: j.id, lang: docLang() })) }, "agent", t("Write 10 more scripts")) : null,
      b && b.ready && part === "map" ? addScenes() : null,                           // scripts written before, in the kit's markdown, beside the map they join (practice is a tab of its own: no second key for it)
      b && b.ready && part === "map" ? carryKeys() : null].flat().filter(Boolean);   // or everything another application's kit holds
    return ks.length ? h("div", { class: "part-keys" }, ks) : null;                // the row only with a key in it
  };
  const addScenes = () => kitKey(j.id, "scenes", { class: "btn", type: "button", "data-key": "iv-scenes", onclick: () => { if (kitBusy(j.id)) return; UI.scenesFor = j.id; $("scenepick").click(); } }, "upload", t("Add scenes you wrote"));   // scripts written before
  const carryKeys = () => {                                                         // another application's kit brought in whole: its scripts, deep dives and terms (src/interview/carry.py)
    const others = (S.jobs || []).filter((x) => x.id !== j.id && x.kit && !x.removed);   // the applications that have a kit
    if (!others.length) return null;                                                // nothing to bring
    UI.carryFrom = UI.carryFrom || {};                                              // the application picked, per application: a poll's redraw keeps it
    const from = others.some((x) => x.id === UI.carryFrom[j.id]) ? UI.carryFrom[j.id] : "";   // still one that has a kit
    const go = kitKey(j.id, "carry", { class: "btn", type: "button", "data-key": "iv-carry", disabled: !from || null, onclick: () => carryKit(j.id) }, "copy", t("Bring its scripts"));   // nothing is carried before an application is picked; a Korean posting turns its English scripts round, Korean on top
    const pick = h("select", { class: "input", "data-key": "iv-carry-from", "aria-label": t("Scripts of another application"), disabled: kitBusy(j.id) || null,
      onchange: (e) => { UI.carryFrom[j.id] = e.target.value; go.disabled = !e.target.value || !!kitBusy(j.id); } },
      h("option", { value: "", text: t("Pick an application") }),                    // no default: a click never merges a kit by accident
      others.map((x) => h("option", { value: x.id, selected: x.id === from || null, text: [x.company, x.role].filter(Boolean).join(" / ") || x.id })));
    return h("span", { class: "carry" }, pick, go);                                 // which application, then its key
  };
  const keys = null;                                                                 // before the kit: no keys over it (the empty state holds its own)
  if (!b || b.error) return h("div", { class: "ivpart" }, keys, h("p", { class: "hint", text: t("Reading the interview kit…") }), materialsPart(j));   // loading, or refused for now (never read as "no kit"); the materials need no kit
  if (!b.ready && UI.ivPart === "talk") return h("div", { class: "ivpart" }, keys, talkPart(j), materialsPart(j));   // a talk needs no question map
  if (!b.ready) return h("div", { class: "ivpart" }, h("div", { class: "empty glass" }, h("h3", { text: t("No interview kit for this job yet") }),
    h("p", { text: t("The question map comes from the posting and your resume, on this PC. Scripts are written by the agent.") }),
    h("div", { class: "part-keys" }, kitKey(j.id, "map", { class: "btn primary", type: "button", onclick: () => makeMap(j.id, true) }, "map", t("Make the question map")),   // the main key first: it works on this PC alone, with an icon as its neighbours have
      addScenes(),                                                                   // or the scripts written before, which make the map too
      carryKeys(),                                                                   // or another application's kit, carried whole
      h("button", { class: "btn", onclick: () => { UI.ivPart = "talk"; render(); } }, icon("slides"), t("Prepare a presentation")))), materialsPart(j));   // a talk the interviewers asked for, without the map
  const tk = task("scripts:" + j.id);                                                // the writing task, when one runs
  const writing = tk.state === "running";                                           // writing now
  const parts = [["search", t("Search the scripts"), "search", t("Search")], ["deck", t("Interview deck"), "slides", t("Deck")], practice ? ["practice", t("Practice"), "mic", t("Practice")] : null,
    ["map", t("Question map and scripts"), "map", t("Map")], ["talk", t("Presentation"), "chart", t("Presentation")]].filter(Boolean);   // practice when the kit has it; each with a phone's short name
  const part = parts.some(([k]) => k === UI.ivPart) ? UI.ivPart : soon && practice ? "practice" : "search";   // what the tab shows: the search view (practice within a day of the round), the deck, practice, the map and its scripts, or the talk
  const switcher = h("div", { class: "seg ivseg", role: "tablist", "aria-label": t("Interview") },
    parts.map(([k, w, ic, ws]) => h("button", { type: "button", role: "tab", "aria-selected": part === k ? "true" : "false", "aria-label": w, onclick: () => { UI.ivPart = k; render(); } },
      icon(ic), h("span", { class: "w-l", text: w }), h("span", { class: "w-s", text: ws }))));   // the whole name, or on a phone the short one: five parts on one row
  if (part === "talk") return h("div", { class: "ivpart" }, h("div", { class: "ivtop" }, switcher, keysFor(part)), talkPart(j), materialsPart(j));   // the presentation interview
  if (part !== "map") return h("div", { class: "ivpart" }, h("div", { class: "ivtop" }, switcher, keysFor(part)),
    part === "deck" ? ivDeck(j) : part === "practice" ? ivPractice(j) : ivKit(j),   // each drawn by the panel itself: the deck and practice (interview.js), the contents, the search and the scripts (kit.js)
    materialsPart(j));                                                              // and the person's own files for this job under them, as on every part
  return h("div", { class: "ivpart" }, h("div", { class: "ivtop" }, switcher, keysFor(part)),
    h("p", { class: "hint", text: (b.counts.own ? t("{q} likely questions, {u} without a script yet, {s} scripts, {own} scenes you added.", { q: b.counts.questions, u: b.counts.uncovered, s: b.counts.scripts, own: b.counts.own })   // the scenes the person added, counted where the note that took them said so
      : t("{q} likely questions, {u} without a script yet, {s} scripts.", { q: b.counts.questions, u: b.counts.uncovered, s: b.counts.scripts })) +
      (b.counts.drafted ? " " + t("{n} of them are drafts by the agent.", { n: b.counts.drafted }) : "") }),
    S.agent.state === "ready" && b.counts.uncovered > 0 && (!soon || writing) ? h("div", { class: "band info" },   // a submitted application still gets ready for its interview; within a day of the round the key sits with the others
      writing ? h("button", { class: "btn" + (practice ? " agent" : " primary"), type: "button", disabled: true }, icon("agent"), t("Writing…"))   // the agent writes: the task's own state holds the key
        : kitKey(j.id, "scripts", { class: "btn" + (practice ? " agent" : " primary"), type: "button", onclick: () => kitWork(j.id, "scripts", () => act("/api/v1/interview/scripts", { job: j.id, lang: docLang() })) }, "agent", t("Write 10 more scripts")),   // busy from the click until the task runs
      writing ? h("span", { class: "hint", role: "status", text: t("{done} of {total} written. The search view shows each one as it is finished.", { done: tk.done || 0, total: tk.total || 0 }) })
        : h("span", { class: "hint", text: t("The likeliest questions come first. It takes the agent about ten minutes.") })) : null,
    S.agent.state !== "ready" && b.counts.uncovered > 0 && b.scripts.length ? h("div", { class: "band offer" },   // scripts there, more to write: the agent writes them
      h("p", { text: t("The agent writes the scripts. Turn it on to write the rest.") }),
      h("button", { class: "btn small", type: "button", onclick: () => openAgentMenu() }, icon("agent"), t("Turn on the agent"))) : null,
    tk.state === "done" && tk.result && tk.result.stopped ? band("agent_stopped", { retry: () => act("/api/v1/interview/scripts", { job: j.id, lang: docLang() }) }) : null,
    tk.state === "error" ? band(tk.error.code, { retry: () => act("/api/v1/interview/scripts", { job: j.id, lang: docLang() }) }) : null,
    h("div", { class: "qboard" }, b.categories.map((c) => h("section", { class: "qcol glass", "aria-label": t(CATEGORY[c.kind] || c.kind) },
      h("div", { class: "card-h" }, h("h3", { text: t(CATEGORY[c.kind] || c.kind) }), h("span", { class: "chip count", text: String(c.questions.length) })),
      segBar([["strong", "var(--green)"], ["draft", "var(--orange)"], ["weak", "var(--amber)"], ["none", "var(--rule-2)"]].map(([k, color]) =>   // how many of its questions a script answers
        ({ n: c.questions.filter((q) => (q.coverage || "none") === k).length, words: t(COVERAGE[k]), color })).filter((x) => x.n), { label: t(CATEGORY[c.kind] || c.kind), id: "cov-" + c.kind, compact: true }),   // the kinds this column has: a legend of "0"s said nothing and wrapped one entry alone
      h("ol", {}, c.questions.slice(0, (UI.mapAll || {})[j.id + "|" + c.kind] || c.questions.length <= 6 ? c.questions.length : 5).map((q) => h("li", {}, h("span", { class: "lit " + (COVERAGE_CLS[q.coverage] || "off"), title: t(COVERAGE[q.coverage] || COVERAGE.none) }, h("span", { class: "sr", text: t(COVERAGE[q.coverage] || COVERAGE.none) })),
        h("span", { text: (b.languages && b.languages.note === "none" ? q.text : docLang() === "en" ? q.ask_en : q.ask_ko) || q.text })))),   // in the interview's language when it is the person's own
      // the rest of the column's questions, here: the key opened the search with an empty box, which lists no questions
      c.questions.length > 6 ? moreRow((UI.mapAll || {})[j.id + "|" + c.kind] ? t("Show fewer") : t("{n} more", { n: c.questions.length - 5 }),
        { run: () => { UI.mapAll = { ...(UI.mapAll || {}), [j.id + "|" + c.kind]: !(UI.mapAll || {})[j.id + "|" + c.kind] }; render(); } }) : null))),
    b.scripts.length ? scriptsPart(b.scripts, j) :
      h("div", { class: "empty glass" }, h("h3", { text: t("No scripts yet") }), h("p", { text: S.agent.state === "ready" ? t("Write scripts to let the agent answer the likeliest questions first.") : t("Scripts are written by the agent. Turn it on to draft them.") }),
        S.agent.state === "ready" ? null : h("div", { class: "part-keys" }, h("button", { class: "btn", type: "button", onclick: () => openAgentMenu() }, icon("agent"), t("Turn on the agent")))),   // the one fix, beside its words
    materialsPart(j));                                                              // the person's own files, under what the kit made
}

// ---------------------------------------------------------------- an application's own materials (apps/api/services/applications/materials.py): decks, notes, briefs, answers and code, kept as they came

const MAT_KINDS = /\.(pdf|pptx|docx|md|html|txt|py|png|jpe?g|heic|heif)$/i;       // what a job keeps: the server's own list (a .jpeg is kept as .jpg, an iPhone's .heic as a JPEG)
const MAT_MAX = 50 * 1000 * 1000;                                                   // bytes of one file, as the server caps it
const MAT_KIND = [["pdf", "PDF"], ["pptx", "PowerPoint"], ["docx", "Word"], ["md", "Markdown"], ["html", "Web page"], ["txt", "Text"], ["py", "Python"],  // each kind in words
  ["png", "Picture"], ["jpg", "Picture"]];
function matKind(k) { const x = MAT_KIND.find(([key]) => key === k); return x ? t(x[1]) : k; }   // a kind in the page's language
function matSize(n) {                                                               // a size as people say it: kilobytes, or megabytes with one decimal under ten
  if (n < 1000 * 1000) return t("{n} KB", { n: Math.max(1, Math.round(n / 1000)) });   // a few bytes still read as 1 KB
  return t("{n} MB", { n: (n / 1000 / 1000).toFixed(n < 10 * 1000 * 1000 ? 1 : 0) });
}
const matUrl = (jid, mid) => `/api/v1/jobs/${enc(jid)}/materials/${mid}`;          // one material's address
function materialsPart(j) {                                                         // the files the person brought in for this job: a place to drop them, then a row each
  const list = j.materials || [];                                                   // in the order they came
  const sending = UI.matSending && UI.matSending.job === j.id ? UI.matSending : null;   // an upload of this job in progress
  const zone = h("div", { class: "drop mat-drop", role: "group", "aria-label": t("Add materials") },
    h("strong", { text: sending ? t("Adding {done} of {total} files…", { done: sending.done, total: sending.total }) : t("Drop files here") }),
    h("span", { class: "hint", text: t("PDF, PowerPoint, Word, Markdown, HTML, text, Python, PNG or JPG, up to 50 MB each") }),
    h("button", { class: "btn", type: "button", disabled: sending || null, onclick: () => { UI.matFor = j.id; $("matpick").click(); } }, icon("upload"), t("Choose files")));
  const sec = h("section", { class: "mats", "aria-label": t("Your materials") },
    h("div", { class: "card-h" }, h("h2", { class: "scripts-h", text: t("Your materials") }), list.length ? h("span", { class: "chip count", text: String(list.length) }) : null, sentLine(false)),
    zone,
    list.length ? h("ul", { class: "mat-rows", "aria-label": t("Your materials") },   // the files: the columns' names, then a row each
      h("li", { class: "mt head", "aria-hidden": "true" }, h("div", { class: "mt-row" }, h("span", { text: t("Name") }), h("span", { text: t("Kind") }),
        h("span", { text: t("Size") }), h("span", { text: t("Added") }))),
      list.map((m) => matRow(j, m))) : null);
  sec.addEventListener("dragover", (e) => { if (e.dataTransfer && [...e.dataTransfer.types].includes("Files")) { e.preventDefault(); zone.classList.add("over"); } });   // files held over the part: they come here
  sec.addEventListener("dragleave", (e) => { if (!sec.contains(e.relatedTarget)) zone.classList.remove("over"); });   // moved away from the whole part
  sec.addEventListener("drop", async (e) => {                                       // dropped here: this job's materials, not a run of Make
    if (!e.dataTransfer || !e.dataTransfer.files.length) return;                    // not files
    e.preventDefault(); e.stopPropagation(); zone.classList.remove("over");         // the page's own drop would read them as your career files
    addMaterials(j.id, await droppedFiles(e.dataTransfer, /./, () => true));        // folders walked; each file's kind is checked when it is sent
  });
  return sec;
}
function matRow(j, m) {                                                             // one material: its name, kind, size and day; opened, its preview and its keys
  const key = `${j.id}|${m.id}`, open = UI.matOpen === key;                         // which one is open
  return h("li", { class: "mt" + (open ? " open" : "") },
    h("button", { class: "mt-row", type: "button", "aria-expanded": open ? "true" : "false", onclick: () => { UI.matOpen = open ? null : key; render(); } },
      h("b", { class: "mt-name", text: m.title }), h("span", { class: "mt-kind", text: matKind(m.kind) }),
      h("span", { class: "mt-size", text: matSize(m.size) }), h("span", { class: "mt-day", text: m.added })),
    open ? matView(j, m) : null);                                                   // the preview under its row
}
function matView(j, m) {                                                            // an open material: what to do with it, then what it holds
  const key = `mat|${j.id}|${m.id}|${m.sha256}`;                                    // its preview, fetched once
  if (!UI.docs[key]) getDoc(key, matUrl(j.id, m.id) + "/preview");                 // a deck takes a few seconds the first time
  return h("div", { class: "mt-view", role: "region", "aria-label": m.title },
    h("div", { class: "part-keys" },
      h("a", { class: "btn sm", href: matUrl(j.id, m.id), target: "_blank", rel: "noopener" }, icon("open"), t("Open the file")),   // the browser shows it, or saves it
      h("button", { class: "btn sm", type: "button", onclick: () => saveMaterial(j.id, m) }, icon("desktop"), t("Save to the Desktop")),   // the Desktop's own sign, as the Library and Export carry it
      h("button", { class: "btn sm quiet danger", type: "button", onclick: () => removeAct("/api/v1/jobs/materials/remove", { job: j.id, id: m.id }, t("Removed {name}.", { name: m.title })) }, t("Remove"))),
    matBody(j, m, UI.docs[key] || null));
}
function matBody(j, m, p) {                                                         // what a material holds, drawn by its kind; the person's words are always set as text
  if (!p) return h("p", { class: "hint", role: "status", text: t("Making the preview…") });   // on its way
  if (p.error || p.missing) return h("p", { class: "hint", text: { no_tools: t("Its pages cannot be shown on this PC. Open the file instead."),   // why, and the key above that still works
    too_large: t("This file is too large to show here. Open the file instead.") }[p.missing] || t("This file cannot be shown here. Open the file instead.") });
  const cut = p.cut ? h("p", { class: "hint", text: t("The preview shows the start of the file. Open the file to read it all.") }) : null;   // a long text file
  if (p.view === "pages") return [p.more ? h("p", { class: "hint", text: p.of > p.pages ? t("The preview shows the first {n} of {m} pages.", { n: p.pages, m: p.of })
    : t("The preview shows the first {n} pages.", { n: p.pages }) }) : null,
  h("div", { class: "shots" + (p.wide ? " deck" : "") }, Array.from({ length: p.pages }, (_, i) =>   // every page drawn, read as they load
    h("img", { src: `${matUrl(j.id, m.id)}/pages/${i + 1}.png`, loading: "lazy", alt: t("{doc}, page {n} of {m}", { doc: m.title, n: i + 1, m: p.of }) })))];
  if (p.view === "image") return h("img", { class: "mat-pic", src: matUrl(j.id, m.id), alt: m.title });   // the picture itself
  if (p.view === "text") return [h("textarea", { class: "mat-raw" + (m.kind === "py" ? " code" : ""), readonly: true, spellcheck: "false", "aria-label": m.title,   // as written, to read and copy
    rows: Math.min(18, Math.max(4, String(p.text || "").split("\n").length + 1)) }, p.text), cut];   // as tall as the file, up to a screenful; it scrolls past that
  if (p.view === "blocks") return [h("div", { class: "mat-doc" }, matBlocks(p.blocks)), cut];   // a note's headings, lists, tables and code
  if (p.view === "frame") return matFrame(m, p);                                    // a saved page that runs nothing, as tall as its page
  return null;                                                                      // a view this page does not know
}
// A saved page in its frame, as tall as the page between the frame's floor and ceiling (it scrolls inside past that: a
// three-line page stood in a 629 px frame). No script runs in it (the server took them out, the sandbox runs none), so it
// shares the panel's address as the live deck's frame does: its height can be read, and the panel's font reaches it
function matFrame(m, p) {
  const frame = h("iframe", { class: "mat-frame", sandbox: "allow-same-origin", title: m.title, srcdoc: p.html, referrerpolicy: "no-referrer" });
  const fit = () => {                                                               // the frame as tall as its page
    try {
      const d = frame.contentDocument; if (!d || !d.documentElement) return;       // not laid out yet
      frame.style.height = "0px";                                                   // its own height out of the measure: the page's alone
      frame.style.height = `${Math.ceil(d.documentElement.scrollHeight)}px`;        // the stylesheet's floor and ceiling bound it
    } catch (_) { frame.style.height = ""; }                                        // unreadable: the stylesheet's height
  };
  let wide = 0;                                                                     // the width it was fitted at
  frame.addEventListener("load", () => { fit(); try { frame.contentDocument.fonts.ready.then(fit); } catch (_) { /* no fonts to wait for */ } });   // once laid out, and again once its font is in
  if (typeof ResizeObserver === "function") new ResizeObserver(([e]) => { if (Math.round(e.contentRect.width) !== wide) { wide = Math.round(e.contentRect.width); fit(); } }).observe(frame);   // a new width wraps its lines anew: fitted again, never for its own height
  return frame;
}
function matBlocks(blocks) {                                                        // a note's blocks as text: headings, paragraphs, list items, tables, quotes, code and rules
  const out = [];                                                                   // the nodes in order
  let table = null;                                                                 // the table rows are going into
  for (const b of blocks || []) {                                                   // each block the server read
    if (b.t !== "row") table = null;                                                // a table ends where its rows do
    if (b.t === "h") out.push(h(b.n <= 2 ? "h3" : "h4", { text: b.text }));         // two sizes of heading are enough in a preview
    else if (b.t === "p") out.push(h("p", {}, linked(b.text)));                      // a paragraph, its links live
    else if (b.t === "li") out.push(h("div", { class: "mli", style: `--d:${b.depth || 0}` }, h("span", { class: "mk", "aria-hidden": "true", text: b.mark || "•" }), h("span", {}, linked(b.text))));   // a list item, stepped in by its depth
    else if (b.t === "quote") out.push(h("blockquote", {}, linked(b.text)));         // a quote
    else if (b.t === "code") out.push(h("pre", { class: "mat-code", "aria-label": t("Code") }, h("code", { text: b.text })));   // code as written, to read: a block of the page, not a box to type in
    else if (b.t === "hr") out.push(h("hr", {}));                                   // a rule between parts
    else if (b.t === "row") {                                                       // a table row
      if (!table) { table = h("table", {}); out.push(h("div", { class: "mtab" }, table)); }   // a table starts, in a box that scrolls when it is wide
      table.append(h("tr", {}, (b.cells || []).map((c) => h(b.head ? "th" : "td", { text: c }))));   // its cells
    }
  }
  return out;
}
async function addMaterials(jid, files) {                                           // files into a job's materials, one request each; what stayed out is said
  if (UI.matSending) { toast(t("Wait until the files are sent.")); return; }        // one send at a time
  if (!files.length) return;                                                        // nothing dropped
  const said = [];                                                                  // why a file stayed out, one sentence each
  const refused = (f, why) => said.push(why === "kind" ? t("{name} was not added: this kind of file is not kept.", { name: f.name })
    : why === "empty" ? t("{name} could not be added: the file is empty.", { name: f.name })
      : why === "large" ? t("{name} could not be added: it is larger than 50 MB.", { name: f.name })
        : why === "twin" ? t("{name}: the same file is in the list already.", { name: f.name })
          : why === "bytes" ? t("{name} was not added: it could not be read as a {kind} file.", { name: f.name, kind: (f.name.split(".").pop() || "").toUpperCase() })   // a corrupt or misnamed file of a kind that is kept
            : /^heic/.test(why) ? `${f.name}: ${errorText({ message: why })}`     // an iPhone's picture this computer cannot turn into a JPEG
              : t("{name} could not be added.", { name: f.name }));
  const take = [];                                                                  // what the server keeps
  for (const f of files) {                                                          // checked here first, so nothing is sent for nothing
    if (!MAT_KINDS.test(f.name)) refused(f, "kind"); else if (!f.size) refused(f, "empty"); else if (f.size > MAT_MAX) refused(f, "large"); else take.push(f);
  }
  UI.matSending = { job: jid, done: 0, total: take.length };                        // the drop zone says how far
  render();
  let added = 0;                                                                    // kept
  for (const f of take) {                                                           // in order
    try {
      const r = await postFile(`/api/v1/jobs/materials?job=${enc(jid)}`, f);        // the raw file and its own name, asked again while the server is busy
      const j = await r.json().catch(() => ({}));                                   // a refused upload may not answer with JSON
      const why = j.what || j.error;                                                // a refusal names it in what, a cap in error
      if (r.ok) added++; else refused(f, why === "material_kind" ? "kind" : why === "not_that_kind" ? "bytes" : why === "empty" ? "empty" : why === "material_duplicate" ? "twin" : r.status === 413 ? "large" : /^heic/.test(why || "") ? why : "");
    } catch (_) { refused(f, ""); }                                                 // the server stopped: the band says so
    UI.matSending.done++;                                                           // one more
    render();
  }
  UI.matSending = null;                                                             // done
  // the bold head is one sentence of what happened (the toast bolds up to the first " · "), then each refused file in a
  // sentence of its own with its reason (two at most, then how many more); a file name never lands in the bold part
  const head = added ? tn(added, "{n} file added.", "{n} files added.") : tn(said.length, "{n} file was not added.", "{n} files were not added.");
  const why = [...said.slice(0, 2), said.length > 2 ? tn(said.length - 2, "{n} more file was not added.", "{n} more files were not added.") : ""].filter(Boolean).join(" ");
  toast(why ? head + " · " + why : head, null, added ? (said.length ? "warn" : "done") : "bad");
  refresh();                                                                        // the list shows them
}
async function saveMaterial(jid, m) {                                               // a copy on the Desktop, byte for byte
  const r = await act("/api/v1/jobs/materials/export", { job: jid, id: m.id });     // refused when the file changed since it came in
  if (r && r.exported && r.exported.length) toast(t("Saved to the Desktop: {name}", { name: r.exported[0] }), null, "done");
}
const PLAIN_TITLE = /^(질문|문항|question|q)$/i;                                    // a Korean title that names no question ("### D1. 질문 / Tell me about yourself."), as kit.js reads it
const koTitle = (x) => (PLAIN_TITLE.test(String(x || "").trim()) ? "" : x);         // said only when it says something
function scriptsPart(list, j) {                                                     // the scripts: every title on the left, the one open read on the right, drawn as the search view's card
  const at = Math.min(Math.max(0, UI.scriptOpenJob === S.job ? UI.scriptOpen || 0 : 0), list.length - 1);   // the open one, within range: this application's own (another's place never carries over)
  const s = list[at];                                                               // its scenes
  const ko = LANG === "ko";                                                         // a Korean panel names the Korean title first, as the search view does
  const first = (x) => (ko ? x.title_ko || x.title_en : x.title_en || x.title_ko), second = (x) => (ko ? x.title_en : koTitle(x.title_ko) ? x.title_ko : "");   // the title, and the other language's under it
  const k = j ? ivKitView(j) : null;                                                // the search view's own cards, once the scripts are read
  const card = k ? k.view.card(s.id) : null;                                        // this script as the board draws it
  return h("section", { class: "scripts", "aria-label": t("Script cards") },
    h("h2", { class: "scripts-h", text: t("Script cards") }),
    h("nav", { class: "scriptlist paper", "aria-label": t("Script cards") }, list.map((x, i) => h("button", { class: "scriptrow", "aria-current": i === at ? "true" : "false",
      onclick: () => { UI.scriptOpen = i; UI.scriptOpenJob = S.job; render(); } },
      h("span", { class: "sid", text: x.id }), h("b", { text: first(x) }), second(x) && second(x) !== first(x) ? h("span", { class: "ro", text: second(x) }) : null,   // its number, the title, the other language's
      x.draft ? h("span", { class: "chip ai", text: t("Draft by the agent") }) : null))),
    card ? h("article", { class: "script paper", "aria-label": first(s) }, card) : h("article", { class: "script paper", "aria-label": first(s) },   // the cards are not read yet: the title and the key meanwhile
      h("div", { class: "t-en", text: first(s) }), s.key ? h("p", { class: "key" }, h("b", { text: t("Key") + " " }), speech(s.key)) : null,
      h("p", { class: "hint", role: "status", text: t("Reading the interview kit…") })));
}
// ---------------------------------------------------------------- the presentation interview (src/interview/talk.py): its brief, then its deck and script

function talkOf(jid) {                                                              // the job's talk: its brief, and the talk when made
  const tk = task("talk:" + jid);                                                   // a run changes it
  const key = `talk|${jid}|${rev()}|${tk.run || 0}|${tk.state || ""}`;              // fetched again after each run
  if (!UI.docs[key]) getDoc(key, `/api/v1/jobs/${enc(jid)}/talk`);
  return UI.docs[key] || null;                                                      // null while it loads
}
function talkDraft(jid, st) {                                                       // the form's words: what the person typed, else the brief as kept
  UI.talkDraft = UI.talkDraft || {};
  if (!UI.talkDraft[jid]) {                                                         // first drawn from the brief
    const b = (st && st.brief) || {};
    UI.talkDraft[jid] = { topics: (b.topics || []).map((x) => (typeof x === "string" ? x : x.title || "")).filter(Boolean).join("\n"),
      minutes: b.minutes || 30, when: b.when || "", format: b.format || "", request: b.request || "" };
  }
  return UI.talkDraft[jid];
}
function talkBrief(jid) {                                                           // the form as the API keeps it
  const d = UI.talkDraft[jid];
  const typed = String(d.minutes === undefined || d.minutes === null ? "" : d.minutes).trim();   // the minutes as typed: 0 was kept as 30 without a word while 9999 was refused
  return { topics: d.topics.split("\n").map((x) => x.trim()).filter(Boolean).map((title) => ({ title })), minutes: typed === "" ? null : Number.isFinite(Number(typed)) ? Number(typed) : typed,   // an empty box: the usual length; anything else as typed, for the server's check to say
    when: d.when.trim(), format: d.format.trim(), request: d.request.trim(), lang: docLang() };
}
async function talkMake(jid) {                                                      // keep the brief, then make the talk
  const kept = await act("/api/v1/interview/talk/brief", { job: jid, brief: talkBrief(jid) });
  if (kept) act("/api/v1/interview/talk", { job: jid, lang: docLang() });
}
function isoWeekAhead() {                                                           // a week from today as 2026-12-01: the panel's way of writing a day
  const d = new Date(Date.now() + 7 * 864e5);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
function talkPart(j) {
  const agentOn = !!(S.agent && S.agent.state === "ready");                          // the talk is the agent's to write                                                              // the brief on the left, the made talk beside it
  const st = talkOf(j.id);
  if (!st) return h("p", { class: "hint", text: t("Reading the presentation…") });
  const tk = task("talk:" + j.id), making = tk.state === "running";                 // a run in progress
  const d = talkDraft(j.id, st);
  const field = (label, k, attrs) => h("label", { class: "field" }, h("span", { text: label }),
    h(attrs.rows ? "textarea" : "input", { ...attrs, value: d[k], "data-key": `talk-${k}-${j.id}`, oninput: (e) => { d[k] = e.target.value; } }));
  const form = h("div", { class: "talk-brief card" }, h("h3", { text: t("What the interviewers asked for") }),
    field(t("Topics, one a line, in their order"), "topics", { rows: 4, placeholder: t("e.g. {x}", { x: st.preset === "portfolio_review"   // an example, marked as one: never read as filled in
      ? t("About me\nMy work and how I went about it\nThe hardest decision in it\nWhat I want to do in this role")   // a portfolio review's own
      : t("About me and my strengths\nMy experience and what I can do\nThe hardest problem I solved\nWhy this role, and my plan") }) }),
    h("div", { class: "talk-row" }, field(t("Minutes"), "minutes", { type: "number", min: 5, max: 120 }), field(t("Day and time"), "when", { placeholder: t("e.g. {x}", { x: isoWeekAhead() + " 14:00" }) }),   // a day a week from today: an example never in the past
      field(t("Format"), "format", { placeholder: t("e.g. {x}", { x: t("Presentation + Q&A, video call") }) })),
    field(t("Their words, pasted (optional)"), "request", { rows: 3 }),
    sendNote(t("Making the talk sends the brief, your evidence and the posting to the agent.")),
    h("div", { class: "part-keys" }, h("button", { class: "btn", disabled: making || null, onclick: () => act("/api/v1/interview/talk/brief", { job: j.id, brief: talkBrief(j.id) }, t("Saved.")) }, t("Save the brief")),
      h("button", { class: "btn primary", disabled: making || !agentOn || null, onclick: () => talkMake(j.id) }, icon("agent"), st.made ? t("Make the talk again") : t("Make the talk")),
      agentOn ? null : h("span", { class: "hint", text: t("The talk is written by the agent: turn it on first.") }),   // why the key waits, and the one fix beside it
      agentOn ? null : h("button", { class: "btn", type: "button", onclick: () => openAgentMenu() }, icon("agent"), t("Turn on the agent"))));
  const status = making ? h("div", { class: "band info", role: "status" }, h("span", { text: t("Making the talk: the agent writes from your evidence, then the slides are drawn and printed. It takes a few minutes.") }))
    : tk.state === "error" ? band(tk.error.code === "talk" ? "talk_failed" : tk.error.code, { retry: () => talkMake(j.id) }) : null;
  if (!st.made) return h("div", { class: "talk" }, status, form);
  // the script's own title line, in the frame below, gives the slides and the minutes: beside the keys only what needs a look
  const sum = [st.layout ? t("{n} layout defects.", { n: st.layout }) : "", st.pace ? t("{n} slides whose words do not fit their time.", { n: st.pace }) : ""].filter(Boolean).join(" ");
  return h("div", { class: "talk" }, status,
    h("div", { class: "part-keys" }, sum ? h("span", { class: "hint", text: sum }) : null,
      h("button", { class: "btn", onclick: () => openKit(j.id, "talk/deck.pdf") }, icon("slides"), t("Slides (PDF)")),
      h("button", { class: "btn", onclick: () => openKit(j.id, "talk/script.pdf") }, icon("file"), t("Script (PDF)")),
      h("button", { class: "btn", onclick: () => act("/api/v1/interview/talk/deliver", { job: j.id }).then((r) => { if (r && r.files) toast(t("On the Desktop: {names}", { names: r.files.join(", ") }), null, "done"); }) }, icon("desktop"), t("Save to the Desktop"))),
    ivTalkScript(j, st), form);                                                       // the script, drawn by the panel (interview.js)
}

const ivWide = () => { if (UI.ivWide === undefined) UI.ivWide = localStore("offerowl-ivwide") === "1"; return UI.ivWide; };   // the interview over the whole width, as last chosen in this browser
function ivKit(j) {                                                                 // the kit's contents, search and script cards, drawn by the panel itself (kit.js): no page of the kit's own in a frame
  const k = ivKitView(j);                                                           // made once per kit (interview.js)
  if (!k) return ivWait(ivKitData(j), t("Opening the interview kit…"));             // the scripts on their way, or why they could not come
  if (UI.kitAsk) { const q = UI.kitAsk; UI.kitAsk = null; requestAnimationFrame(() => { if (UI.kit === k) k.view.search(q); }); }   // a script asked for from the deck
  requestAnimationFrame(() => { if (UI.kit === k) k.view.attached(); });           // once it stands in the page: fitted to its room, its board where it stood
  return k.view.el;
}
async function openKit(jid, hash) {                                                 // the kit's own page, started when nothing answers there
  const tab = window.open("", "_blank");                                            // opened in the click itself: after the waits below the browser would block it
  if (tab) tab.opener = null;                                                       // the kit's page cannot reach back into this one
  const r = await act("/api/v1/interview/start", { job: jid });                     // started (or already up)
  if (!r || !r.started) { if (tab) tab.close(); toast(t("The interview kit could not start."), null, "bad"); return; }
  const to = `/kit/${enc(jid)}/` + (hash === "cue" ? "cue" : hash || "");          // the kit, at the panel's own address (web.py kit_proxy)
  if (to && tab) tab.location.href = to;                                            // the tab opened in the click
  else if (to) window.open(to, "_blank", "noopener");                               // a browser that gave none: a tab of its own now
  else if (tab) tab.close();                                                        // nothing to show
}

// ---------------------------------------------------------------- an application's progress: its stage, its next step, its reminders

function openApplication(jid, tab) {                                                // one application, opened in the list (on a phone, on its own)
  UI.jobsMode = "list"; UI.jobPhone = true; UI.lineOpen = null; if (tab) UI.jobTab = tab;   // its page
  if (S.job !== jid) { S.job = jid; act("/api/v1/jobs/select", { job: jid }); }     // the job in view everywhere: drawn at once, kept by the server
  render();                                                                         // drawn
  if (PHONE.matches) window.scrollTo({ top: 0, behavior: "instant" });              // on a phone it reads from its top
}
function stageDaysBack(j, reached) {                                                // the first stage whose day comes before the stage's before it (an import's guessed day, a typo)
  const days = reached.map((st) => [st, ((j.dates || {})[st] || "").slice(0, 10)]).filter(([, d]) => d);   // the days given, in the stages' order
  const i = days.findIndex(([, d], k) => k && d < days[k - 1][1]);
  return i < 0 ? null : h("p", { class: "hint warn", role: "note", text: t("The {a} day comes before the {b} day, so the {b} day is left out of the timeline and the charts.", { a: t(STAGE[days[i][0]]), b: t(STAGE[days[i - 1][0]]) }) });
}
// ---------------------------------------------------------------- an offer and its letter (apps/api/services/applications/offer.py)
const OFFER_DAYS = [["received", "Received"], ["reply_by", "Reply by"], ["start", "Start date"]];   // the offer's days
const OFFER_WORDS = [["salary", "Salary"], ["place", "Place of work"], ["probation", "Probation"], ["bonus", "Bonus"]];   // its terms in the person's words
const OFFER_POINT = { salary: "Salary", start: "Start date", place: "Place of work", probation: "Probation", bonus: "Bonus", side_jobs: "Side jobs", non_compete: "Non-compete",
  ip_assignment: "Inventions and IP", prior_ip: "Work made before", on_call: "On-call", signing: "Signing" };   // every point a letter is checked on (offer.checklist)
const OFFER_DEFECT = { names: "Names", dates: "Dates", amounts: "Amounts", blanks: "Blanks", signature: "Signature", pages: "Pages" };   // what makes the signing wrong
function saveOffer(j, k, v) { return act("/api/v1/jobs/offer", { job: j.id, offer: { [k]: v }, lang: LANG }); }   // one term kept: one undo step
function offerPart(j) {                                                             // the offer's terms, its letter and the letter's check
  const o = j.offer || {}, file = j.offer_file || {}, chk = file.check, tk = task("offer:" + j.id), busy = tk.state === "running";
  const check = () => act("/api/v1/jobs/offer/check", { job: j.id, lang: LANG });   // the letter against the terms and the person's wishes
  const quote = (x) => (x ? h("q", { class: "oq", text: x }) : null);              // the letter's own words
  const found = chk && chk.by === "agent" ? [                                       // what the agent found, each with the letter's words
    ...(chk.terms || []).filter((x) => x.same === false).map((x) => h("li", {}, h("b", { text: t(OFFER_POINT[x.key]) }), " ", t("The letter says {letter}; agreed {agreed}.", { letter: x.letter, agreed: x.agreed }), quote(x.quote))),
    ...(chk.clauses || []).map((x) => h("li", {}, h("b", { text: t(OFFER_POINT[x.kind]) }), " ", x.note, quote(x.quote))),
    ...(chk.defects || []).map((x) => h("li", {}, h("b", { text: t(OFFER_DEFECT[x.kind]) }), " ", x.note, quote(x.quote)))] : [];
  return h("section", { class: "offer", "aria-label": t("Offer") },
    h("div", { class: "card-h" }, h("h3", { text: t("Offer terms") }), busy ? pill("busy", t("Checking the letter")) : null),
    h("div", { class: "ofields" },
      OFFER_DAYS.map(([k, w]) => h("label", { class: "field" }, h("span", { text: t(w) }), dayField({ "data-key": `o-${j.id}-${k}` }, o[k] || "", (v) => saveOffer(j, k, v)))),
      OFFER_WORDS.map(([k, w]) => h("label", { class: "field" }, h("span", { text: t(w) }), h("input", { "data-key": `o-${j.id}-${k}`, value: o[k] || "", maxlength: 300,
        onchange: (e) => saveOffer(j, k, e.target.value.trim()) }))),               // kept when the box is left
      h("label", { class: "field wide" }, h("span", { text: t("Notes") }), h("textarea", { "data-key": `o-${j.id}-notes`, rows: 2, maxlength: 2000,
        onchange: (e) => saveOffer(j, "notes", e.target.value.trim()) }, o.notes || ""))),
    h("div", { class: "part-keys oletter" },
      h("span", { class: "hint", text: file.letter ? t("Letter: {name}, {day}", { name: file.letter.name, day: file.letter.at }) : t("No letter yet") }),
      h("span", { class: "grow" }),
      h("button", { class: "btn small", type: "button", onclick: () => { UI.letterFor = j.id; $("letterpick").click(); } }, icon("upload"), file.letter ? t("Another letter") : t("Add the letter")),
      h("button", { class: "btn small", type: "button", disabled: busy || null, onclick: check }, icon("check"), t("Check the offer"))),
    tk.state === "error" ? band(tk.error.code, { retry: check }) : null,
    found.length ? h("ul", { class: "ofound" }, found) : null,                      // differences, binding clauses, signing defects
    chk && chk.stopped ? h("p", { class: "hint", text: t("The agent stopped part way. The checklist below is from the letter's words.") }) : null,
    chk ? h("table", { class: "otable" },                                            // every point, with what was agreed, what the person wants and where the letter speaks of it
      h("thead", {}, h("tr", {}, [t("Point"), t("Agreed"), t("You want"), t("In the letter")].map((x) => h("th", { scope: "col", text: x })))),
      h("tbody", {}, (chk.checklist || []).map((r) => h("tr", {}, h("th", { scope: "row", text: t(OFFER_POINT[r.key] || r.key) }), h("td", { "data-label": t("Agreed"), text: r.agreed || "" }), h("td", { "data-label": t("You want"), text: r.wanted || "" }),
        h("td", { "data-label": t("In the letter") }, (r.lines || []).map((x) => h("span", { class: "oline", text: x }))))))) : null);   // each cell names its column where a phone stacks them
}
async function letterFromFile(jid, f) {                                             // the offer letter or contract, kept and read as text on the server
  toast(t("Reading the letter..."));
  try {
    const r = await postFile(`/api/v1/jobs/offer/letter?job=${enc(jid)}`, f);      // the raw file and its own name
    const j = await r.json().catch(() => ({}));
    if (r.ok) toast(t("Letter kept: {name}", { name: f.name }), null, "done");
    else toast(errorText({ message: j.what || j.error || "unexpected", info: j, status: r.status }), null, "bad");   // why, in the words a refusal has
  } catch (_) { toast(t("The file could not be sent. Try again."), null, "bad"); }
  refresh();                                                                        // the block shows it
}
// ---------------------------------------------------------------- the mails around an application (apps/api/services/applications/mail.py)
const MAIL_KIND = { application: "Application", follow_up: "Follow-up", thank_you: "Thank-you", answers: "Answers" };   // what a mail is for
function mailPart(j) {                                                              // one mail of a kind: drafted, edited, copied, saved to the Desktop
  const kind = MAIL_KIND[(UI.mailKind || {})[j.id]] ? UI.mailKind[j.id] : Object.keys(MAIL_KIND).find((k) => (j.mails || {})[k]) || "application";   // the kind in view: the one picked, else the first drafted
  const m = (j.mails || {})[kind], tk = task("mail:" + j.id), busy = tk.state === "running";
  const draft = () => { forget(`m-${j.id}-${kind}-`); return act("/api/v1/jobs/mail", { job: j.id, kind }); };   // the words typed give way to the new draft; its language is the posting's
  const edit = debounce(() => {                                                     // the person's own words, checked as a drafted mail is
    const sub = document.querySelector(`[data-key="m-${CSS.escape(j.id)}-${kind}-subject"]`), body = document.querySelector(`[data-key="m-${CSS.escape(j.id)}-${kind}-body"]`);
    if (sub && body) act("/api/v1/jobs/mail/edit", { job: j.id, kind, subject: sub.value, body: body.value });
  }, 900);
  const held = m ? (m.issues || []).filter((i) => !String(i).startsWith("too_long")) : [];   // what the Desktop's copy waits for
  return h("section", { class: "mail", "aria-label": t("Mail") },
    h("div", { class: "card-h" }, h("h3", { text: t("Mail") }), busy ? pill("busy", t("Drafting")) : null),
    h("div", { class: "seg mailkinds", role: "group", "aria-label": t("Mail") }, Object.keys(MAIL_KIND).map((k) =>
      h("button", { type: "button", "aria-pressed": k === kind ? "true" : "false", onclick: () => { UI.mailKind = { ...(UI.mailKind || {}), [j.id]: k }; render(); } }, t(MAIL_KIND[k]),
        (j.mails || {})[k] ? h("span", { class: "lit ok", "aria-hidden": "true" }) : null))),   // a kind drafted already
    m ? [h("label", { class: "field wide" }, h("span", { text: t("Subject") }), h("input", { "data-key": `m-${j.id}-${kind}-subject`, value: m.subject || "", maxlength: 200, oninput: edit })),
      h("label", { class: "field wide" }, h("span", { text: t("Body") }), h("textarea", { "data-key": `m-${j.id}-${kind}-body`, rows: 9, maxlength: 12000, oninput: edit }, m.body || "")),
      (m.issues || []).length ? h("ul", { class: "problist" }, m.issues.map((i) => h("li", { class: "lit " + (String(i).startsWith("too_long") ? "warn" : "bad"), text: issueWords(i) }))) : null] : null,   // what keeps it home in red; its length, a note
    h("div", { class: "part-keys" },
      h("button", { class: "btn small", type: "button", disabled: busy || null, onclick: draft }, icon("mail"), m ? t("Draft it again") : t("Draft the mail")),
      m ? h("button", { class: "btn small", type: "button", onclick: () => navigator.clipboard.writeText(m.body || "").then(() => toast(t("Copied."))) }, icon("copy"), t("Copy the body")) : null,
      m ? h("button", { class: "btn small", type: "button", disabled: held.length || null, title: held.length ? t("The mail still needs your fix. Its problems are under it.") : null,
        onclick: async () => { const r = await act("/api/v1/jobs/mail/export", { job: j.id, kind }); if (r && r.exported && r.exported.length) toast(t("Saved to the Desktop: {name}", { name: r.exported[0] }), null, "done"); } },
      icon("download"), t("Save to the Desktop")) : null),
    tk.state === "error" ? band(tk.error.code, { retry: draft }) : null);
}
function progressPart(j) {                                                          // where one application stands, what is next, how it ended
  const stages = S.stages || [];                                                    // the four stages, in order
  const reached = stages.slice(0, stages.indexOf(j.stage) + 1);                     // the stages it went through, the one it is in last
  return h("div", { class: "progress" },
    h("div", { class: "seg stages", role: "group", "aria-label": t("Stage") }, stages.map((st) =>   // its stage, chosen in place
      h("button", { "aria-pressed": j.stage === st ? "true" : "false", onclick: () => j.stage === st ? null : act("/api/v1/tracker/edit", { job: j.id, stage: st }, t("Moved to {stage}", { stage: t(STAGE[st]) })) },
        t(STAGE[st]), (j.days || j.dates || {})[st] ? h("span", { class: "when", text: shortDay((j.days || j.dates)[st]) }) : null))),   // the days that count (tracker.stage_days)
    h("div", { class: "pdates", role: "group", "aria-label": t("Days of the stages") }, reached.map((st) =>   // each stage's day, each its own field (a card added late keeps the real ones)
      h("label", { class: "field" }, h("span", { text: t("{stage} day", { stage: t(STAGE[st]) }) }), dayField({ "data-key": `p-${j.id}-date-${st}` }, (j.dates || {})[st] || "",
        (v) => act("/api/v1/tracker/edit", { job: j.id, dates: { [st]: v } }))))),
    stageDaysBack(j, reached),                                                      // a later stage's day before an earlier one's: said, so it can be fixed
    h("div", { class: "prow nodate" + (j.stage === "result" ? " with-result" : "") },   // the result once there is one, the next step: one row
      j.stage === "result" ? h("div", { class: "field" }, h("span", { text: t("Result") }), h("div", { class: "seg results", role: "group", "aria-label": t("Result") },
        Object.keys(RESULT).map((k) => { const on = resultOn(j, k); return h("button", { type: "button", "aria-pressed": on ? "true" : "false",   // a second press takes it back
          onclick: () => { if (on && j.result !== k) return; act("/api/v1/tracker/edit", { job: j.id, result: on ? "" : k }); } }, h("span", { class: "lit " + (on ? RESULT_CLS[k] : "off"), "aria-hidden": "true" }), t(RESULT[k])); }))) : null,   // lit when chosen: an unchosen offer is no green
      h("label", { class: "field" }, h("span", { text: t("Next step") }), h("input", { "data-key": `p-${j.id}-next`, "data-job-next": j.id, "data-was": j.next || "", value: j.next || "", placeholder: t("Add a next step"),   // data-was: the words it started from
        oninput: debounce((e) => saveNext(e.target, j.id), 700) }))),
    h("div", { class: "prow names" },                                               // its company and role, as the posting gave them or as the person writes them (POST /api/v1/tracker/edit)
      h("label", { class: "field" }, h("span", { text: t("Company") }), h("input", { "data-key": `p-${j.id}-company`, value: j.company || "", placeholder: t("Company"),
        onchange: (e) => act("/api/v1/tracker/edit", { job: j.id, company: e.target.value.trim() }, t("Saved. Undo takes it back.")) })),   // saved when the box is left: one undo step
      h("label", { class: "field" }, h("span", { text: t("Role") }), h("input", { "data-key": `p-${j.id}-role`, value: j.role || "", placeholder: t("Role"),
        onchange: (e) => act("/api/v1/tracker/edit", { job: j.id, role: e.target.value.trim() }, t("Saved. Undo takes it back.")) })),
      j.stage === "preparing" || j.closes ? h("label", { class: "field" }, h("span", { text: t("Applications close") }), dayField({ "data-key": `p-${j.id}-closes` }, j.closes || "",   // the posting's closing day, reminded the day before
        (v) => act("/api/v1/tracker/edit", { job: j.id, closes: v, lang: LANG }))) : null),
    linksIn(j.next).length ? h("p", { class: "next-links" }, linkKeys(j.next)) : null,   // the next step's links, to open from here
    ownResult(j) ? h("p", { class: "hint own-result" }, t("Result") + ": " + ownResult(j),   // a result the person wrote in words: a key above replaces it, undo brings it back
      resultDay(j) ? h("button", { class: "btn small", type: "button", onclick: () => act("/api/v1/tracker/edit", { job: j.id, dates: { result: resultDay(j) } }),
        text: t("Set the result's day to {d}", { d: resultDay(j) }) }) : null) : null,   // its words start with the day it ended, the card says another
    roundsPart(j),
    j.offer || (j.stage === "result" && OFFER_RESULTS.includes(j.result)) ? offerPart(j) : null,   // an offer came: its terms, its letter and the letter's check
    mailPart(j),
    reminders([j], j),
    h("div", { class: "jd-foot" }, h("button", { class: "btn small quiet danger", onclick: () => removeAct("/api/v1/jobs/remove", { job: j.id }, t("Removed the job {name}. It waits in the trash.", { name: j.company || j.role || j.id })), text: t("Remove this job") })));   // what takes it away, apart from the rest
}

// ---------------------------------------------------------------- every application at once: by stage, or by date

function trackBoard(jobs) {                                                         // four columns of cards
  const board = h("div", { class: "board", onscroll: (e) => { if (PHONE.matches) UI.boardLeft = e.target.scrollLeft; } });   // on a phone the columns slide sideways (skin.css); where the person slid it is kept
  requestAnimationFrame(() => {                                                     // laid out: where the person left it, or on the first look the open application's column
    if (!board.isConnected || board.scrollWidth <= board.clientWidth + 1) return;   // no sideways room
    const f = UI.boardFollow, moved = f && board.querySelector(`.col[data-stage="${f.to}"] .tcard[data-job="${CSS.escape(f.id)}"]`);   // a note just moved on by its key
    if (moved) { UI.boardFollow = null; board.scrollLeft = moved.closest(".col").offsetLeft - board.children[0].offsetLeft; UI.boardLeft = board.scrollLeft; return; }   // its new column comes into view: the note never seems to vanish off the side
    if (typeof UI.boardLeft === "number") { board.scrollLeft = UI.boardLeft; return; }   // a redraw (a move, a poll) never jumps the board
    const cols = [...board.children], open = (jobs.find((j) => j.id === S.job) || {}).stage;
    const at = cols.find((c) => c.dataset.stage === open && c.querySelector(".tcard")) || cols.find((c) => c.querySelector(".tcard"));
    if (at && at !== cols[0]) board.scrollLeft = at.offsetLeft - cols[0].offsetLeft;  // its column at the left edge
    UI.boardLeft = board.scrollLeft;                                                // from now on the person's own place
  });
  return fill(board, (S.stages || []).map((st) => {
    const col = h("section", { class: "col glass", "aria-label": t(STAGE[st]), "data-stage": st },
      h("div", { class: "card-h" }, h("h3", { text: t(STAGE[st]) }), h("span", { class: "chip count", text: String(jobs.filter((j) => j.stage === st).length) })),
      jobs.filter((j) => j.stage === st).map((j) => h("article", { class: "tcard paper", draggable: "true", "data-job": j.id, "data-stage": st, "aria-label": jobName(j),
        ondragstart: (e) => { e.dataTransfer.setData("text/plain", j.id); e.dataTransfer.effectAllowed = "move"; UI.dragging = j.id;   // held: the page stops redrawing until it lands
          requestAnimationFrame(() => e.target.classList && e.target.classList.add("lifted")); },
        ondragend: (e) => { if (e.target.classList) e.target.classList.remove("lifted"); UI.dragging = null; document.querySelectorAll(".col.over").forEach((c) => c.classList.remove("over")); render(); } },
        h("div", { class: "tc-top" }, mono(j.company || "", "sm", j.stage), h("button", { class: "co tco" + (noCompany(j) ? " missing" : ""), type: "button", onclick: () => openApplication(j.id), text: companyOf(j) }),   // its mark; the name opens the application
          st === "result" && j.result ? stagePill(j) : null),   // how it ended, on the name's line: a long role never pushes it down
        j.role ? h("span", { class: "ro", text: j.role }) : null,
        UI.nextEdit === j.id ? h("input", { class: "tnext", "data-key": `b-${j.id}-next`, "data-job-next": j.id, "data-was": j.next || "", value: j.next || "", placeholder: t("Add a next step"), "aria-label": t("Next step"), draggable: "false",   // a box only while it is typed in; data-was: the words it started from
          oninput: debounce((e) => { j.next = e.target.value; saveNext(e.target, j.id); }, 700),
          onblur: () => setTimeout(() => {                                         // a redraw (its own save coming back, a poll) takes the box away and draws it again with the keyboard in it (drawPane): the typing goes on
            const again = document.querySelector(`[data-key="b-${CSS.escape(j.id)}-next"]`);
            if (again && document.activeElement === again) return;
            if (UI.nextEdit === j.id) { UI.nextEdit = null; render(); }
          }, 0),
          onkeydown: (e) => {
            if (imeKey(e)) return;                                                  // the syllable's own Enter or Escape, not the box's
            if (e.key === "Escape") { e.preventDefault(); if (e.target.value !== (UI.nextOrig ?? "")) { e.target.value = UI.nextOrig ?? ""; e.target.dispatchEvent(new Event("input")); } }   // Esc puts the words back, as the sentence editor's does
            if (e.key === "Enter" || e.key === "Escape") e.target.blur();
          } })
          : j.next ? h("button", { class: "tnext-view", type: "button", title: t("Next step"),   // words the card can be lifted by; a click opens the box
            onclick: () => editNext(j.id), text: unlinked(j.next) }) : null,       // no next step: no empty row, its key sits in the foot
        UI.nextEdit === j.id ? null : linkKeys(j.next),                             // its links beside the words, to open at once
        h("div", { class: "tfoot" }, (j.days || {})[st] ? h("span", { class: "when", title: j.days[st], text: t("Since {date}", { date: String(j.days[st]).startsWith(String(new Date().getFullYear()) + "-") ? String(j.days[st]).slice(5) : j.days[st] }) }) : h("span", { class: "when" }),   // the stage's day as counted, this year's as MM-DD ("Since 2026-11-…" was cut on every English card), the full day on hover; none known, no day (the day it was added is not when it got here)
          !j.next && st !== "result" && UI.nextEdit !== j.id ? h("button", { class: "btn small ghost icon add-next", type: "button", title: t("Add a next step"), "aria-label": t("Add a next step"), onclick: () => editNext(j.id) }, icon("plus")) : null,
          st !== "result" ? h("button", { class: "btn small move", "data-to": S.stages[S.stages.indexOf(st) + 1], onclick: () => { const to = S.stages[S.stages.indexOf(st) + 1]; UI.boardFollow = { id: j.id, to }; act("/api/v1/tracker/next", { job: j.id }, t("Moved to {stage}", { stage: t(STAGE[to]) })).then((r) => { if (r && to === "result" && !j.result) askResult(j.id); }); }, text: t("Move to {stage}", { stage: t(STAGE[S.stages[S.stages.indexOf(st) + 1]]) }) }) : null))),   // the key ends it as a drop does: how, asked at once
      jobs.some((j) => j.stage === st) ? null : h("p", { class: "hint col-empty", text: t("Nothing here yet.") }));   // an empty stage says so
    const card = (e) => e.dataTransfer && [...e.dataTransfer.types].includes("text/plain") && ![...e.dataTransfer.types].includes("Files");   // a card, not files
    col.addEventListener("dragover", (e) => { if (!card(e)) return; e.preventDefault(); col.classList.add("over"); });      // a card held over it
    col.addEventListener("dragleave", (e) => { if (!col.contains(e.relatedTarget)) col.classList.remove("over"); });   // left the column itself, not a card inside it
    col.addEventListener("drop", (e) => { if (!card(e)) return; e.preventDefault(); e.stopPropagation(); col.classList.remove("over");   // dropped here: its card moves
      const job = e.dataTransfer.getData("text/plain"), j = (S.jobs || []).find((x) => x.id === job);
      UI.dragging = null;                                                           // landed
      if (!j || j.stage === st) { render(); return; }                               // the same column: nothing to save
      j.stage = st; j.dates = { ...(j.dates || {}), [st]: (j.dates || {})[st] || S.today || "" };   // moved on the page at once, keeping the day it first reached that stage (the server does); its answer confirms it
      UI.justMoved = job;                                                           // it settles into its new column (motion.js)
      render();
      act("/api/v1/tracker/edit", { job, stage: st }, t("Moved to {stage}", { stage: t(STAGE[st]) })).then((r) => { if (r && st === "result" && !j.result) askResult(job); }); });   // ended: how, asked at once
    return col;                                                                     // one column
  }));
}
const ownWords = (words, day) => (String(words).startsWith(day) ? String(words).slice(day.length).replace(/^[\s,:·-]+/, "") || words : words);   // a result written after its own day: the row says the day once
function trackTimeline() {                                                          // every dated step, the newest first
  const tl = [];                                                                    // from the jobs' dates and reminders
  for (const j of S.jobs) {                                                         // each job
    const days = j.days || j.dates || {};                                            // the days that count: none left from a move taken back (tracker.stage_days)
    for (const r of j.rounds || []) tl.push({ at: r.at, kind: "round", st: "interview", job: j.id, name: jobName(j), text: t(ROUND_KIND[r.kind] || "Other round") });   // each interview round, on its day
    for (const st of S.stages) if (days[st]) tl.push({ at: days[st], kind: "stage", st, job: j.id, name: jobName(j),
      text: st === "result" && j.result ? (RESULT[j.result] ? t(RESULT[j.result]) : ownWords(j.result, days[st])) : t(STAGE[st]) });   // the result says how it ended, in the person's words when they wrote them
    for (const r of j.reminders || []) tl.push({ at: r.at, kind: "reminder", job: j.id, name: jobName(j), text: remText(r), done: r.done,
      due: S.due.some((d) => d.job === j.id && d.id === r.id) });
  }
  const order = (e) => (e.kind === "round" ? S.stages.indexOf("interview") : e.st ? S.stages.indexOf(e.st) : -1);   // within a day: the later step first, as the days go
  tl.sort((a, b) => String(b.at).slice(0, 10).localeCompare(String(a.at).slice(0, 10)) || String(a.name).localeCompare(String(b.name)) || order(b) - order(a) || String(b.at).localeCompare(String(a.at)));
  const days = [];                                                                  // one row a day: a day with twenty steps is one line of chips, not twenty rows
  for (const e of tl) {
    const d = String(e.at).slice(0, 10), last = days[days.length - 1], row = last && last.day === d ? last : (days.push({ day: d, items: [] }), days[days.length - 1]);
    const same = row.items[row.items.length - 1];                                   // the same application's steps that day are one chip: its name once, its steps after it
    if (same && same.job === e.job && e.kind !== "reminder" && same.kind !== "reminder") { same.text += ", " + e.text; same.st = same.st || e.st; } else row.items.push({ ...e });
  }
  const pages = Math.max(1, Math.ceil(days.length / TL_PAGE)), page = Math.min(UI.tlPage || 0, pages - 1);   // pages of days, the newest first
  const turn = (p) => { UI.tlPage = p; render(); readFromTop(".tl-wrap"); };   // a page, read from its top
  const dateless = S.jobs.filter((j) => !Object.keys(j.days || {}).length && !(j.rounds || []).length && !(j.reminders || []).length);   // nothing to place on a day
  const none = dateless.length ? h("p", { class: "hint tl-none" }, tn(dateless.length, "{n} application has no day yet:", "{n} applications have no day yet:") + " " + dateless.map(jobName).join(", ") + " ",
    h("button", { class: "linkish", type: "button", onclick: () => { UI.editDays = true; render(); }, text: t("Edit the days") })) : null;   // said, never left out without a word
  return h("div", { class: "tl-wrap" }, none, h("ol", { class: "timeline paper", style: "list-style:none;margin:0" }, days.slice(page * TL_PAGE, (page + 1) * TL_PAGE).map((d) => h("li", { class: "tl day" + (d.items.some((e) => e.due) ? " due" : "") },
    h("time", { text: d.day }), h("i", { "aria-hidden": "true" }),                    // the day, then its node on the line
    h("span", { class: "tl-day" }, d.items.map((e) => [h("button", { class: "tl-ev", type: "button", "data-stage": e.st || null, "data-kind": e.kind,   // each step: the company and what happened, in the stage's colour
      onclick: () => openApplication(e.job, "progress"), title: String(e.at).replace("T", " ") },   // the name opens its progress; the time on hover
      h("b", { text: e.name }), e.kind === "reminder" ? h("span", { class: "chip pc", text: e.done ? t("Done") : e.due ? t("Due") : t("Reminder") }) : null,
      h("span", { class: "tl-what", text: unlinked(e.text) })), linkKeys(e.text)]))))),   // a link beside the step's key, never inside it
    pager(page, pages, turn, pages > 1 ? t("{a}–{b} of {n} days", { a: page * TL_PAGE + 1, b: Math.min(days.length, (page + 1) * TL_PAGE), n: days.length }) : ""));   // the pages, numbered, when there is more than one
}
const TL_PAGE = 40;                                                                 // days on one page of the timeline
const DT_PAGE = 30;                                                                 // applications on one page of the days table
// ---------------------------------------------------------------- every application's days in one table
// The progress tab sets one application's days; this sets them all at once, a row each, the stages each went through. A day
// that comes after a later step's is left out of the timeline and the charts (tracker.stage_days) and wears the warning colour
// here, for the person to set. When five or more applications were added on one day and carry it as a stage's day (a list
// brought in: the adding stamped its own day), one key clears that day from them, in one undo step
function batchDay(jobs) {                                                           // as tracker.batch_day: {day, ids} or null
  const by = new Map();                                                             // the day added -> the cards whose stamp of it a later step's earlier day disproves
  const day = (v) => String(v || "").slice(0, 10);
  for (const j of jobs) {
    const made = day(j.created), d = j.dates || {};
    const stamped = made && S.stages.some((s, i) => day(d[s]) === made && S.stages.slice(i + 1).some((x) => d[x] && day(d[x]) < made));   // a card added by hand never is
    if (stamped) by.set(made, [...(by.get(made) || []), j.id]);
  }
  let best = null; for (const [day, ids] of by) if (!best || ids.length > best.ids.length) best = { day, ids };
  return best && best.ids.length >= 5 ? best : null;
}
function daysTable(jobs) {
  const batch = batchDay(jobs);
  const clear = async () => {                                                       // asked first: many cards change at once (undo brings them back)
    if (!(await askFirst({ title: tn(batch.ids.length, "Clear {day} from {n} application?", "Clear {day} from {n} applications?", { day: batch.day }), ok: t("Clear"),
      text: t("The stages that carry that day lose it and leave the timeline and the charts. Undo brings it back.") }))) return;
    await act("/api/v1/tracker/clear_day", { day: batch.day }, tn(batch.ids.length, "Cleared {day} from {n} application.", "Cleared {day} from {n} applications.", { day: batch.day }));
  };
  const reached = (j) => S.stages.slice(0, S.stages.indexOf(j.stage) + 1);         // the stages it went through
  const offAny = jobs.some((j) => reached(j).some((st) => (j.dates || {})[st] && !(j.days || {})[st]));   // a day out of order somewhere: its mark is said in words
  const inBatch = (j, st) => !!batch && batch.ids.includes(j.id) && String((j.dates || {})[st] || "").slice(0, 10) === batch.day;   // a day the band's key clears
  const pages = Math.max(1, Math.ceil(jobs.length / DT_PAGE)), page = Math.min(UI.dtPage || 0, pages - 1);   // pages of applications: the table drew all of them, 23,000 px on a phone
  const turn = (p) => { UI.dtPage = p; render(); readFromTop(".daystable"); };
  return h("section", { class: "daystable paper", "aria-label": t("Edit the days") },
    batch ? h("div", { class: "band info dt-batch", role: "status" },
      h("p", {}, h("b", { text: tn(batch.ids.length, "{n} application added on {day}", "{n} applications added on {day}", { day: batch.day }) }),   // what, in bold,
        tn(batch.ids.length, " carries that day as a stage's day.", " carry that day as a stage's day.")),   // then what it means, one sentence
      h("button", { class: "btn small", type: "button", onclick: clear }, t("Clear that day"))) : null,
    offAny || batch ? h("p", { class: "hint dt-legend" },                           // the marks in words, for a phone too (no hover)
      offAny ? h("span", { class: "dt-key" }, h("span", { class: "dt-swatch", "aria-hidden": "true" }), t("A day in amber comes after a later step's day: the timeline and the charts leave it out.")) : null,
      batch ? h("span", { class: "dt-key" }, h("span", { class: "dt-swatch batch", "aria-hidden": "true" }), t("A dashed day is the one the key above clears.")) : null) : null,
    h("div", { class: "dt-row dt-head", role: "row" }, h("span", { role: "columnheader", text: t("Application") }),
      S.stages.map((st) => h("span", { role: "columnheader", text: t(STAGE[st]) }))),
    jobs.slice(page * DT_PAGE, (page + 1) * DT_PAGE).map((j) => h("div", { class: "dt-row", role: "row", "data-stage": j.stage },
      h("span", { class: "dt-name", role: "cell" }, mono(j.company || "", "sm", j.stage),
        h("button", { class: "linkish", type: "button", onclick: () => openApplication(j.id, "progress"), text: jobName(j) })),
      S.stages.map((st) => {
        if (!reached(j).includes(st)) return h("span", { class: "dt-none", role: "cell", text: "–" });   // a stage it has not reached
        const kept = (j.dates || {})[st] || "", off = kept && !(j.days || {})[st];     // a day out of order: kept, not counted
        return h("span", { class: "dt-cell" + (off ? " off" : "") + (inBatch(j, st) ? " batch" : ""), role: "cell", title: off ? t("It comes after a later step's day, so the timeline and the charts leave it out.") : null },
          h("span", { class: "dt-lab", "aria-hidden": "true", text: t(STAGE[st]) }),   // its stage's name, where the head row is not shown (a phone)
          dayField({ "data-key": `dt-${j.id}-${st}`, "aria-label": `${jobName(j)}: ${t(STAGE[st])}`, placeholder: "" }, kept,   // an empty day stays empty: sixty "YYYY-MM-DD" hid the days there are
            (v) => act("/api/v1/tracker/edit", { job: j.id, dates: { [st]: v } })));
      }))),
    pager(page, pages, turn, pages > 1 ? t("{a}–{b} of {n}", { a: page * DT_PAGE + 1, b: Math.min(jobs.length, (page + 1) * DT_PAGE), n: jobs.length }) : ""));   // the pages, numbered, when there is more than one
}
// ---------------------------------------------------------------- the interview rounds of one application (tracker.set_round)
const ROUND_KIND = { call: "Recruiter call", first: "First interview", second: "Second interview", third: "Third interview", final: "Final interview",
  coding: "Skills test", assignment: "Assignment", culture: "Culture fit", aptitude: "Aptitude or written test", presentation: "Presentation interview",   // the tracker's ROUND_WORDS
  group: "Group discussion", portfolio: "Portfolio review", case: "Case interview", reference: "Reference check", health: "Health check", other: "Other round" };
const ROUND_FORMAT = { "": "Not said", video: "Video call", phone: "Phone call", in_person: "In person" };   // how a round is held (tracker ROUND_FORMATS)
const ROUND_NEXT = { call: "first", first: "second", second: "third", third: "final" };   // the round that usually follows
const roundWas = (r) => ({ kind: r.kind || "", format: r.format || "", at: r.at || "", asked: r.asked || "", notes: r.notes || "" });   // a round as its form opens on it: sent back with the change, so another window's change since is never written over
const weekdayOf = (day) => {                                                        // 2026-11-12 as 목 or Thu
  const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(String(day || "")); if (!m) return "";
  const d = new Date(+m[1], +m[2] - 1, +m[3]).getDay();
  return (LANG === "ko" ? ["일", "월", "화", "수", "목", "금", "토"] : ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"])[d];
};
const whenWords = (at) => { const [d, tm] = String(at || "").split("T"); return `${shortDay(d)} (${weekdayOf(d)})` + (tm ? " " + tm : ""); };   // 11-12 (목) 14:00
function roundsPart(j) {                                                            // what each round asked and how it went, kept round by round
  const rs = j.rounds || [], edit = UI.roundEdit && UI.roundEdit.job === j.id ? UI.roundEdit.id : null;   // the round being written, "new" for a new one
  return h("section", { class: "rounds", "aria-label": t("Interview rounds") },
    h("div", { class: "card-h" }, h("h3", { text: t("Interview rounds") }), sentLine(false),
      edit ? null : h("button", { class: "btn small", type: "button", onclick: () => { UI.roundEdit = { job: j.id, id: "new" }; render(); } }, icon("plus"), t("Add a round"))),
    rs.length ? h("ol", { class: "round-list" }, rs.map((r) => edit === r.id ? h("li", { class: "round editing" }, roundForm(j, r)) : roundRow(r, j))) : null,
    !rs.length && edit !== "new" ? h("p", { class: "hint", text: t("No round recorded yet.") }) : null,   // the state, in words
    edit === "new" ? roundForm(j, null) : null);
}
function roundRow(r, j) {                                                           // one round, read
  return h("li", { class: "round" },
    h("div", { class: "round-h" }, h("b", { text: t(ROUND_KIND[r.kind] || "Other round") + (r.format && ROUND_FORMAT[r.format] ? ", " + t(ROUND_FORMAT[r.format]) : "") }), h("span", { class: "when", text: whenWords(r.at) }), h("span", { class: "grow" }),
      h("button", { class: "btn small quiet", type: "button", onclick: () => { UI.roundEdit = { job: j.id, id: r.id, was: roundWas(r) }; render(); } }, icon("edit"), t("Edit"))),   // the form, with the round as it opened on it
    roundAsked(r, j),
    r.notes ? h("div", { class: "round-said" }, h("span", { class: "k", text: t("How it went") }), h("p", { class: "round-notes" }, linked(r.notes))) : null);   // named as the form names them, as the questions above are (they read as the map key's)
}
function roundAsked(r, j) {                                                         // a round's questions, each with the script that answers it: they lead the question map (plan.py, kind "asked")
  const lines = String(r.asked || "").split("\n").map((x) => x.trim()).filter(Boolean);   // as written, one a line
  if (!lines.length) return null;
  const head = h("span", { class: "k", text: tn(lines.length, "{n} question asked", "{n} questions asked") });
  const b = boardOf(j.id);                                                          // the job's interview board, read once per revision
  const cat = b && b.ready ? (b.categories || []).find((c) => c.kind === "asked") : null;
  const qs = cat ? cat.questions.filter((q) => (q.rounds || []).includes(r.id)) : [];   // this round's questions as the map read them, a question asked again among them
  if (!qs.length) return h("div", { class: "round-asked" }, head, h("ul", {}, lines.map((q) => h("li", { text: q }))),   // no kit yet (or still read): the words as written
    b && b.ready === false ? h("div", { class: "round-kit" }, kitKey(j.id, "map", { class: "btn small", type: "button", onclick: () => makeMap(j.id, false) }, "map", t("Make the question map"))) : null);   // busy from the click until the map is made, as on the Interview tab
  const tk = task("scripts:" + j.id), writing = tk.state === "running";            // the agent writing this job's scripts now
  const missing = qs.filter((q) => ["none", "weak"].includes(q.coverage || "none")).map((q) => q.id).slice(0, 30);   // no script answers them, or one only in part (30 a press, as the route takes)
  const open = (id) => { UI.jobTab = "interview"; ivOpenScript(id); };              // the script in the scripts' search, on the interview tab
  const titleOf = (id) => { const s = (b.scripts || []).find((x) => x.id === id); return s ? (LANG === "ko" ? s.title_ko || s.title_en : s.title_en || s.title_ko) : ""; };
  return h("div", { class: "round-asked" }, h("span", { class: "k", text: tn(qs.length, "{n} question asked", "{n} questions asked") }),   // as many as are listed: a line asked twice is one
    h("ul", { class: "asked-list" }, qs.map((q) => { const by = (q.covered_by || [])[0], c = q.coverage || "none";
      return h("li", {}, h("span", { class: "lit " + (COVERAGE_CLS[c] || "off"), title: t(COVERAGE[c] || COVERAGE.none) }, h("span", { class: "sr", text: t(COVERAGE[c] || COVERAGE.none) })),
        h("span", { class: "asked-q", text: q.text }),
        by ? h("button", { class: "btn small quiet asked-by", type: "button", title: titleOf(by) || t(COVERAGE[c] || ""), onclick: () => open(by) }, t(c === "draft" ? "Draft {id}" : "Script {id}", { id: by }))   // the script's own title on the hover: a match can be checked
          : h("span", { class: "asked-none", text: t("No script yet") })); })),
    missing.length ? h("div", { class: "round-kit" },
      S.agent.state === "ready" ? (writing ? h("button", { class: "btn small agent", type: "button", disabled: true }, icon("agent"), t("Writing… {done} of {total}", { done: tk.done || 0, total: tk.total || 0 }))   // the agent writes: the task's own state holds the key
        : kitKey(j.id, "scripts", { class: "btn small agent", type: "button", onclick: () => kitWork(j.id, "scripts", () => act("/api/v1/interview/scripts", { job: j.id, lang: docLang(), ids: missing })) },
          "agent", tn(missing.length, "Write a new script", "Write {n} new scripts")))   // busy from the click until the task runs
        : null,
      S.agent.state === "ready" ? null : h("span", { class: "hint", text: t("Scripts are written by the agent. Turn it on to draft them.") })) : null);   // the key's words say what it writes; with no agent, why there is no key
}
function roundForm(j, r) {                                                          // a round written or changed: its kind, day, time, the questions, notes
  const last = (j.rounds || []).slice(-1)[0];
  const kind = r ? r.kind : (last ? ROUND_NEXT[last.kind] || "other" : "first");    // a new round: the one that usually comes next
  const [d, tm] = String(r ? r.at : "").split("T");
  const key = `i-${j.id}-${r ? r.id : "new"}-`;                                     // kept across redraws until saved or closed (core.js DRAFT_KEYS)
  const close = () => { UI.roundEdit = null; forget(key); render(); };
  return h("form", { class: "round-form", novalidate: true, onsubmit: async (e) => { e.preventDefault(); const f = e.target;
      const day = isoDay(f.elements.day.value), time = isoTime(f.elements.time.value);   // read the way the fields read them
      if (!day) { fieldNote(f.elements.day, t("Write the day as 2026-11-09.")); return; }   // said under the field, in the panel's words
      if (time === null) { fieldNote(f.elements.time, t("Write the time as 19:00.")); return; }
      const body = { job: j.id, kind: f.elements.kind.value, format: f.elements.format.value, at: day + (time ? "T" + time : ""), asked: f.elements.asked.value, notes: f.elements.notes.value };
      if (r) { body.id = r.id; body.was = (UI.roundEdit && UI.roundEdit.id === r.id && UI.roundEdit.was) || roundWas(r); }   // the round as this form opened on it, not as the last poll redrew it
      try {
        const out = await api("/api/v1/tracker/round", body);
        toast(t("Round kept."), out && out.step ? { words: t("Undo"), run: () => undoOnly(out.step) } : null, "done"); schedule(); close();   // kept, as act() says it, with its Undo
      } catch (err) {
        if (!(err.info && err.info.what === "round_changed")) { actFailed("/api/v1/tracker/round", err); return; }   // anything else is said as any failed write is
        toast(errorText(err), null, "bad");                                         // another window changed the round meanwhile: said, never silent
        await refresh();                                                            // the round as it is now
        const now = ((S.jobs.find((x) => x.id === j.id) || {}).rounds || []).find((x) => x.id === r.id);
        forget(key); UI.roundEdit = now ? { job: j.id, id: r.id, was: roundWas(now) } : null; render();   // its form drawn again from it: the change can be made again over the other window's
      } } },
    h("div", { class: "round-top" },
      h("label", { class: "field" }, h("span", { text: t("Kind") }), h("select", { name: "kind", "data-key": key + "kind" },
        Object.keys(ROUND_KIND).map((k) => h("option", { value: k, selected: k === kind || null, text: t(ROUND_KIND[k]) })))),
      h("label", { class: "field" }, h("span", { text: t("How") }), h("select", { name: "format", "data-key": key + "format" },   // video, phone or in person: the kit's opening follows it
        Object.keys(ROUND_FORMAT).map((k) => h("option", { value: k, selected: k === ((r && r.format) || "") || null, text: t(ROUND_FORMAT[k]) })))),
      h("label", { class: "field" }, h("span", { text: t("Day") }), dayField({ name: "day", "data-key": key + "day" }, d || S.today)),
      h("label", { class: "field" }, h("span", { text: t("Time") }), timeField({ name: "time", "data-key": key + "time" }, tm || ""))),
    h("label", { class: "field" }, h("span", { text: t("Questions asked, one a line") }), h("textarea", { name: "asked", "data-key": key + "asked", rows: 3, class: "short",
      placeholder: t("Tell me about a time you…") }, r ? r.asked || "" : "")),
    h("label", { class: "field" }, h("span", { text: t("How it went") }), h("textarea", { name: "notes", "data-key": key + "notes", rows: 2, class: "short",
      placeholder: t("What landed, where you got stuck, what to prepare next") }, r ? r.notes || "" : "")),
    h("div", { class: "part-keys" }, h("button", { class: "btn primary", type: "submit", text: r ? t("Save") : t("Keep the round") }),
      h("button", { class: "btn", type: "button", onclick: close, text: t("Cancel") }), h("span", { class: "grow" }),
      r ? h("button", { class: "btn small quiet danger", type: "button", onclick: async () => { if (await removeAct("/api/v1/tracker/round", { job: j.id, id: r.id, remove: true }, t("Round removed."))) close(); }, text: t("Remove") }) : null));
}
function reminders(jobs, one) {                                                     // add a reminder; let the PC show them (one: the application they belong to)
  if (one && jobEnded(one) && !(one.reminders || []).length) return null;  // an ended application with none: no section holding a lone calendar key
  const rk = `r-${one ? one.id : "all"}-`;                                          // its fields' keys: words half typed for one application never follow to the next
  const what = h("input", { name: "text", "data-key": rk + "text", placeholder: t("Reply to the invitation") });   // what to be reminded of
  const form = one && jobEnded(one) ? null : h("form", { novalidate: true, onsubmit: (e) => { e.preventDefault(); const f = e.target;   // an ended application asks nothing more (tracker.due): no new reminder offered there
    if (!f.elements.text.value.trim()) { fieldNote(f.elements.text, t("Write what to be reminded of.")); return; }   // said under the field, never a request refused (the browser's bubble stayed on it and kept the form from being sent again)
    const day = isoDay(f.elements.day.value), time = isoTime(f.elements.time.value);   // read the way the fields read them
    if (!day) { fieldNote(f.elements.day, t("Write the day as 2026-11-09.")); return; }   // a reminder needs its day
    if (time === null) { fieldNote(f.elements.time, t("Write the time as 19:00.")); return; }
    const at = day + (time ? "T" + time : "");
    act("/api/v1/reminders", { job: one ? one.id : f.elements.job.value, at, text: f.elements.text.value }, t("Reminder kept.")).then((r) => { if (r) { forget(rk); render(); } }); } },   // saved: the whole form empties (its day and time too)
    h("label", { class: "field" }, h("span", { text: t("What") }), what, noteOf(what)),   // and under it the note its kept words still have
    one ? null : h("label", { class: "field" }, h("span", { text: t("Job") }), h("select", { name: "job", "data-key": "r-job" }, jobs.map((j) => h("option", { value: j.id, selected: j.id === S.job || null, text: jobName(j) })))),
    h("label", { class: "field" }, h("span", { text: t("Day") }), dayField({ name: "day", "data-key": rk + "day" }, S.today)),
    h("label", { class: "field" }, h("span", { text: t("Time") }), timeField({ name: "time", "data-key": rk + "time" }, "")),
    h("button", { class: one && jobEnded(one) ? "btn" : "btn primary", type: "submit", text: t("Remind me") }));   // an ended application's reminder is a plain key: nothing is due on it
  const perm = typeof Notification === "undefined" ? "unsupported" : Notification.permission;  // can this browser show notifications
  return h("section", { class: "remind" + (one ? " one" : " glass"), "aria-label": t("Reminders") },
    h("div", { class: "card-h" }, h("h3", { text: t("Reminders") }), sentLine(false)),
    form,
    h("div", { class: "part-keys" },
      perm === "default" ? h("button", { class: "btn small", onclick: () => Notification.requestPermission().then(() => render()), text: t("Show reminders as notifications on this PC") }) : null,
      perm === "granted" ? h("span", { class: "pill ok", text: t("Notifications are on") }) : null,
      h("a", { class: "btn small", href: `/api/v1/reminders.ics?${one ? "job=" + enc(one.id) + "&" : ""}lang=${LANG}`,   // this application's reminders and rounds, its rounds in the page's words
        download: `offerowl_${one ? one.id + "_" : ""}calendar_${String(S.today || "").replace(/-/g, "")}.ics`, text: t("Add them to your calendar") })),   // underscores and the day it was made, as every file Offerowl hands over
    jobs.some((j) => (j.reminders || []).length) ? h("div", { class: "rows" }, jobs.flatMap((j) => (j.reminders || []).map((r) => h("div", { class: "remrow" },
      h("span", {}, one ? null : h("b", { text: jobName(j) + " " }), linked(remText(r)), " ", h("span", { class: "when", text: String(r.at).replace("T", " ") })),
      h("span", { class: "part-keys" }, h("button", { class: "btn small", "data-key": "rem-done-" + r.id, "aria-pressed": r.done ? "true" : "false", onclick: () => act("/api/v1/reminders", { job: j.id, id: r.id, done: !r.done }), text: r.done ? t("Done") : t("Mark done") }),
        h("button", { class: "btn small quiet danger", "data-key": "rem-remove-" + r.id, onclick: () => removeAct("/api/v1/reminders", { job: j.id, id: r.id, remove: true }, t("Reminder removed.")), text: t("Remove") })))))) : null);
}
function notifyDue() {                                                              // due reminders as the browser's notifications, once each
  if (!S || typeof Notification === "undefined" || Notification.permission !== "granted") return;  // only when allowed
  for (const d of S.due || []) {                                                    // each due reminder
    const key = `${d.job}:${d.id}`;                                                 // its identity
    if (UI.notified[key]) continue;                                                 // shown already
    UI.notified[key] = true;                                                        // once
    try { new Notification("Offerowl", { body: `${d.name}: ${remText(d)}`, tag: key }); } catch (_) { /* a browser without the constructor */ }
  }
}
