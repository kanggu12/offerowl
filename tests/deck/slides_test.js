// Unit checks of the deck's page rules (src/deck_slides.js, src/deck_structure.js): which cards a project page prints, how figures
// that take the body's width share it, and the parts of the contents, the career slide and a chapter divider. Node only, no
// browser; the one profile it needs is written to a temporary folder of its own and removed.
//   node tests/deck/slides_test.js     -> one line per failed check, then "slide tests: N passed, M failed"
const fs = require("fs");                                         // the temporary profile
const os = require("os");                                         // the temporary folder
const path = require("path");                                     // paths
const DS = require("../../src/deck_slides");                      // the deck's page rules under test
const ST = require("../../src/deck_structure");                   // the chapters and the contents under test
const G = require("./fixtures/gallery.json");                     // fictional figure data in both languages

let pass = 0, fail = 0;                                           // counters for the final line
function ok(name, cond, detail = "") {                            // one check
  cond ? pass++ : (fail++, console.log(`FAIL ${name}${detail ? ": " + detail : ""}`));   // a failure prints its name and detail; passes stay quiet
}

for (const lang of ["ko", "en"]) {                                // both editions
  const g = G[lang], figs = [g.tree, g.timeline];                 // a page of two figures, as the full fixture's spread has
  const title = f => f.caption.split("**")[1];                    // a figure's title: the bold head of its caption
  // Cards worded from the figures' own titles and labels say nothing of their own, so the page prints none of them
  const repeats = [{ t: title(g.tree), b: g.tree.root[1], no: 1 }, { t: title(g.timeline), b: g.timeline.phases[1][0], no: 2 }];
  ok(`${lang}: cards that only repeat the figures are not printed`, DS.ownCards(repeats, figs).length === 0, JSON.stringify(DS.ownCards(repeats, figs)));
  ok(`${lang}: a figure's title alone over no text is a repeat too`, DS.ownCards([{ t: title(g.tree), b: "" }], figs).length === 0);
  // A card that says something of its own stays, even under a panel's title, and so does one with a head of its own
  const own = [{ t: title(g.tree), b: lang === "en" ? "Teams keep their own values in one place" : "팀마다 다르던 값을 한 저장소에 모음" }, { t: "Rollback", b: g.tree.root[1] }];
  ok(`${lang}: cards with words of their own stay`, DS.ownCards(own, figs).length === 2);
  ok(`${lang}: a list card whose items are all the figure's labels is a repeat`, DS.ownCards([{ t: title(g.timeline), b: [g.timeline.phases[0][0], g.timeline.phases[1][0]] }], figs).length === 0);
  ok(`${lang}: a list card with one item of its own stays`, DS.ownCards([{ t: title(g.timeline), b: [g.timeline.phases[0][0], "x y z"] }], figs).length === 1);

  // The figures that take the body's width: a canvas as wide as the frame's inside at the main figure's scale, and the tree and the
  // timeline stacked (side by side they stood in panels nearly twice as tall as they are)
  const size = DS.fullCanvas(lang === "en" ? "One line." : "한 줄.", lang);
  ok(`${lang}: the wide canvas keeps the main figure's scale`, Math.abs(size[0] - 1188 * 760 / 662) < 1 && size[1] > 500 && size[1] < 600, size.join("x"));
  const one = { type: "panels", caption: g.tree.caption, layout: "2v", panels: figs.map((f, i) => ({ title: title(f), mark: i + 1, figure: f })) };
  ok(`${lang}: a tree and a timeline share the wide frame stacked`, DS.wideLayout(one, size[0], size[1]) === "2v", DS.wideLayout(one, size[0], size[1]));
  // Two narrow, tall figures stand side by side instead
  const tall = { type: "panels", panels: [{ title: "a", figure: g.bars }, { title: "b", figure: g.columns }] };
  ok(`${lang}: two charts share the wide frame side by side`, DS.wideLayout(tall, size[0], size[1]) === "2", DS.wideLayout(tall, size[0], size[1]));
}

// rooms(): a spread's page whose cards only repeat its figures has no right column, so the drafting step sizes no side figure for it
{
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "offerowl-slides-"));   // this test's own folder
  try {
    const prof = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "..", "examples", "sample_full_ko.json"), "utf-8"));   // the fictional example
    const g = G.ko, p = prof.roles[0].projects.find(x => x.id === "alpha-2");   // a project of the example
    p.pages = [{ figure: p.figure, figures: p.figures, cards: p.cards },   // page one as it was
      { figure: g.tree, figures: [g.timeline], cards: [[g.tree.caption.split("**")[1], g.tree.root[1]], [g.timeline.caption.split("**")[1], g.timeline.phases[1][0]]] }];   // page two: the panels' titles over their labels
    delete p.figure; delete p.figures; delete p.cards;            // the pages carry them now
    const file = path.join(dir, "profile.json");                  // the profile, written here only
    fs.writeFileSync(file, JSON.stringify(prof));
    const r = DS.rooms(file, "ko")["alpha-2"] || [];              // one room per page
    ok("rooms: page one keeps its right column", typeof r[0] === "number", JSON.stringify(r));
    ok("rooms: a page of repeated cards has no right column", r[1] === null, JSON.stringify(r));
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });             // nothing left behind
  }
}

// The contents: one block in the room under the title, and the bars' label without a line on how to read them
for (const lang of ["ko", "en"]) {
  const groups = [{ no: "01", name: "A", page: 4, last: 6, items: [{ title: "x", tagline: "", page: "5" }] }];   // one chapter of one project
  const html = ST.contentsBody(groups, lang, 8);
  ok(`${lang}: the contents stand as one block`, /^<div class="contents"><div class="in">/.test(html) && /<\/div><\/div>$/.test(html));
  ok(`${lang}: the bars keep their label alone`, html.includes(`<b>${ST.WORDS[lang].structure}</b></div>`), html.match(/<div class="cap"[^>]*>.*?<\/div>/)[0]);
  ok(`${lang}: no words on how to read a chart`, !("timelineNote" in ST.WORDS[lang]) && !("structureNote" in ST.WORDS[lang]));
}

// A chapter divider: one or two projects stack from the top one gap apart; three spread over the panel as before; the timeline's
// caption is its label alone
{
  const tl = path.join(__dirname, "..", "..", "docs", "assets", "banner.png");   // any picture stands in for the timeline image
  const pr = n => Array.from({ length: n }, (_, i) => ({ title: `P${i + 1}`, page: String(5 + i) }));   // n projects
  const div = n => ST.chapterSlide({ no: "01", name: "A", projects: pr(n), stack: [["k", ["v"]]], timeline: tl }, "ko");
  ok("a chapter of one project is packed", div(1).includes('<div class="cr packed">'));
  ok("a chapter of two projects is packed", div(2).includes('<div class="cr packed">'));
  ok("a chapter of three projects spreads as before", div(3).includes('<div class="cr">'));
  ok("the chapter timeline's caption is its label alone", div(1).includes(`<figcaption><b>${ST.WORDS.ko.timeline}</b></figcaption>`), (div(1).match(/<figcaption>.*?<\/figcaption>/) || [""])[0]);
}

console.log(`slide tests: ${pass} passed, ${fail} failed`);      // the summary line run.py reads
process.exit(fail ? 1 : 0);                                       // a failure fails the run
