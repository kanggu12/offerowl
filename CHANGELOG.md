# Changelog

What changed in each release of Offerowl. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
versions follow [Semantic Versioning](https://semver.org/). Each release's section here is its release notes.

## [Unreleased]

### Added

- Interview deck: a kit can set `"deck": {"order": "file"}` to print every question script in the file's own order,
  for a short call prepared by hand, where the question map would leave scripts out.

### Fixed

- Interview deck: the last page's breath marks no longer break each line apart.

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

[Unreleased]: https://github.com/kanggu12/offerowl/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/kanggu12/offerowl/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/kanggu12/offerowl/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/kanggu12/offerowl/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/kanggu12/offerowl/releases/tag/v0.1.0
