# Interview kit

The interview kit turns a job's scene files into a search view you keep open during the interview, checks those
scenes before you rely on them, and lets you practise them aloud beforehand. It is the "Interview kit" of
[DESIGN.md](DESIGN.md) and closes phase 4 of [ROADMAP.md](ROADMAP.md). The code is the `src/interview/` package; the
commands run through `src/interview/cli.py`.

```bash
python3 src/interview/cli.py serve --job <workspace>/jobs/<job>          # the search view on http://127.0.0.1:8796
python3 src/interview/cli.py check --job <workspace>/jobs/<job>          # scene checks
python3 src/interview/cli.py cards --job <workspace>/jobs/<job>          # card defects in the real page
python3 src/interview/cli.py eval  --job <workspace>/jobs/<job>          # search hit rate on the job's eval set
python3 src/interview/cli.py plan  --job <workspace>/jobs/<job>          # question map
python3 src/interview/cli.py draft --job <workspace>/jobs/<job>          # new scenes for planned questions (model)
python3 src/interview/cli.py audit --job <workspace>/jobs/<job>          # posting coverage and portfolio claims; consistency with --consistency (model)
python3 src/interview/cli.py cue   --job <workspace>/jobs/<job>          # printable cue cards
```

`--job` takes the job folder or its `interview/` folder. Every command also takes `--kit` (a kit.json kept somewhere
else), `--workspace`, `--profile` and `--out`. Messages are in Korean or English: `OFFEROWL_LANG=ko|en`, else the
kit's `ui`, else Korean (the kit is written for Korean speakers who interview in English).

Only `cards`, `eval` and `cue --pdf` need a browser (Playwright with Chromium: `pip install playwright && python3 -m
playwright install chromium`). Only `draft`, `audit --consistency`, `audit --judge`, `plan --phrase` and practice
mode with an agent call a model. Practice mode transcribes speech only when faster-whisper is installed. Everything
else uses the Python standard library.

## The workspace

```
profile/profile.json          confirmed facts (docs/profile.schema.md)
stories.md                    behavioral stories, shared by every job
style/<name>.json             style packs
jobs/<job>/posting.md         the posting
jobs/<job>/research/*.md      company research notes
jobs/<job>/submitted/         the resume and portfolio that were sent (text, markdown or PDF)
jobs/<job>/interview/         scene files (*.md), kit.json, alts.json, eval_questions.json
out/interview/<job>/          what the commands write: plan, drafts, audit, eval and card results, cue cards, and
                              practice/ (one file per practice session) and model_cache/ (the audit's model answers)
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
| `coverage` | `{"strong": 0.6, "weak": 0.3, "spoken": true, "strong_roles": ["scenes", "deep"]}` | coverage thresholds; whether a scene is measured on what it says only, and the roles that can rate a line strong |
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

On a window 720 pixels wide or less (a phone) the same page changes shape: the question box takes its own row under
the keys, the tabs scroll sideways, the contents are one column, and the answers are one column that scrolls down
instead of screens that slide sideways, a size larger. Wider windows keep the board as it was: the phone rule never
applies at the sizes `cards` and `eval` measure by default, and `cards --size 390x844` measures every card in the
phone layout.

## Practice mode

The 연습 (Practice) key in the bar, or the page's address with `#practice` (the panel links there), opens a mock
interview. It is for practice only: the microphone is used only between Record and Stop, the feedback and your own
script appear only after you answer, and nothing listens to or suggests anything during a real interview.

- **Questions.** The question map (`plan`, built when practice first opens) gives the topics an interviewer has in
  front of them. Every topic a scene covers becomes one question, one per scene, the kinds taken in turn (posting,
  resume, portfolio, behavioral and company by default; openings and terms on request). Without an agent the
  question is the scene's own first interviewer line and the follow-ups are its later interviewer lines (the fixed
  list). With an agent, one call per session (`src/llm.py run()`) phrases the questions as an interviewer would, and
  one call per answer asks a follow-up about what you actually said, in English whatever language the agent usually
  answers you in; a follow-up that comes back in another language gives way to the scene's own.
- **Answers.** Record answers aloud (the browser's MediaRecorder) or type them. A recording is transcribed on this
  PC when faster-whisper is installed (below); otherwise its time and pauses are still measured and you type what you
  said. You can play the recording back in the tab; it is never saved.
- **Feedback, without a model,** compared with the scene's answer for that turn and with the job's evidence:
  - length: words against the scene's (short under 60 percent, long over 150 percent), and for a spoken answer its
    time against the scene spoken at 140 words a minute, and your own rate;
  - long pauses: silences of 2.5 seconds or more inside the answer, from the speech model's word times, else from the
    microphone level the page records every 50 ms;
  - fillers: the style pack's `fillers` list (um, uh, you know, ...; "like" only between commas, "kind of" not after
    "what"), with their rate a minute;
  - departures from your facts: a number changed against the same unit in the scene ("5 minutes" where it says 4,
    number words read as digits), numbers and names found neither in the scene nor in the evidence, and claims
    stronger than the scene's ("I led" where the scene gives the work to the team, a colleague or a proposal). With
    an agent, the follow-up call also lists departures; each is kept only when both of its quotes are found;
  - the key phrase: the scene's `==key phrase==` for that turn, landed when 60 percent of its words were said.
- **Timer and sessions.** The pane shows the session's clock and the answer's clock. Each session is kept on this PC
  as `<out>/practice/<id>.json` (every turn, its feedback and a summary: answers, time, mean length, long pauses,
  fillers, departures, key phrases landed); only the newest 500 files are kept. The setup screen lists the recent
  sessions, and the summary links to the session's cue cards.

| Setting | Meaning |
|---|---|
| `serve --backend` | the agent for practice (default: `OFFEROWL_LLM`, else the signed-in Claude Code CLI); `none` keeps to the fixed list |
| `OFFEROWL_STT_PYTHON` | a Python that has faster-whisper (default: the one running the server) |
| `OFFEROWL_WHISPER_MODEL` | model size or folder, default `base` (`small` is slower and more accurate) |
| `OFFEROWL_WHISPER_THREADS` | CPU threads for a transcription, default 4 |
| `OFFEROWL_WHISPER_DOWNLOAD=1` | allow one download of the model; without it only a model already on this PC is used |

The speech model never runs inside the server: each recording is decoded by `src/interview/transcribe.py` in its own
process at a lower priority, because a process holding the model's native threads must not start other programs, and
the server starts the agent's CLI. Recording needs a page the browser trusts with the microphone, which on a phone
means the page reached as `127.0.0.1` (for example through `adb reverse tcp:8796 tcp:8796`) or over HTTPS; typed
answers work on any page the server answers.

## Cue cards

`/cue` on the search view (`?ids=A1,B2`, `?sec=A,B`, `?roles=scenes,deep`) and the `cue` command print one scene per
card: the title, each interviewer line small and grey, my lines at full size with `**stress**` in bold, the
`==key phrase==` on the yellow highlighter, a faint mark for each breath and a new line for each sentence mark, and the
해석 under each of my lines in small type. Cards flow in two columns on A4 with dashed edges to cut along, and a card
breaks only when it is longer than a page; on a phone the page is one column. `cue --pdf` prints the page to
`cue_cards.pdf` with Playwright.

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

`audit` writes `audit.json` and `audit.md` (and `recall.json` with `--key`) to the output folder.

**Posting coverage** (no model) rates every posting line strong, weak or none (`src/interview/cover.py`). A term counts
when an item uses the word, a synonym, or (for a Korean word) all its syllable pairs. Strong: a scene or a resume deep
dive uses at least 60 percent of the line's terms and is about it (a term in its title, key line, first interviewer
line or phrasings); weak: some item uses at least 30 percent; none: no item does. A scene is measured on what it says
(titles, key line, dialogue in both languages), not on the writer's notes, which often quote the posting line they
answer; and a "what is X" term entry can make a line weak but never strong, since a definition does not show you did
the thing. `kit.json` `"coverage": {"spoken": false, "strong_roles": [...]}` restores the first version's rule.
`--judge` adds one model call that reads each line with its closest scenes (the rule's covering scenes, then the
closest by rare words) and says yes, partly or no: a strong line that no scene answers drops to weak, a weak line that
a candidate answers rises to strong, and the judge's reasons go into the report.

**Portfolio claims** (no model) list the lines of the portfolio an interviewer may ask about that no scene speaks to.
The portfolio is read in reading order and cut into claims (a sentence, a badge or a label of two words or more). A
claim is unanswered when it holds a phrase no scene or deep dive says: a number with its unit, where quantity words
count as numbers and "1,000+" and "a thousand" are the same amount; a name; or two content words in a row. When the
scenes give the same unit another amount ("Hundreds of researchers" against "dozens of researchers"), the claim says
so and ranks higher. The rule ranks the claims by the rarity of what is missing and by their shape (badges and
sentences before lists of tools) and lists the first 30. A portfolio holds many such claims (about a thousand on a
32-page deck), and rarity alone does not tell a notable claim from an unusual pair of words, so `--judge` adds one
call that reads every candidate and keeps the 20 an interviewer is most likely to ask about.

**Consistency** (`--consistency`, model-assisted) compares each scene's English with the submitted resume and
portfolio and with what the other scenes say:
- The documents are read in reading order and cut into paragraphs; a short header (a company, a date line, a title)
  stays with the paragraph it heads, because a date is only useful next to its name.
- Each scene gets the paragraphs of each document and the other scenes' sentences that share its rarest words
  (inverse document frequency over an inverted index, no model).
- Scenes are ranked by risk: how often the scene limits its own scope ("already existed", "a colleague's", "stayed a
  proposal"), claims in the first person ("I founded", "I ported"), gives dates or titles, and how closely it touches
  the documents. `--calls N` sends only the N riskiest batches of 12 scenes; without it every scene that touches the
  documents goes, four to a call.
- The model lists disagreements of number, date, title, scope, claim or name with the documents or with another scene,
  quoting both sides exactly. A flag is kept only when both quotes are found in the texts (the other scene's lines for
  a scene-to-scene flag); the others are counted as dropped. `--ids` and `--limit` narrow the scenes.

Every model answer of an audit is kept in `<out>/model_cache/` under a hash of the backend, the task and the prompt,
so a rerun over the same scenes asks the model nothing again (the newest 400 answers are kept; delete the folder to
ask afresh).

## Answer keys

`audit --key <file>` scores the audit against a person's own audit of the same kit:

```json
{
 "coverage_gaps": [{"posting_line": "Terraform and infrastructure as code", "expect": "none"}],
 "resume_contradictions": [{"id": "R2", "what": "the scene says ..., the resume says ..."}],
 "portfolio_contradictions": [{"id": "R1", "what": "the scene says about 5 minutes, the portfolio says 4"}],
 "portfolio_claims_without_answer": ["shown at the engineering day"]
}
```

- A coverage gap is found when the audit rates the same posting line (60 percent of its words) weak or none.
- A contradiction is found when a kept flag is on the same scene and is about the same problem: its quotes and reason
  share at least two content words with the key's description. The document a flag quotes does not decide it, since a
  person may file under the resume what the model shows from the portfolio. Flags on the same scene about another
  problem are counted beside it as `same_scene`.
- A claim is found when a listed claim holds at least half of the phrase's words, two of them for a phrase of two
  words or more, and one of its names or numbers when it has any.
- Recall is the share of the key's items found; precision is the share of the audit's findings (weak or none lines,
  kept flags and listed claims) that match a key item. A key is one person's list, so precision against it counts real
  findings the person did not list as misses.

### Measured against a person's audit

The scenes of one job were audited by hand (posting coverage, resume and
portfolio consistency, portfolio claims without an answer) and fixed them; the copy before the fixes and the 30
findings of that audit are the answer key. The kit holds 635 items, 588 of them scenes, 26 posting lines, a 6-page
resume and a 32-page portfolio. The audit ran with `--judge --consistency --calls 9 --key`: 11 model calls (2 judges,
9 consistency batches) of the signed-in Claude Code CLI, 244 seconds of model time in all.

| Part | Key | First version | Found (matcher) | Found (read) | Audit findings | Of them in the key |
|---|---|---|---|---|---|---|
| Posting coverage gaps | 4 | 0 | 2 | 2 | 17 lines weak or none | 2 |
| Resume contradictions | 12 | at most 3 | 8 | 7 | 29 kept flags, 0 dropped (both kinds) | 12 (10 by reading) |
| Portfolio contradictions | 4 | at most 1 | 3 | 3 | | |
| Portfolio claims without an answer | 10 | 0 (no such check) | 5 | 5 | 20 listed | 6 |
| **All** | **30** | **at most 4 (13%)** | **18 (60%)** | **17 (57%)** | **66** | **20 (30%)** |

- **First version.** Its coverage rule rated all four key lines strong. It had no portfolio claims check. Its
  consistency pass sends scenes in file order, four to a call, so nine calls reach 36 scenes, of which 3 are among the
  15 scenes the key names (they carry 4 of its items); the new risk order puts 14 of the 15 in its first 96 scenes
  and all 15 in its first 108.
- **Read.** The matcher counts one resume contradiction that reading does not: the flag on that scene is a real
  disagreement (the resume ends the work a month before the scene does) but not the one the key describes.
- **Precision by reading.** Of the 29 kept flags, 26 are real disagreements a careful reader would want to know
  about, and 3 are not (two flags on one pair of scenes about "a switch" against "switches", and one quote that is
  right in its own context). Ten of the 26 are the key's problems; the other 16 include the same resume claim
  contradicted in four more scenes than the one the key names.
- **Coverage.** Two of the four key lines are answered in this copy by scenes that first appear in it (they are absent
  from the copy saved an hour earlier); the judge reads both as answered. With those scenes removed, the stricter rule
  alone rates all four key lines weak.
- **Not found:** two resume contradictions whose document side never reached the model (one project is named only
  in the interviewer's question, and paragraphs are matched on my lines; the other claim sits in the resume's project
  table, which splits apart in reading order), two scenes flagged for another problem, one portfolio contradiction
  about where a measurement was made, and five portfolio claims, among them two numbers that disagree across two
  badges and a table of requests.
- **In-sample.** The risk signals, the prompts and the claims rule were written while looking at this key, so these
  are in-sample numbers. A second person's key on another job would measure them out of sample.

## Models

Every model call goes through `src/llm.py` `run()`: `OFFEROWL_LLM=claude-code|codex|openai-compat|none`, or
`--backend`. With `none` the commands say that no model was used and keep the rule-made results. Each call is logged
with its sizes only, never its text (`output/_llm/calls.jsonl`).

## The example

`examples/interview/` is a fictional workspace: the person of `examples/sample_ko.json` applying for a fictional
platform job at a fictional company. It has a posting, research notes, a submitted resume and portfolio as text, three
stories, a style pack, 15 scenes in three files, phrasings, a 15-question eval set and an answer key
(`expected_findings.json`). One scene (R1) says a rollback took "about 5" minutes where the portfolio says 4, so that
`check --strict` and `audit --consistency` have something to find, and one portfolio line (the engineering day) is
answered by no scene, for the portfolio claims.

```bash
python3 src/interview/cli.py serve --job examples/interview/jobs/gamma-platform
python3 src/interview/cli.py check --job examples/interview/jobs/gamma-platform
python3 src/interview/cli.py plan  --job examples/interview/jobs/gamma-platform --out /tmp/iv   # --out keeps outputs out of the repository
python3 src/interview/cli.py audit --job examples/interview/jobs/gamma-platform --out /tmp/iv \
        --key examples/interview/jobs/gamma-platform/expected_findings.json                       # coverage and claims scored, no model
python3 src/interview/cli.py cue   --job examples/interview/jobs/gamma-platform --sec A --out /tmp/iv
python3 -m pytest tests/interview          # no model, no browser, no speech model
```

## Relation to the private kit

The kit was generalized from the author's private interview kit, which held one job's names and sections in code.
What moved into data: the source files, their labels and roles, the section names, the synonym pair for the company,
the cross-reference patterns, the hidden labels, the fallback item and its advice, the search examples and the
wording rules. The private kit attached short English answers from a separate file to their items; its page no longer
showed them, so that path is gone. On the author's most recent job (636 items) the generalized kit loads the same
items, draws the same pixels under the bar, ranks the eval set the same way and reports the same checker result.
