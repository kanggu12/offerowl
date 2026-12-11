# Writing: drafts from evidence

A profile in the ledger form ([The profile format](DOCUMENTS.md#the-profile-format)) holds facts, not resume sentences. This page describes the step that writes every part
the resume prints from those facts, the checks every drafted sentence passes, the depth review that says what a true sentence
still leaves out, the style packs that carry a person's writing rules, the claim-strength check, how the cover letter uses
them, and JSON Resume import and export.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagram-sentence-dark.svg">
  <img alt="How one sentence is made. A fact you confirmed carries the source&#x27;s own words. The AI backend drafts the sentence from that evidence and cites its ids. The fact check holds every number, name, tool and claim against the evidence: a sentence that fails is stopped, rewritten once from the same evidence, and dropped if it still fails. The style pack checks the wording. The page is typeset, the layout is checked, and then it can be exported" src="assets/diagram-sentence-light.svg" width="100%">
</picture>

## The drafting step

```bash
./offerowl draft write profile.json --job posting.md --style mine     # writes profile.draft.json, its record in output/_draft/
./offerowl draft check profile.draft.json --style mine                # every drafted sentence against its evidence again
```

`python3 src/write_resume.py write|check` runs the same code. The input profile is never overwritten.

### What it writes

| Part | Profile field | Notes |
|---|---|---|
| Headline | `summary.headline` | one line that leads with what the target cares about most, no highlight |
| Introduction | `summary.intro` | one or two sentences with one `==highlight==` |
| Overview cards | `summary.cards` | target role (the role first, then its scope in the posting's words: an aim, not a claim of past work), focus (the methods, tools and settings central to the target), strengths (the breadth of the record across its field and the depth of the person's own hands-on scope, not two narrow skills), industries; the target card may use the posting's words |
| Selected projects | `summary.highlights` | challenge, action and result rows; the result row has one highlight; the place line ("Nara Cloud  2024 ~ 2025") is computed, not written |
| Core competencies | `competencies` | four to six (the pack decides), each `{name, text, evidence}`; `evidence` is the projects its cited blocks belong to |
| Company line | `roles[].desc` | one sentence per role, from the role's head and context blocks |
| Work-history items | `roles[].projects[].title`, `short`, `summary` | one item is one project; sentences in the order scope, decision, result ([The rubric](#the-rubric)); exactly one highlight per item |
| About me | `about` | the pack's number of sections (three by default), an optional quote box |
| Motivation | `motivation` | two or three sentences; a sentence about the company may only use the posting's own text |
| Deck cover and overview | `summary.stats`, `summary.focus`, `roles[].journey`, `summary.contents`, `summary.glance` | four proof tiles `[value, note]` (each a result, the scale of what the person ran or served (users, patients, a budget, an audience, a system's load) or an outside validation, never a bare constraint or a count of facilities or parts), four focus columns `[title, line]` and a career path station per printed role `{phase, line, key}` for the deck's cover, one line over the contents and one over the career at a glance; no highlight |

Every text is written in Korean and in English (`--langs ko,en`), as a language pair (`{"ko": ..., "en": ...}`), which the
profile loader (`src/profile_loader.js`) reads for each edition. Projects the draft does not choose stay in the profile with
`resume: false`; a drafted project keeps what it replaced under `ledger`.

With `--job`, every part is written for that posting. Without it, only the parts the profile lacks are written, and
what the person wrote stays. `--parts items,summary,competencies,about,deck` picks parts by hand.

### The rubric

What the prompts ask of each part, in `src/prompts/write_items.md` and the rules every prompt shares (`write_rules.md`):

- **Scope** says what the person was responsible for and the situation, and what made the work hard when the evidence says:
  a constraint, the scale, a failure and its cost, requirements that pulled against each other, or what did not work first.
- **Decision** says what the person decided and how, with the alternative set aside when the evidence holds one.
- **Result** says what came of it and why it worked: the mechanism in the field's own terms. The selected-project cards' result
  row and the deck's proof tiles say it too when the evidence does.
- **Which projects lead**: those whose evidence holds a difficulty, a decision and a result with its mechanism. A project
  marked `signature: true` (the person's signature work) comes first in its role and among the selected projects, unless the
  posting asks most for other work.
- **Who reads it**: the manager hiring for the posting's role, else for the person's own headline (`person.tagline`, then
  `summary.headline`), else one in the person's own field. No field is assumed: where a field's terms help, the prompts give
  one short example per field (software, marketing, nursing, finance, design, data).
- **Never invented**: a difficulty, a reason, an alternative or a mechanism the evidence does not state is never written.
  When the evidence holds none, the item says less, and the depth review asks the person.
- **Circumstances are not achievements**: the only, first or sole one in a role, working alone, a team's size, the day the
  person joined. The work stands in their place.
- **No filler**: no definition of a standard term or explanation of a standard method; a thin record writes less. One
  project at a time, and each fact in one part of the document. Parallel parts (a role's items, the cards, a card's rows)
  share one form. A patient, a student, a customer or another private person is never named. The top of the resume
  (headline, intro, cards, selected projects) gives a project the same scope, part and result as its items.
- **The person's own forms stand**: a job title with two positions or a gloss in parentheses is written whole, and a
  phrase the person's rules keep is never rewritten (below).
- **A title says the whole scope**: work the person both ran and improved is titled for both (운영 및 고도화, operation
  and upgrade), and a design names what was designed (온보딩 화면 설계, onboarding flow design), never one bare verb for wider
  work. A title ends with the field's own noun for the work (구축 or 이관 in software, 기획 or 집행 in marketing, 간호 or 교육 in
  nursing, 결산 or 감사 in finance).
- **A named family shows each part**: a title, card or opening line that names a family, a suite or a set of parts gives
  each part it names a fact of its own, or names only the parts the evidence covers.
- **The result leads**: what the work achieved comes first; its setting (a place, its equipment, its size: rooms, racks, a
  ward, a count of machines) leads only when the setting is the work.

A part added to a prompt can make the fields it already wrote worse, so each addition is one clause. One real draft of the
fictional example before and after the rubric (the six calls of a draft): 184 and 182 texts, 20 and 14 sent to repair on
the first round, none dropped, both passing their check; the items now open on the situation that made the work hard.

### Stages and calls

| Stage | Calls | Reads |
|---|---|---|
| items | one per group of roles (a group holds about 45,000 characters of ledger text) | the roles' head, context and project blocks, the hierarchy rows, the posting's lines |
| summary | one | the drafted items with the blocks they cite, every role's head, skills, sections, education, hierarchy rows |
| competencies | one | the same |
| about | one | the same, and the posting's text about the company |
| deck | one | the same; a form of its own, asked apart so the other prompts stay as they are |
| repair | one, only when something failed | each failing text with the reasons, and its evidence |

A profile with five roles and 58 projects took seven calls. Space follows tenure: each role gets an item range and a word
budget in proportion to its months (`work_words`, 1,200 English words over the whole resume by default), the posting
decides which projects, and after the checks each role is trimmed to its budget in the model's order of importance (at
least the role's minimum stays; the record lists what gave way under `trimmed`). Counting words rather than items matters:
a role with many small projects and a role with a few large ones of the same tenure get the same space. `--raw answers.json` keeps every answer as it comes (saved after each call), and `--replay answers.json`
runs the checks and the assembly again with no call.

### Evidence ids

Ids are the units of `src/cover.py`, listed under [cover.json](DOCUMENTS.md#coverjson-offerowl-cover01): `nara-2#3` is the
third block of a project. Notes to the ledger's owner (HTML comments) are never evidence and never reach a prompt.
A drafted text may cite ledger units and hierarchy rows only; the summary, competency, about and motivation units are what
the draft writes, so they cannot be cited by it.

Every surviving sentence is recorded in the new profile:

```json
"evidence": [{"at": "project.nara-1.summary", "lang": "en", "text": "...", "ev": ["nara-1#2", "nara-1#3"], "names": {}}]
```

`at` names the field (`summary.headline`, `summary.cards.focus`, `summary.highlights.0.result`, `competencies.2.text`,
`about.1.text`, `motivation`, `role.<key>.desc`, `project.<id>.title`, `project.<id>.summary`). The ids keep their meaning
after drafting: a drafted summary would otherwise become block 1 of its project and shift every other block, so ids are
always read against `ledger_view(profile)`, the profile as the ledger had it.

## The checks

Each language of each text is held against the text of the ids it cites:

| Level | Codes | Effect |
|---|---|---|
| facts | `unknown_id`, `no_ev`, `frame_where`, `number`, `number_word`, `name`, `org`, `name_src`, `empty` | dropped after the repair round |
| style | `banned_char`, `banned_pattern`, `banned_word`, `coined`, `too_long`, `highlight`, `retired` (a phrase the person's pack retired) | dropped after the repair round |
| claims | `claim`, `proposal` (work the pack says ended as a proposal, written as done) | sent to repair; dropped when still too strong |
| polish | `ending` (a Korean item ending like prose), `routine` (a highlight that reads as a routine duty), `title_end`, `circumstance` (the only, first or sole one in a role, alone, a team's size, a join date) | reported only |

- **Numbers** follow the pack: `evidence` (the default) allows a number the cited evidence states; `forbid` allows none
  in the prose. A product name that starts with digits (`389DS`) is a name; a figure with a unit (`400Gbps`) is a number.
- **Names** use the cover letter's rules (capitalised, upper-case and mixed-case words in English; every Latin word and
  every organisation in Korean). A spelling in the other language passes when the text declares it
  (`"names": {"Gasang Bank": "가상은행"}`) and the source stands in the cited evidence, or when a glossary pair has one side
  in the text and the other in the evidence. The glossary is built from the profile: its own `glossary` field
  (`{"가상은행": "Gasang Bank"}`), the two spellings of each role's name, short name and places, a heading such as
  `가나전자 (Gana Electronics)`, the cell-by-cell pairs of bilingual summary rows, and general place names (`중국` and China).
- **Both editions say the same thing**: a sentence that fails in one language is dropped in both.
- **One item is one project**: a sentence of an item may not cite another project's blocks; such ids are removed before
  the check.
- **Phrases fixed once** hold while drafting: a text that prints a phrase of the pack's `claims.retired` goes to the repair
  round with the words to write instead, and one that speaks of a `claims.proposal` topic without its word goes back as a
  claim ([Phrases fixed once](#phrases-fixed-once)). The pack's rows never enter a prompt: the checks hold them.

`draft check` repeats all of it on a drafted profile and also reports text that no linked sentence covers (`unlinked`, or
`edited` when the field changed after drafting). Its last line is the verdict, for example
`resume check: PASS (310 sentences, 0 fact flags, 0 claim flags, 4 to polish)`. Facts, style and unlinked text fail it;
claims and polish are counted.

What the checks stopped when the AI backend drafted for the fictional example:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/chart-factcheck-dark.svg">
  <img alt="Texts drafted for the fictional example, by task. Resume: 184 texts, 164 passed as written, 20 stopped and rewritten from the same evidence, 0 dropped. Cover letter: 18 sentences, 0 stopped. Interview scenes: 6, 3 stopped. Why: 16 for a name the cited evidence lacks, 3 for a number the cited evidence lacks, 2 for a tool the profile does not show, 0 for a claim stronger than the evidence, 2 for wording the style pack bans" src="assets/chart-factcheck-light.svg" width="100%">
</picture>

<sub>Measured by `tools/measure.py`, replaying one recorded run of the AI backend.</sub>

## The depth review

The checks above hold every sentence to its evidence. A sentence can be true and still say nothing a hiring manager can
weigh ("ran the payment platform", "covered the night shift"). The depth review (`src/depth_review.py`, its prompt
`src/prompts/depth_review.md`) reads each project item the edition prints and each page of its last deck, in one language, as
the manager hiring for the role reads them (the posting's role, else the person's headline, else the person's own field;
`write_resume.reader_of`), and says what each leaves out.

| Code | What is missing |
|---|---|
| `depth_scope` | what the person was responsible for, and the situation |
| `depth_hard` | what made the work hard: a constraint, the scale, a failure and its cost, requirements that pulled against each other, what did not work first |
| `depth_decision` | what the person decided, and the alternative set aside |
| `depth_mechanism` | why the result came about, in the field's own terms (a design or configuration, a channel choice, a care protocol, a control, a research finding, a method) |
| `depth_names` | the organisations, products, tools, methods, clients and places the evidence names, where the words stay general |
| `depth_routine` | a regular duty of the role written as an achievement |
| `depth_circumstance` | a circumstance written where the work should be |
| `depth_thinner` | a difficulty, a mechanism or names that the copy that went out printed and the edition lost |

Each unit the agent reads also gets a **verdict** on the three core parts: what made the work hard, the decision and the
alternative it beat, and why the result came about. The agent copies the printed words that state each part; a part counts
as stated only when those words are found in the unit (marks, quotation marks, hyphens and Korean spacing aside; a quote
that skips words with "..." holds its pieces in their order, four letters each at least), so the verdict follows a rule, not
a word the model picks. The same words count for one part only, and one sentence never states all three: when every quote
stands in one sentence, the last part does not count. A quote for what made the work hard does not count when it only names
where the work began: its last word is a setting, the equipment, the material or a state ("scattered metadata", "a slow
query", "a closed network") and no word in it says how the work was hard ("could not", "stayed at", "took three days", "had
to", "at once", "because"; `depth_review.is_situation`, in both languages). Such a quote is a starting situation, and the part
counts as not said:

| Verdict | Rule | Its findings |
|---|---|---|
| **thin** | two or three parts not stated | one for each missing part: **the gate** (fixed from the evidence or answered before the edition goes out), the rest suggestions |
| **adequate** | one part not stated | one for the missing part, the others only where they matter: suggestions |
| **strong** | all three stated | none of the agent's but `depth_names` and `depth_routine`, when they matter; the two checks that need no agent still say a circumstance or a lost name |

A stated part takes no finding; a missing part always has one (the agent's, else the part's own question). Units are listed
thin first (the most parts missing first), then adequate, then any the agent did not rate, then strong. Without an agent no
unit has a verdict. A quote that did not count is kept on the unit (`refused`, and why in `refused_why`: `not_in_words`,
`situation`, `repeated`, `one_sentence`), so a reader sees why a part the agent called stated counts as missing.

- **Two ways on.** A finding is a **rewrite** when the item's evidence holds what is missing: one sentence that replaces a
  printed one or follows the last, citing the evidence, held to the draft's own checks (facts, names, claim strength, the
  pack's words); a rewrite that fails them, or cites what the item was not shown, is never offered and the finding becomes a
  **question** for the person ("What made this hard? What failed first? Why did it work?").
- **An answer becomes evidence, never a line of its own.** The person's answer is kept as a typed fact of that project: one
  more line of its ledger, which the next draft may cite and the canvas counts as the item's evidence. A deck page that names
  no project asks which project the answer belongs to; an answer with no project, or whose project is gone, is refused
  (`depth_no_project`), and so is one on a submitted application (`locked`). Using a rewrite edits the sentence through the
  canvas's own path and records the blocks it cites as the item's evidence (one undo step); on an English edition translated
  from a Korean profile, only a sentence a draft wrote takes a rewrite, as the canvas refuses the rest (`edit_in_korean`).
- **What the person did is kept apart.** Used, answered and left live in `depth.<lang>.acts.json`, never in the review: a
  review that finishes while the person acts keeps what they did, an undo takes back that step only, and a later review of
  the same words keeps each finding used, answered or left.
- **What each unit is read with.** Its project's own ledger blocks, the entries it names in `evidence: [ids]`, its role's
  context, and for an item with no ledger of its own (a resume written by hand beside a ledger of the same company) the
  role's projects that the resume does not print, best match first. A deck page is paired with the project its title names:
  the page's first lines that hold words must hold most of one project's title (its rare words weighing more), well ahead of
  any other; a page that names two alike, or none, stays unpaired.
- **Without an agent**, two checks still run: circumstance phrases (in both languages) and the names, tools and
  organisations the copy that went out printed and the edition lost. A circumstance is the person's own (the only or first
  person in a role, alone, a team's headcount, a join date), never the scale of the work ("an organisation of 3,000"); in an English
  edition a lost name is a word that looks like one (Kubernetes, AWS, PostgreSQL), never an ordinary word. The review says
  that the rest did not run.
- **Against the copy that went out.** An export and a lock keep the edition's words beside its baseline pages
  ([The pages that went out](DOCUMENTS.md#the-pages-that-went-out)); a lock's frozen copy counts too, the newer one first.
  Items are matched by their project's id only: another project with the same title is not the same item.
- **Calls.** One per batch of units (about 36,000 characters), eight at most for one review unless `OFFEROWL_DEPTH_CALLS`
  says otherwise (`draft write --depth-calls N` too; `draft write` says the count before the review runs, and `--no-depth`
  skips it). Units left unread are counted with their reason: the call limit, an agent that stopped, or an answer that left
  them out. `python3 src/depth_review.py review <profile.json> --count` says how many calls a review would make.
- **The gate is the procedure's, not the export's.** No finding stops an export. The procedure an agent works in makes a
  thin unit's missing parts its gate and the rest suggestions ([MCP.md](MCP.md#the-procedure)); the review's `now` counts
  the findings still open and the thin units whose gate is still open, as the person acts on them.

It runs as the last stage of a drafting run (the panel's write and tailor tasks, `draft write` unless `--no-depth`), on
demand from Documents (**Review each item's depth**, whose sheet opens at the window's right edge), through the API
(`POST /api/v1/jobs/depth` and the finding's `answer`, `apply` and `leave`), the command line and the MCP tools:

```bash
./offerowl depth review gamma                     # the edition of the job gamma, Korean (--lang en for English)
./offerowl depth show general                      # the general edition's last review, thin units first (`general`: a shell reads -general as an option)
./offerowl depth answer gamma f3a9c1d2e4 "..."     # the person's answer, kept as a fact of that project (--project ID for a page that names none)
./offerowl depth apply gamma f0b1c2d3e4            # a rewrite in place of the sentence it replaces
./offerowl depth leave gamma f0b1c2d3e4            # left as it is
python3 src/depth_review.py review profile.json --deck deck.pdf --against sent.json   # a profile on disk, its deck and what went out
```

## Claim strength

`factcheck.claim_issues(sentence, evidence)` flags a sentence that says the person **led**, **designed**, **built** or
**owned** something (and the Korean forms: 주도, 이끌다, 총괄, 설계, 구축, 구현, 개발, 신설, 담당, 맡다, and a bare work noun at
the end of a resume bullet) when the evidence it cites says the person **helped**, **proposed**, **took part**, or did it
**with the team** or **a colleague** (도왔다, 제안했다, 참여했다, 팀과 함께, 동료와, 공동으로). It passes when the evidence
makes the same claim without a qualifier, or when the sentence keeps the qualifier ("designed and proposed").

- An adopted proposal (관철, 채택, 합의를 받다, adopted) is the person's own result.
- "led the team" and "founded the SRE team" are not qualifiers; "A와 B를 함께 개발했다" lists two objects and is not "with
  someone".
- For a cited project, the claim is held against the three blocks that share the most words with the sentence.

It runs in the resume draft (repaired, then dropped), in the cover-letter draft (the same), in `cover.py check` (a
`claims` check that fails the letter), in the interview scene drafts (`src/interview/draft.py`: an overclaim in my
lines sends the scene back once with the reason, then to the rejected file), in the talk's texts
(`src/interview/talk_write.py`: sent back once, then dropped) and on a sentence you edit on the canvas, which is then
marked unsupported and blocks the export. `claim_text(issue, lang)` gives the message in Korean or English.

## Style packs

A style pack is one JSON file. The shipped `src/style/default.json` holds rules for everyone: numbers from the evidence
only, a short list of hype words, and the marks of machine-written prose (a dash or an arrow between clauses, a middle dot
in English, "not just A but B", a sentence that opens with a connective or with 저는, a trailing "ensuring" clause, a label and
a colon in place of a sentence, filler endings such as 할 수 있었습니다 and 라고 생각합니다). A person's own pack lives in their
workspace (`<workspace>/style/<name>.json`, found from the folders above the profile or the plan) or anywhere by path. The
default pack lies under it: the pack overrides only the keys it sets (its `resume` and `cover` objects key by key), so a pack
that sets its own `banned_patterns` has those in place of the default's, and one that sets only `resume.numbers` keeps the
rest. A draft is held to every rule it inherits; on the printed documents, what only the default pack bans is a note to
polish and what the person's own pack bans is a defect.

In the panel, the inspector's Style tab chooses the pack (**Writing rules**) and takes a new one (**Add your own rules**): the file is
checked first (a JSON object; `banned_chars` text; `resume` and `cover` objects; every `banned_patterns` entry a `[pattern, why]` pair
whose pattern compiles; the `printed`, `claims`, `ledger`, `structure` and `pages` objects in the shapes below, every pattern of them
compiling), kept as `<workspace>/style/<name>.json` and chosen. The same goes through `POST /api/v1/style` (`{name, pack}`), and from a
shell through `offerowl api post /api/v1/style`. From then on every draft, rewrite, translation, application
answer and document check uses it (`Tasks.style_spec`). The interview scenes and the talk read the kit's own pack instead
(`style` in kit.json, [Style packs](INTERVIEW.md#style-packs)); the Style tab's choice does not reach them.

```json
{
 "banned_chars": "—",
 "banned_patterns": [["(?:가|이) 아니라 ", "the 'not A but B' pattern"]],
 "resume": {
  "numbers": "forbid",
  "items": 20, "competencies": [4, 6], "about_items": 3, "about_quote": false, "highlights": 3,
  "highlight": {"ko": [10, 22], "en": [2, 8]},
  "banned_words": {"en": ["spearheaded"], "ko": ["성공적으로"]},
  "coined": {"ko": {"관측 가능성": "Observability"}},
  "routine": {"en": ["handed over"], "ko": ["인수인계"]},
  "title_end": {"ko": ["구축", "설계", "개발"], "en": ["build", "design", "development"]},
  "rules": {"en": ["Write the client's name when the evidence has it."], "ko": ["고객사 이름이 근거에 있으면 쓴다."]},
  "avoid_lead": ["first-startup"],
  "ko_ending": "nominal"
 },
 "cover": {"numbers": "forbid", "banned_words": ["leverage"], "max_words": {"en": 520}}
}
```

| Key | Default | Meaning |
|---|---|---|
| `numbers` | `evidence` | `forbid`: no numbers in the prose, dates aside (they live in the period fields) |
| `items` | 20 | work-history items over the whole resume |
| `work_words` | en 1,200 | the space of all work-history items, shared out by tenure |
| `competencies`, `about_items`, `highlights` | [4, 6], 3, 3 | how many |
| `highlight` | ko 6 to 24 characters, en 2 to 9 words | the size of one highlighted phrase |
| `*_chars`, `*_words` | see `RESUME_DEFAULTS` in `src/write_resume.py` | length limits per part |
| `banned_words`, `coined` | hype words and the words of machine-written prose; none | words that may not appear; coined terms and the term the industry uses |
| `routine`, `title_end` | none | polish checks: a highlight that reads as a routine duty; titles that end with a work noun |
| `rules` | none | rules in words, carried by every prompt (scope words, what not to lead with) |
| `avoid_lead` | none | role keys the headline and the introduction should not lead with |
| `ko_ending` | `nominal` | Korean items, cards and competencies end in a noun (resume bullet style); `plain` allows ~했다 |

The rules every pack shares are in the prompts (`src/prompts/write_rules.md`): only facts of the cited evidence, the
person's part as the evidence states it (scope words kept), no dressed-up routine work, each part of a named family shown,
the result before its setting, no definitions of standard terms, one form for parallel parts, names kept, the field's own
terms, and the marks of machine-written prose avoided.

### Printed words

The drafting checks see each text as it is written; the document checks (`src/check_documents.py`) read the words the PDFs
print, so a sentence the person edited, an edition brought in and the deck are held to the same rules. Some hold for
every document, whatever the pack:

- a value a build left empty (`undefined`, `[object Object]`; in English only where it stands alone);
- marks left as they were typed (`==`, `**`);
- an editing note (`(확인 필요`, `TODO`, `TBD`, `FIXME`, `<!-- -->`, a document file's name such as `notes.docx`).

The rest are the pack's, in its `printed` object. The default pack turns on the comma after a connective ending, "A가 아니라 B"
(none) and a word twice in one sentence, as notes to polish (`"words": "polish"`); a pack with a `printed` object of its own
has its rules instead, as defects unless it says `polish`:

```json
"printed": {
 "comma_after_endings": true, "instead": true, "not_a_but_b": 0, "latin_and": true, "repeated_words": true,
 "colloquial": ["(?:에서|으로|로) 도는 "], "editing_notes": [["이직\\s*사유", "a reason for leaving"]],
 "lines": "fail", "highlight_names": ["Gasang Bank", "가상은행"]
}
```

| Key | Meaning |
|---|---|
| `comma_after_endings` | no comma after a Korean connective ending (`만들고,`, `맡아,`); nouns that end alike (`보고`, `이해`) pass |
| `instead` | no contrastive 대신 or "instead of" (`사용자를 대신해` is a verb and passes) |
| `not_a_but_b` | how many "A가 아니라 B" (in English, "rather than") one document may hold |
| `latin_and` | 와/과 between two Latin words: a slash instead (`Kafka/Redis`) |
| `repeated_words` | one word twice in one sentence (Korean words of three syllables and more, read without their particle; English words of six letters and more) |
| `colloquial` | patterns of words the person does not want printed, such as a machine said to act like a person |
| `editing_notes` | more editing notes, each a `[pattern, why]` pair |
| `lines` | `fail` makes the line checks below defects; by default they are notes to polish, shown and never in the way |
| `words` | `polish` makes the word rules above notes to polish; by default they are defects |
| `highlight_names` | names that never stand inside a highlight (a client's, an institution's), besides the never-shown words of the blind table |

**Line checks** (`src/check_lines.py`) read the PDF's word boxes against what the typesetting set: `src/layout.js` writes
`<name>.highlights.json` beside the document, every highlight in the order it was drawn and every paragraph it set (the
introduction, a card's cells, a competency, an item, about me, the motivation). They say when a highlight breaks across two
lines, when it is shorter or longer than the pack's `highlight` range, when it holds a name of `highlight_names` or of the
blind table, and when a paragraph's last line holds one word alone. A highlight or a paragraph the checks cannot find on the
page is said too: a check that measured nothing does not pass in silence. Cards stand side by side and a PDF's text reads
them row by row, so a card's paragraph and a card's highlight are also read down their own column: a highlight that breaks
inside its card is measured there, never passed as the same words standing on one line in an item further down.

**A deck source's own checks.** When the workspace's `deck/` folder ships `tools/check_deck.py`, `check_align.py`,
`check_density.py` or `check_contrast.py`, each runs on every build's deck (the first on its PDF and its `.probe.json`, the
others on its page) before the engine's folder is cleaned; a check that fails gives its lines as the deck's issues, and one
that breaks says it did not run.

The panel words every finding by its code in the person's language (`--report` writes them with their values), lists the
defects over the pages, which keep the PDFs home as before, and the notes to polish in a quieter band.

### Phrases fixed once

The person's corrections are how the harness remembers: each one becomes a row of these lists (in the panel's Style tab as a
new pack, or one row at a time through `POST /api/v1/style/rule`, the MCP tool `remember_rule`), which every draft and every
build reads from then on.

A sentence corrected against the facts tends to come back in the next edition written from an older one, and an edition
corrected alone leaves the others saying it the old way. The pack's `claims` object keeps the corrections, and every build's
document check (`src/check_claims.py`) holds the resume and the deck to them. Each list is one for both languages, or one per
language (`{"ko": [...], "en": [...]}`); every pattern is a Python regular expression.

```json
"claims": {
 "retired": {"ko": [["결제 표준을 홀로 세워", "결제 표준을 팀과 정리", "the standard was the team's", "팀 공용 결제 표준"]]},
 "shared": [["주문 이벤트", "Kafka 이벤트로 내보내", "one wording of the order events in every general edition"]],
 "proposal": [["주문 재처리", "제안|설계안|propos", "the reprocessing was designed and proposed only"]]
}
```

| List | A row | Fails when |
|---|---|---|
| `retired` | `[old, new, why, ledger words]` | the old phrase is printed again; the finding says what to write (`new`, may be `""`) and why |
| `shared` | `[topic, phrase, why, ledger words]` | a general edition speaks of the topic without the phrase (an edition for one posting words it its own way; a blind edition's bars may cover the topic, so it is not read) |
| `proposal` | `[topic, need, why]` | a sentence that speaks of work which ended as a proposal or a plan lacks the word that says so (the sentence runs from the full stop before to the one after, or 120 letters either way) |

A `retired` or `shared` row may end with the ledger words it rests on (one text or a list): when the person's profile no longer holds
them (spaces and emphasis marks aside), the check says the rule is stale (`claim_anchor`), so the table never outlives the facts it was
written from. The words read are the Word file's paragraphs and the deck's page beside the PDFs (no line break or footer cuts a phrase
there), else the PDF's text. Every finding is a defect.

### The edition against the profile

An edition brought in, or edited by hand, may print a period, a number or a title the facts never had, and an edition rewritten for
one posting may lose an item, a section, a figure or a required line. The pack's `ledger` object holds an edition to the person's
profile (the ledger: `profile/profile.json` and its English translation, which the build stages for the check), and `structure` to the
shape the person keeps (`src/check_ledger.py`). The example below is a fictional engineer's; a nurse would require a licence's
name (`간호사 면허`) and list other headings.

```json
"ledger": {
 "periods": true,
 "ids": [{"printed": "KR(\\d{9})0000", "ledger": "KR(\\d{9})B1", "why": "a registered patent's number", "all": true}],
 "lists": ["논문", "Papers", "등록 특허", "Patents"],
 "required": {"ko": ["정보처리기사", ["선임 엔지니어", "선임 개발자"]], "en": ["Engineer"]},
 "core": ["결제 승인 서비스 재설계"],
 "min_items": {"알파페이": 3, "Alpha Pay": 3}
},
"structure": {
 "sections": {"ko": ["개요", "경력요약", "학력사항", "핵심역량", "보유 역량", "상세경력사항", "기타사항", "자기소개", ["지원 동기", "커리어 목표"]]},
 "figures": ["timeline", "stack"], "about_max": 3, "title_lead": "latin", "title_ranks": true,
 "not_skills": ["Soft Skills", "Statistics", "Experiment(?:ation|s)?\\b", "A/B Test"]
}
```

| Key | Fails when |
|---|---|
| `ledger.periods` | a closed period printed (`2022.03 ~ 2024.02`, `2022.03 - 2024.02`, digits a wide letter spacing split) is not one the profile writes or keeps as a `start` and `end`; `22.03` and `2022.03` are the same month |
| `ledger.ids` | an identifier printed (`printed`) is not one the profile holds (`ledger`, the same pattern when left out): the first group of each pattern is the part both share, else the whole match; with `all`, one the profile holds is not printed |
| `ledger.lists` | an entry of a section or group of these titles (its item, its dated line's main text, its table row's cell with the most letters) is not in the profile, read by its first 40 letters with spaces aside and in any case |
| `ledger.required` | words every edition prints are missing (spaces aside, any case); an entry that is a list passes with any of its words |
| `ledger.core` | a project no edition leaves out is not printed |
| `ledger.min_items` | in a general edition, a company (by any of its names) prints fewer items than this; a project marked `resume: false` or written for the other language is not printed. An application's edition is not held to it: it drops items for its posting on purpose |
| `structure.sections` | a section title is missing, or the printed ones are in another order (an entry that is a list names alternatives) |
| `structure.figures` | a figure the form places (`timeline`, `stack`) is not placed |
| `structure.about_max` | about me has more parts (stage bands and boxed statements) than this |
| `structure.title_lead` | `latin`: the job title printed under a company band (after its department and ` / `) has Hangul before its first comma; `same`: those titles lead in two scripts |
| `structure.title_ranks` | a job title says one rank twice: the same rank twice, or a Korean rank with its English word (`Project Lead, 플랫폼 운영 리드`). A gloss in parentheses translates the rank before it (`팀장(Platform Lead)`), and two different ranks are two positions (`Team Lead, Release Owner`): neither is a finding |
| `structure.not_skills` | a category or a skill of the skills table matches one of these patterns: experience, not a stack |

The ledger rules are read only when the check has a ledger (`--ledger`; the panel's build always gives the workspace's profile). What
the typesetting set comes from its sidecar (`<name>.highlights.json`, its `parts`: section titles, figures, about-me parts, job titles,
company bands), so a document typeset without one (an older engine's) is held to its printed words only. In a blind edition a
required word or a core project counts as printed when the letters its bars leave are there. Every finding is a defect. A word that
may never be printed (`GPA`, a client's name) is a `banned_patterns` entry, which every document check already reads.

### What the pages show

The pack's `pages` object measures what only the pages show (`src/check_pages.py`): page pictures at 100 dpi for the fill, 200 dpi
for the bands, and the PDF's words.

```json
"pages": {"fill_last": 12, "mid_gap": 22, "summary_first": ["경력요약", "Career Summary"], "bands": 0.75, "volume": 1.6}
```

| Key | Fails when |
|---|---|
| `fill_last` | an application's last page leaves more than this share (percent of the page) empty at its foot; the finding counts the lines that would fill it. The room is for facts: never cut the margins or merge items to pass it. A general edition is not held to it |
| `mid_gap` | a page in the middle leaves more than this share empty at its foot: a block that moved whole to the next page is a typesetting accident (a first page of twelve lines or fewer is a cover) |
| `summary_first` | in an application, a section of these titles runs past page 1 (its title is not on page 1, or page 2 holds one of its rows before the next section's title) |
| `bands` | a company band's name, place, period or badge, or an about-me band's title, sits more than this many points off its band's middle; a logo sticks out of its band by more than 0.5 pt or sits more than 1 pt off its middle; a band the measurement cannot find is said too |
| `volume` | a company held clearly shorter (two thirds of another's tenure or less) prints more lines of experience than the longer one, or one prints more lines per month than this many times the median of all (an ongoing role runs to today) |

A page's foot is measured above the footer (the bottom 50 pt of a portrait page). The bands are found by the colour the typesetting
painted them in, which the sidecar names. Lines that could not be counted (a band found twice) are said as such, never passed.
Every finding is a defect.

**From a shell.** `offerowl build profile.json job.json` runs the same document check: `job.json` names the pack (`style`), and may
name the ledger (`"ledger": "<profile.json>"`) and the edition's kind (`"edition": "general"` or `"job"`, the default). `python3
src/check_documents.py <profile.json> <resume.pdf> [deck.pdf] --style <pack> --ledger <profile.json> --edition job` runs it on PDFs
already made.

### Across documents

A pack's `parity` object holds the person's own words for the checks that hold an application's documents together: the
Korean and the English edition, and the resume and its deck. `aliases` and `glossary` say what the English may say for a Korean
word, `deck_only` and `whole_period` name slides and projects, `newest_first` names the lists that must run newest first, and
`terms` names the words for one thing, the one to use first, so the resume and its deck say it with one word.
[Checks across documents](DOCUMENTS.md#checks-across-documents) says what each check looks at and the shape of each key.

## Cover letters

- **Weak lines get a paragraph** when the model judged them partly shown (a compiler requirement shown by porting work,
  an English line shown by work with partners abroad). A line lowered only because a tool it names is missing, or rated by
  word overlap alone, needs its other words in the evidence (`partial_cover` at least 0.3). Lines about degrees, years of
  experience or certificates stay with the resume. A licence the role requires (a nurse's, an accountant's) that the entries
  hold is named once in the opening, without a paragraph of its own. The plan notes which lines were added.
- **Trimming keeps duties, then requirements, then preferred lines**, strong before weak inside a kind, so a partly shown
  requirement outranks a fully shown nice-to-have.
- **Wider evidence pools.** A duty paragraph also sees up to two projects per line that word matching ranks close to the
  best; the opening sees every project the planned lines rest on, the summary rows, and the person's statements (about,
  motivation, `summary.direction`). Long projects keep the blocks that fit the paragraphs they serve.
- **Names.** The evidence block ends with the names it holds and their spelling in the other language, and the checker
  accepts a glossary spelling without a declaration. The prompt asks to keep the names the evidence holds.
- **Direction.** `summary.direction` (the person's own statement of the direction or position they work from) is a unit
  the opening and the motivation may cite; a `direction` written into `plan.json` is shown to the model as the person's
  words for a framing sentence. Paragraph themes in `plan.json` are printed in the prompt, so an edited theme steers its
  paragraph.
- **Matching** sees more of each project: the index row adds the two blocks that share the most words with the posting.
- **Claim strength** is checked while drafting and by `check` (see above).

## JSON Resume

```bash
python3 src/write_jsonresume.py import resume.json [-o profile.json]
python3 src/write_jsonresume.py export profile.json [--lang en|ko] [-o resume.json]
```

| JSON Resume | Offerowl profile |
|---|---|
| `basics` | `person` (name, `tagline` from label, email, phone, links from url and profiles, location, image), `summary.intro` |
| `work` | `roles` (org, title, place, start, end; no end date means ongoing); `summary` becomes `desc`; `highlights` become one project per role whose points are the highlights (the drafting step reads them as evidence) |
| `volunteer` | `roles` of `type` `volunteer` (org from organization), printed under their own heading and never counted as employment; on export they go back to `volunteer` |
| `projects` | a project of the role it names (`entity`) or whose dates hold it; the rest go to a "Projects" section |
| `education` | `education` (school, major, degree, note from score, courses, start, end) |
| `skills` | `skills` (category, items from keywords, level) |
| `awards`, `certificates`, `publications`, `languages` | sections of dated lines or items, marked with `_jr` |
| anything else (`interests`, `references`, `meta`, unknown keys) | kept under `_jsonresume` and given back on export |

On export a role's resume items become its highlights ("Title (period): summary", highlight marks removed); a role whose
only project came from imported highlights gives them back as they were. Dates go out as `YYYY-MM`; a day is not kept,
because the resume prints months.

## What the checks cannot see

- Whether a sentence means what its evidence means. The checks compare numbers, names, tools and the strength of the
  person's part; a person reads the rest (the panel shows each sentence with its evidence).
- Whether an English spelling is the right translation of a Korean name: only that the source exists in the evidence.
- Whether a fact is the person's own work when the ledger states it without a qualifier. The claim check only sees
  qualifiers the evidence writes down.
- The judgment that makes a document good: which project leads, what the narrative is, which facts a reader remembers.
  The draft follows the posting and the pack's rules; a person decides.

## Tests

```bash
python3 -m unittest discover -s tests/write    # drafting with a stand-in model, claim strength, style packs, the depth review, JSON Resume
python3 -m unittest discover -s tests/cover    # the cover letter, with the gap tests in test_cover_gaps.py
python3 -m unittest tests/app/test_depth.py    # the depth review in the panel's API and its command line, with a stand-in
```

The stand-in (`tests/write/standin.py`) answers for a fictional ledger (`tests/write/fixtures/ledger_ko.json`) and plants
an overclaim, a counted amount under a pack that forbids numbers, and a client no evidence names; the tests check that
the first two are repaired, the third dropped in both languages, and that the drafted profile loads in the profile loader.
