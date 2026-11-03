# The panel and the desktop app

Offerowl's panel is a local web page for people who never open a terminal. The desktop app starts it, opens it in
the browser and keeps it running. Both follow docs/DESIGN.md: decisions 4 to 6 and the "Desktop app" section.

## Start it

| What | Command | Address |
|---|---|---|
| The panel, from a checkout | `python3 apps/panel/server.py --open` (or `./offerowl panel --open`) | http://127.0.0.1:8797 |
| The desktop app, from a checkout | `python3 apps/desktop/app.py` | the same panel, opened for you, with an icon in the notification area |
| The desktop app, built | `Offerowl.exe` (Windows), `Offerowl` (macOS, Linux) | the same |
| The fact review screen alone | `python3 src/ui/server.py`, or `docker compose up -d ui` | http://127.0.0.1:8798, on step 2 |

The panel needs Python 3.10 or newer and nothing else to run. Making documents (step 4) still runs in the render
container through `./run.sh`, so that step needs Docker for now (see "Open questions").

Options of `apps/panel/server.py`:

- `--port N`: another port on 127.0.0.1 (default 8797, also `OFFEROWL_PANEL_PORT`).
- `--workspace DIR`: another workspace folder. This is the "path setting" of docs/DESIGN.md. Without it the workspace
  is the data folder's `workspace/`.
- `--open`: open the panel in the browser.

The desktop app takes `--no-browser`, `--no-tray`, `--port N` and `--check`.

## The data folder

| System | Folder |
|---|---|
| Windows | `%LOCALAPPDATA%\Offerowl` |
| macOS | `~/Library/Application Support/Offerowl` |
| Linux | `$XDG_DATA_HOME/offerowl`, or `~/.local/share/offerowl` |

`OFFEROWL_DATA_DIR` names another one. It holds:

- `settings.json`: the language, the theme and the agent.
- `workspace/`: the person's files, with the layout of docs/DESIGN.md ("A user's workspace"):
  - `profile/profile.json` is built from the confirmed facts. `profile/details.json` holds the person's own fields.
    `profile/base.json` holds an imported profile.
  - `sources/` holds the material and `candidates.json`, `review.json` (kept or dropped) and `edits.json`.
  - `jobs/<job>/` holds `posting.md`, `plan.json` (the posting analysis), `status.json` (the board) and
    `resume/<lang>/` (the last edition: PDFs, DOCX, pages, checks). It also holds `submitted/<time>/`: exact copies and
    `hashes.json`, written by "Lock when submitted".
  - `.history/` holds the undo steps (50 at most).
- `logs/`. Each log is capped with one older file kept:
  - `panel.log` is the panel's own log (2 MB). Engine output that is too long for the screen goes there.
  - `app.log` is what the desktop app did (2 MB).
  - `server-console.log` is what the server printed (2 MB).
- `app.lock`: one copy of the app at a time.

## The page

The right column holds the agent card and the six steps. Each step has a status pill and one main button, and the
open one carries the red ribbon. The left column is the notebook: the resume pages, the deck slides, the cover letter
and the interview. Before the first documents it shows a draft of the profile written from the kept facts, as a
two-page spread on a wide screen.

| Step | What it does | What is sent to the agent |
|---|---|---|
| 1 Add material | Drag files in or pick them. Each file is read with src/ingest.py: text from PDF, Word and PowerPoint, OCR for scans. The agent proposes facts, and a fact whose quote is not in the file is dropped. An Offerowl profile file (`resume-profile/0.1`) is read as it is. The card says "N facts found, M to confirm". | The text of each file, in parts of up to 12,000 characters. A profile file: nothing. |
| 2 Confirm facts | One card per fact, with the line it came from and Keep, Edit and Drop. "Your details" holds the name, email, headline and the rest. Only kept facts reach the profile. Facts from files are merged with src/review.py's rules, as on the old review screen. | Nothing. |
| 3 Add a job | Paste a posting. It creates `jobs/<job>/` and runs the posting analysis (src/draft.py `task_jd`): which skill groups lead, which strengths step back, the project order. | The posting (up to 8,000 characters), and the names of the skill groups, strengths and projects. |
| 4 Make documents | Pick the language (Korean or English), the colour (navy, teal, grey), the page limit, and whether to include the cover letter. It builds through src/resume.py (`build`, `build_deck`) and the generic checks, and when src/cover.py exists, through `cover.py run`. Then it shows the pages and the page count. It also offers "Export to Desktop" and "Lock when submitted". An English edition needs the English profile; "Translate with the agent" makes it (src/draft.py `task_translate`). | The documents: nothing. The cover letter's draft and the translation send what those modules send. |
| 5 Prepare the interview | Opens the interview kit for the job in view: src/interview's own server on 8796. When nothing answers there, it first starts `src/interview/cli.py serve --job <workspace>/jobs/<job> --port 8796`. Without src/interview the step says "Coming soon". | What the interview kit lists on its own page. |
| 6 Track applications | A board with four columns: preparing, submitted, interview and result. Each card shows a date and the next step. Drag a card to move it, or use "Move to …". | Nothing. |

Every step card says what it sends. A closed card has a short tag beside its button, "Sent to the agent" in orange or
"Stays on this PC" in blue. The open card has the full line.

The page also has:

- The agent card. It shows the agent in use (Claude Code, Codex, a local OpenAI-compatible server, or off), its
  sign-in, and the account and plan, as in Sidenote's `server/agents.py`. For Claude Code it also shows the plan's
  usage. The usage comes from the address Claude Code's own `/usage` reads, with the login Claude Code keeps, once that
  address is set: `OFFEROWL_USAGE_URL`, and `OFFEROWL_USAGE_HEADER` for the one header it needs. Sidenote's
  `server/agents.py` names both. Neither is set by default, so the card shows no usage until they are. The token is
  read, never written, never logged, and sent to that address only. `OFFEROWL_USAGE=0` turns the usage off. "Sign in"
  starts the CLI's own sign-in (`claude auth login`, `codex login`), which opens the browser.
- The first-run guide. A band under the bar names the next thing to do until the first documents are made.
- Korean and English, light and dark. Both are in the bar and in the menu, and the browser keeps them.
- Autosave and undo. Every change is saved at once, and "Saved" says so. Undo (the bar, or Ctrl+Z outside a field)
  takes back the last change: a fact kept, dropped or edited, typing in a field (one step per field and pause), a job
  added, a card moved, a lock.
- No file paths or commands on screen. Files are named by the name the person gave them.
- Errors. Each one says what happened and has one fix button, for example "No agent is turned on, so the agent could
  not do this." with "Turn on the agent".

## Safety

The server listens on 127.0.0.1 only. It answers only when the Host header names this PC and its port, which stops DNS
rebinding. A write needs a JSON body and an Origin of the page itself. A file upload needs its own body type and a
header of its own, so a browser asks first and the server never says yes. These are the rules the old review screen
had. Job ids and file names are checked against fixed patterns before they touch the disk.

## Tests

```bash
python3 -m unittest tests/app/test_panel.py -v                      # the API: six steps, undo, board, lock, safety, the Korean table (seconds)
python3 tests/app/walk.py --out <folder> [--no-render]              # the browser walk with screenshots and the layout audit
python3 apps/desktop/app.py --check                                 # the desktop app's own check
```

- `test_panel.py` runs the six steps on the fictional example with the agent off. Its stand-in tests then read
  `tests/app/fixtures/notes_ko.txt` and match `tests/app/fixtures/posting_ko.md` through the real code of
  src/ingest.py, src/draft.py and src/llm.py. No model is called.
- `walk.py` drives Chromium through the six steps with the agent off: it adds the example profile, keeps, edits and
  drops facts, undoes, adds the fictional posting, makes the documents (`--no-render` skips that, the heavy part),
  exports, locks, opens step 5 and moves the job on the board. It then turns the agent on: a fake home's `claude` is
  the stand-in with a fictional account, reads the notes and matches the posting. It measures every state at
  1440x900 and 2560x1440, light and dark, in Korean and English, with `tests/app/audit.js`:
  - overflow: text outside its box, text cut by a box that does not scroll, a word broken across lines, the page
    wider than the window;
  - truncated: text cut short with an ellipsis;
  - overlap: two lines of text on top of each other;
  - markup: `==`, `**`, tags, entities, `{name}`, `undefined`, `NaN` or `null` on screen;
  - paths: a file path, a command or a setting name on screen.

  The audit first runs on a page with one planted defect of each kind and stops when it misses one. The last line
  reads `walk: N states x 8 views, overflow 0, truncated 0, overlap 0, markup 0, paths 0`. It keeps `report.json` and
  one screenshot per view in the output folder.
- `--check` starts the server with the stand-in agent (`OFFEROWL_PANEL_AGENT=standin`) on a free port. It fetches
  `/health` and the page, adds a small text file, lets the stand-in read it through src/ingest.py, and stops. It prints
  `ok`, or one `FAIL` line per problem.

## The one-file build

`apps/desktop/build.py` follows Sidenote's `desktop/build.py`. It builds with PyInstaller `--onefile` and has the panel,
the engine (src/), the example, the fonts and the icon inside. Then it runs the result with `--check` and fails when
the check fails. The engine's modules are loaded from files at run time, so the build reads their imports and bundles
every standard-library module they use. A Windows build needs Windows. Build each system's file on that system, by
hand or in CI:

```bash
python -m pip install -r apps/desktop/requirements-build.txt
python apps/desktop/build.py          # dist/Offerowl(.exe) and dist/Offerowl-<system>-<machine>(.exe)
```

The CI job, for `.github/workflows/app.yml`:

```yaml
name: app
on:
  workflow_dispatch:
  push:
    tags: ["v*"]
permissions:
  contents: read
jobs:
  build:
    strategy:
      fail-fast: false
      matrix:
        os: [windows-latest, macos-latest, ubuntu-latest]
    runs-on: ${{ matrix.os }}
    timeout-minutes: 30
    env:
      OFFEROWL_LLM: none            # no model anywhere in the build; --check uses the stand-in
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Build tools
        run: python -m pip install -r apps/desktop/requirements-build.txt
      - name: Panel tests
        run: python -m unittest tests/app/test_panel.py -v
      - name: Build and check the one-file app
        run: python apps/desktop/build.py
      - uses: actions/upload-artifact@v4
        with:
          name: offerowl-${{ matrix.os }}
          path: dist/Offerowl-*
          if-no-files-found: error
```

## Open questions

- Rendering without Docker (docs/DESIGN.md). On a PC without Docker, step 4 says "Typesetting needs Docker on this PC
  for now." with a link to Docker Desktop. The app needs the Chromium-for-PDF path the design names before it can make
  documents on its own.
- `./run.sh` is a bash script, so on Windows the typesetting path does not start even with Docker. The same change will
  fix both.
- On macOS Claude Code keeps its login in the keychain, so the card shows the account but not the plan's usage.
- The panel's default language follows the browser (Korean when the browser lists Korean first). docs/DESIGN.md
  leaves this decision open.
