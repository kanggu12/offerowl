# Changelog

What changed in each release of Offerowl. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
versions follow [Semantic Versioning](https://semver.org/). Each release's section here is its release notes. Security
fixes come first in a release.

## [Unreleased]

## [0.5.5] - 2026-11-11

A pass over every view on a phone, a laptop and a wide screen, measured on a large workspace as well as on the example,
and read again in full.

### Added

- A look at the panel in Safari itself, by hand (`.github/workflows/look.yml`, `.github/look/safari.py`): on a macOS runner,
  the views that slide under the top bar, measured with the walk's audit and kept as Safari draws them.

### Changed

- On a phone every key is at least 44 px high: the views (now three by two, which takes less height than three rows of
  two), choices, pages, list rows, the timeline's events and the names that open a job.
- The settings and the agent's panel open as sheets from the bar's foot to the window's, at the page's right edge (across on
  a phone), with the page dimmed behind; where they hung from the bar, their foot ran across whatever lay under it. The open
  command bar dims the page too, and on a phone it rises from the foot as the inspector does.
- The command bar's key sits in the window's margin on laptops and wider screens, steps aside while a menu, a panel or a
  question is open, and every page ends with room under it.
- On a laptop or a wider screen a note shows in the top bar, left of its keys, where it had shown at the foot across
  whatever card lay there; what of the bar it covers steps aside while it shows. On a phone it stays at the foot.
- An ended application reads as two lines like the others: its name over its role, in the list and on the board. One with
  no result recorded says so ("No result written"), and in Korean "Closed" no longer reads the same as "Ended".
- Make's cards keep their own height instead of stretching to the tallest. Once facts are kept, the last column offers to
  open the resume instead of the example again. A run in progress shows its step and its Stop key under the chain, and its
  sentences still being checked are grey, not the red of a stopped one. A source's number says that it counts facts, and
  the problems of the last run say which run they were.
- An application's tabs fit one row on a phone (in English from 390 px; its questions tab says "Questions" there, and a
  tab's count is left to the tab itself). The job's own main key steps down on the tabs with a main key of their own, and
  an ended application's reminder is a plain key.
- The interview tab shows each part's own keys only: the search view's window beside the search, the deck's print beside
  the deck, cue cards and scenes beside the scripts.
- The documents' job picker shows the company when closed (the role is in its list and in the page's heading), and a long
  name grows the field instead of running over its rim. A document's state ("As you wrote it", "Submitted and locked")
  reads as words with a sign, not as a key; Export and its lock stay on one row; a named edition's remove key is a trash
  sign; the typeset pages stand in the middle of their column; every list section gets its own name in the margin.
- The inspector counts the sentences resting on your own words among the sources, draws its evidence bar in Make's colours
  and shows a source's fields with middle dots. Its history is the whole workspace's, as undo is, and says so; the same
  change made again in a row is one line with its count.
- Insights: an area counts as a strength from "in part" (35%) up, an area to build is under "met" (60%), and either says
  "None yet" when empty. On a phone the map numbers its dots and names them under it, the career's lanes keep their whole
  names and its years are spaced to be read. The number tiles share one top, the labels stay on one line, and the career's
  bar adds up to the facts it counts.
- The setup guide keeps one height through its steps, its agent menu is named "Which agent" under the agent's card, and
  "Turn it on" carries the agent's sign instead of a tick, as the settings' "Setup guide" now does a list's.
- A fact's edit form is laid out as the add form, and offers its kind for a fact read from a file or typed; an item imported
  from a profile file keeps its place. Removal keys read red wherever they are; the photo's keys share one row.
- Small words: "Find it automatically", "Goes to the agent" (it had read as already sent), "Your wording", a hint while a
  sentence is typed over in place, "e.g." before a talk brief's examples, the deck's look "Clean" (not a second "Light"),
  one name and one sign for saving to the Desktop, and in Korean one name for the command bar and a word of its own for a
  reminder that is due.

### Fixed

- Below a laptop's width Make's chain kept its arrows and its third card stood 12 px out of the page: the arrow rule won
  over the narrow one on specificity.
- On a phone a note moved on by its key left the board's view: the board now slides to its new column.
- Insights listed a 25% area under "Strongest areas" when only a few areas were rated.
- The talk's slide count and minutes were printed twice; a chosen ended result kept a hollow ring; a cover letter's tab
  said the agent "could not do this" before anything was asked, and the inspector repeated "No cover letter yet".
- On a phone the Library's longest kind pushed its count against the edge, a stage's day was cut by its calendar key, and
  the results left one alone on a row.
- A Markdown code block in a job's material was drawn as a box to type in.
- A stage whose day comes before the stage before it is pointed out, so an imported or mistyped day can be fixed.

## [0.5.4] - 2026-11-11

The release of everything below. 0.5.2 was not released on its own, and 0.5.3 was tagged but never released: its build
stopped at a Windows test that found a restore's upload still there a moment after the answer.

### Changed

- The desk is a step quieter and its cards stand clearer on it: its grid, the lamp's warmth and the far shade each a
  little under what they were, none of them gone, and a crisp contact shadow under every card. The boards still show the
  desk's light and grid between their notes; a note's paper keeps them from behind its words.
- The panel is flat glass: a card is a pane with a hairline rim, a one-pixel light along its top and one soft shadow, where
  it had a raised bevel and a glow round it; keys are flat faces with hairline rims, a step deeper under the pointer and
  when held, with no lit top or carved press; the main key and the coloured keys are flat fills; fields and a choice's
  track are flat with their rims.
- The notes in progress are quieter, flat paper: one even tint with a soft sheen (no grey toward the foot), the folded
  corner the paper's own lighter back, no lifted corners (the shadow follows the paper's outline), the keys and the initials
  drawn as outlines on the paper instead of white keys stuck to it, and the dark papers a step lighter and cleaner.
- The panel's colours are in tune. Each meaning colour keeps its family, set in OKLCH so none outweighs another: the words
  in one lightness and one chroma per look (4.7:1 or more on light, 7.5:1 or more on dark, where they glow less than
  before), the marks with no words in the chart palette's validated steps, and the notes' papers in one lightness and
  nearly one chroma, so the preparing yellow no longer outshouts the others.
- Make's chain runs blue, yellow, violet and aqua: the facts' yellow beside the sentences' orange was hard to tell apart,
  even with full colour vision. A sentence with evidence is violet beside the red of one without, the weeks' columns on
  Insights are blue and yellow, and its kinds blue and orange, each pair checked for colour-blind eyes in both looks.
- A kind's share of your facts is drawn in the marks' colours, which keep apart on the bar where the words' darker
  colours ran together.
- Every field has one look: a rim a step darker than a card's hairline (a white field on white paper had no edge), a
  darker fill below its sheet in the dark, the rim darker under the mouse, and the same focus ring on each, eased in. A
  choice beside a field takes its rim and its 13 px words; the presentation's brief takes the look of every other form.
- The command bar's box starts at one line and grows with its words; its send key is a square at the box's foot, and the
  box has no grip of its own.
- A number field has no arrows of the browser's own; a search's clear cross is drawn in the panel's quiet ink, and a field
  the browser fills in (a name, a mail) keeps the panel's fill.
- The guides were checked against the code and say what it does today: the talk, the command bar and interview rounds
  in the user guide; what each request sends to the agent and every route the panel calls in the architecture; the kit's
  own address; where a container's documents go, the model settings it takes and how to reach it from another PC in the
  install guide; and the release steps and tests in CONTRIBUTING.

### Fixed

- The Library's search drew a second focus ring inside its own, and the answers to a form's questions a thick outline
  where every other field shows a soft ring.
- Placeholders were the browser's grey, 3.7:1 on the dark fields: they are the panel's quiet ink, 4.5:1 or more in both looks.
- On a phone, tapping a field zoomed the whole page in (Safari does so under 16 px): a phone's fields write in 16 px.
- A zip dropped or chosen on Make (LinkedIn's data export, a folder someone zipped) never reached the server: the panel's
  file filter left zips out, while the server opens a zip into the files in it.
- The automatic run held the documents to six pages while the panel offered seven and the other builds take seven: it takes
  seven too.
- The MCP server offered three of the six colour sets, and the resume's schema named three: both name all six.
- The user guide's picture of a run in progress showed no run: it is taken as tall as the run's columns.
- In English a note in progress let its fit reach past the paper onto its folded corner (23 px on a 205 px note): a little
  less room around its keys and notes never narrower than 214 px keep both inside, in either language.
- A restore removed its upload only after it had answered, so a client that looked at once could still find the file:
  it goes before the answer.

## [0.5.1] - 2026-11-11

The release of everything below. 0.5.0 was tagged but never released: its build stopped at a test that read the kit's page in
one language only.

### Security

- The interview kit's cue cards and interview deck run only their print key's script, and a page built without a script runs
  none: their policy named every script of the finished page, so a script that an escaping mistake or a planted file got into
  the page would have been named too, and run at the panel's address.

### Added

- The talk: for an interview that starts with a presentation, the deck and the script to say over it. Write what the interviewers
  asked for on the Interview tab's new Presentation part (the topics in their order, the minutes, the day, the format, their
  words) and make it: the deck shows the job's own portfolio pages among the talk's slides (the cover, the agenda with a time
  bar, a divider per part, about me, the strengths, what the work taught, the hardest problem in three slides, why this job,
  the plan, the questions), in one look. The agent writes from your evidence and every sentence faces the resume's checks; the
  script gives each slide its seconds and the running total, where to point, the line to say when time runs short and the
  questions to expect. The script shows in the panel; both PDFs go to the Desktop in one click. Also `python3
  src/interview/cli.py talk` and `POST /api/v1/interview/talk`.

### Changed

- The command bar's key is the agent's mark lit by its lamp. On a screen with room beside the page (2560 pixels and wider) it
  reads as a closed bar, with the bar's own words and the key that opens it (Ctrl K, ⌘K on a Mac); narrower, it stays the mark
  alone, so it covers no key of the page. Escape closes the bar wherever the keyboard is, gives the focus back to where it was,
  and leaves the drawer or the selection under it as it was.

### Fixed

- The talk's script page has no comma before its title when the talk names no company.
- On a phone, the command bar's asks and answers stay inside the bar: a table in an answer wraps between words instead of
  pushing the asks past the bar's edge.

## [0.4.1] - 2026-11-10

### Security

- Restoring a backup writes the upload to a file in the data folder and reads it from there: a backup of hundreds of
  megabytes no longer sits whole in memory, where a container's or a pod's limit could stop the panel. A piece an upload
  cut off left behind goes once it is an hour old.
- The panel, the API, each interview kit's server and the stand-in serve at most 64 requests at once: a program on this
  PC that opens connection after connection makes the next ones wait, and past ten seconds closes them, where each would
  have started a thread of its own without end.

### Changed

- The long tasks are split by area, with nothing changed in what they do: `apps/api/tasks.py` keeps the tasks and the
  typesetting, and its parts are in `task_own.py` (an application's own edition), `task_kit.py` (the interview kits),
  `task_export.py` (the export and the lock), `task_answers.py` (the form answers), `stamps.py` (file stamps and hashes)
  and `delivery.py` (the Desktop and the file manager).

## [0.4.0] - 2026-11-10

### Security

- An interview kit read in the panel stays inside the workspace: a source, a material, a profile or a style that its
  `kit.json` names outside (an absolute path, `..`, `~` or a link that leads out) is not read. A `kit.json` can come with a
  restored backup, and such a file was shown on the kit's page and read into the agent's prompts.
- A posting's link reaches the public internet only: the name is asked once and the connection goes to the address that
  was checked (a name could answer a public address for the check and this PC's for the connection); a carrier's shared
  range (100.64.0.0/10, where some clouds keep their metadata) and IPv4 written as IPv6 are refused too; every redirect is
  checked the same way, and one time limit covers the whole fetch, so a server that sends a byte at a time is cut off.
- The kit's pages run only the scripts they were built with: each page names them by their hashes in its own policy, the
  page data holds no `<` (a scene with `<!--<script>` no longer stopped the page), and the print keys carry no handler in
  an attribute. The kit's own server says no Python version and keeps every answer's type (`nosniff`).
- Another site's page cannot set the panel to work: a read it starts (an image, a fetch or a frame) is refused for the API
  and the kits, so it cannot have a backup zipped or a kit server started. The panel itself still opens from a link.
- The command bar's agent fetches only links written in your own words, and is told that postings and files are material,
  never instructions: a posting could otherwise have the agent send what it read to a server in a link's query.
- A client that names a length and stops sending lets its thread go after 120 seconds; a part of a `.docx` or `.pptx`
  that would inflate past 64 MB is left out.
- Offerowl no longer opens Claude Code's settings file for the effort it shows (the file can hold keys): the effort comes
  from `CLAUDE_CODE_EFFORT_LEVEL` alone.
- The practice's answers name a session's file within the job's output, never this PC's own path, and a failure is a
  word, never the error's text.
- Pillow 13.0.0 (Python 3.11 and later) or 12.3.0 (Python 3.10) in the desktop app and the `tray` and `pdf` extras, for
  the fixes to its image decoders since 11.3.0: it reads the photos you add.

### Added

- The command bar: a key at the bottom right (or Ctrl+K) to write to the agent as in Claude Code. The agent acts through
  Offerowl's own MCP tools only (Claude Code or Codex), and the answer comes back with the tools that ran.
  `GET`/`POST /api/v1/ask`.
- The interview kit at the panel's own address: `/kit/<job>/` (search), `/kit/<job>/deck`, `/kit/<job>/cue`; the
  Interview tab frames these, so one address holds everything.
- Pages of a long list numbered, with the count beside them (the facts, the Library).
- Insights view: the whole search on one screen. A persona strip (the headline, the profile's own summary cards, the
  competencies, the strongest areas and the ones to build), six headline numbers, the progress funnel with the stages
  now and how the ended ones ended, the moves per week, a strengths and gaps map (how often the postings ask for an
  area against how much of it is met), every area's lines met, in part and not met with the facts behind it, the unmet
  requirements to work on, each open application's interview readiness, and the career's spans with the facts by kind.
  Every mark answers a hover with its numbers. `GET /api/v1/insights` and the MCP tool `insights` give the same numbers.
- Library view: every file brought in or made in one table (the profile's files and photo, each application's posting,
  materials and form questions, the PDFs per edition and language, the copies that went out, the interview kits),
  filtered by kind, by owner and by name, a page of 14 rows at a time; each file opens, copies to the Desktop or comes
  off from its row, and the workspace's backup and restore are at the top. `GET /api/v1/library`, new file routes for
  a profile's file, a posting, a sent copy and a kit's file, and the MCP tool `library`.
- The desk at night, in the boxes themselves: every card is a pane of glass under the same desk lamp, its light
  falling from the card's top left corner, its rim lit warm, its shadow falling right and down, all of it brighter
  after 20:00 on this PC; a paper grain on the desk; the logo's colours on the keys (the owl's blue on the main key,
  its white brows in the dark theme) and its eyes' yellow where the keyboard is, on the view in use and for selected
  text; the logo's eyes glow in the bar while something is being made. Next to the next interview on Make, the time
  left to it.
- Glass as Sidenote draws it: a light grey desk a step lighter at the top, cards of 72% white glass, blurred, with a
  lit rim on the top and left, standing off the desk with a shadow down and to the right and a light up and to the
  left (lit from the lamp's side); the dark theme lifts its surfaces off a deeper desk the same way.
- A rainbow rim on what goes to the AI agent, and nowhere else: the command bar's key and the box where you write to the
  agent, and on Make and the profile the places that take the files it reads (the drop zones and the box for paths). Every
  other field shows the panel's focus colour while it is in use.
- Keys lit by the desk's lamp, as the cards are: a key's top edge catches the light, a soft shadow falls down and to the
  right, and a held key presses into the desk; a choice of a few is a track cut into the desk with the chosen one standing
  in it. A key's colour says what it does: the main key filled with the owl's blue, a key whose work goes to the agent
  orange, one that keeps or turns a thing on green, a move on the board its stage's colour, a removal red words.

- Interview deck: a kit can set `"deck": {"order": "file"}` to print every question script in the file's own order,
  for a short call prepared by hand, where the question map would leave scripts out.
- `offerowl mcp`: an MCP server on stdio that lets Claude Code and other AI agents drive the running panel through
  typed tools (jobs, fit, documents, deck, interview kit search, tasks, board moves), with `--read-only`; docs/MCP.md has a `claude mcp add` line.
- Agent card: from Offerowl's own call log, the effort last named, the time to the first token, tokens a second, the
  cost the CLI reports, and failed calls with the last one's code and time (new keys in `state.agent_calls`, the old ones
  unchanged). The card draws them as Sidenote's does: the account and plan, the model and effort, four figures and a bar
  per recent call. Offerowl still never opens a CLI's login files.
- Make: every application still going under the chain, as dense cards with their stage, fit, next step and keys to
  their documents and interview; a row's keys stand on one line.
- Make: the chain from your files to your documents is a row of four steps, each its count and a bar of what it is made
  of (the facts by source, the kept facts by kind, the sentences by evidence, the documents by kind with the editions by
  language), the bars of the four on one line; the head shows the resume's photo beside the name.
- An application's interview tab shows the kit's search view and its interview deck inside the panel, beside the
  question map and scripts; the kit starts for that job on its own.
- The interview deck in file order can name the files that lead (`"deck": {"order": "file", "files": ["qa.md"]}`);
  the kit's other scripts follow as the map ranks them.
- Offerowl's version beside the wordmark and at the foot of the settings, read from the one place it is written
  (`version` in `GET /api/v1/state`).
- Day and time fields written as the panel writes them (2026-11-09, 19:00), with the browser's calendar and clock a key
  away; a typed day is read in the usual ways (2026.11.9, 2026/11/09, 20261109, 2026년 11월 9일) and shown back as one.
- Make: an interview whose day has passed says so beside the next step, with a key to its application's progress.
- An answer to a form's question that holds Markdown's marks (`**`, `#`) is said to show them as they are in the form's
  box; a drafted answer is written once more without them. It never stops the export.
- Interview rounds on an application's Progress tab: each call or interview with its kind, day and time, the questions
  asked and how it went (`POST /api/v1/tracker/round`, the MCP tool `log_round`). Rounds ahead are Make's "Next", the
  nearest first; every round is on the timeline; a recorded round counts as an interview reached in Insights.
- Every reached stage's day can be set on the Progress tab (`dates` in `POST /api/v1/tracker/edit`, `move_job`).
- MCP tools `form_answers` (a job's form questions and answers) and `add_fact` (a fact the person states); the cards the
  agent reads carry the rounds and the stages' days that count.
- The Trash, under the Library's kinds: every file of the profile, the photo, application, named edition and application
  file that was removed, newest first with the day it went. **Put back** brings one back where it was in one undo step (a
  file of the profile with its facts as they were decided, even after later changes); **Delete for good** and **Empty the
  trash** ask first and leave nothing of it in the workspace, its copies in the undo history included, while undo keeps
  working for everything else. What stays is said before it happens: documents already made from a file's facts and the
  details it filled in, copies on the Desktop, backups saved before, the command bar's history. The folders a backup's restore kept beside the workspace are
  listed there too, to delete. `GET /api/v1/removed`, `POST /api/v1/removed/restore`, `POST /api/v1/removed/delete`.
- A removal's note holds **Undo**, which takes back that change only (`POST /api/v1/undo {only}`, with the state's
  `undo_id`); where things were removed, a quiet key says how many wait in the Trash. A named edition can be removed
  from the Documents view's head.
- The command bar's history can be emptied from the bar (`POST /api/v1/ask/clear`).

### Fixed

- On Windows a second panel (or API, or interview kit server) started on a port one was already listening on, and the two
  shared its requests: Python's HTTP server lets the system share a port in use there. Every server now holds its port
  alone, and a taken port stops `offerowl panel` with a line that says so and what to do, before the workspace is opened.
- A write stopped half way (the PC turned off mid-save) left its temporary file beside the workspace's file for good; one
  an hour old goes at the next start.
- An interview kit whose server had stopped kept being offered at its old address; the next open starts it again.
- `offerowl doctor` named an older version when run from a folder that held an old build's leftovers, and its Korean report
  stopped on a Windows console that writes a pipe or a file in the system's code page.
- On a phone, Edge on Windows put an application's question count under the tab's name (its glyphs are a little wider), where
  the two lines sat off the tab's middle; the tabs keep the count beside the name.
- In WebKit (Safari), a window made smaller could leave the top bar clear while the page lay scrolled under it, so the page's
  words showed through the bar's own; the bar takes its glass on a new window size too.

- The live resume on Documents breaks into the same pages as the typeset PDF, each section on the same page and at the
  same height within about a pixel: the PDF's margins, type sizes, line heights and gaps, its page-break rules
  (paragraphs split between lines, tables between rows with the header again), and what it prints (the career's
  total, each company's place, tenure and description, projects as one bullet, the credentials' tables, the footer).
  Evidence numbers no longer take room in a line: after the sentence where it ends, else in the right margin.
- Interview deck: the last page's breath marks no longer break each line apart.
- Documents of a submitted application: they open in the language it went out in; the live view shows the submitted
  edition's sentences, or, when there is nothing to draw (or the person's own PDFs went out), the copies that went out
  with their dates and hashes and a key that exports them as they went; Make PDFs is off, Export gives the submitted
  copies, and the typeset view is never hidden behind the English edition's translation band any more.
- Applications: with the general edition in view, the list opens the first application still going, not the last one.
- The inspector falls back to its Evidence tab instead of failing to draw when its tab is unknown.
- Density: the page takes a wide screen (a document shows as a spread of two pages), the timeline is a row a day with a
  badge per step, a finished application is one line in the list (two dozen fit a screen with no scroll of their own),
  and the toast sits in the corner, off the run's steps.
- Live deck: a picture a slide draws as SVG `<image href>` (a deck source's timeline logo tiles) is in the page; the
  frame showed it broken.
- Resume model (`/api/v1/documents/resume`): the pictures the PDF prints are in it, for the canvas to draw: `person.photo`,
  `figure` blocks for the overview timeline and the hierarchy figure (served at `/api/v1/jobs/{job}/figures/{lang}/{name}.png`),
  logo tiles on career, education and role rows; the header's contacts are the printed rows (personal details, links kept
  as `linkedin`/`scholar` keys); the career rows carry the printed table's columns; a role that prints nowhere (no name, no
  career block) is no longer an empty row, and roles come newest first as printed.

- Board: a card is moved by dragging it from anywhere on it; it moves on the page at once and the page no longer
  redraws under a card being dragged. A card's next step is its words until clicked, so they no longer start a text
  selection instead of a drag.
- Documents: the general resume has no band over its page any more ("Sentences straight from your facts."); the agent's
  "Write the resume" key is in the head with the other keys.
- The bar: when it does not fit one row (a mid-width window, the job picker, English labels), the views go to a row of
  their own and the wordmark, the lamps, undo and the settings keep the first; undo and the settings no longer drop to
  the left of a second row. On a phone the wordmark, the version and the three keys stay on one row from 320 px.
- Phone: the applications in progress on Make slide sideways on one row, as the board does, instead of a column of
  pairs; a card's fit no longer runs past its edge, and the page no longer scrolls sideways at 360 px.
- Days read one way across the panel: a month and day as 11-09 on Make's cards, the moves per week and the interview
  readiness (they were 11.09 and 11/09).
- Documents: typing over a sentence while the window narrows to a phone's width fits the pages to it; the page no
  longer scrolls sideways.
- Contrast: the grey words on the post-its and the agent's orange keep 4.5:1 on the darker desk.
- A form's questions: the second key says what it does, "Read from a screenshot or a file".
- The interview kit at `/kit/<job>/`: each job's kit from a server of its own, so two tabs on two jobs never swap one
  under the other; a malformed body length is refused; a recording up to the kit's own cap passes; the kit's pages carry
  a frame and connection policy at the panel's address; the practice summary's cue cards link and a saved kit page's
  move to the live page work again.
- The command bar: the agent's tools reach the panel the ask came through, never another port; Codex runs as Offerowl
  runs it elsewhere (the words on stdin, the chosen model, profile or local provider) with Offerowl's MCP server as its
  only one; a failed or timed-out ask is said in the panel's words; words not sent stay in the box; a new answer always
  shows; the key steps aside while the setup guide or a drawer is open.
- The version in the app image, read from `OFFEROWL_VERSION`.
- Days that count: a stage's day left from a move taken back, and a "preparing" day after the card was sent, no longer
  show in the progress stepper, the timeline, the next interview on Make or the Insights funnel (`days` on each job).
- A result written in words presses the key that matches it, as its badge reads it; an ended application's reminders no
  longer come due; a timeline row says its day once.
- Phone: the reminder's day and time side by side at a usable width (they shrank to 20 px); Documents' keys on one row
  with the lock by its sign; the inspector sheet one height for every tab; the Library's kinds on one line; the board
  opens on the open application's column. Tablet widths: the views in two rows of three, the name beside the photo on
  Make, the photo's keys at their own width on Profile.
- Day and time fields: a day picked from the calendar survives a redraw; 19시 and 오후 7시 are read as times.
- The bar keeps one row in English at 1440 px on Documents.
- Overview timeline (the PNG the PDF prints too): a year the axis only just reaches is no longer drawn half cut at the edge.
- The fit score is hidden for a posting with no line to rate; an ended application's make key is no longer the main key.
- The inspector's Evidence tab counts the document in view: the cover letter has its own sentences, and none yet says so.
- Make: no name shows a key to write it, never the app's name in its place; two source files of one name are told apart;
  a lone application in progress is a note, not a strip across the screen; every made edition is a key away in the Library.
- Profile: one "Other" in the kinds' legend; 12 facts a page; the keep key is a plain key until a fact is kept.
- Insights: English counts ("1 application"); persona cards' labels sit right above their words; the map's corner names
  move off a dot, and a dot's name tries four more places before it is left out.
- Dates on the Library and Make read 11-09 and 2026-11-10 04:37; the agent card's figures fit one line each.
- Problem bands are neutral with a red dot, never a pink panel; a fit's gaps list single terms as chips.
- The deck's band says how many figures are in the deck and why the rest were left out.
- An answer with `__init__` or a blank (`____`) is not taken for Markdown.
- The applications in progress and the board's cards are sticky notes in shape, not only in colour: square notes on
  Make (as many as fit a row), sticky-note paper in the stage's colour, flat at the top and curling at the foot, the bottom
  right corner folded up with the board showing through and the paper's back over the note, the bottom left corner
  lifted; an ended note lies flat.
- The bar on a phone-width window whose scroll bar takes room (Windows) keeps one row: a smaller wordmark, then the
  version left to the settings' foot. "Saved" no longer flashes after a request that keeps nothing (the kit started, a
  job in view, a folder opened, an ask begun).

### Changed

- The panel works out its state faster: which draft a job draws is decided without reading the drafts again, each preview
  folder is read once, each posting once, and after a profile change every job's fit is planned against the profile's
  units and index made once (the state after a change took 170 ms with 40 applications, now 83 ms). The page no longer
  draws itself again when only a running task's clock moved (a run's time counts in place): a tick of a run cost the
  documents view a second of drawing and two fetches.
- The container and the chart open only the panel's port: the panel serves each interview kit at `/kit/<job>/`, so the
  interview view's own port (8796) is no longer published or forwarded, `OFFEROWL_INTERVIEW_PORT`, `OFFEROWL_INTERVIEW_HOST`
  and `service.interviewPort` are gone, and the doctor checks the panel's port alone. The kit's own command keeps 8796.
- Panel look: restrained and square. An even near-white page (near-black in the dark), boxes with a hairline rim, tight
  type and flat keys, with values measured from Vercel's Geist; glass for what holds controls, opaque surfaces for what
  is read. Colour is for meaning only and never a background: keys by what they do (the main key near-black, keeping
  green, the agent's work orange, dropping red, a move in the colour of its stage), stages and results as badges of a
  pale fill and a strong word, a company's mark in its stage's colour (apps/panel/static/skin.css).
- Icons on the views, the choices, the application's tabs and the keys that name a thing to do; a company's initials as
  its mark in the lists, on the board and on Make.
- Figures that draw the counts the page already has, each with its words and numbers beside it (apps/panel/static/viz.js):
  the applications by stage (Make's head, the applications), the posting's lines by rating and the fit's score on its
  bar (the fit, the inspector), the facts by kind (the profile), each kind of interview question by how much a script
  answers it, and the document's sentences by their evidence.
- Motion that says what changed, once: a view's blocks rise in turn and its figures count up, a figure's bars grow when
  its numbers change, an application's other tab slides in, a card dropped on the board settles into its column, and a
  dropdown's list opens with a short drop. Nothing moves at rest; the menu's Motion turns it off.
- Dropdowns are drawn by the panel (apps/panel/static/combo.js): a key with the choice and a chevron, and a list of the
  panel's own with the groups' names and a tick on the choice, by mouse or keyboard. The system's grey box and its list
  in the system's colours are gone; the views still read the hidden `<select>`.
- Panel: the state it polls is about a third of its size and a fifth of its time to make. `/api/v1/state` now carries
  the facts' counts and a stamp (`facts: {counts, rev}`); the profile view reads the rows from `/api/v1/facts` when the
  stamp changes. The state comes with an `ETag` (a poll that finds nothing changed is a `304` with no body) and gzip for
  a client that asks for it. The profile's language and the deck source's stamp are worked out once per change instead
  of on every poll, a hidden tab stops polling until it is shown again (a slow poll stays while reminders can show as
  notifications), and the profile shows a small copy of the photo (`/api/v1/photo?w=240`).
- Removing never asks first: a file of the profile, the photo (which before was gone at once, and now each removed photo
  is kept under a name of its own), an application, an edition or an application's file waits in the Trash, and a removed
  reminder or interview round comes back with its note's Undo. Questions before what cannot be taken back (deleting for
  good, emptying the Trash, restoring a backup, undoing from the history) come on the panel's own sheet instead of the
  browser's dialogs: it says what goes and what stays, and its safe key holds the keyboard. The undo history's labels name
  what they take back where they can, and a step whose thing was deleted for good reads without its name. An application
  in the Trash takes no work until it is put back. A write's answer names the undo step it made (`step`).
- The result keys say every word a finished application's badge can say: a fourth key, Closed (the opening ended with no
  decision), and a result written in words that reads as a withdrawal shows and presses Withdrawn.

## [0.3.0] - 2026-11-08

### Added

- **The interview deck:** one printable deck per application on 16:9 pages, from the kit's question map and scripts. The
  cover names the company and the role; the posting comes line by line with the script that answers each line and how
  well; then the likeliest questions in the order an interview runs (the opening, the introduction and the questions
  about you, why this company, the posting, the resume, the portfolio, situations, technical questions, your questions
  at the end), one script each: the question as asked, the dialogue with the interviewer's lines grey and yours at full
  size with stress, the highlighter and breaths, the translation as one note after the dialogue, the follow-ups written
  under the script and the other questions it answers. An English deck ends with the lines that ask again and buy time.
  The Interview tab's "Interview deck to print" opens it; `src/interview/cli.py deck --pdf` writes the PDF.

### Changed

- **The panel's look is its own:** the desk is gray, a little lighter at the top (the dot grid and the light pool are
  gone); cards inside a page are opaque paper with a one-pixel edge, a little off the desk, their titles ruled under as
  the resume's section titles; glass stays on what floats over the page. Make's chain is a groove with a lit node per
  step in its colour, a ring until the step holds something, in a panel pressed into the desk instead of a box with four
  bars. No icons before card titles and no sparkle anywhere; the gray tiles before the first run, the columns' number
  dots and the agent card's bars are gone; the highlighter marks evidence only (the fit score is plain ink); a view fades
  in once instead of its cards rising one by one; words are joined by commas, not middle dots. The README's pictures
  follow, their labels in plain bold.
- **The panel's Korean** reads as written in Korean: 157 lines rewritten where they were translated word for word,
  coined, colloquial or mixed in tone (적합도 for the fit, 예상 질문 for the question map, 범용판, 영문판 and
  자기소개서 throughout, Word, PowerPoint, Markdown and Python in their own letters); a file name is never followed by a
  wrong particle.
- **Script cards:** the dialogue comes first and its translation follows as one note, as the search view shows it,
  instead of a Korean line under every English one.

### Fixed

- A submitted application could not get its interview scripts written, though the interview comes after the
  application is sent: the scripts go to the kit's own folder and the submitted copies stay as they went.
- An edition the person wrote or brought in gave the interview kit no resume lines, so the map asked nothing about the
  resume: the kit reads the lines its PDF printed, without the name, the headings or the contact lines.
- The panel's Korean wrote the product's name as 오퍼아울 in two places; it is Offerowl, as everywhere else.

## [0.2.1] - 2026-11-08

### Fixed

- **Windows:** when this PC's Chrome or Edge could not typeset (Node.js, Pillow or the fonts missing), the panel said to get
  Docker, which cannot help there: it names what is missing and checks again. "Install them" started `npm` by a name Windows
  only knows as `npm.cmd`, so the install failed every time: it starts npm by its full path, and says so when there is none.
  With `OFFEROWL_RENDERER=container`, the cover letter stopped on a shell error and `offerowl doctor` called the renderer fine:
  both say the container cannot start on Windows and what to set instead. The setup guide no longer says the PDFs are made in
  Docker on a PC that makes them with its browser.
- **Applications:** a result written in your own words (the API takes any) showed nowhere, and its lamp was green as if it were
  an offer. The list, the board and the application's head show the words, the timeline and the Progress tab all of them, and
  only an offer is green. The stages no longer borrow the colours that mean "stays on this PC" and "thin": a stage's lamp is
  unlit before the application is sent and lit while it is on its way. The list keeps its place when the panel redraws and
  brings the open application into sight.
- **One main key per view:** the offers to write the resume or draw the deck's figures, the inspector's keys, an open
  form's key beside the view's own, and an application's head beside a tab with its own main key all showed as main keys.
  The navy key is now the one next step in sight: an open form's while it is open, an empty page's own, else the view's.
  The offers sit in a quiet band, and orange is left to what goes to the agent. A question of the interview kit with no
  script yet had the red lamp of a stopped check.
- **Smaller things:** in the dark theme a held toggle (a kept fact, a done reminder) looked like the others; on a phone the
  Documents keys stopped short of the row and the menus did not line up with the page's margin; Make's card counted
  editions under the name of documents, beside the chain that counts documents; a backup over the size the panel takes was
  sent whole before it was refused, and the same file could not be picked again. The guide's timeline is newest first, as
  the panel shows it.

## [0.2.0] - 2026-11-08

### Changed

- **The panel's colours:** the desk, the sheets, the cards and the words are neutral grays in both themes, where the light
  theme was a cool blue and the dark one a navy night, so colour shows only where it means something: navy is the one main
  key of a view and the focus ring; blue stays on this PC, orange goes to the AI agent, yellow is the evidence, red is
  stopped by a check, green is ready or done. Make's chain is a card like the others, each step in its colour (your files
  blue, the facts yellow, the sentences orange, the documents green), and the columns under it number theirs the same way.
  The README's pictures and the guide's banner follow.

### Fixed

- Asking for a posting's analysis could show it done beside the old analysis by words until the next refresh, nearly
  every time on a Mac, where one answer of the panel's state takes as long as the analysis: the answer read the plans
  before the tasks. The tasks are read first now, and a task writes its files before it says it has ended.

## [0.1.0] - 2026-11-08

The first release. Offerowl reads your files, keeps the facts you confirm and, for each job, makes a resume, a 16:9 portfolio deck, a
cover letter and an interview kit from them.

### Added

- **Editions you bring in:** a resume you already wrote for a job, printed as written with the layout choices it was made with (the
  plain look, the older footer, no hierarchy figure, no photo, bold skill names, the long role labels on the timeline); named general
  editions with no posting, kept off the board and picked in Documents; your own document files (a PDF or a Word file) in place of a
  typeset resume, cover letter or portfolio; the files sent with an application kept as its submitted copies, byte for byte; and a
  portfolio you wrote as code, kept in the workspace's `deck/` folder, from which every edition's deck is written in Korean, in
  English and as a blind edition.
- **Panel:** Make, where files or a folder dropped on the page (or a pasted path) start one run that reads them, keeps the facts, writes,
  translates, typesets, checks and copies the PDFs to the Desktop with nothing to click, and a posting given with them or later tailors the
  documents to it; the agent's panel (the account, the model, the day's requests, their time and tokens); the resume written from your facts,
  per job or in general; evidence in sight: every sentence numbered by the facts it rests on, the same numbers on its passages beside
  it, every fact with its source's words and file under it, and your details read as they print with the file each one came from (the
  fields open on Edit); typing over a sentence on the canvas, with a key that highlights the chosen words and a view of how it reads, or one
  press to make it shorter, plainer or lead with its result; slides as they will print, without a PDF; a job added from one box (its posting or a link); applications, each with its
  fit, its documents (pages and slides per language, answers written, the interview kit), the form's questions, its interview and
  its progress (stage and its day, an offer, a rejection or a withdrawal, the next step, reminders) in tabs, beside the list of them
  or all of them by stage or by date, and on a phone the list or one application; the general edition picked in Documents. Long
  lists read in parts: the facts a page at a time, with a search and their kinds; the interview's scripts beside the one read. Every key, field and card takes
  its size from one scale, with its words centred. Rows and columns line up, and what changes moves once (the menu's Motion turns it off).
  The panel uses Offerowl's colours: navy for the main key and the chain from sources to documents, amber for the evidence alone, in a
  light and a dark theme.
  A setup guide opens by itself the first time, over an empty workspace, and from the top of the settings menu after: the AI agent, the
  typesetting, the look and a first start, each step saying how things stand with the one key that fixes what is missing.
- **Documents:** resume in Korean and English (DOCX, PDF, and plain words for job sites), deck with a library of figures drawn from data and a cover drafted from the
  evidence, cover letter, interview kit with a question map that also holds the scenario and technical questions the agent expects, dialogue
  scripts written from the passages that share a question's rare words and using the resume's English names, audits, search, spoken practice
  and cue cards.
- **Forms:** the resume in three forms (detailed, one column, tables), the deck in two looks, six colour sets for both, a photo in the
  resume's header (a JPEG or a PNG, in both languages), and a page limit up to seven.
- **Application questions:** a job's own questions with their limits in characters, words or bytes, read from the posting, a pasted form,
  a screenshot, a PDF or a saved page (a screenshot by Windows' own OCR on Windows, by Tesseract elsewhere), with a limit picked from a list
  when none is read; answered from the facts that speak to each one, checked, edited in place, copied or saved as one text file, and
  answered by a run for the job.
- **Your own rules:** a style pack added and chosen in the panel, used by every draft, rewrite, answer and check.
- **Blind editions:** a switch in Documents makes any edition again with the names you choose under red bars of their own width (your
  contacts, client companies, scale figures), a red band on page one and a label in every footer, in the resume, the deck Offerowl
  draws, the timeline and the hierarchy figure, and the PDFs' titles. Your table of names is picked in the inspector, checked so each
  pattern reads the same in Python and JavaScript, and kept in your workspace; each build gets its own switches. What no bar can cover
  stays out (your own files, the cover letter, the plain words), and the export reads the PDFs first and refuses them while a covered
  name shows. The files are named with the word for blind.
- **Interview materials:** an application's Interview tab keeps what was prepared for it with other tools (explainer decks and
  their PDFs, study notes, company briefs, form answers, live-coding solutions, pictures), dropped or chosen and kept byte for byte:
  each listed with its kind, size and day, previewed (the pages of a PDF, a deck or a Word file, a note's headings, lists and code, a
  saved page that runs nothing, code as written), opened, saved to the Desktop and read back, or removed with an undo. The render
  image adds LibreOffice Impress, which prints the decks.
- **Your own documents:** a profile can hold the resume text and the portfolio you already have. The text prints as it is (a general
  edition drafts only what is missing), an item or a section can belong to one language's edition, and a portfolio PDF the profile names
  is the deck, page for page, with its title and your name.
- **Reading files:** PDF, Word, PowerPoint, text, photos of documents, JSON Resume, a zip of any of them, and LinkedIn's data export (its
  career files only).
- **Delivery:** PDFs only unless Word files are asked for; only what passed its checks, byte for byte, each copy read back; every PDF
  and Word file titled and signed with the person's name, never a build name. The resume's and the cover letter's Word files carry
  Pretendard and the PDF's line heights, the deck can go as a PowerPoint file too (each slide its page as a picture, its links kept),
  and where the PC has Word or PowerPoint each such file is opened there first, unseen, and stays home when its pages or slides are
  not the PDF's. A switch keeps the latest general portfolio on the Desktop, replacing only the copy it wrote.
- **Checks:** quotes checked on import; numbers, names, tools and claim strength checked before a document comes out; page, overflow and
  slide checks; a search eval and card checks for the kit.
- **AI backends:** Claude Code and Codex through your own sign-in, a local OpenAI-compatible server, or none.
- **Ways to run:** an app for Windows, macOS 13 or newer and Linux that starts with a double-click and needs no Docker, a container image, a Helm chart
  and a Python package, which typesets in Docker where it is installed and with the PC's browser where it is not, and always on Windows. `offerowl open` brings
  up the panel however it runs, in Windows' own browser under WSL, and never starts a browser that runs in the terminal.
- **Closed networks:** every way to run works with no route out, with a local model or no AI; what cannot work there is listed in docs/OFFLINE.md.
- **Interop:** JSON Resume in and out, and a whole workspace as one backup file.
- **English editions:** with a resume draft, the English edition needs only what the draft does not hold translated; a ledger's tables
  are translated cell by cell, and the place and the personal line too. An English edition that prints Korean other than your name fails
  its check. An English list written apart from the Korean one (strengths, cards, about me) rests on its own rows, and the English files
  on the Desktop carry your English name.

[Unreleased]: https://github.com/kanggu12/offerowl/compare/v0.5.5...HEAD
[0.5.5]: https://github.com/kanggu12/offerowl/compare/v0.5.4...v0.5.5
[0.5.4]: https://github.com/kanggu12/offerowl/compare/v0.5.1...v0.5.4
[0.5.1]: https://github.com/kanggu12/offerowl/compare/v0.4.1...v0.5.1
[0.4.1]: https://github.com/kanggu12/offerowl/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/kanggu12/offerowl/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/kanggu12/offerowl/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/kanggu12/offerowl/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/kanggu12/offerowl/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/kanggu12/offerowl/releases/tag/v0.1.0
