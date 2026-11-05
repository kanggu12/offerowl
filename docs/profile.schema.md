# Profile schema `resume-profile/0.1`

The shape of the one file that holds a person's facts. The panel builds it from the facts you keep, and `offerowl init` copies an
example to start one by hand. It holds personal data, so keep it out of any repository.

A profile comes in two forms, and the loader (`src/profile_loader.js`) reads both.

- **Plain fields**, below: what a person or the panel writes. A resume can be built from these alone.
- **The ledger form**, in this table: a long record of every role and project with its evidence text, as a script of your own might
  export it from your notes. It holds facts rather than sentences, so `draft write` turns it into resume text ([WRITING.md](WRITING.md)).

| Key | Shape | Meaning |
|---|---|---|
| `schema` | string | `resume-profile/0.1` |
| `person` | object | `name` and `email` are required. `birth`, `phone`, `linkedin`, `scholar` are optional |
| `summary` | object | `intro`, `highlights`, `layers` (the summary paragraph, the representative cards, the layers of the overview figure) |
| `roles[]` | list | One company. `key`, `heading`, `period`, `career` (the period and the Korean and English names; null for a short career), `context[]` (context sections such as a business overview), `projects[]` |
| `roles[].projects[]` | list | One project. `id` (company key plus a number), `title`, `period`, `body_md` (the evidence text), `source` (the source file and line) |
| `education[]`, `service[]` | list | Education and military service (the period and the Korean and English names) |
| `skills[]` | list | `category`, `items[]`. The `skillsFocus` of an application edition uses these category names |
| `sections[]` | list | The remaining sections: papers, patents, awards, certificates, training, press, outside activities (`title`, `body_md`, `source`) |
| `confirmed[]` | list | Sections of facts the person confirmed. The source priority is conversation, then confirmed, then profile, then _raw |

Every body field carries a `source`. A claim that the LLM makes during extraction cannot get in without a `source` as its evidence either.

## Profile fields

These are the fields that `src/resume_form.js` (the resume) and `src/deck_slides.js` (the portfolio deck) read. The example is `examples/sample_ko.json` (a fictional person). Start with `python3 src/resume.py init <folder>`.

| Key | Shape |
|---|---|
| `person` | `name` and `email` are required. `name_en`, `phone`, `tagline`, `links[]` ([name, visible text, address]) |
| `summary` | `headline` (one line), `intro.{ko,en}` (paragraph) |
| `roles[]` | `org`, `title`, `dept`, `place`, `start`, `end` (null while still employed, an empty string or no field when unknown), `projects[]` |
| `roles[].projects[]` | `id`, `title`, `period`, `summary` (one or two sentences; `==phrase==` is the yellow highlight). For the portfolio: `points[]` (bullets on the left of the slide), `figure` (`{type:"flow", steps:[[title, description]]}`, `{type:"compare", unit, beforeLabel, afterLabel, rows:[[metric, before, after]]}`, `{type:"layers", rows:[[layer, content]]}`, each with an optional `caption`). A project with a figure takes one slide in the deck |
| `education[]` | `school`, `major`, `degree`, `start`, `end` (null while still enrolled, an empty string or no field when unknown) |
| `skills[]` | `category`, `items[]` |
| `sections[]` | `title`, `title_en`, `items[]` (lists such as certificates and awards) |
| `service` | (optional) `{label, start, end}`, one period such as military service. The third line of the overview timeline |
| `summary.cards` | (optional) `[[title, text], ...]`, an even number. The two-column cards of the overview (for example target roles, main fields, strengths, industry domains) |
| `summary.highlights` | (optional) `[{title, where, rows: [[row name, text], ...]}, ...]`, up to four. The representative project cards (problem, what was done, result). The portfolio cover card uses them too |
| `summary.layers` | (optional) `[[layer, technology, place], ...]`. The hierarchy figure of the core competencies |
| `competencies` | (optional) `[[head, text], ...]`. The core competency bullets. A name listed in `competencyWeak` of the settings goes to the back, faded (an unknown name stops the build) |
| `about` | (optional) `[[title, paragraph or list of paragraphs], ...]`. The self-introduction band |
| `motivation` | (optional) The motivation paragraph (the `motivation` of the settings comes first) |

Text that differs by language can be given as `{ "ko": ..., "en": ... }` (`summary.intro`, `cards`, `highlights`, `layers`, `competencies`, `about`, `motivation`).
The English edition is built from the `<name>.en.json` that `python3 src/resume.py draft translate` makes, with the setting `lang: "en"` (the English name comes first).
The overview figures (timeline, hierarchy) are drawn by `src/overview_figures.py` before the build, at a fixed size, in the deck's font and colours.

Settings (job.json): `out`, `lang` (ko, en), `theme` (the name of a colour set), `form` (`detailed`, `compact` or `table`), `deckStyle` (`classic` or `clean`), `skillsFocus` (the list of skill categories to put in the front layer), `competencyWeak`, `projectOrder` (the order of project ids), `motivation`, `photo`, `style` (the style pack `src/style/<name>.json`, default `default`), `maxPages` (the page limit of the resume, default 3). `python3 src/resume.py draft jd` proposes `skillsFocus`, `competencyWeak` and `projectOrder` from a job posting.
A profile in the ledger form holds evidence text (`body_md`) instead of sentences. The loader reads it too (see [PARTS.md](PARTS.md)), but without the drafting step (`python3 src/draft.py write`, see [WRITING.md](WRITING.md)) the resume lists the ledger's project titles only.

Year and month are read as `2022.03`, `2022-03`, `2022/3`, `2022년 3월` or `2022`. An entry that cannot be read for a figure is left out of it and reported (the build continues).
When a per-language field (`{ko, en}`) has no text in the language being built, the build stops (so nothing is dropped silently). For the English edition, `draft translate` fills in `en`.

AI: when `OFFEROWL_LLM` is not set, the signed-in Claude Code is the default, else Codex. A local model (`openai-compat`) is optional.
The LLM is used only for fact extraction (`ingest`) and proposals (`draft`), and every result must pass the rules of `src/factcheck.py` (numbers and units, number words, English words and company or institution names that the evidence lacks) before it enters the profile.
