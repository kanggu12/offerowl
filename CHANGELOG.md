# Changelog

What changed in each release of Offerowl. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
versions follow [Semantic Versioning](https://semver.org/). Each release's section here is its release notes. Security
fixes come first in a release.

## [Unreleased]

## [0.17.2] - 2026-12-17

A fix to the panel's look: **Ask the AI** is a shorter button.

### Changed

- **Ask the AI** at the window's bottom right shows its sparkles and its words only. Its key, Ctrl+K (⌘K on a Mac), is
  named when the pointer rests on it.

### Fixed

- The dot that says the agent is not ready covered the small sparkle of the button's mark. It sits in the mark's empty lower
  corner now.

## [0.17.1] - 2026-12-12

Fixes for macOS: the desktop app starts in seconds instead of half a minute, an update takes the place of the version
that runs, and Korean names, iPhone photos and screenshots are read as they come from a Mac.

### Added

- On a Mac, screenshots and scans are read by the system's own text recognition, Korean included, with nothing to install.
- iPhone photos (HEIC) are taken on a Mac wherever a picture is: the resume's photo, postings, forms, letters and
  materials. On Windows and Linux the panel says to save them as JPEG or PNG.
- `offerowl --stop` quits the desktop app that runs on this computer.
- A double-click on Offerowl while it runs opens the panel (macOS).
- On a Mac with Safari alone, the app says that making PDFs needs Chrome or Edge, with a key to get one. Chromium in your
  own Applications folder and the Beta, Dev and Canary releases of Chrome and Edge typeset too.

### Changed

- The panel says "this Mac" on a Mac, and names the keys as its keyboard does (⌘K, ⌥1). The app's menu and messages are in
  the Mac's language.
- macOS says why Offerowl asks for the Desktop, Documents or Downloads. A refusal is said in words, with the place in
  System Settings to change it.
- The menu bar icon takes the bar's own colour, light or dark, and is sharp on a Retina screen.

### Fixed

- The app took more than half a minute to start on many Macs, and macOS asked whether Offerowl may find devices on the
  local network. It asked the network for this computer's name; it no longer does.
- Installing a newer Offerowl while it ran left the older one running, on macOS, Windows and Linux. The newer one now takes
  its place. A newer app opened by hand does the same.
- macOS removed files of an app left open for several days, and parts of it stopped working until it was started again.
- The macOS installer deleted the old app before the new one was whole, installed the Intel app from a Rosetta terminal on
  Apple silicon, and could leave a second copy.
- Links to postings and model servers on the web could not be read by the macOS app, which found no certificates. A refused
  certificate was called a bad link, on every system.
- Korean file names and text from a Mac (each syllable kept as its letters) lost a posting's closing day, an application's
  name and quotes from your files. Zips made by the Finder had unreadable names.
- In Safari, an Enter that only confirms an input method's word (Japanese, Chinese) sent the request or the form, and an
  Escape that takes it back closed the sheet.
- The panel's shortcuts did nothing on a Korean keyboard layout, and the ones with Option nothing on a Mac.
- The panel and the interview kit did not open in Safari older than 16.4.
- In Safari, the columns of the cue cards and of the scripts' contents began at different heights, the cross that clears a
  search stood too high, and a phone's page slid sideways.
- Typing after a click on the scripts went nowhere, and Tab left an open sheet on a Mac.
- Your own Word file could not be printed with the LibreOffice installed on a Mac or a Windows PC, and previews of Word and
  PowerPoint files made by LibreOffice on a Mac came out with the Korean left out.
- A phone photo stored on its side printed on its side in the Word file and in PDFs made with LibreOffice.
- One password-protected Word file stopped a whole run, or cost the other files of a zip.
- The backup of a workspace with no profile yet could not be restored, nor one that Safari had unpacked and the Finder
  compressed again.
- Pictures inside a Pages document or a photo library were read as your files, and the Finder's own files went into backups
  and interview kits.
- A `file://` address and a path dragged from Terminal were not found, and files that are only in iCloud were passed over
  without a word.
- Claude Code or Codex installed while the app runs was not found until the app was started again.
- Rules files whose names differ only in capitals replaced one another without asking.
- The setup guide could open again right after it was closed, and the settings lost the keyboard when the bar was drawn
  again.
- A request's box did not grow with its words in Safari older than 26.2.
- From the source: a Python older than 3.10 stopped with a traceback instead of saying what to install, and typesetting with
  Docker failed on a Mac with no `md5sum`.

## [0.17.0] - 2026-12-11

Offerowl for any job seeker: a new graduate, a nurse, a designer applying abroad or a person changing fields now gets
documents, checks and interview scripts made for their own situation, and an English edition follows the conventions of
an English-speaking employer.

### Added

- A record with no full-time job makes a resume. School, club, bootcamp and personal projects are kept as projects, never
  as employers, and internships as internships; licences, languages, activities and training are read into their own
  lists. With no full-time role the resume opens with education and leaves out the career summary and the total. The
  depth review and the interview kit read these projects as they read the projects of a job.
- Each edition has its own defaults by the market it writes for, and Settings has an Editions block to change them: the
  photo, the about-me and motivation, military service, how a marked phrase prints (plain, bold or yellow), the page limit,
  the date style and the paper size. The API takes them as the setting `editions`.
- The setup guide asks which editions to make (Korean, English or both) and whether to make a portfolio deck. A run makes
  only those, and drafts only what they print.
- Four more fictional people to try: a new graduate in marketing, a nurse, a product designer in the US and a teacher
  becoming a data analyst. "Try an example" offers the one closest to your editions first. `offerowl init` starts from a
  blank profile, or from a person with `--example`.
- Your details take your location, your links and what you want from an offer (salary, start, notice, work authorization,
  places and way of working).
- A posting can be added as a picture, a PDF, a Word file or an HWP/HWPX file. Its closing day is read and reminded.
- Offers: an offer stays open until you accept or decline it. Keep the terms you were offered, and "Check the offer" reads
  the letter against them: what differs, the clauses that bind you after signing (side jobs, non-compete, assignment of
  inventions and the day to declare earlier ones, on-call duty) and what the signing needs.
- Mail drafts for an application, a follow-up, a thank-you or answered questionnaires, as plain text for a mail's body.
- Interview kits follow the interview's language and yours: an interview held in your own language has no translation
  note and no plain-English lines. Questions about pay, start date and the offer are answered from your own preferences.
  A new graduate, a person changing fields and a licensed professional get the questions their interviews ask. More kinds
  of rounds (skills test, aptitude or written test, presentation, group discussion, portfolio review, case interview,
  reference and health check) and how a round is held (video, phone, in person) shape the kit.
- The portfolio deck shows your own pictures (screens, designs, photos of the work) as an image or a gallery, and a funnel.
- Insights and the fit know the words of design, marketing, healthcare, finance and education as well as software.

### Changed

- The writing rules read as a hiring manager of the job's own field: the depth review, the summary, the items, the cover
  letter and the form answers no longer ask everyone for engineering detail.
- The default writing rules avoid the phrasing that reads as machine-written (em dashes, "not A but B", sentence-opening
  connectives, filler endings, Korean sentences opening with 저는). A finding the default rules alone make is a note to
  polish, never a stop.
- A cover letter may state a number its evidence holds; leaving numbers out is a style choice.
- Form answers aim at about half of the limit; an answer is made longer only below about a third of it, and one close to
  the limit is a note, not a fault.
- English editions print no photo, about-me, motivation or military service unless you turn them on in Settings, and
  Korean editions print a marked phrase in bold. An edition you set before keeps its form, and a photo turned off stays off.
- The documents' colour is mono unless you pick another, kept by the panel for every browser.
- The skills section is "Skills / 보유 역량" in every field; total experience counts employment only, with overlapping
  jobs once.

### Fixed

- A project done outside a job made its school or club an employer with no dates.
- The interview kit said English for a kit with no scenes yet whatever the posting's language.
- A posting with no headings Offerowl could read was reported as a profile with no evidence.
- A company name of two words ("Acme Labs") was not read as a company when an application was added.
- The English Insights page named the person by their Korean name.
- A deck item with no title printed four asterisks, and a figure's note could print twice.
- When a depth review ended, the keyboard fell off the Documents head's key, and off the review's sheet when it was open.

## [0.16.8] - 2026-12-09

A fix to typesetting: a resume with a photo no longer fails when it is built right after the panel starts or beside
another build.

### Fixed

- A resume with a photo could fail to typeset with "no such file" for the photo when it was built right after the panel
  started, or while another edition was being typeset. Its copy of the photo was made before it waited its turn, and the
  tidy-up at the start, or the other build's clean-up, took that copy away meanwhile. The copy is made again once it is the
  build's turn.

## [0.16.7] - 2026-12-03

On Windows a list read at the moment it was being written no longer comes back empty, and an interview that is written down
no longer asks for its result.

### Fixed

- On Windows a file being replaced, or looked at by a virus scanner, refuses to be read for a moment. The panel took that
  for a damaged file: your files, applications or facts showed as none for that moment, and a change saved right then could
  write its one record over the whole list (a copy of the list was kept beside it). The same moment could put the defaults
  over the settings. Such a read is waited for now, as a write already was, and so is a write of the interview kit's files.
- The copy kept of a damaged list is deleted with a source, a material or an application deleted for good: it could still
  name what was deleted.
- The Next line kept "Passed, write the result" for as long as an application stood in its interview stage, beside a step
  such as "waiting for the offer" and with how the interview went already on its round. It asks only while the last
  interview behind you has nothing written about it, and again when a later one passes with nothing written.

## [0.16.6] - 2026-12-01

Deleting for good, made whole: a source's words leave the kept fits with it, and a request for something that is not in
the Trash is said as such while a task runs.

### Changed

- The installer test's manual run takes a release from v0.16.4 on, the first one published here (it named v0.15.0).

### Fixed

- A source deleted for good left its words in a kept fit made while its facts were in the profile, until the fits were
  made again: the fits of an earlier profile go with it now, and a fit made while the profile changed is never kept.
- Deleting a job on the board or a source on the list answered "busy" while a task ran (a job just added starts its
  analysis at once); it says that only what was taken off can be deleted.

## [0.16.5] - 2026-12-01

Fixes across the panel, the interview kit, the server and the documents: a large workspace opens at once and stays quick
under many requests, a carried kit leaves the earlier company behind, every refusal is said in words, and the deck's
pages hold their columns and gaps.

### Security

- Outside a container, `offerowl panel --host` and `offerowl interview serve --host` refuse an address that is not this
  PC, with words: the panel never listens on the network by mistake.
- The local model's address must be an `http://` or `https://` address; anything else is refused with `llm_url`.

### Added

- `POST /api/v1/paths`: the check of a run's paths before it starts takes as many paths as the run does (the query of
  `GET /api/v1/paths` stopped near 64 KB).
- The motion setting (`settings.motion`: `auto`, `on` or `off`) is kept by the server like the theme and the language,
  and every browser follows it once it is picked.
- The Documents head on a window up to 1,100 px wide: Options holds the switches and the keys used now and then, so the
  head is one height on every tab and the document starts on the first screen.

### Changed

- A large workspace: each application's fit is kept on disk under its posting's and its profile's hashes and made in the
  background only while no request waits. The first answer after a start comes at once (8.3 s to 0.2 s with 178
  applications), the page says "Opening your workspace…" after a second, and the board, the Library and Insights share
  one answer among many requests (60 at once: 45 to 93 s before, 0.3 to 1.1 s now).
- An upload's refusal has the shape of every other refusal (`{"error": "bad_request", "what": ...}`), and an upload that
  made an undo step names it in `step`.
- Every write reaches the disk before its rename, and one writer writes text or bytes whole wherever the panel writes.
- A file brought in as an application's own never replaces the one before: it is kept as a new version
  (`resume_ko~2.pdf`) in one undo step, and a full disk keeps the earlier file.
- The MCP tools that can replace or remove something are marked destructive.
- Removing the example person also sets aside the PDFs typeset from it, in the same undo step; Undo brings them back.
- Make, Profile, Documents and the Library say each state once: no how-to sentences, no counts said twice, no inspector
  or backup key with nothing to act on. The documents sent with an application say their language and the day they
  went; the hash is on hover.
- Profile: the add form opens on the kind in view, its preview waits for words, and the Trash names a photo as the resume
  photo.
- The deck: the career slide's two columns start at one top, a card that only repeats a figure's panel titles is left
  out and the figure takes the width, a chapter with one or two projects is packed like one with three, the contents sit
  a little above the middle, and the notes on how to read a chart are gone.
- The resume: a short table keeps with the line after it, the table form prints the work in detail right after the
  career table, and competencies printed with their figure leave out the projects the figure already names.
- The interview kit: a carried kit keeps nothing of the earlier company (its names in every spelling, its section, the
  scenes that point into it, its phrasings and its tab), and words a company's name shares with everyday text
  ("Solutions", "Cloud", "Labs") no longer count as the company.

### Fixed

- A posting of 1.9 million characters was stored whole and read at every poll (64 reads took the server from 68 MB to
  947 MB); it is cut at 200,000 characters when it is added, as when it is replaced.
- A link Python cannot take apart (`http://a..b/x`, a port over 65535) answered with Python's own error text; it is a bad
  link now.
- The setup guide's step kept a value of any type and said "welcome" for good; it keeps the guide's own steps or none
  and refuses the rest. A portfolio size outside 0 to 1,000 MB is refused too.
- A restore stopped between its two renames left an empty workspace; the next start finishes it.
- The kit's search: a question nothing matches left the board blank, the English-only cautions read at 2.6:1 (5.6:1 or
  more now), and Korean typed on a key did not reach the search box.
- `/kit` and `/kit/` opened in a browser go to the panel.
- Adding scenes: a file of more than 1,000 scenes or a scene over 50,000 characters is refused at once (2,000 scenes held
  the upload 17 s), and each reason has its own words.
- The talk's minutes go as typed (0 went as 30), in whole minutes.
- Undoing a carry asked for a kit that was gone.
- A busy key keeps its width, so the keys after it never move.
- A long company name with no space no longer scrolls the page sideways (201 px on a phone).
- On a phone: the guide's Back and Next stay where they are between steps, an opened fact shows its words before its
  keys, and the timeline puts one step on each row.
- A file whose bytes are not the kind its name says is refused as such ("could not be read as a PDF file").
- An application with no company says "No company name" wherever the company shows.
- A failed build is said in words for its known causes, and the blind edition's switch says why it went back.
- The resume: a timeline label keeps its second line, the name band keeps its room without a headline, and the English
  career table fits its roles on one line.
- The applications head's Trash key stands as tall as the keys beside it.

## [0.16.4] - 2026-12-01

The product of 0.16.3 on a new repository history: this is the first release tagged here, and the earlier releases keep
their notes below without a tag. A clone made before 0.16.4 needs a fresh clone.

## [0.16.3] - 2026-12-01

The first run, fixed: a setup guide every browser agrees on, empty pages that say what is missing with the key that does
it, the example person marked as the example, and every word of the portfolio at a readable contrast.

### Added

- Two reads that tell a first try whether it can run before it is sent: `GET /api/v1/paths` for a typed path and
  `GET /api/v1/posting` for a posting's link, each answered 200 with its verdict, so the page says why in words and sends
  nothing that would be refused.
- The agent's card on "Find it automatically" with no agent on this PC carries `installs`: each agent's own install page.

### Changed

- The setup guide follows the workspace's own first-run record, in every browser: it opens by itself until it is closed
  (Done, its close key, Esc or a click beside it), closing it is kept on the server, and a reload in the middle brings it back
  at its step. A workspace that already holds files, facts, applications or editions counts as past its first run.
- The theme and the language picked in the guide, the menu or the inspector are the person's settings, kept by the server,
  and every browser follows them; until one is picked, each browser keeps its own.
- A page with nothing in it yet is one state with the key that does it: Insights with nothing to count (its parts come with
  their data), a Library that never held a file (no filters and no table head), a Documents tab with no document (its head
  offers only the keys that apply and keeps its height).
- While every kept fact is the example person's, Make and Profile say so in one line, with "Remove the example" (the
  example file's own removal, with Undo).
- The notes after a build have their own room above the page, so the page no longer moves when they come.
- A posting that cannot be used (empty, too short, a link that cannot be fetched) is said in one place, the note under the
  box.
- Make's four counts wait until one of them is not zero, so the drop zone, the first step, comes first (on a phone it
  stood under the fold).
- The deck's checks measure every word for contrast, not only the figures': cards, labels and the footer, against what lies
  under them on the page.

### Fixed

- Starting over in a browser that had seen the old workspace opened it on the remembered view with no guide, naming an
  application that was gone; a remembered view or application the workspace does not have is dropped.
- The guide's "seen" mark was set when it opened: a reload in the middle lost the step, and a browser that refuses storage
  never showed the guide. A page left open while the workspace starts over meets the guide at its next poll.
- A band stayed after its cause was gone (a missing name, after trying the example); Make PDFs waits, with its reason beside
  it, while there is nothing to typeset.
- The example person's first PDFs came with notes (lines left with one word): its words are set so both editions come out
  with none.
- A note on a phone covered the page's title for 8 seconds or more: it closes at a tap, and one with no Undo leaves after 3
  to 6 seconds.
- A first action that could not run (a posting's documents with no facts, a typed path, a link that cannot be fetched) sent
  a request that was refused and logged a console error.
- The guide's ticks: a step shows one only when it needs nothing more; Look keeps its number.
- The agent's state reads in one word everywhere (its card, its key and the list). On "Find it automatically" with no agent
  on this PC it says Not found and offers each agent's own install page side by side, so no one company's agent stands for
  every agent; the ask sheet names the agents together, or none.
- Tab and Shift+Tab stay in the guide while it is open.
- Colour that meant nothing on Make: its step numbers are one quiet grey, and the facts bar keeps its step's own hue.
- The version on a phone and Insights' axis labels read at 11 px (they were 10 and 10.5).
- The inspector's Korean labels keep their word spaces ("내가 고침").
- The resume's faint text reads at the WCAG 4.5:1 contrast on white: the footer's name and page numbers (9A9A9A to
  717171), the crimson set's English section labels (8B8B94 to 71717A) and the default label tone (8A94A3 to 64707F).
- The portfolio's faint text reads at 4.5:1 too: the footer's name and page number (9A9A9A to 6B7280), the small labels
  (8A939F to 646C78), the English label beside a section title (8A94A3 to 64707F) and the footer on a dark panel (white at
  0.5 to 0.72); a chapter's large number reads at 3:1 on its panel in every colour set and look.
- An edition that leaves out the about-me also leaves out the motivation that belongs to it.
- The line checks no longer take a paragraph for another one that starts and ends with the same three words: a card's
  paragraph was measured on a later line with the same ends, so its own one-word last line went unsaid.
- A connection answered busy waits for the rest of its request before it closes: closed at once, a request still coming
  reset it, and on Windows the reset threw away the 503 the client had not read yet.

## [0.16.2] - 2026-11-26

Fixes across the panel: notes that stay clear of the bar, sturdier requests and files handed out under one naming rule,
an interview kit whose long actions say they are working, and a lighter, steadier server under many tabs.

### Security

- A request whose body stops coming is answered 408 after 10 seconds (it was a 500); a Content-Length that is not a number
  is refused with `length`.
- A text field refuses a value that is not a string, with the field's name (a posting of 10^30 made an application, a
  reminder `["r"]` was kept as the words `['r']`); a fact's edit takes its `fields` as an object of strings; NaN and
  Infinity in a body are refused; a write that names none of its route's fields is refused instead of answered `ok`.
- "Busy" is answered at once to every waiting connection (each waited a second on the accept loop, so the twelfth waited
  nine seconds).
- HEAD on a file route answers its headers without making the file (HEAD on the backup built the whole archive).
- A `settings.json` holding a list, a string or `null` no longer stops the panel at its start; a damaged one is kept beside
  it as `settings.json.bad` before a change replaces it.

### Added

- An edition prints or leaves out the resume's about-me and the time at each company, per language: two switches in the
  Documents head beside the blind edition's, and `POST /api/v1/jobs/form` (kept in the edition's `form.json`); the canvas
  follows at once and the PDFs made before count as stale.
- Backup and restore check the free space before writing and say so (`disk_full`); the backup keys ask first with
  `?check=1`, so a full disk shows words instead of a download that never comes.
- The round form sends the round it started from (`was`): a save over a round another window changed is refused with
  `round_changed` and the form is drawn again from the round as it is.
- Scene files picked together are one undo step (`join=<step>`), with Undo on the note; a scene file that is not .md or
  .txt is refused with `scenes_kind`.
- A fact's title holds up to 200 characters and its words up to 20,000; longer is refused (`fact_title_long`,
  `fact_statement_long`) instead of cut, and a long title folds in the list as long words do.
- An email in the details that is not an address is refused (`email`) and waits in the form, marked, until it is one.

### Changed

- A note sits in the bar's free room, or along the bar's foot when it is long and always on a phone: never over the views,
  the agent's chip or the keys. While the band says the server is down, a failed write adds no second note.
- Insights stacks its tiles in columns (no hole under the short ones), and the interview-prep rows show the company and
  the role whole.
- The Documents head keeps its subtitle (up to two lines) and gives its keys their own row: no sideways scroll in English.
- A board card keeps its day whole at every width; under 1000 px the stages keep their day under the word.
- The applications list is one Tab stop (the arrow keys move, Enter opens), and applications added the same day are listed
  newest first.
- A submitted application's card lists each document that went out, with its language, its day and a key that opens it.
- The interview kit: a long action's key is busy from the click and takes no second one (three clicks made three maps and
  three undo steps); a question no script is close to shows its best three cards and one row for the rest; the writer's
  notes that name the writer's own records are left out of the cards; the question counts and KO/EN are chips; a short placeholder on a
  narrow window; sliding rows of chips snap; the map counts the scenes you added and names the ones it renumbered.
- The kit's empty pages (no talk yet, no script to print) and the busy page are the panel's own designed pages, in one
  language, light or dark.
- Files handed out are named with underscores and the day: the calendar file, the backup and a Library export (a made or
  sent document under the Documents export's name, no name starting with "-", a twin `_2`). The calendar file folds its
  lines at 75 octets.
- A poll within a second of the last state reuses it while nothing changed (five tabs: a median of 79 ms became 2 ms), and
  the kit caches keep the four kits used last.
- An HTML material's preview fits its page in the panel's font; a Markdown list is spaced as the paragraphs around it.

### Fixed

- A section an edition leaves out on purpose is not reported missing by the typesetting's checks; the kit bar's language
  chips stand as tall as the keys beside them.
- A fact's edit with `fields` that were not an object, and four requests with ids or names of the wrong type (question ids,
  the autopilot's ids and paths, `/open`'s `what`, a carry's `names`), answered 500.
- A refused day's note vanished at the first redraw; pasting questions that were all there said "0 added" in the done tone.
- The details form's first row moved when the email's note showed, and Esc did not close it.
- The Library's empty line had no padding, the Remove key of My files stood 10 px out, and on a phone three of the
  Library's tabs were off the screen.
- On a phone a table in an answer was cut at the ask sheet's edge.
- A posting whose first line is a company's name alone kept that name as the role.
- The overview figure went blank for a moment after a sentence's edit.
- A job added and undone at once left an empty folder, and the next job of its name became "-2".
- An undone carry or scenes add left the kit folders it made; adding scenes made an English kit's map again in Korean;
  carrying into an empty application said a script was there already.
- Renaming a job also moves the kit's output paths kept in its undo steps.
- A round's notes have their label again, the inspector no longer names a sentence's state twice, and the cue page no
  longer says "카드" twice.

## [0.16.1] - 2026-11-26

Fixes over every view: what a page says in its toasts and notes, forms that say what is wrong under the field, a
submitted application kept as it went, the interview kit's own windows and links, sturdier uploads and settings, a
studio backdrop for a cut-out photo and a switch that leaves the time at each company off an edition.

### Security

- An upload's file name loses its control characters before it is kept or shown (a NUL stayed in a material's name).
- A job's material named .pdf, .pptx, .docx, .png or .jpg must start as that kind; random bytes under such a name are
  refused.
- `POST /api/v1/materials/read` refuses ids that are not a list of strings with 400 (a number was a 500), and a setting of
  the wrong type is refused with its name (a string sent as a number or a list, a switch sent as a string).
- A request's head has 10 seconds to arrive (connections that never finish their headers made every request busy); a busy
  answer to a page is a small page that reloads itself, the API keeps its JSON; an upload over its limit gets its 413
  instead of a dropped connection. A body that is no JSON, of the wrong shape or length says which.

### Added

- A cut-out photo (a PNG with a see-through ground) is set on a studio backdrop in the edition's colour pack: the name
  band's colour lit from behind the head. The copy is made again when the photo changes and the canvas shows the same
  picture (`GET /api/v1/photo?theme=`).
- An own edition's `form.json` takes `"tenure": false`: the resume prints no time at each company and no total, the bands'
  dates in their quiet grey, the department and role columns keeping their widths; the canvas draws it the same way.
- The calendar file of an application's Progress tab holds that application's reminders and its interview rounds from
  today on; without a job, every application's.
- Questions pasted without a limit say in the toast that they took the usual one.
- The question map can be made again from its keys; adding written scenes and making the map are undo steps of their own,
  and taking a kit from another application is one undo step with its map.

### Changed

- A submitted, locked application's questions and answers are read only, in the panel and in the API, as its documents
  are.
- Fit reads a posting without the part a form's questions take: a short heading over them and a numbered line with its own
  limit are never rated as requirements.
- A form's short questions ("1. 지원 동기 (500자)") are read: a numbered line or one with its own limit is a question
  however short.
- A first line that starts with a company's name names the company when an application is added from a posting.
- Forms say what is wrong under the field in the panel's words (the fit's re-paste, the round form, reminders, a posting
  too short to read), never in the browser's bubble.
- The due band shows one row per reminder with its key at the row's end; a board card's day is this year's month and day.
- An upload's toast is one sentence of what happened, then each refused file in a sentence of its own; the same file under
  the same name is said and not listed twice, and a list name's number counts the listed copies only.
- A window opened on one application's scripts (`/?job=<id>&show=scripts`) keeps that application while the panel's other
  windows keep theirs; an old kit link's part (#practice, #deck, #map, #talk) and question (`?q=`) open there.
- A kit page that is not there is a page of the panel's own, in the person's language, with the key back to the Interview
  tab; a kit with no script offers no print keys; the printable cue page's tab names the company.
- The writer's own references (a script's sources, an id in brackets, a bracketed note on the ledger) leave every card and
  the printed cue page.
- Make, the profile, the Library and the bar's sheets: a posting with no agent ready is refused before anything is made, a
  failed step says its reason, Esc closes the fact forms, the profile's tabs slide on a phone, the details mark an email
  that is no address, keys are flat paper with a rim in both themes.
- A phone's Documents head is one row of short keys; an unwritten cover letter is one card with its key; the sent copies
  are named by the document and the day they went.
- Practice says how many questions each kind holds; the question map's columns open their other questions in place and
  are as tall as their questions.
- The search board turns by an "n / N" pager like the other pagers, an answer longer than a screen scrolls in its card, a
  query no script matches says so instead of a full board, and the English beside a script is a column with a hairline.
- The question map leaves out the cover, the person's own employers and labels that only start a line.
- A style pack written over one of the same name asks first and is an undo step; the "next step" box refuses to write over
  words another window changed and shows them.
- Changing the portfolio's size limit shrinks the Desktop copy as a task; the request answers at once.
- The backup is made in the data folder and zipped outside the workspace's lock; leftovers of a killed backup or restore are
  swept at start; Insights and the Library say when their numbers could not be read and read again when the server is back.
- A failed run lists its steps without repeating their keys; the Documents head keeps one height across tabs; the board
  opens on the open application's column after the window narrows.

### Fixed

- After a note's Undo the keyboard goes on from the work area; Undo while the server is down says nothing was undone.
- `/api/v1/history/undo` refuses steps outside 1 to 50 (it undid the newest change for 0 or none).
- An English word missing from the evidence is shown as the text spells it.
- A talk brief whose topics were all emptied is refused instead of kept with no topic.
- The deck of the interview kit is cached per kit (a repeat open took 2.5 seconds); a file-ordered deck folds a part of one
  or two scripts into the part before it; the Trash lists a second restore made in the same second.
- The read-only preview of a material has no resize grip; a Korean unit sits on its number in the answers' count.

## [0.16.0] - 2026-11-24

The API's code in seven services that each own their files and their endpoints, behind one gateway: still one process,
one folder of plain files and no database, with boundaries a test keeps. Every endpoint answers as before.

### Changed

- `apps/api` is seven service packages under `apps/api/services`: profile (facts, evidence, the photo, the person's
  sources and writing rules), applications (the board, postings, fit, the form's answers, a job's materials), documents
  (the canvas, drafts, editions, the depth review, builds, the export), interview (the kit's board, the kit servers, the
  talk), agent (the agent card, the command bar, the autopilot, the stand-in), library (the Library, the Trash, the backup)
  and insights. Each says in its package what it does, the files it owns and the functions it offers the others, and holds
  its own table of endpoints and its own part of the long tasks.
- The gateway (`apps/api/routes.py`) gathers the services' tables and does no work of its own; `apps/api/app.py` builds the
  shared pieces and the services and keeps only the settings, the job a request names and the state; `apps/api/tasks.py`
  is the runner the services' task parts make up. The storage (paths, atomic writes, the writer lock, undo) is
  `apps/api/core`.
- A service reads another's data only through that service: the Library, the Trash and the backup ask each file's owner,
  the documents ask for a posting's plan and a kit's presence, the autopilot for an edition's build and a job's questions.
- `tests/app/test_architecture.py` fails when a service imports another's inner module or the hubs, when the core imports a
  service, when a service builds a path under another's folder, when a package does not say what it owns and offers, or
  when two routes match one path. [ARCHITECTURE.md](docs/ARCHITECTURE.md#the-services) has the services, their files and
  their offers, and what could run as its own process later.

### Fixed

- A deck or a Word file whose preview was stopped mid-way (the PC shut down, the panel was killed) left its copy in the
  render engine's folder for good: the next preview removes the copies older than any conversion's time limit.

## [0.15.1] - 2026-11-24

Fixes over every view: nothing the person keeps is replaced or lost without a word and an Undo, Korean postings are read
in the interview tab, kits carry cleanly, and the panel keeps the interview's address.

### Fixed

- A backup of a workspace over 500 MB could not be restored: the panel took 500 MB at most. A backup is built in a
  temporary file and sent in pieces (it was built in memory), PDFs and pictures are stored as they are, and a restore takes
  up to 4 GB.
- Two windows on one application's questions: the window with the older list removed the other's new question and its
  answer. The page sends the list it saw, and a list changed meanwhile is refused with words; removing, pasting and
  answering are each an undo step.
- Locking a submitted application again (a double click, a second window) made another frozen copy each time.
- A state file cut short read as empty, and the next write put a list of one over the real one: a file that does not parse
  is copied aside (`<name>.broken-<size>-<crc>`) and logged before anything writes over it. The finished runs' list is
  written whole or not at all.
- A job id over 255 bytes, JSON nested a hundred thousand deep, details that are not an object, and an edition's languages
  that are not a list answered 500: they are refused with a 400, and the kit's address answers 404.
- Five tabs polling built five states, and with many applications two tabs took several times one tab's time: polls share one state
  for a second and wait for the one being made, and any write makes the next one anew.
- A write over 2 MB reset the connection and the page advised to try again: it is answered 413 with words, and a file over
  its upload limit is said in the page before it is sent. A body that stops coming frees its thread after 10 s.
- A program, or a file that is not the kind its name says (a PDF that is no PDF), was kept as a source; a zip member packed
  beyond any document unpacked to 200 MB.
- Exporting the same files again wrote another numbered copy on the Desktop each time: the copy already there is named.
- A job's material uploaded under the id it had before a rename was refused.
- Other methods and broken request lines got the server's own HTML pages: every error is JSON with its code.
- A new job id was cut in the middle of a word at 32 letters.
- "Try an example" replaced a profile of the person's own kept facts with the made-up person's. It is offered only before a
  fact is kept, and the server refuses it after (`example_over_own`).
- Changing the photo deleted the one before. It goes to the Trash, and the change's note has an Undo that puts it back.
- Undoing "files added" brought the facts back and left the files listed: the step owns the files it read, and the
  Library counts each file's facts as it holds them now.
- A fact with no words was refused with a posting's message, and an edit could save a blank fact: both are refused, in the
  page and on the server, with their own words. A title with no spaces made the page 2,600 px wider.
- With the agent off, a run from pasted paths said it had started and stopped a moment later for another reason: it is
  refused at once, saying nothing readable is there or that those files need the agent. The command bar's send key waits for
  an agent that can act, and the server refuses before anything is kept.
- A board card's next-step box closed after a pause in typing and lost what came next, and Esc saved the words: the box stays
  through a redraw, and Esc puts the words back.
- Removing an application with Enter put the keyboard on the next application's remove key: it lands on the note's Undo.
- Removing an application question took its answer with no undo step and no word: it is one undo step with an Undo on its
  note, as is a question's limit.
- A half typed reminder followed to the next application, an ended application offered reminders that never come due, and
  an empty reminder went to the server.
- "See what was sent" opened the edition in the panel's language rather than the one sent.
- An answer's problem read "Latin word not in the evidence" in the Korean panel.
- A Korean posting written with bare headings ("주요 업무", "자격 요건") gave the question map, the deck and practice no posting
  line, and a Korean line with a capitalised acronym was taken for a heading.
- Practice asked an opening scene's talk about the interview's format as a question.
- Carrying a kit twice doubled it: a kit already carried is refused, the key waits while a carry runs, and one undo step takes a
  carry back. The earlier company's research file came along; a scene whose note only named that company stayed behind (the
  note goes, the answer comes); a scene the kit holds under the same title came again; a carried tab name replaced the kit's
  own. The note says how many scenes came, stayed there and were there already.
- With motion off, arrows pointed back.
- The deck in the panel and the cue cards drew a gloss said aloud ("PoC(Proof of Concept, 개념 검증)") as a stage note.
- Notes citing the writer's own files ("(qa.md D3)") showed in scripts, and a note they alone filled left an empty label.
- The English panel's contents read "Resume: 이력: …".
- A question that matched no word of any script, with the similarity model on, showed a best card without the line that
  says no script is close.
- A talk of 999 minutes was kept.
- The kit's address was dropped on landing, so a reload opened the application's first tab. The address of an application
  that is gone opened another one without a word, and a kit page that is not there was a bare "not found".
- The open script card carried over to another application.

### Changed

- Icons a size up and small keys a little taller: a key's icon is 17 px, a small key's, a tab's and a choice's 16 px, an
  icon-only key's 18 px, beside 13 px words (most were 14 to 15 px, some 12); small keys are 30 px tall (44 px on a phone).
- The AI agent's card: its account on the card's own surface (no box inside the card), its figures in the page's words
  ("14.2초"), and the day's requests as a chart with its caption, the longest request named, a legend (waiting for the
  first token, then writing, in two tones of one ink instead of violet) and each bar's figures on its hover; its last error
  in words with its sign. The command bar's sheet reads as a conversation (the agent's mark beside each answer) over one
  composer box that holds its key, its head on two lines on a phone. The floating key keeps its pill and words, with its
  keyboard key (Ctrl K, ⌘K on a Mac) small beside them.
- The interview's board of answers: every card as tall as its words, and "2 / 5" between two keys says the board goes on
  sideways. On a phone the tab's parts take one row by their short names and the application's head two lines, so the search
  starts 120 px higher. The deck's tab row fades where more tabs are from the start.
- Make: a next step whose day has passed says so; "the rest" of the fact kinds is one split in Make, Profile and Insights
  (the five largest named kinds, then the rest); a count and its edition share one line; the agent's sheet has its name and a
  close key; a stopped run's bar takes its lamp's colour and words; a fit of 0 shows.
- Applications: a card moved to its result asks how it ended; a stage key in Progress says so with an Undo; the company and the role can be written in Progress; the due band's names
  open their application and a reminder is marked done there; a card's foot stays on one line.
- The Library shows twenty rows a page and its groups slide on one row on a phone. Undo keys quote names one way and cut
  long ones. Removal keys show a red rim, quiet keys with words a faint one. Insights' tiles are as tall as what they hold.
- The setup guide is "시작 안내" in Korean, each step as tall as it is on a phone.

## [0.15.0] - 2026-11-24

A one-line install, job addresses in plain ASCII, interview kits carried from one application to the next, interviews held
in Korean from the scripts to practice, and a design pass over every view of the panel.

### Added

- **One-line install.** Each release carries an installer for its own version: `offerowl-X.Y.Z-windows-installer.ps1`
  (`irm … | iex`), `offerowl-X.Y.Z-macos-installer.sh` and `offerowl-X.Y.Z-linux-installer.sh` (`curl -fsSL … | sh`). Each
  puts the app in place for this user (Windows: `%LOCALAPPDATA%\Programs\Offerowl` with a Start menu entry; macOS:
  `/Applications`, else `~/Applications`; Linux: `~/.local/bin/offerowl`, apart from the data folder) and opens it;
  `OFFEROWL_INSTALL_ONLY=1` installs without opening. The README's Quick start is now one line per system, and Docker, the
  chart and the source are in [INSTALL.md](docs/INSTALL.md).
- **Carrying a kit.** A new application's interview starts from everything prepared for another: the Interview tab's
  **Bring its scripts**, `POST /api/v1/interview/carry` or `offerowl interview carry` copies that kit's scenes, deep dives,
  terms, notes and other phrasings ([INTERVIEW.md](docs/INTERVIEW.md#carrying-a-kit)). Scenes that name the earlier
  company stay behind, nothing of the new kit is replaced (a taken id moves to the hundreds of its letter, a list of
  labelled bullets gets ids of its own), and kit.json records where the files came from. A Korean stage note stays with the
  spoken Korean when a scene is turned round.
- **Interviews held in Korean.** A scene spoken in Korean, with the English under each line, reads that way everywhere: the
  search page and the panel's Interview tab put the Korean script on top and head the note under it 영어 (English), the KO and
  EN switch shows one or the other, and the deck heads it the same. The checks read such a scene's English and Korean sides
  the other way round. A carried kit turns English scenes round for a Korean posting. Practice asks, follows up and transcribes
  in the interview's language (kit.json `speak`, else the language most scenes are spoken in).
- `POST /api/v1/jobs/rename {job, id}` gives a job another id.

### Changed

- **A job's id is ASCII**, since it names the job in every address (`/?job=`, `/kit/<job>/`): the Latin name written beside a
  Korean company name (`감마시스(gammasys)` is `gammasys`), else the name romanized, without a legal form such as 주식회사. A
  workspace from before has its Hangul ids renamed once when the panel starts: the folder, its interview kit's output, the job
  in view and the undo steps follow, and the old id keeps working as an alias (an old `/kit/` address is redirected).
- **The panel's look, redone.** The main key of a view is ink, black by day and white at night (the owl's
  navy is gone), and every key is flat with a rim you can see; under the pointer keys deepen, the main key rises a pixel and a
  mark that points leans the way it points (off with the menu's motion switch). The ask button is a pill of frosted glass:
  under the pointer it rises, a band of light crosses it once and its mark turns. The rainbow rims are gone from the drop
  zones and the ask box. The desk is neutral with a fine grid of dots under frosted panes; what holds words to read stays
  opaque, and a bar over words is thick enough that nothing behind it crosses its own words. Sticky notes are flat paper with
  their folded corner, canary yellow while the interview is on and plain paper otherwise, as tall as what they say. "More"
  under a list is a key on a hairline that goes where the rest is, and pages turn with one key back, the page with the
  panel's own list of every page, and one key on. Scripts read one sentence a line, and a Korean answer's conclusion comes
  first in bold; the phrase to land is lit in the dark too.
- **Every view, tidied.** Things stand as tall as what they hold: the board's columns, Make's three steps, a board
  card (its "add a next step" is a key in its foot, never an empty row) and Make's notes (a next step takes two lines at most,
  and a row's bars meet at its foot). The list of applications puts the open ones first, the newest on top, the ended
  ones under their line, with one size of initials. The stage rail of an application's progress is one rimmed control. The
  settings sheet has its name and a close key, its choices filled when picked. The interview kit's section letters share one
  ink, its section chips wrap on a wide window, and the printable deck and cue cards are ink, never navy, with flat keys.
  A page of a list opens at its top; a list's dropdown stays open while the page draws again; seven themes sit four and three.
- **Scripts, read better.** A gloss said aloud, "PoC(Proof of Concept, 개념 검증)", is part of the line, never a grey stage
  note; a Korean scene's English note reads a sentence a line with its conclusion in bold; a title that is the question leads
  the search ("자기소개" finds 자기소개 first). Practice asks for an answer in the interview's language, and shows the line a
  question was phrased from only when the agent phrased it.
- **Carrying a kit leaves more of the earlier company behind**: a section whose heading names it, and a scene that rests on
  that company's research (its notes cite company.md), stay; the carried sections' tab names come along. The panel's key
  waits for an application to be picked.
- **The kit's own address leads to the panel.** Opening `/kit/<job>/` in a browser (a bookmark, an older link) shows the job's
  scripts in the panel's Interview tab, inside its menus; its printable pages, practice and API stay where they were.

### Fixed

- A refresh of an interview kit (the panel's question map) wrote over the kit's own names file and the English name written for
  its company: the names written by hand or carried now stay, with the resume's spellings added under them.
- `/?job=<id>&show=scripts` on a phone stayed on the list of applications: it opens that application's Interview tab.
- The particle check read the bracket of a Korean stage note as a word: "(잠깐 쉬고) 이 결과가" is no spaced particle.
- Renaming a job leaves no old id in its question map or in the autopilot's list of finished runs.
- Keeping or dropping a fact answered after seconds with a few dozen applications: the lists show each application's last fit at once
  while a thread makes the new ones (an ended application's when it is opened).
- A stage's day was rewritten to today when an application moved back and forth: the day it first reached a stage stays.
- A board card's next-step box, still typed in when the page drew itself again (a poll, a change of look), stopped that
  drawing half way with an error: its blur asked for a draw inside the draw. A draw asked for during another now follows it.
- A posting's company paragraph under a heading with a note ("회사 (헤드헌터 소개와 기사)") was counted as unmet preferred
  lines; such a heading, and "회사", "기업 소개", "회사 정보", now start a section that is not rated.
- With the agent off, files that need it to be read are no longer sent to a run that stops at once: the panel says so, with
  the key that turns the agent on. The talk's key waits for the agent the same way, and its example day is never past.
- A file's count of facts on Make is the count it holds now (one more than the profile's before); a submitted application's
  documents are named, never its working files; an empty "add a posting" is said instead of refused; a board move by its key
  says so like a drag; the bar's undo puts back a photo just removed; an address of an application that is gone opens the
  panel.

## [0.14.6] - 2026-11-20

The line check finds a highlight that breaks inside a resume card, which it could pass before.

### Fixed

- A resume's selected-project cards stand side by side, and a PDF's text reads them row by row, so a highlight that wrapped
  onto a card's second line was not in one piece of the reading order. The line check then measured the same words wherever
  they stood on one line further down (the item the card sums up) and passed a highlight broken over two lines. A highlight is
  now also read down its own column, as a card's paragraph already was, and the place that comes first in the document is
  the one measured ([WRITING.md](docs/WRITING.md#printed-words)). A highlight on one line, in a card or not, measures as
  before.

## [0.14.5] - 2026-11-20

The resume's small headings and about-me stage rails can take a colour set's own tone, so crimson's headings read as one system.

### Changed

- The resume's small headings (a sub-heading over a table or a group, a quote box's heading, the header's field names) and the
  bar beside an about-me stage title and a quote box took the dark accent `acc`, which a set with a black dark accent prints
  black while its section titles carry a bar in the small accent. A colour set may now name `subHead` and `stageRail`
  ([DOCUMENTS.md](docs/DOCUMENTS.md#resume-parts-srcresume_formjs)); crimson names its accent for both, with the card labels
  and department lines of 0.14.4: section and stage titles in black beside a crimson bar, small headings and labels in
  crimson, tables and body in black. The page check that finds the about-me bands reads the same rail colour. A set that names
  neither, the built-in navy and the five other sets among them, prints as before, byte for byte.

## [0.14.4] - 2026-11-20

The resume's card labels and department line can take a colour set's own tone, and crimson's no longer print black.

### Changed

- The career-description resume printed the selected-project cards' row labels (problem, what was done, result) and the
  department and title line under each company band in the colour set's dark accent `acc`, which a set with a black dark
  accent prints black, beside overview cards whose labels take the small accent `acc2`. A colour set may now name its own
  tone for them, `cardLabel` and `subLine` ([DOCUMENTS.md](docs/DOCUMENTS.md#resume-parts-srcresume_formjs)); crimson names
  its accent for both. A set that names neither, the built-in navy and the five other sets among them, prints as before,
  byte for byte.

## [0.14.3] - 2026-11-20

The form answers' text file on the Desktop is named as the other files handed out are.

### Fixed

- Saving an application's form answers as one text file named it with spaces and no day (`홍길동 감마 지원서 문항.txt`),
  and a second file got ` (2)`: the one Desktop file left out when 0.13.2 named the exported PDFs, the kept portfolio and the
  talk. It now takes the same name rule: the words joined by underscores with no space, the day the answers were last written
  at the end (`홍길동_감마_지원서_문항_20261120.txt`), and `_2`, `_3` for a name a file has already
  ([APP.md](docs/APP.md#applications)).

## [0.14.2] - 2026-11-20

The deck cover's career path takes a colour set's ramp, the same steps as the overview's career bars.

### Changed

- The deck cover's career path drew its stations and its line from the accent's pale step to the dark colour, which in a set
  with a black dark colour ran from pale pink to black while the overview's career bars stood in the set's ramp. In a set that
  names a ramp (`ramp1`, `ramp2`, ...) the stations now take the steps the overview's career bars take, the darkest for the
  newest role and one lighter for each role before it, and the line toward a station that station's step
  ([DOCUMENTS.md](docs/DOCUMENTS.md#resume-and-deck-parts)). The deck counts a ramp as the figures do: steps in order up to the
  first missing one, three or more. Crimson's path now stays in its crimson steps. A set without a ramp, the built-in navy and
  the five other sets among them, draws as before, byte for byte.

## [0.14.1] - 2026-11-20

The built-in deck's dark panels and category tints take a colour set's own tones, and crimson's no longer read pink on black.

### Changed

- The classic deck's dark panels (the cover's name panel, a chapter's panel, the last slide) took the accent's pale steps for
  their large accent and their small words, which crimson's pale pinks turned into pink on black. A colour set may now name
  them: `deepMark` for a chapter's number, the last slide's rule and the rail's marker, `deepEyebrow` for PORTFOLIO, CHAPTER
  and END OF DOCUMENT, and `deepLabel` for the field labels and the English name lines, with the last slide's tagline then
  white, as the cover's is; and `a3`, `a4`, `t3` and `t4` for the figures' amber and teal fills and grounds
  ([DOCUMENTS.md](docs/DOCUMENTS.md#the-portfolio-deck)). Crimson names a crimson number and eyebrows with grey labels, and
  apricot and mint grounds that stand apart from its pale crimson (the figures' own pale amber was 2.2 from it in OKLab,
  apricot is 4.4), with amber and teal words still reading at 4.5:1. A set that names none of them, the built-in navy and
  the five other sets among them, draws as before, byte for byte.

## [0.14.0] - 2026-11-20

The figures, the logo tiles and the built-in deck can be drawn with square corners, and a black and crimson colour set joins
the six, its figures in its own tones.

### Added

- **Square corners.** The setting `corners`, a switch of the Style tab ("Square corners on the figures, logos and portfolio",
  off by default), draws the timeline's bars, the hierarchy figure's boxes, the logo tiles, a blind edition's bars and every
  box of the built-in deck with square corners, for a resume and a deck that match a portfolio made square; a dot stays round
  ([DOCUMENTS.md](docs/DOCUMENTS.md#figures-and-logo-tiles-srcoverview_figurespy)). A logo that is already a finished rounded
  tile gets its plate squared around the logo, which stays pixel for pixel, and a round emblem keeps its shape. The live
  pages follow at once, the PDFs the next time they are made. Each build gets it as `OFFEROWL_CORNERS=square`, which a
  command line sets by hand and `render/run.sh` hands to the container. Off, or `round`, every picture and every deck page is
  the same as before, byte for byte.
- **Crimson.** A seventh colour set, a black base with one crimson accent ("Black, crimson" on the Theme tab, `crimson` for
  a build and the agent's tools). It names the figures' tones itself (`deep`, `paper`, `n2`, `n3`, `b1` to `b5`, `hair`,
  `label`, `ink2`, optional keys any set may now carry in `src/themes.json`), so its resume and its deck, stylesheet and
  figures alike, hold nothing of the navy family ([DOCUMENTS.md](docs/DOCUMENTS.md#the-portfolio-deck)). It names a ramp
  of eight crimson steps too (`ramp1` to `ramp8`, optional for any set), and the resume's career bars and hierarchy plates
  are drawn in it, from rose for the oldest role to a deep wine for the newest, where a black base alone would have drawn
  them in greys.
- **Timeline gaps.** `summary.timeline.gaps` squeezes stretches inside the overview timeline behind the same double wave as
  the study-only lead-in (`[["2014.06", "2016.01"]]`), for a long run of one bar that would take the width the recent
  years need: every bar through a gap is cut by its wave, the years inside it are not labelled, a label never runs under a
  wave, and the plain years share what is left. The resume's timeline, the built-in deck's and the chapters' narrow ones
  read it; a profile without gaps draws the same pixels as before ([DOCUMENTS.md](docs/DOCUMENTS.md)).

### Changed

- The figures follow the colour set in every set but the built-in navy, which is the same as before, byte for byte. The
  resume's hierarchy figure takes the set's band for its boxes and the logo tiles its rule for their outline, where both
  stayed pale blue; the resume's faint English labels take the set's `label` when it names one. The deck's stylesheet and its
  figures share one palette, so the pale words on its dark panels and the defaults of its stylesheet take the set's tones too.

### Fixed

- The check of an edition's resume against its deck missed a project's period when the deck printed it with wide letter
  spacing, which a PDF reader returns digit by digit ("2 0 31 .1 2"). A slide whose figure printed a month of its own then
  had only that month to compare, and the resume's period was reported as missing from the slide; a slide that printed no
  other date was not compared at all. Such a period is now read as the date it is.

## [0.13.2] - 2026-11-19

The files Offerowl puts on the Desktop are named with no spaces and with the day they were made.

### Fixed

- The export, the portfolio kept on the Desktop and the talk's slides named their files with spaces ("홍길동 포트폴리오.pdf"),
  which upload forms and command lines take badly, and the name did not say when the document was made. The words are now
  joined by underscores and the day the build made the document comes last: 홍길동_포트폴리오_20261119.pdf,
  Gildong_Hong_Resume_20261119.pdf ([APP.md](docs/APP.md#documents-the-live-canvas)). A name a file already has takes _2,
  _3. The portfolio kept on the Desktop takes the day of each new build, and its copy of an earlier day goes.

## [0.13.1] - 2026-11-19

The resume and its deck name one thing with one word, the drafts say the whole scope of the work, the portfolio on the
Desktop can be kept under a size, and a PC without poppler reads the words of the PDFs it checks. 0.13.0 was not
released: the public tests of its commit stopped on the last of these, so its changes come out in this release.

### Added

- **One thing, one word.** A style pack's `parity` object takes `terms`: groups of patterns that name one thing, the word to
  use first. When the resume and its deck both name the thing with words of their own, the build finds `term_drift`, which
  names the resume's word, the deck's and the one to use ([DOCUMENTS.md](docs/DOCUMENTS.md#the-resume-and-its-deck)). The
  words are read from both PDFs, a line end inside a term reading as a space, and a portfolio you made as a PDF is read for
  them too. The panel refuses a pack whose `terms` are not groups of two or more patterns that compile.
- **A portfolio under a size.** The setting `deck_max_mb` keeps the portfolio on the Desktop under a size, for a site that
  takes 2 MB at most (`1.99`, a megabyte of 1,000,000 bytes). A deck over it goes as a smaller copy: first with no change a
  reader can see (its shapes' coordinates rounded, images of few colours as palettes of exactly those colours, its objects
  packed), then its text positions, then its images at fewer colours, 256 down to 128 at the fewest, never JPEG, each step
  only while the copy is still over the size ([APP.md](docs/APP.md#documents-the-live-canvas)). The next build replaces
  that copy as before, and the export names it. `offerowl shrink <in.pdf> <out.pdf> --max-mb 1.99` makes one PDF smaller
  the same way. It needs pikepdf, which the app image carries and the desktop app does not: there the deck goes at its
  own size.

### Changed

- The drafting prompts ask for what an application's review asked for ([WRITING.md](docs/WRITING.md#the-rubric)): the
  target card names the role first, then its scope in the posting's own words, as an aim and not a claim of past work; the
  strengths card shows the breadth of the record across its field and the depth of the person's own hands-on scope, not two
  narrow skills; the headline leads with what the target cares about most; a title says the whole scope (a system both run
  and improved, what was designed); a proof tile on the deck is a result, the scale of a system or an outside validation,
  never a bare constraint or a count of facilities or parts; a title, card or opening line that names a family, a suite or
  a set of parts gives each part a fact of its own; and a system's result leads a facility detail.
- The procedure's check step names the terms, and has the agent read the overview cards, the titles and the deck's tiles
  before it calls an edition done ([MCP.md](docs/MCP.md#the-procedure)).

### Fixed

- On a PC without poppler, where Offerowl reads PDFs with PDFium (the desktop app), the checks that read a PDF's words
  read none: the line checks said no words could be read from the resume, and the checks of the company bands and of
  the deck's terms had nothing to measure. The word boxes PDFium gives now read as poppler's do, and a hyphen that ends
  a line, which PDFium gives as U+FFFE, a character XML cannot hold, reads as the hyphen it is.

## [0.12.2] - 2026-11-19

An application's own edition can order its core competencies.

### Fixed

- An application's own edition (one brought in, or started from another edition's words) can send core competencies to the
  back or leave them out. Its layout choices per language (`form`) now carry `competencyWeak` and `competencyDrop`, which a job
  drafted from the profile takes from its posting analysis ([DOCUMENTS.md](docs/DOCUMENTS.md)). Before, an own edition printed
  its competencies only in the profile's order.

## [0.12.1] - 2026-11-17

A rule for the person's own part of the work.

### Changed

- A file that seems to give the person's own work to someone else (a commit's author, a contractor's file header, a
  meeting note) no longer makes a draft, or a rewrite the depth review offers, write their part smaller than their
  confirmed facts state it. The difference becomes a question for the person, and the agent's procedure says to ask it
  and keep the answer as a fact ([MCP.md](docs/MCP.md#the-procedure)).

## [0.12.0] - 2026-11-17

The desktop app starts the agent's tools, and Offerowl has no Python package any more: it runs as the app, a container,
a Helm chart, or from the source.

### Added

- The desktop app starts Offerowl's tools for an AI agent of your own: `claude mcp add offerowl -- <the app> mcp`, with no
  checkout ([MCP.md](docs/MCP.md)). Its own check (`--check`) starts them that way too, beside the way the panel's command
  bar does.

### Removed

- The Python package. A release carries no wheel or source archive, and `pyproject.toml` is gone. The one thing only the
  wheel gave without a checkout, the agent's tools on PATH, the app now gives. To run Offerowl from the source, clone the
  release's tag and start the launcher: `./offerowl panel --open` ([INSTALL.md](docs/INSTALL.md#4-from-the-source)). CI runs
  that on Windows, macOS and Linux with the oldest and the newest Python, where it ran `pip install .`. The version is
  written in `src/version.py`.

## [0.11.1] - 2026-11-17

The release files, named one way.

### Changed

- Every release file is named in lower case and says what it is, `offerowl-<version>-...`: the desktop app is
  `offerowl-<version>-<system>-<machine>` (`.exe` on Windows, `.zip` on macOS, and on Linux a `.tar.gz` that holds the
  program `offerowl` and keeps its execute bit through a browser's download), the Helm chart
  `offerowl-<version>-helm-chart.tgz`, and the checksums `offerowl-<version>-sha256sums.txt`. The Python wheel and source
  archive keep the names Python's tools read. [INSTALL.md](docs/INSTALL.md#1-the-desktop-app) says what each file is, and
  its download links name the version. Earlier releases keep their files as they were.

## [0.11.0] - 2026-11-17

The writing harness: the drafting step, a review of each item's depth, and the procedure an agent works in, held together so
a correction made once stays made.

### Added

- **The depth review.** Each project item an edition prints and each page of its last deck is read for what it leaves out:
  the scope, what made the work hard, the decision and the alternative set aside, why the result came about, the names the
  evidence holds, routine work dressed up, circumstances written as achievements, and what the copy that went out said that
  the edition lost. Each finding offers a sentence that cites the item's evidence and passes the draft's own checks, or a
  question for the person, whose answer is kept as a fact of that project for the next draft
  ([WRITING.md](docs/WRITING.md#the-depth-review)). It runs as a drafting run's last stage, from Documents (**Review each
  project's depth**, a sheet at the window's right edge), through the API, `offerowl depth` and the MCP tools. With no agent,
  circumstances and lost names are still found. No finding stops an export, and an answer never prints by itself. A review
  takes eight calls at most (`OFFEROWL_DEPTH_CALLS`; `draft write --depth-calls`), and `draft write` says them before it runs.
- **A verdict per item.** The agent quotes the words that state what made the work hard, the decision and its alternative,
  and why it worked; a part counts only when its words are found in the item, and a quote for what made it hard that only
  names the starting situation (a setting, the equipment, the material or a state, with no word of how it was hard) does not
  count. Three stated is strong (no findings but names
  and routine), one missing adequate, two or three thin. Thin items come first in the sheet, the API, `offerowl depth` and
  `depth_findings`, and the procedure makes their missing parts a gate: each fixed from the evidence or answered by the
  person before the edition goes out; the rest are suggestions.
- **The procedure.** A step-by-step way to make or strengthen an application, each step with its gate and its MCP tool, API
  route and command: the MCP tool `procedure` and a Claude Code skill folder (`apps/mcp/skills/offerowl-application/`)
  ([MCP.md](docs/MCP.md#the-procedure)).
- **Corrections kept as rules.** `POST /api/v1/style/rule` (MCP `remember_rule`) adds one row to the claims of the writing
  rules in use, `GET /api/v1/style` reads them; a draft now holds them too: a retired phrase is rewritten or dropped and a
  proposal written as done work goes back like a claim.
- MCP tools for the steps that had none: `checks`, `editions`, `start_edition`, `write_resume` and `lock_submitted`.
- A project item may name the ledger entries it rests on (`evidence: [ids]`), which the canvas counts as its evidence.

### Changed

- The drafting prompts ask the scope for what made the work hard, the decision for the alternative and the result for its
  mechanism, each only as the evidence states it, and keep circumstances out and the person's own forms (a title with two
  positions or a gloss) whole. On the fictional example the first round sent 14 texts to repair where it sent 20.
- An export and a lock keep the edition's profile beside its baseline pages, so a later review can say what an item lost.
- A typed fact may name a project (`project`): it becomes one more line of that project's evidence.

## [0.10.0] - 2026-11-17

Checks on what an edition says and on how its documents agree: phrases fixed once, the edition against your profile, what
the pages show, the Korean and the English editions, the resume and its deck, a blind edition and its ordinary twin, and the
pages that went out. And a new application can start from the words of another edition.

### Added

- **Start an application from another edition.** A new application can start from the sentences you keep up to date as a
  named edition, or from an earlier application's own edition, and then be rewritten for its posting. The facts, edits,
  locks, languages and layout choices are copied as they are now; the profile and its evidence are built again with your
  details as they are now, and the edition says where it came from. Documents has **Start from another edition** beside
  its head, and `offerowl edition list|start` and `POST /api/v1/jobs/own/copy` do the same
  ([DOCUMENTS.md](docs/DOCUMENTS.md#starting-from-another-edition)).
- **Phrases fixed once.** A style pack keeps the phrases you retired and the ones you settled on: a retired phrase never
  comes back, a general edition says one topic with one phrase, and work that ended as a proposal says so. A rule whose
  words are no longer in your profile is reported as stale ([WRITING.md](docs/WRITING.md#phrases-fixed-once)).
- **The edition against your profile.** Printed periods, names and list entries are checked against the profile, with the
  words every edition must hold, the core projects and, in a general edition, the items each company keeps (an application
  drops some for its posting on purpose). The shape is kept too: the section
  order, the figures, the about-me parts, the job titles' form and a skills table of stacks only
  ([WRITING.md](docs/WRITING.md#the-edition-against-the-profile)).
- **What the pages show.** An application's last page is filled, no middle page has a hole, the career summary sits on
  page 1, the company and about-me bands are centred and each company's lines follow its tenure
  ([WRITING.md](docs/WRITING.md#what-the-pages-show)).
- **The Korean and the English edition agree.** When an edition is made in both languages they are compared: counts,
  periods, filled fields, skills, patent numbers and list dates, and every Latin word of the Korean text appears in the
  English one (the style pack's aliases and glossary help). The language your words are written in is the source: its
  differences are notes, the other edition's are defects, and that edition is not exported until it agrees
  ([DOCUMENTS.md](docs/DOCUMENTS.md#the-korean-and-the-english-edition)).
- **The resume and its deck agree.** The deck's project slides carry the resume's project names and periods, its theme's
  colours and font, and the lists you name run newest first
  ([DOCUMENTS.md](docs/DOCUMENTS.md#the-resume-and-its-deck)).
- **A blind edition is checked against its ordinary twin.** A blind build also typesets the edition without bars: every word
  it leaves uncovered stays in place, on the same number of pages. A mask pattern no blind edition matches is noted, unless
  the table's new `mask_keep` names it ([DOCUMENTS.md](docs/DOCUMENTS.md#a-blind-edition-and-its-ordinary-twin)).
- **See what changed since the pages went out.** An export or a lock keeps the pages as small pictures, and every later
  build marks the pages that changed and draws them side by side. Documents shows **See what changed** and **Keep these
  pages as the baseline**; `offerowl baseline show|accept|compare` and `POST /api/v1/jobs/baseline` do the same
  ([DOCUMENTS.md](docs/DOCUMENTS.md#the-pages-that-went-out)).
- `offerowl build` runs the checks across documents too.

### Fixed

- Editing or locking an application's own words is one step of the workspace's undo history, so Undo no longer takes back
  the change before it. Bringing an edition in is one undo step too, and undoing it a second time no longer deletes the
  files brought in for the job. An edition's files are replaced with its printed profile last, so the panel never finds a
  job without one.

## [0.9.2] - 2026-11-13

Fixes to the first run, the Documents area, the rest of the panel, the server and the docs' pictures, and checks on the
words and lines a PDF prints.

### Added

- **The printed words are checked too.** Every build reads the PDF it made: a value a build left empty, marks left as typed
  and editing notes stop an export. A style pack's new `printed` object adds the house rules the person keeps (a comma
  after a Korean connective ending, "A가 아니라 B", 와/과 between Latin words, one word twice in a sentence, colloquial
  patterns) and the line checks: a highlight broken across two lines, its size, a name inside it, and a paragraph that
  ends on one word ([WRITING.md](docs/WRITING.md#printed-words)). Findings show in the panel in its own words, the notes to
  polish in a quieter band.
- A deck source's own `tools/check_deck.py`, `check_align.py`, `check_density.py` and `check_contrast.py` run on every
  build's deck, and what they find is the deck's issues.
- Page 1 of a resume links its email and web addresses (LibreOffice dropped links inside table cells).
- The English edition's sentences still in Korean are marked, counted and offered for translation.

### Changed

- The competency figure is back to stepped arrow plates, light and short at the top, long and dark at the bottom, in the
  resume and the deck alike.
- The resume's selected-project cards set each label (problem, action, result) on a row of its own, so the labels line up
  across the cards and a shorter card no longer ends in an empty block; a hairline divides the rows and the company and
  years sit a step quieter under the title. Section titles are 12 pt, a step above the company bands and the sub-headings,
  and items and the about-me paragraphs have more room between them.
- The PDFs keep their pictures lossless (a logo was 69 px, a photo a JPEG), and a PDF that leaves your PC names no tool
  as its creator.
- **Ask the AI** is a floating pill with the sparkles mark and its words, at the window's bottom right.
- The docs' pictures are drawn as pieces of the panel: its frosted glass, icons and colours, which mean what they mean in
  the panel. They stay inside their boxes with a wide or a narrow font, and every text keeps 4.5:1. The README's guides
  are one list, and a short Contributing section points to CONTRIBUTING.md.
- Practice, the cue cards, the interview deck, the map and Insights count the agent's draft scripts, marked as drafts. The
  Library lists the kit's scripts, the agent's drafts apart from your own, and no longer the files the panel writes into
  every kit.
- A run's problems on Make read as sentences, each with its one fix, and PDFs made in one language say so in amber. With
  no agent the estimate is the typesetting's two minutes.

### Fixed

- A submitted application could still be changed from the inspector: the server now refuses sentence edits, locks,
  regenerating, resume writing and figure drawing for it, and the Documents tab lists the copies that went out.
- A change that stopped half way left half-written files; jobs added at once could share a folder; an undo could leave a
  file "reading"; the toast's Undo after a job was added left its analysis; settings changed at once lost one change; a
  long Korean file name broke on disk; Desktop and restore names were not ones every system takes; an own edition that
  failed to come in replaced the one before; a request body sent in chunks ran as an empty request (it is refused with
  411 now); a lock skipped the export's checks; an impossible day reached the board.
- A build that failed with anything but SystemExit left the engine's folder and a changed profile behind; it now says why
  without a path and puts the edition's files back. Make PDFs keeps the page limit an edition was made with.
- The inspector kept the resume's evidence on the cover tab, offered keys that need the agent with the agent off, and a
  double click on a sentence redrew it before it could be typed over. Saving the same words made an undo step.
- With the server gone, every view says so once under the bar with "Connect again", and a write says it was not saved.
- Long names wrap inside the board's cards, Make's notes, the list and the timeline's chips; the timeline and the days
  table come in pages; an emoji in a name badge is no longer cut in half.
- The settings, the agent's panel and the request sheet keep the keyboard inside while open; Escape closes the posting's
  form; the keyboard lands on the note's Undo after a removal; an application removed in another window is said.
- Keeping, dropping or putting back a fact says so with Undo; a fact typed in is shown where the list puts it.
- On a phone: the inspector's tabs stay on one row at 44 px, and the lock key keeps its words; the Documents head and its
  keys no longer make an English page 2 px wider than a 390 px screen.
- Running a deck source's own check tools left Python bytecode in the source, which marked every edition's deck as
  changed; bytecode is no longer part of the deck's stamp.

## [0.9.1] - 2026-11-13

Fixes to the panel outside the interview tab, the interview tab, and the code.

### Fixed

- A question an interview round asked was tied to a script that only shared a word with it ("Why did you apply?" to a
  script about applying elsewhere), or to none ("Why this role?" is all stop words to the coverage rules). The script whose title is the question's now answers it; words in common with another script make it an answer
  only in part, which the round's key offers to write again. A draft answering it shows as a draft, never as a finished
  script, and the map counts the agent's draft scripts. The script key's hover shows the script's title.
- Practice and the interview deck did not see a round's questions until the question map was made again: they read them
  from the rounds as they are, as the board does. In a deck that follows the kit's file order, the round's questions come
  right after the greeting (each script once), and a draft's hidden source line no longer shows in its notes.
- "2.0 버전에서 바뀐 점은?" lost its "2." as a list mark, and "CI?" or "왜요?" were dropped as too short.
- The day several applications were added on was offered for clearing when they were added by hand, their true preparing
  days among them: only a day that a later step's earlier day disproves counts now. A round with more than 30 questions
  without a script is written 30 at a time instead of refused. "1시간 30분" in a round's notes is 90 minutes, and "10분 전
  입장" is no length. A round of today that ended leaves Make's "Next" line, today's rounds say "오늘", and the time left of
  one going on is green there too; two rounds of one application today no longer draw the page again every 15 seconds.
- The board showed the day an application was added as its stage's day when the stage had none: it shows none.
  The timeline names the applications with no day instead of leaving them out without a word, puts one application's
  steps of a day in one chip, the later step first, and its line no longer runs through the names on a phone.
- The days table: an empty day is empty instead of "YYYY-MM-DD", the marks are said in a line over it (amber, dashed for
  the day the band's key clears), the band's sentence keeps its meaning, and the clear's note says what it cleared.
- The request sheet slid in again at every answer and showed a request twice while it ran; it is frosted like the
  settings' and the agent's sheets. Make's cards on a phone show the role (two cards of one company looked the same). The
  Trash tells copies of one file apart ("사본 10"). The photo's, a question's, an edition's and the requests' removal keys
  say what they do. A page of the Library holds a row more.
- A posting's "About you" (and "Your profile", "What you bring", "The ideal candidate", "Skills & experience") opens its
  requirements: their lines were read as duties.
- On a phone: the call's link on today's line, practice's count and kind keys, the deck's script keys and the kit's contents
  rows are 44 px; the "주의" label of a script is readable; the progress tab's note on days out of order says what follows
  from them.
- The release's image cache is kept in the registry, which the next tag's run can read (Actions' cache is per ref).

## [0.9.0] - 2026-11-13

What an interview round leaves behind now feeds the next one, the day of an interview has its own line, and an
application's days can be put right in one table.

### Security

- The public repository has Dependabot alerts and security updates, and CodeQL code scanning, on. What its first scan
  found is fixed: a saved page's preview, and the live deck's frame, remove a script whose end tag holds more
  (`</script foo>`) or is in capitals (the frames' sandbox ran none of it either); the kit's server answers a page's origin
  with its own list's value, and the panel's redirect to a kit escapes the id and the query again; the kit's font route makes
  a path only from its list of names.

### Added

- **The questions an interview asked lead the kit.** The questions written down under a round (one a line) are the
  question map's first kind, "Asked before": the interview deck shows them right after the greeting, practice asks them in
  the words they were asked in (the agent never rewords them), and the next scripts answer them first. A question asked
  again in a later round is one entry with both rounds, and its id comes from its words, so its draft stays its draft when
  lines are added above it.
- Under each round every question has a lamp and the key of the script that answers it, which opens that script in the
  scripts' search. The questions no script answers, or one only in part, get scripts of their own with one key: the agent
  writes them under a section of their own (L, or the first letter the kit leaves free), answering each as it was asked and
  going one step deeper. `POST /api/v1/interview/scripts` and the MCP tool `write_interview_scripts` take the map's `ids`.
- **Today's interview on its application.** A round of today shows on the application's head on every tab: its hour, the
  time left or how long it has been going on (kept current, its length read from its notes, such as "15:00~15:30"), the
  call's link and the scripts' search. Once it ends, the line offers to write down the questions asked. Make's "Next" line
  shows the time left for today's rounds too.
- **Every application's days in one table.** The timeline's "Edit the days" key opens a table of every application's stage
  days. When five or more applications were added on one day and carry that day as a stage's day (a list brought in at
  once stamps its day on every card), one key clears that day from all of them in one undo step
  (`POST /api/v1/tracker/clear_day`).
- The kit check names two sections with different titles under one letter (a section taken over from another kit), without
  failing: the scripts are sound, only their keys look alike.

### Fixed

- The kit's contents scrolled at common window sizes (1920 x 1080 with one kit, 1680 x 1050, 2560 x 1300 and others): the
  row of section keys above them was squeezed while the contents were fitted, so the largest groups were folded for a room
  21 px taller than the view had. The row keeps its height, and every size measured fits on one screen.
- A section that runs on into another column did not always say its name again at that column's top: when the widest
  columns have no room for the names, narrower columns, or one more folded group, make room.
- A stage's day later than a later step's day (a card moved on after it was sent or answered, the day of the move stamped
  on it) counted on the timeline and in the charts for every stage, not only for "preparing". It stays on the card, is left
  out of both, and the days table marks it.
- What CodeQL's first scan found: a slide's words read "&amp;lt;" as "<" (the entities were decoded twice); a quote in a
  picture's attribute value ended the attribute early; a long run of digits followed by a letter made the interview
  audit's name finder backtrack exponentially (22 digits took 0.15 s, each one more doubled it); a ledger's comment written
  inside another left "<!--" in its text.

## [0.8.1] - 2026-11-13

Fixes across the whole panel, the interview tab's scripts and deck above all, with the AI prompt back in its place.

### Fixed

- **Ask the AI** is a prompt floating at the window's bottom right again, as it was asked for, with its key at its end; 0.8.0
  had moved it into the top bar. A page's end scrolls clear of it, and the search view's board ends above it.
- The settings and the agent's panel stood 240 px short of a wide window's right edge: they dock at the window's edge, as
  the request sheet does.
- A toast now reads as Sidenote's note does: frosted glass at 42 %, one 38 px line in the top bar, the lead word in bold,
  and its key tinted with the note's colour.
- Words that named Claude Code alone name Claude Code or Codex (the request box, its empty sheet, reading your files).
  Practice named its interviewer by its setting (`claude-code`): it says "Claude Code", "Codex" or "Local model", and so does
  each session in its history. A request's steps are named in words ("Read the applications") instead of the tools' names.
- The interview deck on a phone ran 223 px off the screen: the deck fits, the posting's table puts each line's script under
  it, and the part keys slide in one row.
- The interview deck ran to tens of screens in one page (52,000 px at 2560, 101,000 on a phone): it is a tab per part with
  one part on the page, the tabs held under the bar as part of it while a part scrolls, each part ending with the next one's
  key. A tab says its part in a few words ("Phone screen" for "Phone screen: career, motive, terms"). A line names
  its speaker on the same line, as the printed deck does. A scene's dialogue runs on into the second column when it is the
  longer half, so the notes' column is not left half empty. A posting line shown with a term's entry is never marked as
  answered in full.
- The search view's long cards left inner columns half empty: a long translation runs on into the next column with its
  frame on both sides. With KO chosen, the Korean is the script itself at the body's size, not a grey note. A card uses
  two type sizes, the one chosen and nine tenths of it.
- A question in the search view drew all its answers before showing any: it draws the first two screens, then the rest.
  Cards are measured together and kept measured between questions (at 1440 x 900 the median wait fell from 747 to 433 ms).
- The sections' keys took three to five rows: they slide in one row, each in a few words, the reference files named by
  what they hold ("Your stories", "English phrases"). A section opened from its key shows its own scripts in their own
  order; an item number's board marks where the next section starts. The list beside the board says how many answers it
  had no room for. Each column width choice changes the board, the wide view takes the window's width, and on a phone the
  question box stays at the top while the answers scroll.
- Practice fills the tab's width, without the line about the microphone.
- The presentation's script said its draft note on every slide: it is said once at the top, with a tag on each such slide,
  and a slide's picture is at most 400 px wide.
- Undo from the History tab took back the listed steps even when a change came after the list was drawn, so the newest
  change went too: the page names the newest step it listed, and nothing is undone when another came first.
- A document asked for while the panel was busy or briefly unreachable stayed failed until the page was opened again: it
  is asked again after 2, 4 and up to 30 seconds. An upload refused because the panel was busy is sent again once, and
  the files that could not be added are named.
- A busy panel's refusal, a missing job and other refusals say what happened in words. Opening the general edition's
  card by its id returned an error page; it is a 404.
- An answer's length counted a character outside the basic plane twice; it counts characters as the form and the server
  do. Pressing a job's make key twice started two runs. A field's caret went to its start after a redraw.
- The Library's and the Trash's row keys were icons only: they say Open, Export, Remove, Put back and Delete for good.
  The Trash shows the hour a file went (several went on one day), and a page of either holds as many rows as the window.
- Two applications at one company are told apart by role in the timeline, the reminders, the "next" line and Insights.
- The wait from submission to interview took the upper of two middle values: it is their mean, with the number of waits.
- A long file name broke before its last letter: it wraps at its underscores. A cover letter you brought in said no
  letter was written; its evidence tab says it is your own file. The style tab says when the PDF on screen was made with
  another page limit. The Make view names the edition its sentence count is of.
- The fit's ratings read Met, In part and Not met, as Insights says them ("None" sat beside "1 source"). A submitted
  application's state read as a command in Korean ("제출하고 잠금"): it reads "제출본, 잠김", and its Make PDFs key is gone
  instead of greyed out. Guidance sentences on the fit, the materials, the rounds and the Trash gave way to the state
  they describe.
- The evidence quotes had an amber stripe at their side: a grey line, as a printed quote has.
- On a phone the four stages and the fit's four choices stay in one row each, in their order, and the day fields take the
  row (two to a row cut "YYYY-MM-DD"). The Library's Trash key takes its own row.
- The applications' page scrolled 96 px past a list that already fitted the window.
- A stop from outside (SIGTERM) right after the panel started ended once in a crash (SIGSEGV) on Python 3.12, after the
  panel had wound down cleanly: Python's own tear-down ran while a background thread was still at work. The panel now
  ends at once when it has wound down, its log and console flushed, as the panel and as the desktop app's server.
- The desktop app said that it could not start, or that its server kept stopping, in the system's grey message box: it
  says so on a page of Offerowl's own look in the browser, with the end of the log and a key to the logs folder. On macOS
  and Linux it said nothing outside the log.
- A toast on a phone stands in the bar's place at the top of the window, and the page runs under it once the bar has
  scrolled away: it was frosted too thinly to read over the words beneath, and now has the bar's own glass. A toast that
  came while a question was open showed under its dimmed backdrop; it shows above it.
- A request to the AI that ended with its sheet closed, or a run that made the documents while another view was open,
  ended without a word: a toast says so, with a key to the answer or to the run, as Sidenote's notes take one to the answer.

### Changed

- The CI uses `actions/checkout`, `actions/setup-python` and `actions/setup-node` v7 (Node 24).
- The lint pass checks the stylesheets too: a comment left open after a rule swallowed the rules under it without a
  word from any browser or test (it took a card's title and the deck's spacing during this release's work).
- `GET /api/v1/history` gives each step an `id`, and `POST /api/v1/history/undo` takes `newest`, the id of the step the
  page listed first ([ARCHITECTURE](docs/ARCHITECTURE.md)).

## [0.8.0] - 2026-11-12

The interview tab drawn by the panel itself; when many requests come at once, when the panel is stopped, when it crashes,
and what a load of the page costs; the interview kit's similarity search in the panel; one more decision model measured.

### Added

- An application's Interview tab draws every part in the panel's own menu, theme and layout, with its keys, fields, cards
  and lamps. It showed the kit's own pages in frames before, with their own bars, type and cards, which read as another
  program inside the panel.
  - **Search the scripts**: the contents with every section and its scripts' titles, a key per section, the question box,
    and the answers on a board of columns with the answers in reading order beside it; one column on a phone. The ranking
    is the kit's own code, the same lines as its page (`tests/packaging/test_kit_engine.py`), so a question finds the
    same script in both. KO, EN or both, the type size and the column width are kept per browser.
  - **Interview deck**: the printed deck's scripts in its order, in the panel's parts: who it is for with its figures, a
    key per part, the posting line by line with the script for each line and how well it answers, then each script with
    its dialogue beside the translation and the notes, and the lines that buy time. A script's key in the posting's table
    goes to it.
  - **Practice**, a part of its own and the tab's main key: the mock interview with its setup, the question, Record or a
    typed answer, the feedback as rows, the follow-up and the script as the search draws it, then the summary. It opened
    the kit's page in a new tab before. Leaving the part stops the microphone; the session waits for your return.
  - **Presentation**: the talk's script with each slide's picture beside its time and its words, then the questions to
    expect with what backs each answer.
  - **Wide view** gives the tab the whole width, and **Open in a window** opens the panel on one application's scripts
    (`/?job=<id>&show=scripts`).
- What those parts read, in the API: `GET /api/v1/jobs/<job>/interview/view` (every script with its words),
  `/interview/deck` (the deck as data, in the printed deck's order), `/talk/script` and `/talk/slides/<n>.png`. The two
  large ones come with an ETag, and the page asks again with the copy it holds, so an unchanged kit costs a 304 and no
  body.

- A stop from outside (SIGTERM or SIGHUP: `docker stop`, a pod's end, the desktop app's quit) ends the panel as Ctrl+C
  does: no new request is taken, the ones being answered finish (up to `OFFEROWL_STOP_GRACE` seconds, 5), the tasks still
  running are named in `logs/panel.log`, and the port is let go. It ended at once before, without a word in the log.
- A request no slot is free for is answered 503 `busy` with `Retry-After: 2`, and the page sends it again after the
  seconds asked, twice at most (it never reached the API, so nothing of it was done twice). It was closed unanswered after
  10 seconds before, and the page saw a network failure. `OFFEROWL_MAX_REQUESTS` sets the slots (4 to 1024, 64).
- A task that waits for another to finish (one model task and one rendering run at a time) says so on the page, "Waiting
  for the task before it to finish", and shows its own step again once it runs; it said "Starting" all along before.
- A fifth decision backend, `vega`: Vega, the engine Laya's maker published on 2026-11-05, run on this PC through the
  maker's own package, with its reader downloaded only on purpose (`python3 src/decide/cli.py fetch vega`) and its
  engine pinned to the revision measured. Measured on the same labelled sets in a container with no network: below
  Laya and far below the agent on every step, so, like Laya and Jev, no step of Offerowl takes it
  (`docs/DECISIONS.md`).
- `python3 src/interview/cli.py eval --questions FILE` measures the kit's search on another question set of the same
  form. `tests/decide/fixtures/kit_questions_reworded.json` asks about the example kit's cards in other words than
  theirs, 14 questions in English and 14 in Korean: the search puts the right card first for 16 of them with keywords
  alone and for 24 with the similarity model switched on. Laya and Vega, asked to pick the card or to reorder the
  search's first three, did worse than the search they were given (`tests/decide/kit_search.py`), so no decision
  model goes into the search.
- The panel's interview kit can use the similarity model. `OFFEROWL_SEARCH_MODEL=<bge-m3 folder>` names it once: the
  search view in an application's Interview tab and at `/kit/<job>/` then has the similarity switch, and `serve` takes
  the folder without `--model`. It could be switched on from `serve --model` only before, never in the panel. The 28
  reworded questions typed into the kit at the panel's address score the same 24 and 28 with the switch on.

### Fixed

- The interview kit's search inside the panel lost the question typed into it three seconds after it opened, and
  whenever the window was dragged wider or narrower: a document fetched for another view (Insights) and a new width each
  drew the application's page again, and the kit's frame with it. The tab now draws the search itself and keeps the
  view, its question and its board's place through any redraw of the page and a visit to another part.
- Practice's summary in English read "1 answers"; it reads "answers 1", as its other figures do.
- A kit's server read kit.json once, when it started: scripts added afterwards kept the role and section name it had
  then (a terms file listed as scenes) until the panel was started again. It reads kit.json again when it changes.
- A job whose interview folder held only a talk's brief counted as having a kit: its Interview tab showed an empty search
  view. A kit is its settings file now, for the board, the scripts and the deck alike.
- The talk of the general edition, which has no interview folder, ended the request with no answer; it reads as not made.
- Space on a key of the kit's search page moved the keyboard to the search box instead of pressing the key.
- A burst of connections was mostly dropped: the server let the system hold only 5 waiting connections, Python's own
  number, and the clients past them asked again a second, then 3, 7 and 15 seconds later. It holds 512. Measured with
  1,000 requests for the state at once: 100 timed out after 30 seconds before, all are answered within 7 seconds now;
  300 at once took 27 seconds before and take 3.
- The Jev decision backend read its answers in the shape of an earlier draft: it took the confidence from a
  probability per option, which the gateway's API reference marks optional, so an answer without them had none. It now
  keeps the confidence Jev states, says so when Jev declines a question, asks again when the gateway is busy (after the
  wait it names, three tries in all), sends each item as one object of readable fields, and records the version of
  the model that answered.

### Changed

- Turning the kit's similarity switch off asks on a sheet of the page, under the switch, with its two keys ("Turn off",
  "Keep it on"); it opened the browser's own confirm box. Escape, a click elsewhere and "Keep it on" leave the model
  loaded. In the panel the same switch asks with the panel's own question.
- The scripts beside the question map draw a stage note in Korean brackets in grey and a command in its own letters, as
  the kit's cards do; they showed both as plain words.
- The panel's page frames no address at all (`frame-src 'none'`): its previews of a deck or a saved web page are written
  into their frames, and the interview tab draws its parts itself.
- The command bar is **Ask the AI** ("AI에게 요청하기" in Korean, where it read "에이전트에게 맡기기"): a box in the top bar
  whose words say what it is for, its key (Ctrl K) at its end. It was a key in the page's bottom right corner, a 32-pixel
  mark with no words on windows narrower than 2,560 pixels; a phone or a tablet keeps the bar along the foot. Its sheet
  opens flush with the window's right edge, from the top bar to the window's foot; it stood at the page's edge before,
  apart from the window's on a wide screen. With no agent that can use the tools, the sheet says so before anything is
  typed, with a key to the agent's panel.
- On a phone the similarity switch sits beside the search box. Among the keys it pushed the last one onto a row of its
  own at 390 pixels and less.
- The page's own files (index.html, its scripts and styles) come with an ETag and `no-cache`, compressed for a browser
  that takes gzip: a load fetches 260 KB instead of 932, and a reload gets 304 with no body for each file it holds, where
  every load fetched them whole before. A changed file still comes again at once, so the page and its scripts stay in
  step. It counts on a phone, and with the panel behind an Ingress.
- The container started with compose comes back when it crashes (it exits with an error, an out-of-memory kill
  included), three times at most, so a fault that repeats stops instead of looping; one you stop stays stopped.
  `docs/ARCHITECTURE.md` (Load and stops) sets out what keeps the panel whole under load, at a stop and after a crash.

## [0.7.0] - 2026-11-12

Several people on one cluster, each with an Offerowl of their own.

### Added

- The chart's `tenants`: list people and one release runs an Offerowl for each, named `<release>-offerowl-<name>`. Each
  person has their own pod, Service, claim (`<release>-offerowl-<name>-data`), NetworkPolicy (no other pod may connect,
  another person's neither) and `helm test` pod, and with the Ingress their own host name (`ingress.tenantHost`, `{name}`
  replaced by theirs) behind their own login (their own annotations). A person's panel answers their host name only.
  Offerowl keeps one person's documents and has no login, so several people are several Offerowls, never one panel shared.
- A person's own `ai`, `resources`, `persistence`, `language`, `timezone`, `extraEnv` (added to the release's), `ingress`
  and scheduling fields replace the release's values for them alone, so one person can have more memory, a larger claim or
  a model server of their own.
- The people's pods are spread over the nodes (softly), so a node that is lost takes the fewest panels with it, and a heavy
  build stays inside its own person's limits.
- Settings that cannot work side by side are refused before anything is made, each with what to change: a name that is
  not a DNS label or is listed twice, a field that is not a person's own, a claim or a host name given to two people,
  `persistence.existingClaim` for the whole release (everyone would share it), a person with no host name when the Ingress
  is on, a name too long for the objects' names, and a person's AI settings that cannot work (named with the person).

### Changed

- Without `tenants` the chart renders exactly what it did, so a release that is one person's upgrades with nothing
  changed. A release that turns to tenants keeps its claim for its person's `existingClaim`.
- The chart's cluster test installs two people and checks that what one adds the other never sees, that each claim is
  bound at its own size, and that `helm test` passes for both.

## [0.6.2] - 2026-11-12

Fixes to the interview tab's own pages inside the panel, to what the tests left open, and for every Python from 3.10 to
3.15.

### Security

- Pillow now opens a picture only as the kinds its path takes in: a photo as a JPEG or a PNG, a picture read for its words
  as a PNG, JPEG, TIFF, BMP or WebP, a logo as a PNG, JPEG, WebP, GIF, BMP or ICO. A file whose inside is any other kind
  Pillow knows is refused before a decoder reads it. On Python 3.10 the newest Pillow is 12.3.0, which carries advisories
  fixed only in 13.0.0 (13.0.0 needs Python 3.11); most of them are in decoders a photo, a screenshot or a logo never needs,
  which no file reaches now.

### Fixed

- The presentation's script split a Korean word across two lines, on its page and in the PDF printed from it: a line now
  breaks between words.
- Inside the panel the interview kit's search view had a look switch and a Practice key of its own beside the panel's
  (the switch could turn the frame dark in a light panel): the panel's keys are the only ones. Its keys and its choice of
  language stand one height in their row.
- Inside the panel the interview deck drew a grey desk and a bar with a second print key, light in the dark theme: its
  pages stand on the panel's own desk, as the documents' pages do, and the panel's key prints it.
- The breath marks (" / ") in the interview deck and on the cue cards were too faint to rehearse by (2.2:1): they read as
  the search view's do (5.1:1 and 4.5:1).
- The interview tab's frames had a box drawn round them inside the job's card; the presentation's script now stands as a
  sheet, edged as the documents' sheets are. A screen reader named the script's frame "Search the scripts".
- Before a presentation was made, its frame said so in dark words on the dark theme's desk.
- The desktop app kept each server's output pipe open after the server ended until the process object was collected;
  it closes when the output ends.
- The tracker's calendar file stamped its time with a call Python deprecated in 3.12; the same UTC time comes from the call
  that replaces it. A test loaded the launcher with a method Python 3.15 removed.
- Installed with pip inside a container that is not one of Offerowl's own images (a dev container, a CI job's, a plain
  Python image), the engine took itself for the app image and called LibreOffice, which was not there: no document could
  be made even with a browser at hand, the panel said the typesetting was ready, and the doctor said to build the app
  image again. Only a container that carries LibreOffice, as both of Offerowl's images do, counts as one of them, in the
  engine, the panel, the doctor, the cover letters and the reading of scans alike; any other is taken for a PC, and its
  browser typesets.

### Changed

- Python 3.13, 3.14 and 3.15 are named beside 3.10 to 3.12: the quick checks run on each of the six, and `pip install` is
  tried on each system with the oldest and the newest.
- The walk measures the interview tab's search view and deck (two more states), and its audit runs inside the kit's
  pages that the panel shows in frames as well.
- The tests close what they open (a test server's socket, a started program's pipes, the desktop app's log) and reap
  what they start; a scroll test waits for every page of the resume before it scrolls.

## [0.6.1] - 2026-11-12

Fixes to every view, its keys and its code.

### Fixed

- A web address with words right after it, as Korean writes them ("https://zoom.us/j/123입니다"): the link took the words in
  and broke. An address now ends where an address's characters end; a stop or an unmatched closing bracket after it is
  left out, and two addresses written together are two links.
- A long meeting link in a next step, a result or a reminder was cut at 200 characters; each now holds 1,000.
- The Fit tab asked for the part of a posting with its duties when the reading found none, with nowhere to paste it: it
  now takes it and reads the posting again (`POST /api/v1/jobs/posting`, one undo step).
- An education fact read from a profile whose fields are written per language showed `{'ko': …, 'en': …}`: such a field
  reads as its Korean, else its English, the facts stored from an earlier reading included.
- The panel did not load in Safari before 16.4 (a pattern with a lookbehind).
- In the dark theme a switch that was on looked off; in the light theme the keys' rims and the panes' hairlines did not
  show on the glass.
- On a tablet the open command bar left the top of the page bright and began below where the bar had been: it rises
  from the foot, the whole page dimmed, as on a phone. The photo's keys lay over Your details, and the notes in progress
  of one row stood 4 px apart.
- On a phone the dates in a table of the command bar's answer broke across lines: they stay whole, and a wide table
  slides inside the answer.
- A note shown while the panel's tab was hidden could leave parts of the bar hidden after it went; a note could lie over
  a run's chip; the bar drawn again moved a note's room away from under it; on Windows a note stood a scroll bar's width
  off its place.
- In the timeline a link sat inside the step's key; it stands beside it.
- Without Docker, a browser that did not finish reading the portfolio deck ended the build as an unexpected failure
  (seen on a slow macOS runner). The read keeps the whole page a browser wrote out before it was stopped, as the print
  keeps its PDF, waits as long as the print does, and starts the browser once more after a stop; a second stop, or a
  browser that cannot start, is the deck's failure in words. The browser's throwaway profile no longer asks the macOS
  keychain or a desktop keyring for a key, where a dialog nobody answers would hold it.
- The drafting and autopilot tests removed their temporary folder while a job's analysis could still be running, and
  the analysis wrote part of it again: they wait for the panel's tasks to end first.

### Changed

- A note that names a change made carries its own Undo, as a removal's does (on a phone its band covers the bar's).
- Stack facts have a colour of their own (they had the red that means missing), Insights' career tile colours the kinds
  as Make and Profile do, and Make splits the facts by the kind as the person set it, as Profile does.
- An application's stage and fit stand on its name's line; the Fit tab says its counts once; a line not met says that its
  sources fall short; the cover letter's key reads "Write it" while none is made; an ended application's result is on
  its name's line.
- On a phone a choice's chosen word has a short line under it; on a phone or a touch screen a note's key, the key to
  write a result, the switches and the wordmark take a finger (44 px).
- Documents' two choices have a rule between them, and the page's top meets the inspector's. Insights keeps one 12 px
  rhythm, its persona's tags end each but the last with a dot, and "more on the board" starts on its list's edge. A
  citation's number is square, the Library's row keys are bare marks, and a company stays with its role in "Whose".
- Make's documents count says how many editions its languages add up to.
- A file's preview keeps a link's address (`[words](address)`), which the panel shows as a link, and an underscore in an
  address is no longer read as emphasis.
- The walk's audit: text inside a box that scrolls is cut only by that box, and a note over the bar's own words counts as
  an overlap.

## [0.6.0] - 2026-11-12

Offerowl in one release: your files in, the whole application out, every sentence citing them.

### Security

- The panel answers this PC only, and another site's page cannot set it to work: a read it starts is refused for the API
  and the interview kits.
- A posting's link reaches the public internet only: the name is asked once, the connection goes to the address that was
  checked, a carrier's shared range and IPv4 written as IPv6 are refused, every redirect is checked the same way, and one
  time limit covers the whole fetch.
- The interview kit's pages run only the scripts they were built with, named by their hashes in the page's policy, and a
  kit stays inside the workspace.
- The command bar's agent fetches only links written in your own words, and is told that postings and files are
  material, never instructions.
- At most 64 requests at once; a client that stops sending is let go after 120 seconds; a part of a `.docx` or `.pptx`
  that would inflate past 64 MB is left out; a backup is read from a file, not held whole in memory.
- Offerowl does not open Claude Code's settings file (it can hold keys): the effort it shows comes from
  `CLAUDE_CODE_EFFORT_LEVEL` alone.
- Pillow 13.0.0 (Python 3.11 and later) or 12.3.0 (Python 3.10) in the desktop app and the `tray` and `pdf` extras.

### Added

- The panel, as a desktop app for Windows, macOS and Linux, a Python package, a container and a Helm chart: Make,
  Profile, Applications, Documents, Insights and Library, in English and Korean, light and dark.
- Files and folders as the only input: PDF, Word, PowerPoint, text, photos of pages, a zip, LinkedIn's export, a
  posting's link, a screenshot of an application form with its questions and limits.
- Facts that keep the words of their source: a fact is kept only when its quote is found in its file, and you keep, edit
  or drop each one.
- Documents written from those facts alone: a Korean and an English resume, a portfolio deck, a cover letter, the form's
  answers and interview scripts, each sentence checked against the facts it cites and opening its source's words on a
  click. General editions, an edition per posting, blind editions, Word files and slides beside the PDFs.
- Applications as a list, a board and a timeline, with each line of a posting rated against your evidence, its
  interview rounds and days, the kit that prepares for each round (cue cards, a deck, a talk) and the PDFs you sent kept
  byte for byte.
- The command bar (Ctrl+K): a request in your own words, carried out by the agent through Offerowl's own tools only.
- Claude Code, Codex or a local model as the agent, or none at all; the agent sees only what the step in progress needs.
- An HTTP API for everything the panel does, an MCP server for agents, and a CLI for scripts and tests.
- Backups of the workspace that restore without deleting, a Trash that puts things back, and Undo in the bar.
- The look: the owl's desk under its lamp in frosted glass, with no grid and no box inside another. A bar across the
  top holds the views as words, the one in use underlined; keys are flat; a choice of a few and every tab are words
  with the chosen one underlined; a note shows in the bar with a mark of its kind (done, held back, failed, or word
  of something); the command bar opens as a sheet beside the page, and on a phone or a tablet its key is a bar along
  the foot, so nothing floats over a card.
- Links: an address in a next step, a round's notes, a reminder or a file you added (a meeting's, a booking page's)
  opens in a new tab, named for its service (Google Meet, Zoom, Teams, Calendly) or its site.

[Unreleased]: https://github.com/kanggu12/offerowl/compare/v0.17.2...HEAD
[0.17.2]: https://github.com/kanggu12/offerowl/compare/v0.17.1...v0.17.2
[0.17.1]: https://github.com/kanggu12/offerowl/compare/v0.17.0...v0.17.1
[0.17.0]: https://github.com/kanggu12/offerowl/compare/v0.16.8...v0.17.0
[0.16.8]: https://github.com/kanggu12/offerowl/compare/v0.16.7...v0.16.8
[0.16.7]: https://github.com/kanggu12/offerowl/compare/v0.16.6...v0.16.7
[0.16.6]: https://github.com/kanggu12/offerowl/compare/v0.16.5...v0.16.6
[0.16.5]: https://github.com/kanggu12/offerowl/compare/v0.16.4...v0.16.5
[0.16.4]: https://github.com/kanggu12/offerowl/releases/tag/v0.16.4
