# Resume and deck parts

What the resume and the deck can draw, and which fields of the profile and the job each part reads. For the profile's
format, see [profile.schema.md](profile.schema.md).

## The loader

One loader, `src/profile_loader.js`, reads the profile for the resume, the deck and the figures, so the three cannot disagree on
names, periods, tenure or logos. It reads two shapes of `resume-profile/0.1`:

- the fields described in [profile.schema.md](profile.schema.md);
- the ledger form: `roles[].career` with `ko` and `en` halves, `education[]` and `service` with language halves,
  and `sections[].body_md` markdown.

Any text field may be a language pair `{ "ko": ..., "en": ... }`. A pair without the build language stops the build and names the
field. An explicit `null` in a pair means the field has no text in that language.

### Resume forms (`src/resume_form.js`, job setting `form`)

| Form | In the panel | Prints |
|:---|:---|:---|
| `detailed` | Detailed | the header, overview, career summary, education, competencies, skills, experience, other lists, about me, motivation |
| `compact` | One column | the name and one contact line, headline and intro, experience, skills, education and other lists, with no table, figure or logo |
| `table` | Tables | a personal table, then education, career, other lists, service and skills as tables, then experience, about me and motivation |

### Resume parts (`src/resume_form.js`)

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

The Korean edition keeps a faint English label to the right of each section title; the English edition has none. The tables have
preset column widths per language, and `job.widths` overrides them.

### Figures and logo tiles (`src/overview_figures.py`)

- Timeline: labels inside a bar (bold name, regular note after two spaces, a
  sub line), above a short career bar, or beside it; shared boundary months stay on one row; an unfinished degree with `fadeTo`
  fades out; a study-only lead-in is squeezed behind a double wave. The deck gets a flatter variant (1184 px) and one chapter
  variant per role with that role dark.
- Hierarchy figure with ink-centered text.
- Logo tiles: an image is trimmed and placed on a white rounded tile with a light outline; a square image with transparent corners
  is taken as a finished tile; `{ "text": "AB", "color": "#2F6EBA" }` draws a monogram.

### Deck parts (`src/deck_slides.js`, `src/deck_structure.js`, `src/deck_figures.js`)

The default layout is unchanged (cover, career overview, one slide per project with a figure, end). The job field
`"deck": "chapters"` turns on the chapter structure:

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

Figures come from a library of templates, listed in [DECK.md](DECK.md). They are drawn with the deck's own drawing parts, so the deck
checks (overflow, overlap, arrows, small text, contrast) measure them. A second figure in the narrow right column is drawn on its
own smaller canvas.

## Tests

- `node tests/parts/loader_test.js`: the loader (tenure, periods, language pairs, ledger markdown, ledger-form profiles) and
  the figure templates' data checks and drawings.
- `python3 tests/parts/run.py`: builds the fictional full example in both languages with the chapter deck and an ledger-form
  fixture, then checks the document check, raw markup in the text layer, every part listed above, embedded images,
  deck structure, deck defects and cut figure text. `--no-build` checks existing outputs.
- The fictional examples are `examples/sample_full_ko.json`, `examples/sample_full_en.json` with `examples/job_full_ko.json` and
  `examples/job_full_en.json`; `tests/parts/fixtures/export_shape.json` is a fictional ledger-form profile.
