# The portfolio deck

The deck is a 16:9 portfolio built from the same profile as the resume. With the job setting `"deck": "chapters"` it follows
the reference structure:

- a cover with stat tiles, a career path and focus columns;
- contents, and a career-at-a-glance slide;
- a divider per chapter, and one slide per project (or several, see [Spreads](#spreads)) with a breadcrumb, the client's
  logo, a role, context and stack line, scale chips, a lede, figures and numbered cards;
- a side rail on every inner slide, and an end slide.

A chapter is a company, or a chapter of another kind, such as research (see [Chapters that are not companies](#chapters-that-are-not-companies)).
The resume's layout, theme and drawing parts are shared (`src/portfolio/`). This page covers:

- the figure library;
- two figures on a project slide;
- spreads;
- chapters that are not companies;
- the figure drafting step;
- the deck tests.

## Figures on a project slide

A project's figures are `figure` plus `figures` (or, on a spread, each page's own). The deck places them the way the reference
slides do:

| What the project has | Left column | Right column |
|---|---|---|
| figures and cards | the main figure, 760 x 570, in a 662 x 497 frame | a side figure, 470 wide, at the height the cards leave, then the cards |
| figures, no cards | what I did (`points`) | the figure, 700 x 488 |
| cards only | the cards in a grid | |

- **Packing.** A main figure shorter than about 60% of its frame shares the frame with the next figure, as two panels. A lone strip
  in a tall frame reads as empty, and reference main figures are always full multi-panel frames.
- **The side figure.** The second figure goes to the right column when it is a side type (`pipeline`, `bars`, `metric`,
  `columns`, `trend`, `phases`, `cluster`) and draws there without losing any text. Otherwise it joins the main figure as a panel.
- **Three or four figures** become one main composite (`1+2` or `2x2`).
- **Older types.** The template types `flow`, `compare` and `layers` are older. `compare` and `flow` join a composite as
  `metric` and `pipeline`. A `layers` figure that cannot be placed is reported, never dropped without a word.
- **Card numbers.** A card may carry a number, `[head, text, 1]` or `{ head, text, mark: 1 }`. A panel, a zone, a node or a
  before/after side with the same `mark` shows the same badge, so a reader can match a card to the part of the figure it explains.

## The figure library (`src/generic_charts.js`)

Every template draws from data with the deck's own drawing parts (`src/portfolio/draw.js`): measured text, boxes, and arrows
whose heads snap to the box they point at. Because of that, the browser probe measures them like hand-drawn
figures: overflow, overlap, arrows, small text and contrast. All templates draw into one coordinate system. That is what lets
`panels` hold several of them in one frame.

| Type | Use | Data |
|---|---|---|
| `panels` | The main figure of a slide: two to four figures, each on a white panel with a title, a badge and a closing note. Layouts `1+2`, `2+1`, `2`, `2v`, `3v`, `2x2`, `3` | `{ layout, panels: [{ title, mark, note, figure }] }` |
| `architecture` | Zones of nodes, left to right, with labeled links. Nodes may hold a grid of squares (GPUs, members) | `{ zones: [{ title, kind, nodes: [{ id, title, sub, kind, units, unitKinds, mark }] }], links: [[from, to, label, kind]] }` |
| `rack` | Racks of units under a switch fabric, the servers drawn as squares | `{ fabric: { label, items }, racks: [{ name, sub, units: [[label, kind, count]] }] }` |
| `timeline` | Phases in lanes and milestones on a date axis | `{ phases: [[name, start, end, note, kind]], milestones: [[label, date, kind]], tracks }` |
| `gantt` | Workstreams of tasks on a month axis, with milestones and today | `{ groups: [{ name, tasks: [[name, start, end, kind]] }], milestones, today }` |
| `metric` | Before and after values under stated conditions | `{ unit, beforeLabel, afterLabel, rows: [[name, before, after, condition]], conditions, delta }` |
| `columns` | Grouped vertical bars on a value axis | `{ unit, series, groups: [[label, v1, v2]], highlight }` |
| `trend` | Lines over ordered points, labeled at their ends | `{ unit, x, series: [[name, values, kind]] }` |
| `tree` | A root, its children, their items | `{ root: [title, sub], children: [[title, sub, kind, [[title, sub, kind]]]] }` |
| `matrix` | Rows against columns with marks or short text, column bands, a chosen column | `{ cols, rows: [[name, ...cells]], groups, highlight }` |
| `beforeAfter` | The old structure next to the new one, sides that may chain their items | `{ before: { title, items, flow, note }, after: {...}, change }` |
| `pipeline` | Steps in a row, a second row running back | `{ steps: [[title, sub, kind]], groups: [[label, from, to]] }` |
| `bars` | One value per row, with an axis | `{ unit, rows: [[label, value, kind]], highlight, note }` |
| `phases` | A few named periods on months | `{ rows: [[name, start, end, note]] }` |
| `cluster` | Counts of nodes per role as squares | `{ unit, groups: [[name, count, note, kind]] }` |

`CATALOG` in the same file says the same in one line per type. The drafting step puts it in its prompt.

**Kinds and legends.** Color carries a meaning only with a word for it. A figure that uses a kind draws a legend of the kinds
it used, and a default look draws none. Rename a word with `legend: { mine: "Rebuilt by me" }`.

| Kind | Look | Korean | English |
|---|---|---|---|
| `mine` | blue outline | 맡은 부분 | My part |
| `key` | dark fill | 핵심 | Core |
| `old` | grey, dashed | 이전 | Before |
| `ext` | teal | 외부, 고객 | External |
| `data` | amber | 데이터, 저장 | Data |
| `plan` | dashed outline | 제안, 계획 | Proposed |
| `stop` | red | 막힘, 실패 | Stopped |
| `hl` | highlighter yellow | 근거 | Evidence |

**Schemes.** There are two schemes, `light` and `dark`, and both pass the deck's contrast check.
- `light` is the deck's own: the frame's paper shows behind the drawing.
- `dark` paints its own page and uses its own arrowheads, for pictures on dark pages (docs/VISUALS.md asks for two copies of
  every picture). In code: `render(fig, W, H, cut, { lang, scheme })`.

**Heights.** A figure ends under its content (the SVG is trimmed), and a frame centers it. Inside `panels`, each row gets the
height its figures need. The search finds the least height at which no more is cut than at full height (a note that holds at any
height, such as a link crossing, does not count against a height), and the spare height is shared in proportion.

**Layout rules that keep text whole.**
- *pipeline*: up to five steps a row, then the steps snake back on a second row. A short frame, such as the side column, keeps up
  to six steps on one row of narrower boxes when every title word still fits. A band may start on any row.
- *architecture*: a node that several links reach on one side grows until each arrow has its own point, 10 px apart.
- *phases*: a note sits inside its bar, else on the side of the bar with more room.

**Nothing is lost quietly.** Text that does not fit its box is shortened with an ellipsis, and the cut is listed; a room too
narrow for one letter and the ellipsis shows nothing, and that is listed too. A figure taller than its frame is listed, and so are
a link label with no room, a link to an unknown node, a link crossing that no lane order removes, and a band that would sit across
the snake's turn. The generic check counts every
note as a defect. `audit(svg)` is a static check of a drawing, with no browser: text outside the canvas, text over text, text
across a box edge, and text wider than its box. From the command line: `node src/generic_charts.js --audit fig.json [W H ko|en light|dark]`.

## Spreads

A project with `pages: [{ lede, figure, figures, cards }, ...]` takes one slide per page:
- each slide's title ends in `(1/2)`, `(2/2)`;
- the breadcrumb keeps one project number;
- the contents and the chapter list show the range, `9-10` (Korean `9~10`);
- the rail counts every page.

## Chapters that are not companies

A top-level `chapters` list adds chapters after the company chapters (research done during a degree, open source):

```json
"chapters": [{
  "key": "research", "kind": "research",
  "name": { "ko": "연구", "en": "Research" }, "enName": "Research",
  "title": { "ko": "연구원", "en": "Research assistant" }, "start": "2016.03", "end": "2018.12", "place": "Seoul",
  "funder": "Example Research Foundation", "timeline": "ganada", "logo": { "text": "R", "color": "#2F6EBA" },
  "lead": "...", "stack": [["Networks", ["MAC", "NS-2"]]],
  "projects": [{ "title": "...", "tagline": "...", "lede": "...", "figure": {}, "figures": [], "cards": [] }]
}]
```

- **Divider.** The divider shows the funder where a company divider shows its clients, labelled 연구 지원 or Funder (`kind:
  "opensource"` says 저장소 or Repository; `metaLabel` sets any word).
- **Timeline.** `timeline` names the education entry (or role) the chapter belongs to. `src/generic_figs.py` draws the
  chapter's timeline with that bar dark.
- **Logo.** `logo` is an image next to the profile or a monogram, drawn as a tile like the company logos.
- **Rail and contents.** The chapter takes a tab on the rail and a group in the contents.

The shared loader (`src/generic_profile.js`) does not carry `chapters`, so the deck and the figures read them from the profile
file with the loader's language rule (`pickDeep`).

## Drafting figures (`src/figure_draft.py`)

The drafting step proposes figure data for each deck project from its evidence. Nothing reaches the profile until a person
accepts it. It replaces `draft.py figures`, which proposed one of three simple types.

```bash
python3 src/figure_draft.py propose profile.json --max-calls 8      # -> profile.figures.json with every proposal and its checks
python3 src/figure_draft.py repair profile.figures.json profile.json # one more call for the flagged proposals, checked again
python3 src/figure_draft.py review profile.figures.json             # the list: proposal, slot, type, status, what was fitted, reasons
python3 src/figure_draft.py review profile.figures.json --accept all --reject 'p1#0.side'
python3 src/figure_draft.py apply profile.figures.json profile.json # -> profile.figs.json (never over the input)
```

- **Evidence.** A project's evidence is its own text, the text of the entries it names in `evidence: [ids]` (for example the
  ledger notes behind a deck project), and its chapter's facts. Both languages count. A short period such as `24.02` also counts
  as `2024.02`.
- **Calls.** The projects of one chapter share a call, up to three or four a call. `--max-calls` caps the calls, and a wrong
  answer is asked again only while the cap allows. The answer gives, per page, a main figure (usually `panels` with the card
  numbers) and a side figure. Every shown text is a `{ko, en}` pair when the profile has two languages.
- **The prompt.** Besides the catalog and the evidence, it gives each page's card heads and its side room, says which view suits
  which work (zones of a system, racks of a cluster, a hierarchy, options against criteria, a schedule, a change, measured numbers,
  and a pipeline only for a real sequence of steps), and what a panel of half the main frame holds.
- **Checks.** Every proposal is checked before anyone reviews it, and checked again on `apply` against the profile it is
  written into:
  - *shape*: the library's data check, and a side figure must be a side type;
  - *drawing*: the figure is drawn at its slot's size in every language, then the audit and the cut list are read;
  - *facts*: every value, count, date and number in a label, every Latin name in Korean text, every proper name in English text,
    and every Korean company name must be in that project's evidence (`src/factcheck.py`);
  - *style*: the style pack's banned characters and patterns.

  A proposal that fails any check cannot be accepted.
- **Side room.** A side figure is drawn at the room its page's cards leave, as the deck computes it
  (`node src/generic_deck.js --rooms profile.json ko`), with a number badge on every card, since `apply` numbers the cards that
  figure parts show and a badge narrows a card's head. A page whose cards fill the column gets no side figure.
- **Fit.** A proposal that fails only on layout gets lighter forms tried in turn. Notes are box subs, step notes, side notes,
  panel notes and link labels:
  - the notes of one panel, then of two, and so on, later panels first;
  - every note;
  - then panels from the end, with their notes and then without;
  - last, the first panel alone, with its notes and then without.

  The first form that passes every check stands in for the proposal. `fitted` says what was dropped, and `proposed` keeps the
  model's version. A lighter form never says more than the proposal.
- **Repair.** `repair` sends each flagged proposal back with its findings, its size and its evidence, in one call. The answers
  go through the same checks.
- **Card numbers.** On `apply`, a card whose number a figure part shows gets that number, so the badges pair up.
- **Tests.** The tests use a stand-in, `propose(..., ask=fn)`, or `--stand-in answers.json` on the command line.

## Tests

```bash
python3 tests/deck/run.py            # unit tests, then the gallery and the full fixture decks in the render container (heavy)
python3 tests/deck/run.py --no-build # the checks of decks already built
python3 tests/deck/run.py --unit     # node and python only
```

- **`tests/deck/figures_test.js`.** Every template is drawn in both languages and both schemes, at the main, wide and side sizes.
  The test checks:
  - the canvas and the label;
  - no NaN and no `undefined`;
  - a clean audit and nothing cut;
  - the dark page and its arrowheads, and the legends;
  - natural heights, and the badges in panels;
  - long text shortened and reported, and never wider than its room;
  - separate end points for links into one node, and a node that grows for them;
  - a band on the snake's second row, one row of steps in a short frame, a phase note before a late bar;
  - every data check, and the catalog.
- **`tests/deck/test_figure_draft.py`.** The drafting step with a stand-in model:
  - an invented value, an invented date, a name not in the evidence, an unknown type, a wide side figure and overlong text are
    each flagged;
  - flagged proposals cannot be accepted;
  - a crowded proposal stands in lighter, and the model's version is kept; notes go in growing sets of panels, link labels
    count as notes;
  - the prompt gives each page's side room;
  - repair sends the findings, and a repaired figure passes the same checks;
  - apply writes a new file, checks again and numbers the cards;
  - the call budget and batching hold, and the command line works end to end.
- **`tests/deck/run.py`.** It builds the figure gallery (`tests/deck/gallery.js`: every template, light and dark, main and side
  size, 30 slides per language). It also builds the full fixture: the fictional `examples/sample_full_<lang>.json` with a research
  chapter, a spread and second figures, 16 slides. Then it checks:
  - 0 probe defects and nothing cut;
  - the spread's marks and page range;
  - the research divider and its timeline;
  - at least six project slides with two figures or a composite;
  - card numbers, and no raw markup.


## Measured against a hand-drawn deck

A real profile was built through this path and compared slide by slide with its hand-drawn 32-slide deck. The figure data
came from `figure_draft.py` and the profile's evidence, with nothing typed by hand:
- seven model calls (six for proposals, one repair);
- 44 proposals, of which 35 passed every check and went on the slides;
- the first round flagged a count and a ratio that the evidence does not hold, and the repair call dropped both;
- of the 9 left out, 2 were side figures on pages whose cards leave no room, 6 did not fit their frame even in their lightest
  form, and 1 named a word the evidence lacks.

| | Before the library | With the library | Hand-drawn deck |
|---|---|---|---|
| Slides | 29 | 32 | 32 |
| A project over two slides, a research chapter | no | yes | yes |
| Project slides with a figure | 4 of 20 | 22 of 22 | 22 of 22 |
| Project slides with two or more figure parts | 0 | 18 of 22 | 22 of 22 |
| Slides whose cards carry the numbers of figure parts | 0 | 19 | 12 |
| Text labels in figures, per project slide | 2 | 29 | 71 |
| Boxes in figures, per project slide | 1 | 20 | 80 |
| Probe defects, English and Korean | 0, 0 | 0, 0 | 0, 0 |

The structure now matches. The figures still carry about 40% of the hand-drawn labels and a quarter of the boxes. The drafting
step chose pipelines and before/after structures far more often than the cluster grids, zoned architectures and measured
charts a person draws.

## What still falls short

- Hand-drawn figures are made for each project. They can include maps, protocol timing diagrams, screenshots and console
  views, which no template draws. The library covers the common shapes (structure, flow, layout, time,
  numbers), not every picture a project needs.
- A template lays out what it is given; it does not choose the most telling view. That choice comes from the drafting step and
  the person reviewing it.
- `audit()` approximates the browser's measures. The browser probe in the deck build is the final word.
- **Density.** The fit step trades density for a clean drawing. It drops notes and panels rather than shrinking text below the
  deck's 10 px floor.
- **Short figures.** A short main figure with nothing to pack beside it is centered in a tall frame, with paper above and
  below it.
- **Figures that find no place.** A figure that fits neither the side column nor the main composite is listed in
  `<out>_deck.left.json` and printed. It is not drawn, and the cut list (which the generic check reads) stays clean. The review
  step's side-room check keeps this rare.
