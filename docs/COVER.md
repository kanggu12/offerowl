# Cover letters

A cover letter answers the lines of one job posting, in the posting's order, with facts from your profile. Four rules
hold for every letter, and `check` tests each of them:

- Every sentence points to the evidence it rests on, and the fact check drops any sentence with a number, a name or a
  tool that this evidence does not hold.
- The letter repeats no sentence of the resume built for the same job.
- It has no numbers unless the style pack allows them.
- It fits one page.

It shares the header and the prose paragraph of the resume (`src/layout.js`), so a letter and a resume of one
application read as one set.

## Try it

The example is a fictional person (`examples/sample_ko.json`) and two fictional postings, one Korean and one English.

```bash
# 1. posting -> plan: the posting's lines matched to evidence. --backend none uses word matching only
python3 src/cover.py plan examples/sample_ko.json examples/cover/posting_en.md --backend none -o output/cover_plan.json

# 2. plan -> letter: needs a model. The shipped, reviewed plan and letter sit beside the postings
python3 src/cover.py draft examples/sample_ko.json examples/cover/plan_en.json -o output/cover.json --style examples/cover/style.json

# 3. letter -> DOCX and PDF (renders in the container, like the resume)
python3 src/cover.py build examples/sample_ko.json examples/cover/cover_en.json --job examples/cover/job_en.json --dest output/example

# 4. every check, with the PDF
python3 src/cover.py check examples/sample_ko.json examples/cover/cover_en.json --pdf output/example/cover_en.pdf --style examples/cover/style.json
```

Without `-o`, the files of a posting that sits in `jobs/<job>/` go to `jobs/<job>/cover/` (`plan.json`, `cover.json`,
`cover.docx`, `cover.pdf`), and those of any other posting go beside it.
`python3 src/cover.py run <profile> <posting> --dir <folder>` runs the four steps in a row. The last line of `check` is
the verdict, for example `cover check: PASS (9 passed, 0 not run)`. Messages follow `OFFEROWL_LANG` (`ko` or `en`).

## The four steps

### plan

`plan <profile> <posting> [-o plan.json] [--lang ko|en] [--company X] [--role Y] [--allow NAME] [--no-motivation]`

`--company` and `--role` are needed only to correct the posting: left out, both are read from it.

1. **Reads the posting.** Sections are found by their headings (responsibilities, qualifications, preferred; the Korean
   equivalents too). Every item becomes a line with an id (`d1`.. duties, `q1`.. requirements, `p1`.. preferred) and an
   `order` that follows the posting. A posting the parser cannot read is handed to the model, and each line it returns
   must occur in the posting text.
2. **Matches each line to evidence** with one model call. The model sees the lines and an index of the profile (one row per
   project: where, when, title, opening words, key words) and answers per line: up to three entries, a strength
   (`strong`, `weak`, `none`), the tools the line names that the entries do not show, and a one-sentence basis. Every
   id is checked against the profile; a `strong` line with no existing entry becomes `none`; a tool named by the line and
   absent from the chosen entries takes the line down to `weak`, unless another entry names that tool, in which case that
   entry is added. Without a model, word matching (BM25 with a small English and Korean bridge) does the same job and the
   plan says so (`matched_by: "words"`).
3. **Marks the gaps.** A line rated `none` is not answered. A tool that the posting asks for and no entry of the profile
   names goes into `gap_terms`, and the letter may not claim it.
4. **Plans the paragraphs.** The model proposes groups of neighbouring lines (three to five paragraphs, about ten lines).
   The plan accepts them only if they are sound (known lines, no repeats, the posting's order kept) and otherwise groups
   neighbouring lines itself. When more than `max_lines` (12) lines are left, the strongest duties stay.

### draft

`draft <profile> <plan.json> [-o cover.json] [--style pack] [--resume file] [--repairs 1] [--backend name] [--raw answers.json]`

The letter is an opening, an optional paragraph on why this team (it may use only what the posting says about the
company), one paragraph per planned group, and a closing. One model call writes all paragraphs as sentences with
evidence ids; every sentence goes through the fact check (below). If sentences were dropped, repeat the resume, or leave
a planned line unanswered, one more call rewrites only those paragraphs. Then the letter is cut to its budget. The prompt gives every
paragraph its own share of `max_words` (`max_chars` in Korean); while the letter is still over the whole budget, the
paragraph that is furthest over its share gives up the sentence that speaks least to its posting lines, as long as no planned
line loses its only answer and no paragraph is left empty. What still fails after that is listed in `unresolved`, and `check`
fails on it; a plan made from evidence that has since changed is listed there too (`stale`). `--raw` keeps what the
model wrote, before any check, for audit. The salutation and the closing line are not written by the model; the renderer
supplies them in the letter's language.

Without a model, `draft` writes an empty skeleton (`why_empty` tells why), lists the evidence of every paragraph under
`todo`, and exits with 2. Fill the sentences in by hand; `check` accepts hand-written letters.

### build

`build <profile> <cover.json> [--job job.json] [--dest folder]`

Renders `output/<out>.docx` and `.pdf` inside the render container (`./run.sh`), using `src/cover_form.js` and the same
LibreOffice step as the resume. The renderer tries three spacing levels and stops at the first that fits one page;
if even the tightest does not, `build` says by how much to shorten the letter. Files outside the repository are copied to
`output/_inputs/` first, as `resume.py` does.

### check

`check <profile> <cover.json> [--plan plan.json] [--pdf cover.pdf] [--resume file] [--style pack] [--json out.json]`

| Check | Passes when |
|---|---|
| evidence ids | every sentence cites existing ids; only framing sentences go without, and only in the opening, the motivation and the closing; the evidence the plan was made from is unchanged |
| fact check | no sentence has a number, a name, a tool or an organisation that its cited evidence lacks |
| no resume sentence repeated | no sentence copies the resume (below) |
| duties covered in order | every planned line is answered, in the posting's order, and no line rated `none` is answered |
| no claim beyond the profile | no tool of `gap_terms` appears in the letter |
| style pack | no banned character, pattern or word; no run-on sentence |
| length | within the word (English) or character (Korean) budget |
| one page | the PDF has one page (needs `--pdf`) |
| layout | the body clears the footer, no number is split from its unit (needs `--pdf`); lone words at paragraph ends are listed as polish |

A check that could not run is printed as `skip` and counted as "not run", never as passed.

## What the fact check looks at

For one sentence, against the text of the evidence it cites (a block id `alpha-1#3` cites that block, a project id
`alpha-1` cites the whole project; the words naming the company and the role come with every block):

- **Numbers.** With `numbers: forbid` (the default) any number is dropped: digits, `40%`, and counted amounts
  (`three`, `dozens`, `두 개`). With `numbers: evidence` a number must be one that the evidence states.
- **Names and tools, English letters.** A capitalised word inside a sentence, an upper-case word and a mixed-case word
  (`Kafka`, `AWS`, `gRPC`) must occur in the cited evidence, and so must any tool name of the profile (a single-word item of a skills row, or an
  unmistakable name such as `AWS` or `PostgreSQL`) wherever it stands, in lowercase or at the start of a sentence. Ordinary
  lowercase words need nothing. A tool written in Korean in the
  evidence counts for its English name (`리눅스` for `Linux`). The company, the role and the place from the posting are
  allowed.
- **Names and tools, Korean letters.** Every Latin word and every organisation name (`...은행`, `...페이`, `...랩스`)
  must occur in the cited evidence, or be the posting's company.
- **Names spelled in another language.** When the evidence says `알파페이` and the letter says `Alpha Pay`, the sentence
  declares it: `"names": {"Alpha Pay": "알파페이"}`. The declaration holds only if the source text occurs in the cited
  evidence.
- **Gap terms.** A tool listed in the plan's `gap_terms` is dropped wherever it appears.
- **Framing sentences.** A sentence with `"frame": true` cites nothing, may stand only in the opening, the motivation or
  the closing, and passes the same name and number rules with the posting's company and role as the only names.
- **Style pack.** Banned characters, patterns and words, and a length limit per sentence.

The repeat check measures the longest run of words (characters in Korean) that a sentence shares with the resume. A
sentence repeats the resume when the run reaches `repeat_run` (14 words), or when a run of at least `repeat_min`
(6 words) makes up `repeat_share` (60 percent) of the sentence. Reusing a phrase is normal; copying a sentence is not.
The resume is the PDF or text file given with `--resume`; without one, the text that the profile's resume prints
(summaries, competencies, introduction) stands in.

## Files

### plan.json (`offerowl-cover-plan/0.1`)

| Key | Meaning |
|---|---|
| `lang` | letter language, `ko` or `en` (the posting's language unless given) |
| `posting` | `company`, `role`, `location`, `overview` (what the posting says about the company and the team), `sha` |
| `lines[]` | `id`, `order`, `kind` (`duty`, `requirement`, `preferred`), `section`, `text`, `strength` (`strong`, `weak`, `none`), `ev` (project, block or loose ids), `missing` (tools the line names that `ev` does not show), `basis`, `source` (`model`, `words`, `reviewed`), `use` (answered by a paragraph), `skipped` (why not) |
| `groups[]` | `id`, `lines`, `theme`: the body paragraphs, in the posting's order |
| `fit` | entries that represent the person for the whole posting; they feed the opening and the motivation |
| `gap_terms` | tools the posting asks for and the profile never names |
| `allow` | extra names the letter may use besides the company and the role |
| `motivation` | whether the letter has the "why this team" paragraph |
| `matched_by`, `notes`, `evidence_hash`, `style` | how it was made, what to know, a fingerprint of the evidence used, the style pack |

A plan is meant to be read and edited: change a strength, add an id to `ev`, move a line between groups or set
`use` by hand, then draft again. The lines use the vocabulary of the posting audit in the interview kit (strong, weak or
none), so one posting analysis can serve both.

### cover.json (`offerowl-cover/0.1`)

| Key | Meaning |
|---|---|
| `lang`, `job` | language; `company`, `role`, and an optional `tagline` for the header |
| `signature`, `salutation`, `closing` | optional overrides; the renderer supplies the salutation and the closing in the letter's language |
| `paragraphs[]` | `id`, `kind` (`opening`, `motivation`, `duties`, `closing`), `duties` (line ids), `sentences[]` |
| `paragraphs[].sentences[]` | `text`, `ev` (evidence ids), `duties` (line ids answered), `frame`, `names` |
| `dropped[]` | sentences the fact check rejected, with the reasons |
| `unresolved[]` | what is still wrong after the repair round |
| `plan`, `stats`, `style` | the plan it answers, word and call counts, the style pack name |

Evidence ids: `alpha-1` is a project, `alpha-1#3` its third block (a bullet, a paragraph or a table row), `alpha#c1.2` a
block of the role's context section, `role:alpha` the role's header, `summary#intro`, `competencies#2`, `about#1`,
`skills#Platform`, `sections#1`, `education#1` the loose parts of the profile.

### job.json (render settings)

`out` (file name in `output/`), `lang`, `theme` (a colour set of `src/themes.json`), `tagline`, `person` (fields that replace
`profile.person` for this letter: `name`, `name_en`, `email`, `phone`, `links`, `location`, `tagline`), `photo` (as the
resume takes it), `density` (`0`, `1` or `2`; the build step raises it on its own).

### Style pack

The same JSON as the resume's style pack (`src/style/<name>.json`, `<workspace>/style/<name>.json`, or a path), with
`banned_chars` and `banned_patterns` as before and an optional `cover` object:

| Key | Default | Meaning |
|---|---|---|
| `numbers` | `forbid` | `forbid`, or `evidence` (a number must also stand in the cited evidence) |
| `banned_words` | none | words and phrases the letter may not use |
| `tone` | plain, first person | one line per language that the prompt carries |
| `max_words`, `max_chars` | 560 English words, 1900 Korean characters | length budget of the body |
| `sentence_words`, `sentence_chars` | 55, 140 | longest sentence |
| `repeat_run`, `repeat_min`, `repeat_share` | 14, 6, 0.6 (English); 40, 14 (Korean) | when a sentence counts as a copy of the resume |

`examples/cover/style.json` shows the file.

## What it cannot check

- Whether a sentence means what its evidence means. The fact check compares numbers, names and tools; a person reads the
  rest. The panel is meant to show each sentence with its evidence for that.
- Whether an English spelling is the right translation of a name. It checks that the source text exists in the cited
  evidence, not that the translation is good.
- Anything about the company beyond the posting. There is no research step; the motivation paragraph may only restate
  what the posting says.
- Framing sentences make no claim that the checker can see, so they are limited to two or three per letter by the prompt.

## For the app

The command line is a thin layer over functions that a panel or an API can call: `cover.plan(profile, posting_text, ...)`,
`cover.draft(profile, plan, ...)`, `cover.build(profile_path, cover_path, job_path)` and
`cover.check_cover(profile, cover, ...)`, which returns `{ok, checks: [{key, status, detail, items}]}` with a stable `code` on
every item. The files above are the whole state, so each step can be repeated alone and a hand edit survives until the
next `draft`.

## Tests

```bash
python3 -m unittest discover -s tests/cover                         # no model, no container
OFFEROWL_RENDER_TESTS=1 python3 -m unittest discover -s tests/cover  # also renders both example letters (Docker)
```

The model tests replace `llm.run` with a stand-in that answers from a table, so the plan, the draft, the repair round and
the skeleton path run without a model.
