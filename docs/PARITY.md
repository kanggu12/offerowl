# Quality parity (phase 2)

The rule from [DESIGN.md](DESIGN.md): Offerowl's documents may not be worse than the hand-tuned reference editions.
This page lists the parts the generic path gained in phase 2, how they are measured against those editions, and what still
falls short. The editions belong to a real person, so the measurements were made in a private workspace and only the numbers
are kept here.

## What the generic path builds now

One loader, `src/generic_profile.js`, reads the profile for the resume, the deck and the figures, so the three cannot disagree on
names, periods, tenure or logos. It reads two shapes of `resume-profile/0.1`:

- the generic fields described in [profile.schema.md](profile.schema.md);
- the shape a ledger exporter writes: `roles[].career` with `ko` and `en` halves, `education[]` and `service` with language halves,
  and `sections[].body_md` markdown. Before phase 2 the generic path stopped with an error on such a profile.

Any text field may be a language pair `{ "ko": ..., "en": ... }`. A pair without the build language stops the build and names the
field. An explicit `null` in a pair means the field has no text in that language.

### Resume parts (`src/generic_form.js`)

| Part | Profile fields | Job fields |
|---|---|---|
| Header with info and location rows | `person.info`, `person.location`, `person.links`, `linkedin`, `scholar` | `photo` |
| Headline with a kept line break | `summary.headline` (a `\n` breaks the line) | |
| Overview timeline | roles, education, service; `education[].timeline: false` keeps an entry off; `summary.timeline.break` squeezes a study-only lead-in | |
| Overview cards, selected projects | `summary.cards`, `summary.highlights` | |
| Career summary with logos, place, department, role and tenure; total tenure in the title | `roles[].logo`, `place`, `dept`, `title`, `note`, `start`, `end` | `tenure: false`, `widths.career` |
| Education with logos and grey second lines | `education[].logo`, `school`, `sub`, `major`, `majorSub`, `degree`, `note` | `widths.education` |
| Hierarchy figure | `summary.layers` | |
| Core competencies with evidence projects | `competencies: [{ name, text, evidence: [project ids] }]` | `competencyWeak`, `competencyDrop` |
| Skills with JD layers | `skills` | `skillsFocus`, `skillsStrong`, `skillsHighlight`, `skillsEdit` |
| Company bands with logo, badge, tenure, department line and description | `roles[].badge`, `sub`, `desc`, `context` | `projectOrder` |
| Projects | `projects[].title`, `period`, `summary`; `resume: false` keeps a deck-only project out | |
| Other sections | `sections[]` with `items`, `lines` (`[main, org, date]`), `rows` and `head` with `align`, styled cells `{ t, bold, accent }`, `note`, `groups` of those, or a ledger `body_md` (tables and plain bullets only) | `sections` (titles to keep, in order) |
| About me with an optional quote box | `about: [[title, text], { quote, text }]` | |
| Motivation | `motivation` | `motivation` |
| Name footer | | `footerLabel` keeps the older label footer |

The Korean edition keeps the faint English label to the right of each section title; the English edition has none, as on the
hand-tuned English editions. Table widths per language are the ones measured on the hand-tuned editions.

### Figures and logo tiles (`src/generic_figs.py`)

- Timeline with the row geometry of the hand-tuned editions: labels inside a bar (bold name, regular note after two spaces, a
  sub line), above a short career bar, or beside it; shared boundary months stay on one row; an unfinished degree with `fadeTo`
  fades out; a study-only lead-in is squeezed behind a double wave. The deck gets a flatter variant (1184 px) and one chapter
  variant per role with that role dark.
- Hierarchy figure with ink-centered text.
- Logo tiles: an image is trimmed and placed on a white rounded tile with a light outline; a square image with transparent corners
  is taken as a finished tile; `{ "text": "AB", "color": "#2F6EBA" }` draws a monogram.

### Deck parts (`src/generic_deck.js`, `src/generic_structure.js`, `src/generic_charts.js`)

The default layout is unchanged (cover, career overview, one slide per project with a figure, end). The job field
`"deck": "chapters"` turns on the chapter structure of the hand-tuned deck:

- cover with stat tiles (`summary.stats`), a career path strip (`roles[].journey: { phase, line, key }`) and focus columns
  (`summary.focus`); its headline may differ from the resume's (`summary.deckHeadline`);
- contents with chapter bars sized by slide count and every project with its tagline and page (`summary.contents` is the lede);
- career at a glance: flat timeline, hierarchy layers and two selected projects (`summary.glance`);
- a chapter divider per company: logo, number, name (`roles[].chapterName` for long names), role, period, location, clients
  (`roles[].clients`), lead (`roles[].lead`), the projects with pages, the core stack (`roles[].stack`) and the chapter timeline;
- project slides with a breadcrumb, a tagline, a client logo plate (`projects[].logo`), a role, context and stack line with scale
  chips (`projects[].role`, `context`, `stack`, `chips`), a lede (`lede`, else `summary`), and a body of figures and cards
  (`figure`, `figures`, `cards`); `deck: false` keeps a project off the deck;
- a side rail on every inner slide.

Figure templates: `flow`, `compare`, `layers` (before phase 2) and `pipeline`, `beforeAfter`, `bars`, `matrix`, `phases`,
`cluster`. The new ones are drawn with the deck's own drawing parts, so the deck checks (overflow, overlap, arrows, small text,
contrast) measure them like the hand-drawn ones. A second figure in the narrow right column is drawn on its own smaller canvas.

## How parity was measured

A real profile, exported from its ledger, was built through the generic path twice: as exported, and with an overlay that
carries the text of its current hand-tuned editions (cards, competencies, item sentences, about, motivation, credentials, deck
text). The overlay separates what the engine draws from what the profile contains. Pages were compared as pixels at 60 dpi
against the hand-tuned PDFs.

| Document | Before phase 2 | After, as exported | After, with the editions' text |
|---|---|---|---|
| Korean resume | build stops with an error | builds, 7 pages, ledger titles only | 6 of 6 pages, each within 0.24% differing pixels |
| English resume | build stops with an error | builds, 7 pages, Korean ledger text | 7 of 7 pages, each within 0.32% |
| A submitted English edition (JD-tailored) | not possible | | pages 3 to 6 within 0.09% of its rebuild; pages 1 and 2 differ by the older figure versions that edition keeps |
| Portfolio deck | 3 slides with 'undefined' labels | 3 slides (default layout) | 29 slides in the chapter structure, 0 deck defects in both languages; the hand-tuned deck has 32 |

## What still falls short

- **Sentences from a ledger.** As exported, a profile holds ledger notes, not resume sentences. Without the drafting step the
  resume lists ledger project titles only, and an English edition shows the Korean ledger text. Parity above needs the editions'
  own text.
- **Figures.** The hand-tuned deck draws each project's figure by hand (dense multi-panel diagrams with numbered marks that tie
  figure parts to cards). The templates cover common shapes only, and a project needs figure data to get one; projects without it
  get text cards. `draft figures` proposes only the first three types.
- **Deck structure details.** No numbered marks between figures and cards, no project spread over two slides, no chapter that is
  not a company (a research chapter), no screenshots.
- **Frozen figure versions.** A submitted edition keeps the figure style of its day; the generic figures have the current style only.
- **Badges next to logos** need `src/badge.py`, which this repository does not have yet; without it the badge is left out when a
  logo is shown.
- **Assets.** `resume.py` copies only the profile file into the container, so logo images next to a profile outside the
  repository are not seen; for the parity measurement they were copied in by hand.
- **The generic check** (`src/check_generic.py`) reads the raw profile and stops on language-pair titles and exporter-shaped roles;
  it should read through `src/generic_profile.js`.
- **Selection.** JD-tailored choices (which items, competencies and order) still come from a person or `draft jd`; their quality
  was not measured here.

## Tests

- `node tests/parity/loader_test.js`: the loader (tenure, periods, language pairs, ledger markdown, exporter-shaped profiles) and
  the figure templates' data checks and drawings.
- `python3 tests/parity/run.py`: builds the fictional full example in both languages with the chapter deck and an exporter-shaped
  fixture, then checks the repository's generic check, raw markup in the text layer, every part listed above, embedded images,
  deck structure, deck defects and cut figure text. `--no-build` checks existing outputs.
- The fictional examples are `examples/sample_full_ko.json`, `examples/sample_full_en.json` with `examples/job_full_ko.json` and
  `examples/job_full_en.json`; `tests/parity/fixtures/export_shape.json` is a fictional exporter-shaped profile.
