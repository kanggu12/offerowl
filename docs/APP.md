# The panel and the desktop app

Offerowl's panel is the product: a local web page for people who never open a terminal. The desktop app starts it,
opens it in the browser and keeps it running. Everything the panel does goes through Offerowl's one HTTP API
(docs/API.md); the page never runs a command. The [user guide](README.md) walks through the panel with pictures; this
page is the reference.

## Start it

| What | Command | Address |
|---|---|---|
| The panel, from a checkout | `python3 apps/panel/server.py --open` (or `./offerowl panel --open`) | http://127.0.0.1:8797 |
| The desktop app, from a checkout | `python3 apps/desktop/app.py` | the same panel, opened for you, with an icon in the notification area |
| The desktop app, built | `Offerowl.exe` (Windows), `Offerowl.app` (macOS), `Offerowl` (Linux) | the same |
| The API alone, or one call | `python3 -m apps.api serve`, `python3 -m apps.api get /api/v1/state` | docs/API.md |
| The fact review screen alone | `python3 src/ui/server.py`, or `docker compose up -d ui` | http://127.0.0.1:8798, on the profile |

The panel needs Python 3.10 or newer and nothing else to run. The built app carries its own Python. Typeset PDFs ("Make
PDFs") print with the PC's Chrome or Edge in the built app; from a checkout they render in the render container through
`./run.sh`, or with the PC's browser when `OFFEROWL_RENDERER=html` is set. The live canvas needs neither.

Options of `apps/panel/server.py`:

- `--port N`: another port on 127.0.0.1 (default 8797, also `OFFEROWL_PANEL_PORT`).
- `--workspace DIR`: another workspace folder. Without it the workspace
  is the data folder's `workspace/`.
- `--open`: open the panel in the browser.

`OFFEROWL_INTERVIEW_PORT` moves the interview kit's own port (default 8796). The desktop app takes `--no-browser`,
`--no-tray`, `--port N` and `--check`.

## The data folder

| System | Folder |
|---|---|
| Windows | `%LOCALAPPDATA%\Offerowl` |
| macOS | `~/Library/Application Support/Offerowl` |
| Linux | `$XDG_DATA_HOME/offerowl`, or `~/.local/share/offerowl` |

`OFFEROWL_DATA_DIR` names another one. It holds:

- `settings.json`: the language, the theme and the agent.
- `workspace/`: the person's files, with the layout of docs/ARCHITECTURE.md ("Your workspace"):
  - `profile/profile.json` is built from the confirmed facts, and `profile/evidence.json` says which facts each part
    of it rests on. `profile/details.json` holds the person's own fields. `profile/base.json` holds an imported
    profile.
  - `sources/` holds the material and `candidates.json`, `review.json` (kept or dropped), `edits.json` and
    `locks.json` (locked sentences).
  - `jobs/<job>/` holds `posting.md`, `plan.json` (the posting analysis), `status.json` (the card, its dates and its
    reminders), `resume/<lang>/` (the last edition: PDFs, DOCX, pages, checks, and `cover/` with the letter's draft),
    `interview/` (the kit: `kit.json`, the resume's text, the scene files) and `submitted/<time>/`: exact copies and
    `hashes.json`, written by "Lock when submitted".
  - `out/interview/<job>/` holds the kit's question map, the questions the agent expects and its draft scripts, which join the search view at once.
  - `.history/` holds the undo steps (50 at most).
- `logs/`. Each log is capped with one older file kept: `panel.log` (2 MB), `app.log` (2 MB) and
  `server-console.log` (2 MB).
- `app.lock`: one copy of the app at a time.

## The first run

Five steps on one card, none of which asks for a path, a key or a command:

1. **Welcome**: what Offerowl makes, and that it runs on this PC.
2. **Language**: Korean or English, for the app and the documents at once.
3. **The AI agent**: found by itself (Claude Code, else Codex). Signed in: one click, "Use Claude Code". Installed but
   signed out: "Sign in", which opens the CLI's own sign-in page. Off or missing: "Continue without AI", and the page
   says what still works without one.
4. **Your files**: drop them or choose them, or "Try with an example person". The files are read at once and the card
   says how many facts were found.
5. **Your resume**: "Keep all and show my resume" keeps the facts (one undo takes them back) and opens the workspace
   with the resume on the canvas. "Review them first" opens the profile instead.

The scripted first run with the fictional example and the agent off reaches the first resume preview in about two
seconds (tests/app/walk.py prints the time). The menu's "Show the first-run tour" shows it again.

## The workspace

One workspace with three panes.

- **Navigation** (left): Profile, Jobs, Documents, Interview and Tracker, each with its count (facts to confirm, jobs,
  reminders due). Under it, the agent card: the agent in use, its sign-in, the account and plan as the CLI reports them, and one switch to use it
  or not. Offerowl never opens a CLI's login files.
- **Canvas** (middle): the view itself. On Documents it shows the document as it will print.
- **Inspector** (right, on Documents only; the other views use the width themselves): Evidence, Fit, Style, Theme and History.

Below 1280 pixels the inspector becomes a drawer ("Inspector" in the view's head). Below 860 pixels (a phone) the
navigation moves to a bar at the foot, the inspector opens as a sheet from below, and the pages reflow to the width.

### Profile

- **Your details**: name, email, the English name, phone, the headline and the introduction, saved as you type (one
  undo step per field and pause). They stay on this PC.
- **Your files**: drop them or choose them, or try the example person. Each file shows its reading state and how many
  facts it gave, and "Remove" takes it and its facts out (undo brings them back). The panel says that the text of each
  file goes to the agent, and that a profile file is read without it.
- **Facts**, on notebook paper with the kind of each fact in the red margin: To confirm, Kept, Dropped or All; per fact
  its title, company and period, what it says, and the source's own words with the file they came from; Keep, Edit and
  Drop. "Keep the remaining N" keeps the rest at once. "Add a fact" takes a fact in the person's own words, which is
  its own evidence. Only kept facts reach the profile.

### Documents: the live canvas

- The resume is drawn from `GET /api/v1/documents/resume`: A4 sheets, the parts in the order src/resume_form.js prints
  them (header, headline, introduction, overview with key projects, career summary, education, core competencies,
  skills, experience, the other lists, about me, motivation), in the theme's colours. On a wide screen two pages sit
  side by side.
- The notebook's red margin runs beside each page. It names each section in the app's language and marks a part with a
  sentence without evidence ("No evidence", with a red dot) or a locked sentence.
- With an agent on and no draft yet, a band above the resume offers "Write the resume" and says what it sends. The draft is kept with the
  job (`apps/api/drafts.py`), or as the general edition with no job in view, and a job with no draft of its own uses the general one. If a
  fact changes afterwards, a band offers to write it again, and sentences that rested on that fact are marked.
- Tabs: Resume, Cover letter (drawn from the letter's draft, every sentence with its evidence units), Portfolio deck. With an agent on, the deck's
  tab offers "Draw the figures" once the resume is written, and says what it sends. The tab shows the slides as they will print,
  without a PDF: the deck's own page in a frame that runs no script, made again when the profile, the draft or the colours change.
  "Typeset PDF" shows the PDF's own pages once "Make PDFs" made them.
- With no job in view, "Make PDFs" makes a general edition: the same build, kept in the folder `jobs/-general/`, which is no job on
  the board.
- With a job in view the resume follows its plan: the skill groups the job needs lead, its strengths step back and
  its projects come in its order.

### Evidence on click

- Every sentence is a key. A click (or Enter) opens its evidence in the inspector: the source's own words in a note
  box with the sentence's words on the highlighter, the company and project it belongs to, and the name of the file it
  came from. The person's own words ("Your details") say so.
- **Edit**, or a double click or F2 on the sentence to type over it where it stands (Enter saves, Esc puts it back): new words go into the
  fact the sentence rests on, or into the draft that wrote it (one undo step). They are checked at once with
  src/factcheck.py: a number, a tool, a counted word or a company that the evidence does not hold, or a claim stronger
  than the evidence ("led" where it says "helped"), marks the sentence.
- **Regenerate from the evidence**: the agent writes new words from that evidence alone, and they are used only when
  they pass the same checks. The inspector says that the evidence is sent.
- **Lock**: a locked sentence cannot be edited or regenerated until it is unlocked, and a new draft keeps its words.
- A sentence without evidence has a red wave under it, the toolbar counts it, a band offers "Show the first one", and
  the export and the lock are refused until it is fixed.

### Jobs

- Paste a posting, or give its link (the page is fetched once and only its text is kept). Company and role are
  optional: the posting's own words name it.
- The fit, worked out on this PC by words with src/cover.py's plan: a score out of 100 on the highlighter, the
  counts of strong, weak and none, then each line of the posting with its rating, its section, the evidence that
  covers it (quote, project, file) and the tools it names that the profile never shows. The gaps are listed under it.
- **Tailor all three**: one action that orders the resume for the job (the agent's analysis, or the fit without one),
  drafts the cover letter from the same plan (src/cover.py, needs the agent) and makes the interview kit's question map
  (src/interview, no model), plus with an agent the first five scripts for the likeliest questions (src/interview/draft.py).
  Each part shows its own state. "The PDFs too" (Style) also typesets them.

### Interview

- The question board: the question map by category (posting lines, resume lines, terms, behavioral, company, opening),
  each question with a lamp for whether a script answers it.
- The script cards: English first with the translation below, the key line, the interviewer dimmed, and the speech
  marks drawn as the interview view draws them (a faint slash for a breath, a new line for a sentence end, stress in
  bold, the key phrase on the highlighter).
- "Open the search view", "Practice" (the kit's practice mode at `#practice`) and "Cue cards to print" open the kit's
  own pages on its own port; the API serves the kit for the job in its own process.

### Tracker

- A board of four columns (preparing, submitted, interview, result). Drag a card, or use its "Move to" key, which names
  the next column. Each card has its next step, saved as you type.
- A timeline of every dated step and reminder, oldest first.
- Reminders: a day (and a time) and a few words on a job. Due ones show in a band and in the navigation's count; with
  the person's permission the browser shows them as notifications on this PC; "Add them to your calendar" saves an
  iCalendar file. `GET /api/v1/reminders/due` lets the desktop app show them too.

### Inspector

- **Evidence**: the selected sentence, as above; with nothing selected, the counts (sentences, edited, locked,
  without evidence).
- **Fit**: the score, counts and gaps of the job in view, "See every line" and "Tailor all three".
- **Style**: the document language, the page limit, what tailoring makes (the cover letter, the PDFs) and the template.
- **Theme**: the resume's form (detailed, one column, tables), the deck's look (classic, light), the colour of both (navy, teal, grey, wine, forest, slate), and the
  app's light, dark or automatic look.
- **History**: every change, newest first. A click undoes it and everything after it.

### Everywhere

- Korean and English, light and dark: in the bar, the menu and the first run; the browser keeps the choice.
- Autosave and undo: every change is saved at once, and "Saved" says so. Undo (the bar, Ctrl+Z outside a field, or the
  History tab) takes back the last change.
- No file paths or commands on screen. Files are named by the name the person gave them.
- Errors say what happened and have one fix button, for example "No agent is turned on, so the agent could not do
  this." with "Turn on the agent".
- Every action that sends something to the agent says so in orange ("Sent to the agent"); the rest say "Stays on this
  PC" in blue.

## The design system

`apps/panel/static/tokens.css` holds the design tokens for both looks: the dotted desk, opaque paper for
everything that is read, glass for status, neumorphic keys (raised, pressed when held), the red margin, the
highlighter, the ribbon on what is open, Pretendard. Colour carries meaning only, as in docs/VISUALS.md: blue stays on
this PC, orange is sent to the agent, yellow is the evidence, red is stopped by a check (and the margin), green is
ready or done. `components.css` builds the parts from them: keys, lamps (a dot and a word), toggles, chips,
segmented choices, tabs, fields, glass cards, paper, the note box, the drop zone, the ribbon, the number on a
highlighter stroke, bands and the toast. There are no coloured stripes on card edges, no icon tiles before titles and
no cards inside cards; the few icons sit on keys that also have a label.

- Motion is short and calm, and none when the system asks for less.
- Everything works with the keyboard: Tab order follows the page, arrows move between the inspector's tabs, Enter or
  Space opens a sentence's evidence, Escape closes what is open, Alt+1 to Alt+5 open the views, Ctrl+Z undoes.
- Screen readers get names for the panes, the tabs, every key with an icon, the lamps and the state of each sentence;
  a skip link leads to the document.
- Contrast is measured in both looks (tests/app/audit.js): 4.5:1 for text, 3:1 for large text.
- Layouts run from a 390-pixel phone to a 2560-pixel screen.

## Safety

The API's rules (docs/API.md): 127.0.0.1 only; a Host header that names this PC and its port; a write needs a JSON body
and an Origin of the page itself; an upload needs its own body type and header, so a browser asks first and the server
never says yes; job ids, sentence ids and file names are checked against fixed patterns before they touch the disk; a
link is fetched only from the public internet, with a time limit and a size cap.

## Tests

```bash
python3 -m unittest tests/app/test_panel.py -v       # the API on the fictional example (seconds)
python3 tests/app/walk.py --out <folder> [--render]  # the browser walk with screenshots and the layout audit
python3 apps/desktop/app.py --check                  # the desktop app's own check
```

- `test_panel.py`, with the agent off or the stand-in, and no model: the first run; the resume model and its schema;
  the evidence of a sentence (file and quote); an edit with a number the evidence does not hold (marked, export
  refused, undone); locks and the history; a job's fit and its schema; tailoring (resume done, cover letter needs the
  agent, interview kit done); the interview board; a posting from a link on a local page, and links that are refused;
  the tracker, reminders, the timeline and the calendar file; the stand-in reading notes, analyzing the posting and
  regenerating a sentence through src/llm.py; the safety rules; the in-process client; the schemas against the
  examples and against planted problems; the Korean table.
- `walk.py` drives Chromium. It times the first run (welcome, language, the agent off, the example's file, the first
  resume), then measures 32 states (every step of the first run, the resume, a selected sentence, an edit and an
  unsupported sentence, the profile, a fact being edited and one being typed in, the job form, the fit, the tailored job, the resume for
  the job, the cover letter without an agent, the typeset view without a PDF, the interview board and its scripts,
  the tracker's board and timeline, each inspector tab, the menu, and the agent on through the stand-in) at 2560x1440,
  1440x900 and 390x844, light and dark, Korean and English, with `tests/app/audit.js`:
  - overflow: text outside its box, text cut by a box that does not scroll, a word broken across lines, the page
    wider than the window;
  - truncated: text cut short with an ellipsis;
  - overlap: two lines of text on top of each other (text under an opaque fixed bar is hidden, not overlapping; under
    glass it counts);
  - markup: `==`, `**`, tags, entities, `{name}`, `undefined`, `NaN` or `null` on screen;
  - paths: a file path, a command or a setting name on screen;
  - contrast: text under 4.5:1 (3:1 when large) against what is behind it, glass composited over the desk.

  The audit first runs on a page with one planted defect of each kind and stops when it misses one. The last lines
  read `first run: N s from the welcome to the first resume preview (backend none)` and
  `walk: 32 states x 12 views, overflow 0, truncated 0, overlap 0, markup 0, paths 0, contrast 0`. It keeps
  `report.json` and one screenshot per view in the output folder.
- `--check` starts the server with the stand-in agent (`OFFEROWL_PANEL_AGENT=standin`) on a free port. It fetches
  `/health` and the page, adds a small text file, lets the stand-in read it through src/ingest.py, and stops. It prints
  `ok`, or one `FAIL` line per problem.

## The one-file build

`apps/desktop/build.py` builds with PyInstaller `--onefile` and has the panel, the API, the schemas, the engine (src/), the
example, the fonts and the icon inside. It also carries Node.js, the release and checksums pinned in
`apps/desktop/node/pins.json`, and the pruned typesetting libraries; the app unpacks Node.js once into the data folder. Then
the build runs the result with `--check`, which also makes the example's resume, deck and cover letter, and fails when the
check fails. `--no-runtime` leaves Node.js and the libraries out, for a quicker build that cannot make documents.
`tests/desktop/e2e.py` runs the built file on a PATH with no Docker, Node.js or Python, through the panel's API, and its
`compare` mode checks each PDF against the container's. The modules are loaded from files at run time, so the build reads their
imports and bundles every standard-library module they use. A Windows build needs Windows. Build each system's file
on that system, by hand or in CI:

```bash
python -m pip install -r apps/desktop/requirements-build.txt
python apps/desktop/build.py          # dist/Offerowl(.exe) and dist/Offerowl-<system>-<machine>(.exe, or .zip with Offerowl.app on macOS)
```

In CI, `.github/workflows/desktop.yml` does the same on Windows, macOS (Apple silicon and Intel) and Linux, with no
model (`OFFEROWL_LLM=none`): it installs the build tools, runs the panel's tests, builds the file and starts it with
`--check`, runs the end-to-end test on Linux, and keeps the files with the run. A version tag attaches them to the GitHub release (`release.yml`).

## Known limits

- The live canvas and the typeset PDF are two drawings. The PDF is the authority, and the canvas follows its layout.
- The canvas edits Korean sentences of a Korean profile; an English edition of it is made by translating again.
- The panel's language follows the browser until the first run's choice.
