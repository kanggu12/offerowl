# Interview kit

The interview kit turns a job's scene files into a search view you keep open during the interview, and checks those
scenes before you rely on them. It is the "Interview kit" of [DESIGN.md](DESIGN.md) and closes phase 4 of
[ROADMAP.md](ROADMAP.md). The code is the `src/interview/` package; the commands run through `src/interview/cli.py`.

```bash
python3 src/interview/cli.py serve --job <workspace>/jobs/<job>          # the search view on http://127.0.0.1:8796
python3 src/interview/cli.py check --job <workspace>/jobs/<job>          # scene checks
python3 src/interview/cli.py cards --job <workspace>/jobs/<job>          # card defects in the real page
python3 src/interview/cli.py eval  --job <workspace>/jobs/<job>          # search hit rate on the job's eval set
python3 src/interview/cli.py plan  --job <workspace>/jobs/<job>          # question map
python3 src/interview/cli.py draft --job <workspace>/jobs/<job>          # new scenes for planned questions (model)
python3 src/interview/cli.py audit --job <workspace>/jobs/<job>          # posting coverage, and consistency with --consistency (model)
```

`--job` takes the job folder or its `interview/` folder. Every command also takes `--kit` (a kit.json kept somewhere
else), `--workspace`, `--profile` and `--out`. Messages are in Korean or English: `OFFEROWL_LANG=ko|en`, else the
kit's `ui`, else Korean (the kit is written for Korean speakers who interview in English).

Only `cards` and `eval` need a browser (Playwright with Chromium: `pip install playwright && python3 -m playwright
install chromium`). Only `draft`, `audit --consistency` and `plan --phrase` call a model. Everything else uses the
Python standard library.

## The workspace

```
profile/profile.json          confirmed facts (docs/profile.schema.md)
stories.md                    behavioral stories, shared by every job
style/<name>.json             style packs
jobs/<job>/posting.md         the posting
jobs/<job>/research/*.md      company research notes
jobs/<job>/submitted/         the resume and portfolio that were sent (text, markdown or PDF)
jobs/<job>/interview/         scene files (*.md), kit.json, alts.json, eval_questions.json
out/interview/<job>/          what the commands write: plan, drafts, audit, eval and card results
```

Nothing is written into the job folder: every output goes to `--out`, by default `<workspace>/out/interview/<job>`.

## Scene files

A scene file is markdown. `## A. Section title` opens a section (one capital letter or a digit, then the title).
`### A1. 한국어 제목 / English title` opens an item; the id is a letter and a number, and a stories file may use
`## S8b. title` for an item at the second level. A section without item headings becomes one item per bold-labelled
bullet when it has three or more, and one item otherwise.

Labelled lines are written `**label** text` or `- **label**: text`:

| Label | Meaning |
|---|---|
| `면접관` | the interviewer's English line |
| `나` | my English line |
| `해석` | the Korean translation of the line above it |
| `핵심` | the one line to land |
| `주의`, `꼬리 대비` | cautions and follow-up notes |
| `KO`, `국문`, `EN` | older single-language answer fields, still shown |

Any other bold label in a bullet (`- **상세**: ...`) is a note. Bullets labelled with one of the kit's `hidden_labels`
(default `사용자 원문`, `근거`) are notes for the writer and never appear on the page.

My lines carry speech marks: ` / ` for a breath, ` // ` between sentences inside a line, `**stress**`, one
`==key phrase==` per scene, and Korean stage notes in brackets such as `(웃으며)`. Answers are 2 to 4 sentences of
18 to 35 words; the one-minute self-introduction stays one minute. Facts come only from evidence, and a general
explanation is labeled as general.

## kit.json

Every key is optional.

| Key | Default | Meaning |
|---|---|---|
| `ui` | `ko` | language of the page and the messages |
| `sources` | every `*.md` in the folder, then the workspace's stories | `[{"file", "label", "prefix", "role"}]` in order. `file` is relative to the interview folder; `@stories` is the workspace's stories file. `label` names the source on the page, `prefix` makes ids for items without one, `role` is `scenes`, `deep` (resume deep dives), `terms` ("what is X" entries) or `reference` (notes, stories) |
| `sections` | heading text | short tab name per section letter, e.g. `{"A": "Intro"}` |
| `synonyms` | none | extra synonym groups, added to `src/interview/synonyms.json` |
| `strip` | none | regular expressions (JavaScript syntax) for the writer's cross-references, removed before showing |
| `hidden_labels` | `사용자 원문`, `근거` | bullet labels that are never shown |
| `fallback` | none | the item shown when nothing matches (an "I don't know" scene) |
| `weak_hint` | none | `{"ko", "en"}` advice shown on the best card when nothing is close |
| `examples` | built in | `{"ko", "en"}` examples in the search box |
| `company` | "this company" | `{"ko", "en"}` the company's name for the question map |
| `alts`, `eval` | `alts.json`, `eval_questions.json` | the phrasings and the eval set, in the interview folder |
| `profile`, `stories` | `profile/profile.json`, `stories.md` | relative to the workspace |
| `style` | none | style pack name (`style/<name>.json` in the workspace) or path |
| `posting` | `posting.md` | relative to the job folder |
| `resume`, `portfolio` | first `submitted/*resume*` and `*portfolio*` file | relative to the job folder; `.txt`, `.md` or `.pdf` |
| `materials` | `posting.md`, `research/*.md`, `submitted/*.txt`, `submitted/*.md` | job-relative patterns that ground facts, besides the profile, the stories, the submitted resume and portfolio (PDFs too) and every markdown file of the interview folder |
| `research` | `research/*.md` | company research for the question map |
| `grow_skip` | none | ids or section letters left out of the length-growth rule |
| `draft_sections` | `posting P, resume R, portfolio F, term Q, behavioral D, company C, opening O` | the section letter a drafted scene of each kind joins |
| `coverage` | `{"strong": 0.6, "weak": 0.3}` | coverage thresholds |
| `size_queries` | first, middle and last eval question | the three searches of `cards --sizes` |

`alts.json` maps an item id to other ways the question may be asked. `eval_questions.json` is
`{"questions": [["Tell me about yourself", ["A1"]], ...]}`: a question and the ids that answer it.

## Style packs

The interview rules come from `src/interview/style_default.json` (AI-sounding words, padding phrases, banned
characters, particles spaced after Latin words) and the job's style pack. A style pack is the same file the resume
uses, with an `interview` object; lists add to the built-in ones:

```json
{
 "banned_chars": "",
 "interview": {
  "banned_words": ["rockstar"],
  "padding": ["That's a great question"],
  "forbidden": [{"pattern": "single-handedly|sole owner", "why": "it was a team effort", "in": "en", "except": ["A10"]}],
  "spaced_josa": true
 }
}
```

`banned_words` are whole English words, `padding` exact phrases, `forbidden` patterns checked in the English lines
(`en`), the 해석 lines (`ko`) or both, with `except` naming items they do not apply to.

## The search view (`serve`)

`serve` reads the scene files and serves one page on 127.0.0.1 (port 8796 by default). The page is the private kit's
page with its personal parts turned into data: Sidenote Classic, the English scene first with the Korean 해석 note box
under it (its badge on the first line), the interviewer's lines dimmed, the contents screen that folds the largest
groups until it fits, the tabs, the board of equal columns that places short answers in stacks and long ones across
several columns, and the type size and column width settings. It ranks by keywords (BM25 over the title, key line,
phrasings and text, with Korean particles stripped and synonym groups) in the browser, so it needs no model. Term
entries come first for a "What is X?" question and step back for a scenario question. Edits to the scene files show on
the next page load.

The similarity model is optional and off by default: `serve --model <bge-m3 folder>` (`tokenizer.json`,
`onnx/model_int8.onnx`; needs numpy, onnxruntime and tokenizers) shows a switch on the page that loads the model and
blends similarity into the ranking. Without `--model` there is no switch.

The server listens on 127.0.0.1 only and refuses requests whose Host header names another address. In a container,
use `--host 0.0.0.0` and publish the port to 127.0.0.1 only.

## Checks

`check` reads every scene (an item with 면접관, 나 or 해석 lines) and reports, per scene:
- form: the scene starts with 면접관; every 면접관 and 나 line has its 해석 right under it; every 해석 has Korean; the
  stress and key-phrase marks pair up; ` // ` never starts or ends a line;
- grounding: numbers and names in the English lines appear in the job's materials and the profile. By default the
  files as they are now are the reference, so a hand-written scene grounds itself, as in the kit's earlier checkers;
  `--base <earlier copy of the interview folder>` makes the earlier files the reference, so a rewrite may not bring in
  a number or a name the earlier files did not hold; `--strict` grounds in the materials outside the checked files
  only, with whole-word name matching (the mode `draft` uses);
- wording: banned words, padding phrases, forbidden wording, banned characters and spaced particles from the style
  packs;
- length, with `--base`: no scene's lines may get shorter, and with `--grow F` they must reach F times their earlier
  length (except `grow_skip`).

The last line is the verdict: `checked N scenes (of M items), problems K`, where K counts scenes with any problem.

`cards` opens every card in the real page (an id search shows that card first) at 2560x1300 and 1440x900 in the dark
theme and counts clipped text, speech marks left visible, empty fields, dialogue lines without a name tag, Korean lines
without their note box, interviewer-only scenes and wrong first cards. `--sizes` also opens the contents and three
searches at four window sizes in both themes. The verdict line per size is `W H cards N with problems M`.

`eval` types every question of the eval set into the page at 1920x1080 and counts a hit when the first card (rank one)
or one of the first three cards (top three) is one of the expected ids: `top-1 a/n, top-3 b/n`.

`cards` and `eval` start their own server on a free port, or use `--url` for one that is already running.

## Question map (`plan`)

`plan` collects the likely questions from the job's own text files, without a model:
- one entry per item of the posting (its list items, or its sentences when it has no lists);
- "tell me about this line" for each line of the submitted resume;
- follow-ups for each page of the submitted portfolio (pages split at form feeds, as pdftotext writes them, or at
  markdown headings);
- every abbreviation in the submitted resume and portfolio (a title set in capitals is not one) and every skill in the
  profile;
- behavioral and company questions (`src/interview/questions.json`), one more per heading of the research files;
- the opening logistics: greeting, sound check, camera, sharing the portfolio.

Each entry has rule-made questions in English and Korean and a coverage rating against the existing scenes (below).
`plan --phrase` asks the model to phrase the questions naturally, one small call per kind. The map goes to
`plan.json` and `plan.md` in the output folder.

## Drafting scenes (`draft`)

`draft` writes scenes for planned questions: by default those that no scene covers, or the ones named with `--ids`
(`--limit` caps the count). For each, the evidence is collected without the model: the planned line, the profile's
closest projects, the stories, and the matching lines of the posting, resume, portfolio and research. The writing
rules (`src/interview/prompts/draft_scene.md`, with the style pack's words filled in) and the evidence go to the model
through `src/llm.py` `run()`, one call per scene. Each answer is written in the scene format and checked in strict
mode. Passing scenes go to a new `drafts/drafts-<n>.md` in the output folder, failing ones to
`drafts-<n>.rejected.md` with their reasons. New ids continue after the highest id of their section letter, and a
drafted term joins the kit's term section. Nothing is overwritten: review the drafts and move the scenes you keep into
a scene file.

## Audits (`audit`)

Coverage rates every posting line: a term counts when an item uses the word, a synonym, or (for a Korean word) all its
syllable pairs, and an item is about the line when a term is in its title, key line or phrasings. Strong: an item uses
at least 60 percent of the line's terms and is about it; weak: an item uses at least 30 percent; none: no item does.
The covering items and their shares are listed.

`audit --consistency` compares each scene's English with the submitted resume and portfolio: the closest lines and
pages go with each scene, a few scenes per model call, and the model lists disagreements (numbers, dates, scope,
names, claims) with an exact quote from each side. A flag is kept only when both quotes are found in the texts; the
others are counted as dropped. `--ids` and `--limit` keep the calls few. Results go to `audit.json` and `audit.md`.

## Models

Every model call goes through `src/llm.py` `run()`: `OFFEROWL_LLM=claude-code|codex|openai-compat|none`, or
`--backend`. With `none` the commands say that no model was used and keep the rule-made results. Each call is logged
with its sizes only, never its text (`output/_llm/calls.jsonl`).

## The example

`examples/interview/` is a fictional workspace: the person of `examples/sample_ko.json` applying for a fictional
platform job at a fictional company. It has a posting, research notes, a submitted resume and portfolio as text, three
stories, a style pack, 15 scenes in three files, phrasings and a 15-question eval set. One scene (R1) says a rollback
took "about 5" minutes where the portfolio says 4, so that `check --strict` and `audit --consistency` have something
to find.

```bash
python3 src/interview/cli.py serve --job examples/interview/jobs/gamma-platform
python3 src/interview/cli.py check --job examples/interview/jobs/gamma-platform
python3 src/interview/cli.py plan  --job examples/interview/jobs/gamma-platform --out /tmp/iv   # --out keeps outputs out of the repository
python3 -m pytest tests/interview          # no model, no browser
```

## Relation to the private kit

The kit was generalized from the author's private interview kit, which held one job's names and sections in code.
What moved into data: the source files, their labels and roles, the section names, the synonym pair for the company,
the cross-reference patterns, the hidden labels, the fallback item and its advice, the search examples and the
wording rules. The private kit attached short English answers from a separate file to their items; its page no longer
showed them, so that path is gone. On the author's most recent job (636 items) the generalized kit loads the same
items, draws the same pixels under the bar, ranks the eval set the same way and reports the same checker result.
