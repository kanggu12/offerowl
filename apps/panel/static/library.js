// Offerowl's panel, the Library view: every file the person brought in and every file Offerowl made, in one table.
// Filter it by what a file is (brought in for the profile, for an application, made, sent, the interview kit), by whose
// it is, or by its name; open a file, copy it to the Desktop, or take it off. The list and the routes each row can call
// come from GET /api/v1/library, so the table offers only what the server can do, and a program can do the same.
"use strict";                                                                       // catches undeclared names and silent writes early

const LIB_GROUPS = [["all", "All", "list"], ["source", "Your files", "upload"], ["input", "Application files", "case"], ["made", "Made", "file"], ["sent", "Sent", "lock"], ["kit", "Interview kits", "mic"]];
const LIB_COLOR = { source: "var(--blue)", input: "var(--violet)", made: "var(--green)", sent: "var(--amber)", kit: "var(--orange)" };   // each kind's mark, as in the legend
const LIB_KIND_ICON = { pdf: "file", md: "edit", txt: "edit", json: "list", png: "person", jpg: "person", posting: "link", questions: "chat", html: "globe", pptx: "slides", docx: "file" };
const LIB_KIND_WORD = { md: "Markdown", txt: "Text", json: "JSON", html: "Web page", pdf: "PDF", pptx: "Slides", docx: "Word", png: "Picture", jpg: "Picture", py: "Code" };   // a file's kind in words
const LIB_PAGE = 14;                                                                // rows to a page: one screen, never a long scroll

function libraryDoc() {                                                             // the list, fetched again only when the files changed
  const key = "library|" + JSON.stringify([(S.facts || {}).rev, S.history && S.history.length, (S.materials || []).map((m) => m.id + m.state), S.photo, (S.jobs || []).map((j) => [j.id, j.kit, j.locked && j.locked.folder, (j.materials || []).length,
    Object.values(j.builds || {}).map((b) => b.at).join()]), (S.editions || []).map((e) => Object.values(e.builds || {}).map((b) => b.at).join()), ((S.general || {}).builds && Object.values(S.general.builds).map((b) => b.at).join())]);
  if (!UI.docs[key]) {                                                              // a new list to fetch: the old one goes, and stays drawn until the new arrives
    for (const k of Object.keys(UI.docs)) if (k.startsWith("library|") && k !== key && k !== UI.libKey) delete UI.docs[k];
    getDoc(key, "/api/v1/library");
  }
  if (UI.docs[key] && !UI.docs[key].error) UI.libKey = key;
  return UI.docs[key] || (UI.libKey && UI.docs[UI.libKey]) || null;                 // the last list while a new one loads
}

function bytes(n) {                                                                 // a size in the unit that reads best
  if (!n) return "";
  if (n < 1024) return n + " B";
  if (n < 1024 * 1024) return Math.round(n / 1024) + " KB";
  return (n / 1024 / 1024).toFixed(n < 10 * 1024 * 1024 ? 1 : 0) + " MB";
}
function ownerWords(o) {                                                            // whose a file is, in words
  if (!o) return t("Profile");
  if (o.job) return o.company + (o.role ? " · " + o.role : "");
  return o.name || t("General edition");
}
function rowWords(r) {                                                              // what a row is, beyond its name
  const n = r.note || {};
  const lang = r.lang ? (r.lang === "ko" ? t("Korean") : t("English")) : "";
  if (r.group === "source") return n.photo ? t("Resume photo") : n.error ? t("Could not be read") : t("{n} facts", { n: n.facts || 0 });
  if (r.kind === "posting") return t("{n} characters", { n: (n.chars || 0).toLocaleString() });
  if (r.kind === "questions") return t("{a} of {n} answered", { a: n.answered || 0, n: n.total || 0 });
  if (r.group === "made") return [lang, n.count ? (r.name === "deck.pdf" ? t("{n} slides", { n: n.count }) : t("{n} pages", { n: n.count })) : "", n.stale ? t("older than your facts") : ""].filter(Boolean).join(" · ");
  if (r.group === "sent") return [lang, "sha256 " + (n.sha256 || "")].filter(Boolean).join(" · ");
  if (r.group === "kit") return n.made ? t("Made from the kit") : t("Kit note");
  return t(LIB_KIND_WORD[r.kind] || r.kind || "");
}
function fileName(r) {                                                              // a file's name as a person reads it
  const words = { "resume.pdf": "Resume", "deck.pdf": "Portfolio deck", "cover.pdf": "Cover letter", "posting.md": "Posting", questions: "Form questions" }[r.name];
  return words ? t(words) : r.name;
}

async function libDo(r, what) {                                                     // a row's action: the route the list named, asked first when it cannot be undone
  if (what === "export") {
    const a = await act(r.export.path, r.export.body);                              // copied to the Desktop
    const names = a ? [].concat(a.exported || []).map((x) => String(x).split(/[\\/]/).pop()).filter(Boolean) : [];
    if (a) toast(names.length ? t("On the Desktop: {name}", { name: names.join(", ") }) : t("Nothing was copied."));
    return;
  }
  if (what === "remove") {
    if (!r.remove.undo && !confirm(t("Take {name} off? This cannot be undone.", { name: fileName(r) }))) return;   // the photo: nothing brings it back
    if (r.remove.undo && r.group === "source" && !confirm(t("Take {name} off with its {n} facts? Undo brings both back.", { name: r.name, n: (r.note || {}).facts || 0 }))) return;   // its facts go with it
    await act(r.remove.path, r.remove.body, r.remove.undo ? t("Taken off. Undo brings it back.") : t("Taken off."));
  }
}

function viewLibrary(host) {
  const d = libraryDoc();                                                           // the files
  if (!d) return fill(host, h("div", { class: "lib loading", "aria-busy": "true" }, h("p", { class: "ins-none", text: t("Listing your files…") })));
  if (d.error) return fill(host, h("div", { class: "lib" }, h("p", { class: "ins-none", text: t("The list could not be read.") })));
  const rows = d.rows || [];
  const group = UI.libGroup || "all", owner = UI.libOwner || "", q = (UI.libQuery || "").trim().toLowerCase();
  const owners = [];                                                                // every owner once, in the list's order
  for (const r of rows) { const k = r.owner ? (r.owner.job ? "job:" + r.owner.job : "ed:" + r.owner.edition) : "profile"; if (!owners.some((o) => o[0] === k)) owners.push([k, ownerWords(r.owner), r.owner]); }
  const keyOfOwner = (r) => r.owner ? (r.owner.job ? "job:" + r.owner.job : "ed:" + r.owner.edition) : "profile";
  const match = rows.filter((r) => (group === "all" || r.group === group) && (!owner || keyOfOwner(r) === owner) &&
    (!q || [r.name, fileName(r), ownerWords(r.owner), rowWords(r), r.kind].join(" ").toLowerCase().includes(q)));
  const pages = Math.max(1, Math.ceil(match.length / LIB_PAGE)), page = Math.min(UI.libPage || 0, pages - 1);
  const shown = match.slice(page * LIB_PAGE, page * LIB_PAGE + LIB_PAGE);
  const setUI = (k, v) => { UI[k] = v; if (k !== "libPage") UI.libPage = 0; render(); };   // a new filter starts at the first page
  const counts = d.counts || {};
  const goOwner = (o) => { if (o && o.job) { S.job = o.job; UI.jobTab = "fit"; act("/api/v1/jobs/select", { job: o.job }); go("jobs"); } else if (o && o.edition) { act("/api/v1/jobs/select", { job: o.edition }); go("documents"); } else go("profile"); };
  fill(host, h("div", { class: "lib" },
    h("div", { class: "lib-top" },
      h("div", { class: "lib-sum" }, h("span", { class: "ins-ic", "aria-hidden": "true" }, icon("folder")),
        h("div", {}, h("h2", { text: t("Library") }), h("p", { text: t("{n} files, {size}", { n: rows.length, size: bytes(d.bytes) }) }))),
      segBar(LIB_GROUPS.slice(1).map(([k, w]) => ({ n: counts[k] || 0, words: t(w), color: LIB_COLOR[k] })), { label: t("Files by kind"), id: "lib", compact: true }),
      h("div", { class: "lib-acts" },
        h("a", { class: "btn small", href: "/api/v1/workspace/backup", download: "" }, icon("download"), t("Back up my files")),
        h("label", { class: "btn small" }, icon("upload"), t("Restore a backup"), h("input", { type: "file", accept: ".zip", hidden: true, onchange: (e) => { const f = e.target.files[0]; e.target.value = ""; restoreBackup(f); } })),
        h("button", { class: "btn small", type: "button", onclick: async () => { const r = await act("/api/v1/open", { what: "workspace" }); if (r && !r.opened) toast(t("This PC has no file manager to open it with.")); } }, icon("folder"), t("Open the folder")))),
    h("div", { class: "lib-filters" },
      h("div", { class: "seg lib-groups", role: "group", "aria-label": t("What the files are") }, LIB_GROUPS.map(([k, w, ic]) =>
        h("button", { type: "button", "data-key": "lib-g-" + k, "aria-pressed": group === k ? "true" : "false", onclick: () => setUI("libGroup", k) },
          icon(ic), h("span", { text: t(w) }), h("span", { class: "chip count", text: String(k === "all" ? rows.length : counts[k] || 0) })))),
      h("label", { class: "field lib-owner" }, h("span", { class: "sr", text: t("Whose") }),
        h("select", { "aria-label": t("Whose"), "data-key": "lib-owner", onchange: (e) => setUI("libOwner", e.target.value) },
          h("option", { value: "", selected: !owner || null, text: t("Every owner") }),
          owners.map(([k, w]) => h("option", { value: k, selected: owner === k || null, text: w })))),
      h("label", { class: "field lib-q ai-in" }, h("span", { class: "sr", text: t("Find a file") }), icon("search"),
        h("input", { type: "search", "data-key": "lib-q", placeholder: t("Find a file by its name or whose it is"), value: UI.libQuery || "",
          oninput: debounce((e) => setUI("libQuery", e.target.value), 180) }))),
    h("div", { class: "lib-table", role: "table", "aria-label": t("Library") },
      h("div", { class: "lib-row lib-headrow", role: "row" }, ["File", "Whose", "About it", "Size", "Date", ""].map((w) => h("span", { role: "columnheader", text: w ? t(w) : "" }))),
      shown.length ? shown.map((r) => h("div", { class: "lib-row", role: "row", "data-group": r.group },
        h("span", { class: "lib-file", role: "cell" }, h("span", { class: "lib-ic", style: `--c:${LIB_COLOR[r.group]}`, "aria-hidden": "true" }, icon(LIB_KIND_ICON[r.kind] || "file")),
          h("span", { class: "lib-name" }, h("b", { text: fileName(r), title: r.name }), h("small", { text: t(LIB_GROUPS.find((g) => g[0] === r.group)[1]) + (r.name !== fileName(r) ? " · " + r.name : "") }))),
        h("span", { class: "lib-own", role: "cell" }, h("button", { class: "lib-ownkey", type: "button", title: t("Open"), onclick: () => goOwner(r.owner) },
          r.owner && r.owner.job ? mono(r.owner.company, "sm", r.owner.stage) : h("span", { class: "lib-ownic", "aria-hidden": "true" }, icon(r.owner ? "file" : "person")), h("span", { text: ownerWords(r.owner) }))),
        h("span", { class: "lib-about", role: "cell", text: rowWords(r) }),
        h("span", { class: "lib-size", role: "cell", text: bytes(r.size) }),
        h("span", { class: "lib-date", role: "cell", title: String(r.date || ""), text: String(r.date || "").replace(/^(\d{4})-(\d\d)-(\d\d).*/, "$2.$3") }),   // the day; the hour shows on a hover
        h("span", { class: "lib-keys", role: "cell" },                               // three fixed places: open, to the Desktop, take off; a row without one keeps its place empty
          r.open ? h("a", { class: "btn icon small", href: r.open, target: "_blank", rel: "noopener", title: t("Open"), "aria-label": t("Open {name}", { name: fileName(r) }) }, icon("open")) : h("span", { class: "lib-slot", "aria-hidden": "true" }),
          r.export ? h("button", { class: "btn icon small", type: "button", title: t("Copy to the Desktop"), "aria-label": t("Copy {name} to the Desktop", { name: fileName(r) }), onclick: () => libDo(r, "export") }, icon("desktop")) : h("span", { class: "lib-slot", "aria-hidden": "true" }),
          r.remove ? h("button", { class: "btn icon small danger", type: "button", title: t("Take off"), "aria-label": t("Take {name} off", { name: fileName(r) }), onclick: () => libDo(r, "remove") }, icon("close")) : h("span", { class: "lib-slot", "aria-hidden": "true" }))))
        : h("p", { class: "ins-none lib-none", text: t("No file matches.") })),
    h("div", { class: "lib-pager" },
      h("span", { text: match.length ? t("{a}–{b} of {n}", { a: page * LIB_PAGE + 1, b: page * LIB_PAGE + shown.length, n: match.length }) : "" }),
      h("button", { class: "btn icon small", type: "button", disabled: page <= 0 || null, "aria-label": t("Previous page"), onclick: () => setUI("libPage", page - 1) }, icon("back")),
      h("span", { class: "lib-pageno", text: `${page + 1} / ${pages}` }),
      h("button", { class: "btn icon small flip", type: "button", disabled: page >= pages - 1 || null, "aria-label": t("Next page"), onclick: () => setUI("libPage", page + 1) }, icon("back")))));
}
