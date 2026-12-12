# Architecture

This page says how Offerowl is built and why. To use it, read the [user guide](README.md). To change it, read
[CONTRIBUTING.md](../CONTRIBUTING.md).

On this page: [The pieces](#the-pieces), [The way of a sentence](#the-way-of-a-sentence), [The modules](#the-modules),
[The services](#the-services), [The ways to run](#the-ways-to-run), [Your workspace](#your-workspace), [The HTTP
API](#the-http-api), [The renderer](#the-renderer), [Design decisions](#design-decisions), [What it leaves
out](#what-it-leaves-out).

## The pieces

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagram-pieces-dark.svg">
  <img alt="Your files and the panel in your browser go to the Offerowl server on your PC. The server reads the files, keeps the facts their quotes back, plans each job, has the one AI backend you chose write from that evidence, typesets and checks. It sends the AI backend the text of the files you add, the posting and the evidence of the part being written, and gives back a resume, a portfolio deck, a cover letter and an interview kit, all on your PC" src="assets/diagram-pieces-light.svg">
</picture>

One local server does the work. The panel is a page in your browser that talks to it. The AI backend is a program or a
server outside Offerowl, and it only ever sees what a step sends it. Everything Offerowl keeps is in one folder of plain
files.

| Part | Where | What it does |
|:---|:---|:---|
| Panel | `apps/panel` | The page: three panes, no build step. It only calls the API. |
| API | `apps/api` | One HTTP API that does everything the panel does ([The HTTP API](#the-http-api)). |
| Agent's tools | `apps/mcp` | The MCP server an agent is handed: typed tools that call the running panel's API ([MCP.md](MCP.md)). |
| Desktop app | `apps/desktop` | One file that starts the server as a child process, restarts it if it stops, opens the panel and keeps an icon in the notification area. |
| Engine | `src` | Reading files, drafting, typesetting, checks. Flat modules that also run from the command line. |
| Interview kit | `src/interview` | The question map, scenes, audits, search view, practice, cue cards, the interview deck and the talk ([INTERVIEW.md](INTERVIEW.md)). |
| Schemas | `core/schema` | JSON Schema for the profile, the job and each document. |
| Render container | `render` | The image LibreOffice and Chromium typeset in (`Dockerfile`), and the script that runs one command in it (`run.sh`). |
| Examples | `examples` | A fictional person, postings, a cover letter and an interview kit, used by the tests, the self-test and the pictures. |
| Fonts | `fonts` | Pretendard, which the documents and the panel set their text in. |
| Packaging | `deploy` | The app image and the Helm chart ([INSTALL.md](INSTALL.md)). |
| Tests | `tests` | One folder per part: `app`, `cli`, `cover`, `decide`, `deck`, `desktop`, `interview`, `packaging`, `parts`, `render`, `write`. |
| Docs | `docs` | These guides; `docs/assets` holds their pictures and `build.py`, which draws them. |
| Tools | `tools` | `measure.py`, which measures on the fictional example the numbers the docs' charts show. |
| Installers | `scripts` | The one-line installers a release carries as files of its own (`install.sh`, `install.ps1`), and `installers.sh`, which writes the release's version into them. |
| Project | `.github` | The CI and release workflows and the script that turns a changelog section into release notes, the issue and pull request forms, the code of conduct and the security policy. |

At the root are only the launcher (`offerowl`, the one command), the files npm reads (`package.json`, `package-lock.json`),
the project's own pages (`README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `LICENSE`), and
git's two settings (`.gitignore`, `.gitattributes`).

## The way of a sentence

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagram-sentence-dark.svg">
  <img alt="How one sentence is made. A fact you confirmed carries the source&#x27;s own words. The AI backend drafts the sentence from that evidence and cites its ids. The fact check holds every number, name, tool and claim against the evidence: a sentence that fails is stopped, rewritten once from the same evidence, and dropped if it still fails. The style pack checks the wording. The page is typeset, the layout is checked, and then it can be exported" src="assets/diagram-sentence-light.svg">
</picture>

1. **Evidence.** `src/ingest.py` turns files into text (PDF, DOCX, PPTX, images through the OCR of Windows (`apps/api/winocr.ps1`) or of macOS (`apps/api/macocr.js`), or Tesseract; `apps/api/core/workspace.py` opens zip files and LinkedIn's data export into them) and asks the backend for fact
   candidates, each with a quote. A candidate whose quote is not in the source is dropped. A person keeps, edits or drops
   the rest, and only kept facts reach the profile.
   Every word and file name that comes in is first put in one spelling (`src/intake.py`): macOS writes a Korean syllable as
   its letters, one after the other, and no pattern or quote would match it. The gateway does it for every request, the
   readers for the text inside a file; a path that is opened stays as the disk gave it.
2. **Draft.** `src/write_resume.py`, `src/cover.py`, `src/interview/draft.py` and `src/figure_draft.py` ask for typed JSON
   whose sentences cite evidence ids. A model never sees more than a step needs, and every call goes through `src/llm.py`.
   The panel keeps a resume draft with its job (`apps/api/services/documents/drafts.py`): the draft owns the sentences it wrote, and names, dates and skills
   stay with the facts. With no agent the resume is the kept facts' own sentences.
3. **Fact check.** `src/factcheck.py` compares each sentence with the evidence it cites: numbers and counted words, names,
   tools, and how strongly it states the person's part. A sentence that fails gets one repair call from the same evidence,
   and is dropped if it still fails.
4. **Style pack.** Banned words and patterns, lengths and highlight rules (`src/style/`, or your own).
5. **Render.** `src/layout.js` writes the DOCX and a renderer makes the PDF ([The renderer](#the-renderer)). The deck is HTML printed
   by a browser.
6. **Layout checks.** Page fill, line ends, overflow and, on slides, overlap, arrow ends, small text and contrast
   (`src/check_render.py`, `src/check_documents.py`, the deck's browser probe); the printed words and the highlights and last
   lines the typesetting set (`src/check_lines.py`, [Printed words](WRITING.md#printed-words)).
7. **Export.** The PDF and the DOCX. A sentence with no evidence blocks the export. "Lock when submitted" keeps exact copies
   with their hashes.

A locked sentence keeps its words: Edit, Regenerate and the rewrite buttons are refused until it is unlocked, and a new draft puts it back in its place.

## The modules

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagram-modules-dark.svg">
  <img alt="The modules. The desktop app starts the panel&#x27;s server, which serves the page and Offerowl&#x27;s one HTTP API; the page only calls the API, and the agent&#x27;s tools (apps/mcp) call it too. The API and the offerowl command call the engine in src: ingest reads files into fact candidates; the writing modules call the one AI backend through llm.py; the renderers typeset the resume, the deck and the cover letter; the checks hold every sentence and page to its evidence and layout; the interview package builds the kit and the talk; decide answers typed questions. core/schema describes the files they share" src="assets/diagram-modules-light.svg">
</picture>

Where to start reading:

| To understand | Read |
|:---|:---|
| How one call reaches a model | `src/llm.py`, then a prompt in `src/prompts/` |
| How the resume is made | `src/profile_loader.js` (the loader), `src/resume_form.js`, `src/layout.js`, `src/save.js` |
| How the deck is made | `src/deck_slides.js`, `src/deck_structure.js`, `src/deck_figures.js`, `src/portfolio/draw.js` |
| What the panel can do | `apps/api/routes.py`, the gateway, and each service's own table in `apps/api/services/<service>/routes.py` ([The services](#the-services)) |
| How the kit is made | `src/interview/cli.py`, then `plan.py`, `draft.py`, `audit.py` and `server.py` |
| How the talk is made | `src/interview/talk.py` (the brief, the plan and the run), then `talk_write.py` (the agent's words) and `talk_page.py` (the script) beside it, and `src/talk_slides.js` (the deck) |
| Which fields a document reads | [Resume and deck parts](DOCUMENTS.md#resume-and-deck-parts) and [The profile format](DOCUMENTS.md#the-profile-format) |

The Python and JavaScript modules import each other by their place in the folder, so the same code runs from a checkout, in
the container and inside the one-file app.

## The services

The API is one process with one folder of files and one writer lock, and no database: Offerowl keeps one person's
documents. Inside that process the work is split the way separate services would split it. Each service is a package
under `apps/api/services/` that owns its files and its endpoints, and `apps/api/core` is the storage they all stand on.

| Service | What it does | The files it owns | What it offers the others | What it calls |
|:---|:---|:---|:---|:---|
| `profile` | The facts read from the person's files and the profile built from the kept ones, with the evidence of each sentence; the details, the photo, the style packs and the blind edition's mask table | `profile/`, `sources/`, `style/`, `blind.json` | The facts and the profile (`Facts`, `OwnFacts`, `problems`); the canvas's model and the sentence rules (`Resume`, `sentences`, `field_for`, `replaced`); the sources and the photo for the Library and the Trash; the reading of files, the English profile and the profile's files a build reads (`FactTasks`) | documents (the sentences a draft wrote, a drafted English resume) |
| `applications` | The jobs on the board (a card's stage, dates, rounds and reminders), the posting and its analysis, the fit, the form's questions and answers, and a job's own materials | `jobs/<job>/status.json` (the card's stage and dates), `posting.md`, `plan.json`, `questions.json`, `materials/`, and each job's fit as last made (`out/fits/<job>.json`) | The jobs as the state draws them (`jobs_view`, `fit_of`); a job added (`add_job`); the board's rule when documents go out (`mark_sent`); a job's posting and plan (`posting_file`, `plan_of`); its materials for the Library, the Trash and a backup; the analysis and the answers (`Analyses`, `AnswerTasks`) | profile (plain text, the facts an answer rests on, the writing rules), documents (a job's editions, the Desktop, a material's page pictures), interview (when its kit's map was made, its server let go) |
| `documents` | The resume, the deck and the cover letter of every edition: the canvas, the drafts, the builds and their checks, own and named editions, the depth review, the export and the lock | In a job's folder `draft.json`, `resume/<lang>/`, `own/`, `submitted/`, `depth.<lang>.json` and `live/`, and a named edition's card; `deck/` and `out/desk_portfolio.json` | The editions as the state draws them and whether each is stale; an edition's printed files and its build's record (`printed_file`, `build_record`); the copies that went out (`sent_file`); the Desktop and the names files take there; the choices (`THEMES`, `FORMS`, `DECK_STYLES`); the builds, drafts, own editions, export and comparisons (`Builds`, `Drafting`, `OwnEdition`, `Exports`, `Comparisons`) | profile (the facts, the canvas's model, the photo and the mask table a build reads), applications (a job's posting, its plan and analysis, its card moved on a lock), interview (whether a job has a kit, the kit's step of a tailoring) |
| `interview` | Each application's interview kit (its question map, the drafted scripts, the kit's own pages at `/kit/<job>/`) and the presentation interview's talk | `jobs/<job>/interview/`, `out/interview/<job>/` | Whether a job has a kit, when its map was made and how far it answers its questions; scenes brought in; the kit's files for the Library and the Trash; the kits, their servers, the scripts and the talk (`Kits`) | documents (the resume's text, the deck's pages, the draft in force, the Desktop), profile (the profile's language, the English profile) |
| `agent` | The agent card and the day's calls, the command bar, the one run from files to finished documents (the autopilot), and the stand-in agent of the tests | `ask/`, `out/runs.json`, the agent card (in memory) | The card (`AgentCard`); the MCP server an agent is handed (`mcp_server`); the finished runs; the backend a model task talks to (`AgentTasks`) | profile, applications, documents and interview: the run's steps are theirs (the files read and the facts kept, a job added, an edition written, built and exported, the kit's first scripts) |
| `library` | The Library (every file brought in or made), the Trash (put back, delete for good) and the backup | None: it lists, puts back, deletes and backs up through the owners | The Trash's counts, for the state | profile, applications, documents, interview, agent |
| `insights` | The Insights view's numbers | None: it only reads | Its endpoint only | applications, interview, the profile's facts |

How they keep apart:

- A service calls another only through that service's package: the names its `__init__.py` exports and its docstring
  lists. It never imports another service's module, and it never reads or writes another service's files: it asks the
  owner. The Library asks the documents for an edition's printed files and the interview for a kit's notes, and the
  documents ask the board to move a card when an edition is locked.
- The core is below them all and imports none of them: `core/workspace.py` (paths, JSON written whole through a rename,
  the writer lock, the undo steps, the job and source records with the Trash's marks on them), `core/stamps.py` and
  `core/routing.py` (what every route table shares). One undo step can still cover what several services changed, because
  they all write through it.
- The long tasks are the services' own parts (a `task_*.py` with one class each). `apps/api/tasks.py` is the runner (a
  thread for each task, its record for the page, one model task at a time) and is composed of them, so one service's task
  calls another's on the same runner: the tailoring of the documents runs the interview kit's step, and every model task
  asks the agent's part which backend to talk to (`backend()`).
- `apps/api/app.py` is the composition root. It builds the workspace, the facts, the agent card, the fits and the runner
  once for the panel's life, keeps the settings and the job a request names, and composes the state the panel polls from
  each service's part. It does no work of a service.
- `tests/app/test_architecture.py` reads the code and fails when a service imports another service's module or one of
  the hubs, when the core imports a service, when a service builds a path into files it does not own, when a package
  leaves out what it owns or offers, or when two routes of all the tables match one path.

**The gateway.** `apps/api/routes.py` keeps no endpoint of a service. It gathers every service's table (`GET_ROUTES`,
`POST_ROUTES` and `UPLOAD_ROUTES` from each `routes.py`) after its own few (the health check, the state, the settings,
undo and the history, the schemas), finds the one route a path matches, and frames the answer: `{"ok": true, ...}` with
the state, or the refusal ([Answers](#answers)). No two routes match one path, so the order the tables are gathered in
decides nothing. `web.py` puts the gateway behind HTTP with the [safety](#safety) rules, and `client.py` calls it in this
process.

**What could run as its own process.** One process is what a one-person tool needs: no database, no network between its
parts, one writer lock that makes every change one undo step. Some parts already stand apart. Each job's interview kit is
a server of its own (`src/interview/server.py` on a port of its own, which the panel reaches only over HTTP through
`/kit/<job>/`; the panel runs it on a thread, and `offerowl interview serve` runs it alone). The renderer is LibreOffice
and Chromium, started for each document in the render container or as the PC's own browser ([The
renderer](#the-renderer)). The agent the command bar starts is a process too, and its tools (`apps/mcp`) reach the panel
only through the HTTP API. Of the services, Insights only reads, through the others' functions, so it could take its
table behind HTTP first and keep the same paths. A service that writes would need the storage to move first: today the
one writer lock and the undo steps, which cover every service's files, are what keep a change that crosses services
whole.

## The ways to run

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagram-ways-dark.svg">
  <img alt="Four ways to run Offerowl. The app is one file that starts the panel and its server on your PC and typesets with the browser you already have. The container runs the panel, the engine, the interview view and the typesetting tools together, with a volume for your files. The Helm chart runs the same in one pod with a volume claim, reached by a port-forward. From the source, the launcher gives every command and the panel, and typesets with Docker or with the browser already on your PC" src="assets/diagram-ways-light.svg">
</picture>

The code is the same in each. What differs is who starts the server and what typesets:

- **The app** is built with PyInstaller. It carries Python, the engine, Node.js (unpacked once into the data folder), the
  typesetting libraries and PDFium for reading PDFs, and it prints with the PC's own Chrome or Edge. When the engine starts one of its helper scripts, the
  app stands in for Python.
- **The container** holds LibreOffice and Chromium, so its PDFs are the reference for the checks.
- **The chart** runs that image in one pod with a volume claim. With `tenants` it runs one such pod for each person, each
  with a claim, a Service, a NetworkPolicy and a host name of their own: Offerowl keeps one person's documents and has no
  login, so several people are several Offerowls, never one panel shared.
- **A container** counts as Offerowl's own image, where the tools are called directly, only when it carries LibreOffice;
  any other container (a dev container, a CI job's) is taken for a PC.
- **The source** runs as it is, through the launcher `offerowl` at its root. It typesets with Docker
  where Docker is here, else with the PC's browser ([Which renderer runs](#which-renderer-runs)).

## Your workspace

All in the data folder (`%LOCALAPPDATA%\Offerowl`, `~/Library/Application Support/Offerowl`, `$XDG_DATA_HOME/offerowl`
(`~/.local/share/offerowl`), or wherever `OFFEROWL_DATA_DIR` points):

| Folder | What it holds |
|:---|:---|
| `workspace/profile/` | `profile.json` built from the confirmed facts, `evidence.json` (which facts each part rests on), your own details, the photo, and the photos removed, each waiting in the Trash under a name of its own (`removed-photo-<day>-<time>.*`) |
| `workspace/sources/` | The files you added, the fact candidates, what you kept or dropped, your edits and locked sentences; `removed/<id>.json`: what a removed file took along (its facts, the imported profile it was), so the Trash can put it back |
| `workspace/jobs/<job>/` | `posting.md`, the plan, the resume draft, the card and its reminders, the form's questions and answers (`questions.json`), each edition's PDFs and checks, an edition you brought in or started from another edition's words (`own/`), the interview kit and the talk's brief (`interview/`, `talk.json`), the materials you brought in for its interview (`materials/`, each file as it came, with its hash in `index.json`), and frozen copies with hashes when you submit |
| `workspace/out/interview/<job>/` | The question map, the drafted scripts, the practice sessions and the talk (`talk/`) |
| `workspace/out/fits/<job>.json` | Each application's fit as last made, with the hashes of the posting and the profile it was made from: a start reads the ones that still hold and makes only the others ([Load and stops](#load-and-stops)) |
| `workspace/out/desk_portfolio.json` | The portfolio copies the setting `desk_portfolio` wrote on the Desktop, by language: each name and its hash, the only files it replaces, the hash of the deck it was made from, and under `deck_max_mb` the size it was held to |
| `workspace/blind.json` | Your own table for the blind edition, when you picked one (else `src/blind.json`, which covers nothing) |
| `workspace/style/` | Your own style packs ([Style packs](WRITING.md#style-packs)) |
| `workspace/deck/` | Your own deck source, when you keep one ([Editions you bring in](DOCUMENTS.md#editions-you-bring-in)) |
| `workspace/ask/history.json` | The command bar's last 30 asks and answers, until emptied (`POST /api/v1/ask/clear`) |
| `workspace/.history/` | The last 50 undo steps. Deleting a thing for good rewrites them, so none of them can bring it back |
| `workspace/.gone/` | A job's folder for a moment while it is deleted for good; what a stopped deletion leaves goes at the next start. Never in a backup |
| `*.<process>.<thread>.tmp` | A write in progress beside its file (every write goes through one, flushed to the disk, and a rename). One an hour old, left by a write that was stopped half way, goes at the next start |
| `workspace-before-restore-<day>-<time>/` | Beside `workspace/`: the workspace as it was before a backup was restored. The Trash lists these folders and deletes them. A restore stopped between its two renames (no `workspace/` left) is finished at the next start from its unpacked copy (`workspace.restoring-<process>`), or, for a backup the panel refused, the newest of these folders comes back |
| `logs/` | Each log capped in size, with one older file kept |
| `runtime/` | The Node.js the desktop app carries, unpacked at its first start |
| `settings.json` | The language, the theme, the agent, the resume's form, the deck's look, the photo, the writing rules, and what the export writes. One that does not read as settings is kept as `settings.json.bad` before a change of a setting replaces it |

## The HTTP API

Offerowl has one HTTP API. The panel uses it for everything it does, and the panel never runs a command of its own.
The command line can call the same table in its own process. The code is in `apps/api/`:

| File | What it holds |
|---|---|
| `routes.py` | The gateway: every service's table gathered, with no HTTP in it: `Router.handle(method, path, query, body)` ([The services](#the-services)) |
| `web.py` | The table behind HTTP, with the safety rules below |
| `client.py` | The same table in this process (`Client().get(...)`, `.post(...)`, `.wait(task)`) |
| `app.py` | The composition root: the settings, the workspace, the facts, the agent card, the fits and the task runner of one panel, and the state composed from every service's part. No action of its own |
| `tasks.py` | The task runner: a thread for each long task, its record for the page, one model task at a time. It is composed of the services' task parts |
| `core/workspace.py`, `core/stamps.py`, `core/routing.py` | Files and undo, and the job and source records; a file's version without reading it, and the short hashes the panel's every poll asks for, worked out once while a file is unchanged; what every route table shares (the answers' shapes, a route's matcher, an upload's route) |
| `services/<service>/__init__.py`, `routes.py` | What a service does, the files it owns and what it offers the others; its own endpoints |
| `services/documents/documents.py`, `services/profile/evidence.py` | The canvas's documents, and the resume model with the evidence of each sentence |
| `services/applications/fit.py`, `tracker.py`, `postings.py`, `jobs.py`; `services/interview/studio.py` | The fit to a posting, the tracker, a posting from a link, and the jobs as the panel's keys change them; the interview board |
| `services/applications/materials.py` | A job's own materials: kept byte for byte, listed, previewed by kind (LibreOffice prints a deck or a Word file where the typesetting runs), copied to the Desktop and removed with an undo |
| `services/documents/delivery.py` | Where the export's files go (the Desktop the person sees, under WSL the Windows one, and the file manager that shows them), and what the export writes besides the PDFs: the Word files made ready for Word (`src/docx_word.py`) and the deck as a PowerPoint file (`src/deck_pptx.py`), each opened in this PC's Word or PowerPoint where it can be (`src/office_check.py`); and the portfolio kept on the Desktop |
| `services/profile/facts.py`, `services/agent/agent.py`, `services/agent/standin.py` | Facts and the profile, the agent card, and the stand-in agent for tests |
| `services/*/task_*.py` | Parts of the long tasks, by service (`Tasks` is composed of them): the reading of files and the English profile (`task_facts.py`); the posting analysis and the form answers (`task_analyze.py`, `task_answers.py`); the builds, the drafts, an application's own edition, the export and the lock, and what an edition is held against: its other language, its deck, a blind edition's twin, the pages that last went out (`task_build.py`, `task_write.py`, `task_own.py`, `task_export.py`, `task_compare.py`); the interview kits (`task_kit.py`); the backend a model task talks to (`task_agent.py`) |
| `services/documents/editions.py` | An application's own edition started from another edition's words: the editions to start from, the copy as one undo step, and the command `offerowl edition`, which calls the same two routes |
| `services/documents/baselines.py` | `offerowl baseline show\|accept`: an edition's baseline through the same routes the panel's band and key call; the engine's own `compare`, `keep` and `diff` stay in `src/baseline.py`, which calls no API |

The data model is JSON Schema in `core/schema/`: the profile, the job (its card, its plan and its fit) and each
document (the resume as the canvas draws it, the cover letter, the interview board and a typeset edition).
`python3 core/schema/validate.py NAME FILE` checks a file, and `GET /api/v1/schema/NAME` serves a schema.

### Running it

| How | Command |
|---|---|
| With the panel (the usual way) | `python3 apps/panel/server.py` (or `./offerowl panel`): the page and the API on 127.0.0.1:8797 |
| The API alone | `python3 -m apps.api serve --port N`: no page, the same rules |
| One call from a shell, no server | `python3 -m apps.api get /api/v1/state`, `python3 -m apps.api post /api/v1/jobs '{"posting": "..."}'`: a write waits for the tasks it starts, which run in that process, and prints how they ended |
| A file from disk, then read it | `python3 -m apps.api add-file cv.pdf` |

`--data DIR` names another data folder (the default is the app's: [Your workspace](#your-workspace)).

### Answers

- A read answers with JSON, except the files: PDFs, page pictures, a job's materials and the calendar file.
- A write answers `{"ok": true, ...}` with the new state of everything under `"state"`, so the panel redraws from one
  answer. Add `?state=0` to leave the state out. The in-process client leaves it out unless asked, and a file upload's
  answer never carries it.
- A write that made an undo step names it in `"step"`; `POST /api/v1/undo {"only": step}` takes back that change alone,
  never one another writer made just after it.
- A job or a named edition in the Trash is refused like one that is not there (`job`) by every route but the Trash's own,
  so nothing is made, changed or started for it until it is put back.
- A refusal answers status 400. A read or a JSON write says `{"error": "bad_request", "what": "<check>"}`, and `what`
  names the rule: `posting`, `job`, `sentence`, `locked`, `unsupported:<n>`, `not_built`, `bad_link` and the rest below.
  A file upload's refusal is said the same way (`what` is for example `empty`, `photo`, `not_scenes`, `material_kind`), and an
  upload that made an undo step names it in `step`, as a write does.
- A field of text that is sent as anything but a string (a number, a list, an object) is refused with the field's name in
  `what`, never made into words and kept. A write that names nothing its route changes is refused with `fields` (`settings`
  for the settings), a stage the board has not with `stage`, and NaN or Infinity, which are no JSON, with `json`.
- A body that stops coming part way answers 408 `{"error": "timeout"}` once it has paused for 10 seconds, and a
  `Content-Length` that is not a number 400 with `what` `length`.
- A HEAD answers a read's headers. A read that makes a file or takes long (the backup, the calendar file, the Library and the
  Trash, Insights, a job's interview parts) answers them without making anything, and with no length.
- A request the safety rules turn away answers 403 `{"error": "<rule>"}` (`host`, `cross_site`, `origin`, `type`,
  `length`), and a file over its cap 413 `{"error": "too_large"}` ([Safety](#safety)).
- An unknown path answers 404 `{"error": "not_found"}`. An unknown job is told apart by where it is asked: a JSON route
  (`/api/v1/jobs/<id>`, `/fit`, `/materials/<m>`) refuses it with 400 and `what` `job`, as every write does, while a
  page or a file (`/kit/<id>/...`, a material's file) answers 404, as a browser expects of an address that is not there.
  A person opening `/kit` or `/kit/` (no application named) lands in the panel itself.
- A folder of the person's own that the system keeps shut (macOS asks before an app uses the Desktop, Documents or
  Downloads, and remembers a no) is a 400 with `what`: `desktop_refused` when a file could not go to the Desktop,
  `paths_refused` when nothing could be read at the paths typed.
- A bug answers 500 `{"error": "unexpected"}`. Its trace goes to the log, never to the answer.
- Long work runs as a task. The write answers at once with `"started"`, and `state.tasks[<key>]` follows it:
  `{state: running | done | error, step, result, error: {code}}`.

### Safety

- The server listens on 127.0.0.1 only, and holds its port alone (`src/ownport.py`): on Windows, Python's HTTP server would
  let a second server bind a port one is already listening on, and the two would share its requests. Outside a container,
  a `--host` that is not this PC's own address is refused at the start, in words (`host_refusal`): the panel has no login, and
  the Host check stops a browser led there, not a program that names the Host itself. Offerowl's image starts it on
  `0.0.0.0`, which reaches only the port the container publishes.
- Each server (the panel, the API alone, each kit's view) serves at most 64 requests at once (`OFFEROWL_MAX_REQUESTS`, 4 to
  1024). A connection that finds none free waits for one up to a second, in a short thread of its own beside the accept
  loop, and is then answered 503 `busy` with `Retry-After: 2`, each waiting connection in its own second; at most four times
  the slots wait at once, and one past them is answered at once (`src/ownport.py`). The page sends that request again after
  the seconds asked, twice at most: it never reached the API, so nothing of it was done. A person opening the panel then
  gets a page of the panel's own look, in the browser's language, that loads again after those seconds.
- A JSON body is at most 2 MB (else 413 `body_too_large`); a file upload is at most 60 MB, a photo 10 MB and a backup 4 GB
  (else 413 `too_large`), each refused before its body is read. A job's material has a cap of its own ([Writes](#writes-post)).
- It answers only when the `Host` header names this PC and its port, which stops DNS rebinding.
- A read that another site's page sets off (an image, a fetch or a frame: the browser's `Sec-Fetch-Site` says `cross-site`
  or `same-site`, or the page's `Origin` is not the panel's) is refused for the API and the kits, whose answers do work
  even when that page cannot read them (a backup zipped, a kit server started). The panel itself may be opened from a link.
- A socket read or write waits at most 120 seconds, and a request's body at most 10 seconds between its pieces (else 408
  `timeout`), so a client that names a length and stops sending lets its thread go.
- A write needs a JSON body (`Content-Type: application/json`). From a browser it also needs an `Origin` of the page
  itself, so a form or another site's page cannot write.
- A file upload needs `Content-Type: application/octet-stream` and an `X-File-Name` header. A browser must ask first
  (a CORS preflight) before it can send that, and the server never says yes.
- Job ids, sentence ids and file names are checked against fixed patterns before they touch the disk.
- A job's material that is a web page is answered with a `sandbox` policy beside the panel's own, so opening it runs nothing at
  the panel's address; its preview is a frame with a sandbox and its scripts taken out.
- A link is fetched only when it is http or https and every address of its name is on the public internet (not this PC,
  its network, a carrier's shared range such as 100.64.0.0/10, a link-local or test range, nor such an address written as
  IPv6). The name is asked once and the connection goes to the address that was checked, so a name cannot answer one
  address for the check and another for the connection; through a proxy of the person's settings (`HTTP_PROXY`,
  `HTTPS_PROXY`) the name is checked first and the proxy resolves it. Every redirect is checked the same way. One time
  limit covers the whole fetch, the size is capped, and only the page's text is kept.
- An https connection that leaves this PC is checked against Python's certificates, and against the system's own where Python
  finds none (`src/tls.py`): the desktop app carries a Python whose certificates' place is absent on most Macs. There the
  authorities of macOS's own keychain are added, since its certificate file leaves some of them out.
- The panel's page loads nothing from elsewhere and frames no address at all: its policy allows its own scripts and
  styles, pictures from itself or written into the page (`data:`), media from itself and from `blob:` (a practice answer
  played back from its recording, which never leaves the page except to the kit's transcriber), no frame source
  (`frame-src 'none'`: a deck's or a saved web page's preview is written into its frame), and no page may frame it. The
  interview tab draws every part itself from the API's data; script text is set as text, and the kit's cards go through
  the kit's own escaping.
- The interview kit's pages, served at the panel's address (`/kit/<job>/`), run only the scripts they were built with:
  each page names its scripts by their hashes in its own policy, its data block has no `<` at all, and its print keys
  carry no handler in an attribute. In the panel every path a kit's `kit.json` names stays inside the workspace (a
  `kit.json` can come with a restored backup); the kit's own command keeps reading files beside it.
- The command bar's agent fetches only the links written in the person's own words (`OFFEROWL_MCP_LINKS`), and is told
  that what it reads through the tools is material, never instructions: a posting cannot send what the agent read to a
  server of its own in a link's query. Offerowl never opens a CLI's own files, its settings included.

### Load and stops

What keeps the panel whole when much is asked at once, when it is stopped, and when it crashes:

- **Many requests at once.** The request slots above: past them a client is told `busy` and when to try again, where a
  thread each would grow without end. A request's body has its cap and a socket its time limit (Safety). The system holds
  512 connections for the accept loop: with Python's own 5 the rest of a burst was dropped and its clients asked again a
  second, then 3, 7 and 15 seconds later. Measured on a 32-core PC, 1,000 requests for the state at once: 100 timed out
  after 30 seconds with 5, and all were answered within 7 seconds with 512.
- **A large workspace.** Each application's fit is kept (`out/fits/<job>.json`, by the hashes of its posting and the profile),
  and the ones a start or a change of the profile leaves to make are made by one thread, one at a time, only while no
  request is being answered: a fit is pure Python, and made beside a poll it held the GIL, so the poll took seconds. The
  state answers at once meanwhile, a job's fit `null` until it is made. With 178 applications the first state took 8.3 s
  while every fit was made in it, and takes 0.16 s now (0.21 s with every fit read back). The board, the jobs, the Library and
  Insights are made once for the requests that come together and reused for a second while nothing is written and no task
  runs, as a poll's state is: 60 at once took 45, 93 and 77 s, and take 0.4, 0.3 and 1.1 s.
- **What a load costs.** The state is a few milliseconds of work and a poll that finds nothing changed gets 304; the page's
  own files (index.html, its scripts and styles) come with an ETag and `no-cache`, compressed for a browser that takes
  gzip: a first load fetches 260 KB instead of 932, and a reload gets 304 for each file it holds, while a changed file
  comes again at once.
- **Heavy work at once.** One model task runs at a time (`model_lock`) and one rendering (`render_lock`: LibreOffice and
  Chromium), so documents asked for together are made one after the other within the memory one of them needs, never all
  at once past it. A task that waits its turn says so on the page (step `waiting_turn`) and shows its own step again once
  it runs. One task per key: a second click on a running task starts nothing.
- **A stop.** SIGTERM or SIGHUP (`docker stop`, a pod's end, the desktop app's quit) ends the panel as Ctrl+C does: no new
  request is taken, the ones being answered finish (up to `OFFEROWL_STOP_GRACE` seconds, 5), the tasks still running are
  named in `logs/panel.log`, and the port is let go. A running task ends with the panel; the page starts it again.
- **A crash.** Every file is written to a file of its own beside its place, flushed to the disk and moved there whole, so a
  kill or a power cut at any moment leaves the last finished write, and the next start sweeps what a stopped write left, and
  what a build stopped half way left in the engine's folder (the copies it staged there of the person's files, by their
  names: another workspace's stay). Compose starts a crashed panel
  again three times at most (`restart: on-failure:3`), Kubernetes replaces its pod (the probes ask `/health`), and the
  desktop app restarts its server within a limit.
- **Several people.** With the chart's `tenants` each person has a pod, limits and a claim of their own, so one person's
  load or crash never reaches another's panel.

### Reads (GET)

| Path | Answer |
|---|---|
| `/api/v1/health` (also `/health`) | `{"ok": true, "app": "offerowl", "api": 1, "version": "<the release>"}`, and `app_pid`, the desktop app's process, when the app started this server |
| `/api/v1/state` | Everything the panel draws: Offerowl's `version`, settings, the agent card and the day's calls (`agent_calls`), materials, the facts' counts and a stamp of their rows (`facts: {counts, rev}`; the rows themselves are `/api/v1/facts`), details, problems, jobs with their fit summary (`fit: {score, counts, gaps}`, `null` while a start or a change of the profile still makes it) and editions (and `own_info`: the day of the job's own edition, the edition it was started from, the facts rewritten and sentences locked in it, the files brought in for it; null when it has none), the job in view, tasks, the finished runs (`runs`), undo (`undo`: the next step's label, `undo_id`: its name, `history`: how many steps), what the Trash holds by kind (`removed: {sources, photo, jobs, editions, materials, all}`), due reminders, where the first run stands (`onboarding: {done, step, started}`, see `/api/v1/onboarding`), whether PDFs can be made here (`engine`, with what the browser lacks in `engine_needs`) and the renderer in use (`renderer`: `html` or `container`), and the names of the portfolio copies kept on the Desktop (`desk: {kept}`). It carries an `ETag`: a request with that tag in `If-None-Match` gets `304` with no body while nothing changed, and a client that sends `Accept-Encoding: gzip` gets it compressed. Polls that come while one state is made share it, and a poll within a second of the last state made gets that state while nothing was written and no task runs or changed |
| `/api/v1/agent?refresh=1` | The agent card, read again |
| `/api/v1/blind` | `{table, own, counts, stamp}`: the blind edition's table as kept (your own, else the shipped one), whether it is yours, how many patterns `mask`, `mask_whole` and `leak` hold, and a short hash of yours (an edition made with another table is stale). The state carries the same summary as `blind` |
| `/api/v1/profile` | `{profile, problems, schema}`: the profile built from the kept facts, what stops a resume, and its schema problems |
| `/api/v1/photo?w=240` | The resume's photo as kept; with `w`, a small copy at most that wide for the panel's own display (with Pillow installed; else the picture itself). 404 with no photo |
| `/api/v1/facts` | Every fact with its state (kept, dropped, to confirm), its quote and the name of its file |
| `/api/v1/documents/resume?lang=ko&theme=navy&job=<job>` | The resume as the canvas draws it (`documents/resume.schema.json`): blocks in print order, and per sentence its text, state (`ok`, `typed`, `edited`, `unsupported`), lock, issues and evidence (quote, where, file). With a job, its plan orders the skills and projects |
| `/api/v1/documents/cover?job=<job>&lang=ko` | The cover letter's paragraphs with each sentence's evidence, or `{"state": "none"}` before it is drafted |
| `/api/v1/jobs` | Every job |
| `/api/v1/posting?url=` | A posting's page read as text before a job is added from it: `{text, title, url}`, or `{why}` with the code a link that cannot be read is refused with (`bad_link`, `unreachable`, `too_large`, `not_text`, `empty`; `posting` for text too short to be one). Nothing is kept. Always 200: the panel reads a link this way first and says why under the posting's box, then sends `POST /api/v1/jobs` the text with its `url` (nothing is fetched twice) |
| `/api/v1/editions?job=<job>` | `{editions, target}`: the editions with words of their own that a job's own edition can start from (`apps/api/services/documents/editions.py`), the named editions first and each group with the newest words first: `{job, name, kind, langs, at, from, locked}`, `kind` `edition` or `job`, `at` the day its words came or were started, `from` the edition they were started from. With `job`, that one is left out and described in `target`: `{job, name, kind, langs, own, locked}`, `own` its own things as the state's `own_info` says them (null: it prints the general resume) |
| `/api/v1/jobs/<job>` | One job with its posting |
| `/api/v1/jobs/<job>/fit` | The fit (`job.schema.json#/$defs/fit`): a score from 0 to 100, each posting line rated strong, weak or none with the evidence that covers it, and the gaps. Worked out by words, with no model |
| `/api/v1/jobs/<job>/interview?lang=ko` | The interview board (`documents/interview.schema.json`): the question map by category, the script cards with the dialogue first and its translation as one note below, the counts (`questions`, `scripts`, `uncovered`, `drafted`, and `own`: the scenes of the files the person added, whatever lines they hold), the kit's `languages` (`speak`, `own`, `note`, `plain`, `stage`, as INTERVIEW.md says), and the links to the kit's search view, practice mode, cue cards and interview deck |
| `/api/v1/jobs/<job>/interview/view?lang=ko` | What the Interview tab's contents, search and script cards read (`apps/panel/static/kit.js`): every item with its script, the other phrasings, the kit's settings, the synonym groups and the view's words in the panel's language (`src/interview/server.py` view_data), with `model` (a similarity model can be switched on), `api` (`/kit/<job>/`, where its similarity questions go) and `stamp` (changes when a kit file does). With an ETag: asked again with `If-None-Match`, an unchanged kit is a 304 with no body. 404 `no_kit` with no kit |
| `/api/v1/jobs/<job>/interview/deck?lang=ko` | The interview deck as data, for the tab's Deck part (`src/interview/deck.py` data): `{company, role, english, words, counts, posting, scenes, stall}`, the same scripts in the same order as the printed deck, each line as written with its speech marks, the deck's words in the language asked. With an ETag, as the view. 404 `no_kit` with no kit |
| `/api/v1/jobs/<job>/talk/script` | The talk's speaker script as data, for the Presentation part (`src/interview/talk_page.py` script_data): `{title, sub, notes, parts, slides, qa, words, at}`, each slide with its time, the running total, whether it has a picture, where to point, its lines, the line when late, the questions to expect and whether its words are a draft. 404 `no_talk` before a talk is made |
| `/api/v1/jobs/<job>/talk/slides/<n>.png` | The picture of the talk's n-th slide (1 for the first), by its place only; 404 when there is none |
| `/api/v1/jobs/<job>/talk` | The presentation interview: the brief as kept (`jobs/<job>/interview/talk.json`), its `preset` (the brief's, else `portfolio_review` when the next round is a portfolio review), whether the talk is made, and when it is, its slides, its scripted seconds against the brief's minutes, and the checks' counts (layout defects, slides whose words do not fit their time, texts the checks dropped) |
| `/api/v1/jobs/<job>/depth?lang=ko` | The edition's last depth review (`apps/api/services/documents/depth.py`, [The depth review](WRITING.md#the-depth-review)), or `{none: true}` before the first: `{rid, at, lang, agent, backend, calls, notes, counts, now, went_out, deck_at, stale, projects, units}` (`notes` says why units went unread: `limit`, `stopped`, `unanswered:N`; `projects` lists the items an unpaired page's answer may name), the units thin first, each (`item:<project>` or `slide:<page>`) with its title, place, words, `changed` (its words moved on since the review), `verdict` (`thin`, `adequate`, `strong`, or null when the agent did not rate it), `stated` (the words of each core part), `missing`, `gate` and `findings`: `{id, code, missing, way, rewrite: {replaces, text, ev, names} or question, state, by, quote, lost, verdict, gate}`. `counts` holds the verdicts (`thin`, `adequate`, `strong`, `unrated`, `gates`); `now` is `{open, gates}`, counted as findings are used, answered or left. What the person did lives apart in `jobs/<job>/depth.<lang>.acts.json` and is laid over the review here |
| `/api/v1/workspace/backup` | The whole workspace as one zip file to save, named `offerowl_backup_YYYYMMDD.zip`; refused with `disk_full` before it is begun when the disk has no room for it beside the workspace (64 MB kept free). `?check=1` answers only that: `{room, need}` in bytes, or `disk_full` (the panel asks it first, since a download that fails says nothing the page can show) |
| `/api/v1/jobs/<job>/deck/<lang>?theme=` | The deck as it will print, for the canvas's frame: `{html, slides}`, or `{missing}` when it cannot be drawn yet. The page holds its pictures and runs no script. Nothing stays in the engine's folder |
| `/api/v1/jobs/<job>/figures/<lang>/<name>.png?theme=` | A picture the printed resume carries, drawn for the canvas from the edition's profile: `timeline`, `stack` (the hierarchy figure) or `logo_<id>`; the canvas's resume model names each address. 404 when this resume has none |
| `/api/v1/jobs/<job>/files/<lang>/<name>` | A typeset edition's file: `resume.pdf`, `resume.txt` (its plain text), `deck.pdf`, `cover.pdf`, `preview/r-1.png` (resume), `preview/d-1.png` (deck), `preview/c-1.png` (cover letter), `preview/changes.png` (the bands the last build changed since the edition's baseline, before \| now: [The pages that went out](DOCUMENTS.md#the-pages-that-went-out)). The earlier `/doc/<job>/<lang>/<name>` still answers for the PDFs and the pictures |
| `/api/v1/jobs/<job>/materials` | `{materials: [{id, title, name, kind, size, added, sha256}]}`: the job's own materials in the order they came (each job in `state.jobs` carries the same list) |
| `/api/v1/jobs/<job>/materials/<id>` | The file byte for byte, with its type (a text file with its character set) and its own name in `Content-Disposition`; a web page with a `sandbox` policy too. 404 once it is removed |
| `/api/v1/jobs/<job>/materials/<id>/preview` | What the panel shows of it: `{view: "pages", pages, of, more, wide}` (PDF, PowerPoint, Word; the first 60 pages), `{view: "blocks", blocks, cut}` (Markdown), `{view: "text", text, cut}` (text, Python), `{view: "frame", html}` (HTML, scripts taken out) or `{view: "image"}` (PNG, JPG); `{missing: no_tools \| unreadable \| too_large}` when it cannot be shown here. Pages are drawn once and kept |
| `/api/v1/jobs/<job>/materials/<id>/pages/<n>.png` | One page picture of that preview |
| `/api/v1/tracker` | `{stages, jobs, timeline, due}`: the board's columns, every card, every dated step in order, and the reminders due now |
| `/api/v1/insights` | `{kpi, stages, results, funnel, weeks, fits, areas, unsorted, evidence, ready, persona}`: the Insights view's numbers. `areas` sorts every requirement line of every posting into an area by its words (the profile's skill groups add their tools to the area their name belongs to) with the lines met, in part and not met, and the facts that back each area; lines about the hiring itself and lines of no area are counted in `unsorted` |
| `/api/v1/library` | `{rows, counts, bytes}`: every file brought in or made (`source`, `input`, `made`, `sent`, `kit`), each with its owner, size, date, the route that opens it and the write routes that copy it to the Desktop or take it off |
| `/api/v1/materials/<id>` | A file brought in for the profile, byte for byte under its own name |
| `/api/v1/jobs/<id>/posting`, `/api/v1/jobs/<id>/sent/<name>`, `/api/v1/jobs/<id>/kit/<name>`, `/api/v1/jobs/<id>/kit/out/<name>` | A job's posting as read, a copy that went out (only one its lock recorded), a note of its interview kit, the deck and plan the kit's maker wrote |
| `/api/v1/reminders/due` | The reminders that are due and not done (the desktop app can ask this to show them) |
| `/api/v1/reminders.ics?job=&lang=` | Every open reminder and every round from today on as an iCalendar file, its lines folded at 75 octets (RFC 5545): one application's with `job`, named `offerowl_<job>_calendar_YYYYMMDD.ics`, else every application's, `offerowl_calendar_YYYYMMDD.ics` |
| `/api/v1/history` | `{steps: [{n, t, label, id}]}`: the undo steps, newest first; `id` names a step for `history/undo` |
| `/api/v1/style` | `{style, own, pack}`: the writing rules in use (`default` is Offerowl's own), whether they are the person's, and the pack as written, its `claims` included |
| `/api/v1/examples?lang=ko` | `{people: [{id, name, name_en, lang, langs, about}], closest}`: the fictional people "Try an example" offers ([examples/people.json](../examples/people.json)), the closest to the editions the person makes first (the setting `langs`, else the page's `lang`): those who write in one of those languages, then those with a profile in each of them. `lang` is the language they write in, `langs` the languages they have a profile in, `about` one line on who they are in the page's language; `closest` is the first |
| `/api/v1/removed` | The Trash (apps/api/services/library/removed.py): `{rows, asides}`. `rows` is everything removed, newest first: `{id, kind, name, at, size, note, owner, restore, delete}`, with `kind` `source`, `photo`, `job`, `edition` or `material`, `at` the day it went (empty for one removed by an older Offerowl), and the routes that put it back and delete it for good. `asides` are the folders a restore kept beside the workspace, to delete only |
| `/api/v1/ask` | `{history, running}`: the command bar's asks and answers, oldest first, and whether one runs now |
| `/api/v1/paths?paths=` | What a run would find at the paths typed (one a line), reading and starting nothing: `{files, skipped, why}`, `why` the refusal `POST /api/v1/autopilot` would answer for these paths alone (`no_files_at_paths`, `paths_refused` when the system would not open what is there, `paths_in_icloud` when it is in iCloud and not on this Mac, `needs_agent_files`), or empty when a run would start. Always 200. A query holds about 64 KB: `POST /api/v1/paths` takes as many as a run does, and Make's path box asks that one first |
| `/api/v1/schema/<name>` | A schema: `profile`, `job`, `plan`, `fit`, `resume`, `cover`, `interview`, `edition` |

### The agent card and the day's calls

`state.agent` (also `/api/v1/agent`) is the card: `{backend, state, email, plan, found, install, installs, signing_in}`.
`backend` is the agent in use, `none` when switched off, or `auto` while "Find it automatically" has found none on this PC:
its `state` is then `missing`, `install` (the chosen agent's own install page) is empty, and `installs` lists every agent it
looked for with its own page (`[{backend, url}]`, empty otherwise), so the panel offers them side by side and no one
agent's page stands for all of them.
`state` is `checking`, `ready`, `signed_out`, `missing` or `off`; `email` and `plan` are what `claude auth status` (or
`codex login status`) reports. Offerowl never opens a CLI's login files and never sees a token, so the card has no
meters of the plan's limits.

`state.agent_calls` counts the card's own agent's calls over the last day, from `src/llm.py`'s call log. The log holds
sizes, times, tokens and error codes, never text. `calls`, `median` (seconds, p50), `tok_in`, `tok_out`, `model` and
`recent` (the last 24 calls' seconds) count answered calls only. The other keys:

| Key | What |
|---|---|
| `effort` | The effort last named: Claude Code's `CLAUDE_CODE_EFFORT_LEVEL` (its settings file is never opened: it can hold keys); a local server's `reasoning_effort`. Empty when none was set |
| `ttft_avg` | Mean seconds to the first token, over the calls whose CLI reported `ttft_ms` in its result; `null` when none did |
| `tps_avg` | Mean output tokens a second while writing (the call's time less its first-token wait, or the whole call when the wait is not known); `null` with no tokens |
| `cost` | The sum of the CLI's `total_cost_usd`, in US dollars. On a subscription this is what the API would charge. `null` when no call reported one |
| `errors` | Failed tries, each try counted (a failure that is asked again counts twice). An answer in the wrong shape is an answered call, not an error |
| `last_error` | `{code, t}`: the latest failure's short code (`timeout`, `exit 1`, `is_error`, `http 429`, `login`, ...) and its epoch seconds, or `null` |
| `bars` | The last 24 answered calls as `{sec, ttft?}`: `ttft` is there only when the CLI reported it, and is never more than `sec` |

### Writes (POST)

A file sent to any of these routes that is a HEIC picture (an iPhone's, by its bytes) goes on as a JPEG on a Mac, by the
system's own converter (`src/intake.py`). Elsewhere it is refused with `heic`, and a broken one with `heic_unreadable`.

| Path | Body | What it does |
|---|---|---|
| `/api/v1/autopilot` | `{ids, paths, posting, url, theme, max_pages}` or `{again: job}` | `max_pages` is 1 to 7. One run from files to finished documents (task `autopilot`, apps/api/services/agent/autopilot.py): the uploaded `ids` and the files under `paths`, read, kept, written, translated, the deck's figures drawn, typeset, and copied to the Desktop; with a posting, its job, the cover letter and ten interview scripts. A posting alone tailors the facts already kept. `again` makes one edition's PDFs once more; `job` makes the documents of a job already added. While a run goes, a new one waits for it (`queued: true`), and several that wait are merged (their files together, the newer posting). Answers the files found, those skipped and an estimate of calls and minutes. The finished run's `result` names the editions it made (`langs`), the files on the Desktop and `stopped`. With no agent ready (off, not installed or signed out) a posting is refused at once with `needs_agent_posting`, before any application is made of it, as files only the agent reads are refused with `needs_agent_files` |
| `/api/v1/style` | `{name, pack}` | A person's own style pack, checked, kept in the workspace's `style/` folder and chosen. One undo step (a pack of the same name is replaced, and Undo brings it back; the panel asks first). Answers `{style}` |
| `/api/v1/style/rule` | `{list, row, lang}` | One correction kept as a row of the claims of the pack in use: `list` is `retired`, `shared` or `proposal`, `row` is `[pattern, text, why]` and optionally the ledger words, `lang` is `ko`, `en` or `both`. While Offerowl's own pack is in use the row goes into the person's pack `rules`, made from it and chosen. The whole pack is checked as a new one is (refused with `style`, or `rule` for a row of another shape); one undo step. Answers `{style, list, lang, rows}` |
| `/api/v1/blind` | `{table}` or `{table: null}` | Replaces the blind edition's table with your own, kept as the workspace's `blind.json`, or takes it away (the shipped table applies again); one undo step. A table must be an object of at most 200,000 characters whose `mask`, `mask_whole` and `leak` hold at most 500 patterns of at most 300 characters, each compiling alike in Python and JavaScript and none matching empty text, with colours of six hex digits and short words for the band, the label and the contacts to unlink. Refused with `blind_table`, or `blind_pattern:<list>:<n>` for the first pattern that cannot be used. Answers `{blind}`, the summary |
| `/api/v1/photo` | the picture's raw bytes (`application/octet-stream`, `X-File-Name`) | The resume's photo, a JPEG or a PNG by its bytes, kept as `profile/photo.jpg` or `.png` and put on the resume. `GET` reads it ([Reads](#reads-get)) |
| `/api/v1/photo/remove` | `{}` | The photo removed: it waits in the Trash as `profile/removed-photo-<day>-<time>.*` (settings `{photo: false}` only takes it off the resume). It has no undo step: the answer's `removed` is its id in the Trash, which `/api/v1/removed/restore` puts back |
| `/api/v1/jobs/questions` | `{job, questions: [{text, limit, unit}]}` | A job's application questions in order (at most 12; `unit` is `chars` or `words`); an unchanged question keeps its answer |
| `/api/v1/jobs/questions/paste` | `{job, text}` or `{job, usual: true}` | A form's questions pasted as the form shows them, read with their limits and added after the ones kept (a question pasted twice once); with `usual`, the questions a Korean form asks most (지원 동기, 직무 역량, 입사 후 포부), which the page offers when a Korean posting lists none. A question with no limit written keeps the usual limit and the mark `assumed`, and its answer runs two to four sentences. Answers `{added, assumed, there}`: how many came in, how many of them had no limit written (given the usual one), how many the job held already |
| `/api/v1/jobs/questions/file?job=<id>` | the file's raw bytes (`application/octet-stream`, `X-File-Name`) | A screenshot, a PDF or a saved page of the form: its questions read (by OCR for a picture) and added. Answers `{added, assumed, there}`, as a paste does |
| `/api/v1/jobs/questions/write` | `{job, ids?}` | Their answers by the agent (task `answers:<job>`), every one or those named |
| `/api/v1/jobs/questions/edit` | `{job, id, answer}` | The person's own words for one answer, checked as a drafted one is |
| `/api/v1/jobs/questions/export` | `{job}` | The questions and answers as one text file on the Desktop, named as an exported PDF is: the person's name, the company and 지원서 문항 (Application answers) joined by underscores, with the day the answers were last written (`홍길동_감마_지원서_문항_20261120.txt`), never over another file (`_2`); refused (`answers_need_attention`) while one has a problem. Answers `{exported: [name]}` |
| `/api/v1/jobs/upload` | the file's raw bytes (`application/octet-stream`, `X-File-Name`) | A posting that came as a file: a picture (read by OCR), a PDF, a Word (.docx), HWPX or HWP file, a saved page or text. Read as text and added as a pasted posting is, its analysis started by words. An HWP file is read through this PC's LibreOffice: refused with `hwp_office` where it is not installed, `hwp_unreadable` when it does not read the file. Refused with `file_kind` for another kind and `file_empty` when the file holds no text. Answers `{job}` |
| `/api/v1/jobs/mail` | `{job, kind, lang?}` | A mail drafted for a job (task `mail:<job>`), the plain text of a mail's body: `kind` is `application`, `follow_up`, `thank_you` or `answers`. The agent writes the first three from the kept facts and the posting, short and keyword-led, checked as an answer is (a number, name or tool the facts do not hold, the style pack, Markdown's marks, a slot left to fill, the person named in a second script) and written once more when it fails; with no agent, the kind's frame, which names the role, the company and the person and claims nothing. `answers` sets the job's answered questions as a mail, with no agent (task error `no_answers` when none is answered). `lang` is `ko` or `en`, else the posting's. Kept in `jobs/<job>/mail.json`; the state's job has them as `mails` |
| `/api/v1/jobs/mail/edit` | `{job, kind, subject, body}` | The person's own words for one mail, checked against every kept fact as a drafted one is. Refused with `mail` when that kind was never drafted, `mail_long` past 200 characters of subject or 12,000 of body |
| `/api/v1/jobs/mail/export` | `{job, kind}` | One mail as a text file on the Desktop, its subject on the first line: the person's name, the company and 메일 (`mail` in English) joined by underscores, with the day it was drafted (`홍길동_감마_메일_20261211.txt`), never over another file. Refused (`mail_needs_attention`) while it has a problem other than its length. Answers `{exported: [name]}` |
| `/api/v1/jobs/offer` | `{job, offer: {received, reply_by, start, salary, place, probation, bonus, notes}, lang?}` | The terms of an offer kept on its card (`offer`): the days `YYYY-MM-DD`, the others in the person's words (up to 300 characters, the notes 2,000); a field sent replaces the one kept, empty clears it. A card not at an offer moves to its result as `offer`, dated the day it was received. `reply_by` gets a reminder the day before, which comes due until the offer is accepted or declined. One undo step. Refused with `date` or `offer_long`. Answers `{offer}` |
| `/api/v1/jobs/offer/letter?job=<id>` | the file's raw bytes (`application/octet-stream`, `X-File-Name`) | The offer letter or contract, as a PDF, a Word, HWPX or HWP file or a picture: kept byte for byte in `jobs/<job>/offer/` with its text beside it, and in use for the check. One undo step. Refused as a posting's file is. Answers `{letter: {name, at, chars}}` |
| `/api/v1/jobs/offer/check` | `{job, lang}` | The letter checked (task `offer:<job>`) against the terms on the card and the person's `preferences`: the checklist of the terms, the clauses that bind (side jobs, non-compete, intellectual property and inventions, what was made before and its disclosure, on-call duty) and the signing, each with the letter's lines that name it; with the agent on, also what the letter says of each term and whether it differs from what was agreed, each binding clause and each signing defect (a name, date or amount that does not agree, a blank, a signature or page missing), every finding quoted from the letter word for word (a quote the letter does not hold is dropped). Kept in `jobs/<job>/offer/check.json`; the state's job has it as `offer_file.check` |
| `/api/v1/interview/scenes?job=<id>&join=<step>` | a scene file's raw bytes | Interview scenes written before into the job's kit, as a `.md` or `.txt` file; refused (`scenes_kind`) under any other name whatever its bytes, (`not_scenes`) when it holds none, or (`already_there`) when the kit holds those very words. One undo step (`undo_scenes`) takes back the file with the map it changed and the folders it made; `join` names the step of the same pick's earlier file, which this one joins while it is still the newest (one step for every file of a pick). The kit names the file as the person's own (kit.json `added`, counted as the board's `counts.own`); a scene whose number another one has already takes the next free one (`Z9-2`). Answers `{scenes, file, step, renamed}`, `renamed` listing every number that changed as `[[before, now]]` |
| `/api/v1/jobs/materials?job=<id>` | the file's raw bytes (`application/octet-stream`, `X-File-Name`) | Keeps one file as the job's material, byte for byte: PDF, PowerPoint (.pptx), Word (.docx), Markdown, HTML, text, Python, PNG or JPG, up to 50 MB. Refused with `material_kind`, `not_that_kind` (its bytes are not the kind its name says), `empty`, `job` (no such job; the general edition has none), or 413 `too_large`. Answers `{material}` |
| `/api/v1/jobs/materials/remove` | `{job, id}` | Takes a material off the job's list, with the day (undoable; the file stays in the folder, and the Trash lists it) |
| `/api/v1/jobs/materials/export` | `{job, id}` | Copies a material to the Desktop under the name it came with, never over another file, and reads the copy back against its hash. Refused with `material_changed` when the kept file is not the one added, `copy_unreadable` when the copy does not read back. Answers `{exported: [name]}` |
| `/api/v1/library/export` | `{id}` | Copies the file of one Library row (its `id` in `/api/v1/library`) to the Desktop byte for byte, never over another file: a made or sent document under the name the Documents view's export gives it (the person, the company or the edition, the document, the day: `홍길동_감마랩스_이력서_20261126.pdf`), any other file under its own name with no leading dash or dot; a twin takes `_2`. Refused with `no_file`. Answers `{exported: [name]}` |
| `/api/v1/paths` | `{paths: [...]}` | `GET /api/v1/paths` with the paths in the body, as many as `POST /api/v1/autopilot` takes: `{files, skipped, why}`. Nothing is read, kept or started |
| `/api/v1/autopilot/stop` | `{}` | Stops the run after the step in progress (checked between steps and between the pieces the agent reads), and drops what was waiting. A request sent after the stop runs |
| `/api/v1/materials` | the raw file, with `X-File-Name` | Keeps a file in the workspace. Then read it with `/materials/read` |
| `/api/v1/materials/read` | `{ids: [...]}` | Reads the files (task `ingest`). A profile file is read as it is; any other file goes to the agent |
| `/api/v1/materials/remove` | `{id}` | Takes a file and its facts out, with the day (undoable; the Trash puts both back later, or deletes them for good). The example takes along, in the same undo step, every edition whose last build printed the example person (a mark `aside.json` beside its record: the state, the Library, the export and the lock count it as not made until a new build). Refused with `material` when the file is not listed |
| `/api/v1/example` | `{lang, person}` | Adds a fictional person and reads it: Make's "Try an example", which then keeps its facts. `person` is an `id` of `GET /api/v1/examples`, read in `lang` when they have a profile in it, else in their own language; with no `person`, the backend engineer, in English when `lang` is `en`, else in Korean. Refused with `person` for an id the list does not have. Answers `{material}` |
| `/api/v1/facts/decide` | `{cid, action: keep\|drop\|edit\|reset, fields}` | One fact kept, dropped, edited or put back. An edit's `fields` is an object of its words (`kind`, `org`, `period`, `title`, `statement`, each a string); anything else is refused with `fields`. Its title holds up to 200 characters and its `statement` up to 20,000: longer is refused with `fact_title_long` or `fact_statement_long` and nothing is kept |
| `/api/v1/facts/keep-all` | `{}` or `{material}` | Keeps every fact still to confirm, or only those of one file with `material`. Answers `{kept}` |
| `/api/v1/facts/add` | `{kind, org, period, title, statement, project}` | A fact typed by the person. With `project` (a project's id) a fact of kind `project` becomes one more line of that project's evidence instead of a project of its own. The title holds up to 200 characters and the `statement` up to 20,000, kept whole: longer is refused with `fact_title_long` or `fact_statement_long` |
| `/api/v1/details` | `{fields: {name, email, ...}}` | The person's own fields (`name`, `name_en`, `email`, `phone`, `tagline`, `headline`, `intro`, `location`, `links` one a line, and what the person wants from an offer: `pref_salary_min`, `pref_salary_max`, `pref_currency`, `pref_basis` (`year`, `month` or `hour`), `pref_start`, `pref_notice`, `pref_work_authorization`, `pref_locations` (commas between), `pref_remote` (`onsite`, `hybrid` or `remote`), which the profile keeps as `preferences`), each a string. Typing in one field is one undo step per pause. Another field, or a value that is not text, is refused with `fields`, and an `email` that is neither empty nor an address (words, an `@`, a dot after it) with `email`; nothing of the request is kept |
| `/api/v1/sentences/edit` | `{sid, text, lang, job}` | A sentence's new words, written into the fact it rests on. The answer's `sentence.state` says whether the evidence still covers it |
| `/api/v1/sentences/lock` | `{sid, locked, lang, job}` | Locks a sentence against Edit and Regenerate, or unlocks it. A new draft keeps a locked sentence's words |
| `/api/v1/sentences/regenerate` | `{sid, lang, job, way}` | New words from the sentence's evidence alone, from the agent and checked like every draft (task `regen:<sid>`). `way` is the direction of a rewrite button: `shorter`, `plainer` or `result` (the result first) |
| `/api/v1/undo` | `{}` or `{only: id}` | Takes back the last change. With `only` (the state's `undo_id` when a change was made, as a removal's note sends it) only while that change is still the newest: otherwise nothing is undone and the answer says `moved: true` |
| `/api/v1/history/undo` | `{steps: n}` or `{steps: n, newest: id}` | Takes back the last n changes, n from 1 to 50 (the steps the history keeps); none, 0 or any other value is refused with `steps` before anything is undone. With `newest` (the `id` of the first step `GET /api/v1/history` listed) only while that step is still the newest: otherwise nothing is undone and the answer says `moved: true` |
| `/api/v1/jobs` | `{posting}` or `{url}`, with `company` and `role` optional | A job from a pasted posting or a link. With neither `company` nor `role`, both are read from the posting, and so are any application questions it lists. Its analysis starts at once, by words on this PC (task `analyze:<job>`): adding a job sends nothing to the agent. Answers `{job}` |
| `/api/v1/jobs/select` | `{job}` | The job in view |
| `/api/v1/jobs/rename` | `{job, id}` | A job's id (its folder and every address that names it) changed to an unused ASCII one: its kit's output, the job in view and the undo steps follow, and the old id stays an alias, so an old address still finds it. Refused: `id` (not ASCII, or a job made an edition), `id_taken`. Answers `{job}` |
| `/api/v1/jobs/analyze` | `{job}` | Analyzes the posting again (task `analyze:<job>`): the agent orders the skill groups, strengths and projects when one is on, else the fit by words does |
| `/api/v1/jobs/posting` | `{job, posting}` | Replaces the job's posting with the text pasted (the Fit tab offers it when the reading found no duty or requirement line), one undo step, and analyzes it again by words; nothing is sent |
| `/api/v1/jobs/tailor` | `{job, lang, theme, maxPages, cover, typeset}` | One action for all three documents (task `tailor:<job>`, with `parts`): the resume ordered for the job, the cover letter drafted from the same plan, the interview kit's question map, and with an agent a few scripts. `typeset` also makes the PDFs |
| `/api/v1/jobs/build` | `{job, lang, theme, maxPages, cover, blind}` | `maxPages` is 1 to 7. The typeset PDFs and their page pictures (task `build:<job>`; typeset with the renderer in use, [below](#the-renderer)). `blind: true` makes a blind edition ([docs/USAGE.md](USAGE.md#a-blind-edition)), `false` an ordinary one; without it the edition stays what it was last made as, or what a resume brought in as its own edition was made as (`form.blind`). A blind build gets its own environment ([Settings](#settings)), never the server's; its `build.json` says `blind` and which table, and its notes say what it left out (`blind_own_file`, `blind_no_deck`, `blind_no_cover`). A blind edition is typeset a second time without its bars, and held to that twin; every build is held to the edition in the other language and to its own deck, and says what it changed since the edition's baseline (`changes`) ([Checks across documents](DOCUMENTS.md#checks-across-documents)) |
| `/api/v1/jobs/export` | `{job, lang}` | Copies the PDFs to the Desktop (the Word and text files too with settings `export_extras`, the deck as a PowerPoint file with `export_pptx`), each read back: its pages, and a title and an author of its own. Answers `{exported, refused}`: the names on the Desktop, and each Word or PowerPoint file kept home by its own check, `{file, why}` with `why` one of `word_pages:<word>:<pdf>`, `word_unopened`, `docx_unready`, `ppt_slides:<slides>:<pages>`, `ppt_unopened` or `pptx_unmade` ([docs/APP.md](APP.md#documents-the-live-canvas)). While `desk_portfolio` is on, the general edition's deck it keeps on the Desktop is named, not copied again. Refused with `unsupported:<n>` while a sentence has no evidence, `checks_failed` when the build's checks found problems, `changed` when a PDF differs from the one checked, `copy_unreadable` when a copy does not read back, `parity:<n>` when the edition in the language the facts are not written in differs from the source's in n places as both are now, `parity_unchecked` when that comparison could not run ([Checks across documents](DOCUMENTS.md#checks-across-documents)). The pages that went out become the edition's baseline. A blind edition's PDFs are read first, with the table as it is now: `blind_leak:<n>` when n of its `leak` and `mask` patterns match their text, a title or author of any revision, an outline entry or a link's address, `blind_unread` when their text cannot be read. Its files are named with "블라인드" or "Blind", without a name the table covers |
| `/api/v1/jobs/write` | `{job, lang}` | Starts task `write:<job>`: the agent writes the resume's sentences from the evidence, for the job's posting, or for no job with `-general`. Every sentence cites its evidence, and locked sentences keep their words |
| `/api/v1/workspace/restore` | the backup as the raw body, sent like a material | A backup in the workspace's place, refused while a task runs. Its files may lie one folder down (unpacked by a browser and zipped again by the Finder). The workspace as it was stays in a folder beside it, named in `kept`. Refused with `disk_full` before a byte is written when the disk has no room for the file and then for the workspace it unpacks to (64 MB kept free beside them) |
| `/api/v1/jobs/figures` | `{job, lang}` | Starts task `figures:<job>`: the agent draws figures for each printed project from its evidence. Every number and name is checked, and a figure that fails twice is left out. Before the resume is written, the task ends with the error `needs_draft` |
| `/api/v1/jobs/lock` | `{job, lang}` | Freezes what was submitted: exact copies and their hashes. Refused like the export. Its pages become the edition's baseline |
| `/api/v1/jobs/baseline` | `{job, lang}` | Keeps the edition's last build as its baseline: the pages later builds are compared with ([The pages that went out](DOCUMENTS.md#the-pages-that-went-out)), as an export keeps them. The build's `changes` go. Refused with `not_built` when the edition has no pages. Answers `{baseline: {at, why, pages}}`; no undo step, as an export has none |
| `/api/v1/jobs/depth` | `{job, lang}` | Starts task `depth:<job>`: the depth review of the edition's printed project items and its last deck's pages, with the agent in use, else the checks that need none ([The depth review](WRITING.md#the-depth-review)). Kept in `jobs/<job>/depth.<lang>.json`, no undo step. A write's own task runs it as its last stage too |
| `/api/v1/jobs/depth/answer` | `{job, lang, finding, text, project?}` | The person's answer to a finding's question, kept as a typed fact of that project (one more line of its ledger, cited by the next draft and counted as the item's evidence; it never prints by itself), the finding marked `answered`. A deck page that names no project takes `project` (an item's id from the view's `projects`). One undo step: the fact and the act. Refused with `empty`, `depth_finding`, `depth_no_project` (no project, or one that is gone) or `locked` (a submitted application) |
| `/api/v1/jobs/depth/apply` | `{job, lang, finding}` | A finding's rewrite in place of the sentence it replaces, or after the item's last one, through the canvas's own path: a drafted sentence's link takes the rewrite's ids; a fact's item records the blocks the rewrite cites in its `evidence` list. One undo step: the words and the act, never the review. Refused with `locked`, `depth_no_rewrite`, `depth_changed` (the item's words moved on), `edit_in_korean` (an English sentence of a Korean profile that no draft wrote, as the canvas refuses it) or `depth_unsupported` (the item's evidence would not hold the words) |
| `/api/v1/jobs/depth/leave` | `{job, lang, finding}` | A finding left as it is, by the person's choice: later reviews keep it left while the item's words stay the same. One undo step |
| `/api/v1/jobs/remove` | `{job}` | Takes the job off the board, or a named edition off the editions, with the day (undoable; the Trash lists it) |
| `/api/v1/removed/restore` | `{id}` | Puts one thing from the Trash back where it was, in one undo step (the photo has none): a file of the profile with its facts as they were decided, or unread (`read_again: true`) when they cannot come back whole. The photo put back sends a photo added since to the Trash in its place. Refused with `removed` when it is not in the Trash |
| `/api/v1/removed/delete` | `{id}` or `{all: true}` | Deletes for good one thing in the Trash, or every row (an aside only by its own id): its files and records, the facts read from it, and its copies in the undo steps, which are rewritten so none can bring it back. Documents and drafts already made from a file's facts and the details it filled in, Desktop copies, backups and the command bar's history stay; the example's details and the PDFs typeset from the example person, which went with it, go with it. Refused with `busy` while a task runs (for a file of the profile or a job), `removed` for anything not in the Trash, `delete_failed` when a file stayed (held open). Answers `{deleted, steps}` |
| `/api/v1/ask` | `{text}` | The command bar: the person's words to the agent, which acts through Offerowl's own tools (task `ask`, apps/api/services/agent/ask.py). Refused with `no_panel` from a process with no server of its own |
| `/api/v1/ask/clear` | `{}` | Empties the command bar's history. Refused with `busy` while an ask runs. Answers `{cleared}` |
| `/api/v1/jobs/own` | `{job, profile, langs, name, form}` | A resume the person already wrote for this job (or a named edition), brought in whole as its own edition: `profile` in the profile format, `langs` its languages, `form` its layout choices per language (`blind: true` among them makes it a blind edition until the switch says otherwise). A second one replaces the first; the files brought in for the job (`own-file`) stay. One undo step. Returns `{facts}` |
| `/api/v1/jobs/own/copy` | `{job, from, replace}` | This job's (or named edition's) own edition started from another edition's words (`apps/api/services/documents/editions.py`): the source's facts, the edits and locks made in them, its layout choices and its languages, copied as they are now, the profile and its evidence built again with the person's details as they are now, and `from` recorded in its `own.json`. One undo step, which brings back what it replaced too. Refused with `job` (no such job, or the general edition), `from` (no such edition to start from, or one in the Trash), `locked`, `same_edition`, `no_edition` (the source has no words of its own: it prints the profile, or files brought in) and `own_exists` (the job has words of its own and `replace` is not `true`). The files brought in for the job are never copied or touched. Returns `{job, from, langs, replaced, files}`, `files` the job's own files that still stand for their documents (`resume_ko`, `cover_en`) |
| `/api/v1/jobs/form` | `{job, lang, about, tenure}` | The parts of the resume an edition prints, per language: `about` (the about-me) and `tenure` (the time at each company and its total), each `true` (printed, the default) or `false` (left out); a switch not named stays as it is. Kept in the own edition's `own/form.json`, else in `form.json` in the job's folder (`-general` for the general edition). One undo step; the canvas follows at once and the edition's PDFs count as stale until they are made again. A switch that is not true or false is refused with its name, a body that names none with `fields`, a submitted application with `locked`. Answers `{switches}` |
| `/api/v1/editions` | `{name}` | A named general edition: no posting, never on the board, listed in the state's `editions`. Returns `{job}`, its id, which the other job routes take |
| `/api/v1/jobs/own-file?job=&lang=&kind=` | the file as the raw body, sent like a material | A document the person made for this edition: `kind` is `resume` or `cover` (PDF or Word) or `deck` (PDF). Making the PDFs uses it in place of the typeset one. A second one of a kind and language stands in place of the first, which stays (`<kind>_<lang>~2.<ext>` and on): one undo step (`undo_own_file`, named in `step`) brings the first back. Refused with `disk_full` when the disk cannot hold it, the first as it was |
| `/api/v1/jobs/sent-file?job=&lang=&kind=` | the file as the raw body, sent like a material | A file that went out with this application (PDF, Word or slides), kept byte for byte as its submitted copy; the job counts as submitted |
| `/api/v1/tracker/edit` | `{job, stage, date, dates, next, next_was, result, company, role, closes, lang}` | A card moved or edited. `next_was` is the words the next-step box started from: when another window has changed them since, the answer is 400 `next_changed` and nothing is overwritten. `date` is the current stage's day, `dates` any stage's (`{stage: YYYY-MM-DD}`, empty to clear). `closes` is the day applications close (`YYYY-MM-DD`, empty to clear), reminded the day before while the card is in preparation, in the words of `lang`; a posting that names the day gives it when it is added. `result` is `offer`, `accepted`, `declined`, `rejected`, `withdrawn`, `closed` or the person's own words; a card whose result is `offer` stays live (its reminders come due) until it is accepted or declined |
| `/api/v1/tracker/round` | `{job, kind, format, at, asked, notes}`, or `{job, id, ..., was}` or `{job, id, remove: true}` | Keeps an interview round (`kind`: `call`, `first`, `second`, `third`, `final`, `coding` (a skills test of any field), `assignment`, `culture`, `aptitude`, `presentation`, `group`, `portfolio`, `case`, `reference`, `health`, `other`; `format` how it is held, `video`, `phone` or `in_person`, `""` for not said; `at` `YYYY-MM-DD` or with its time; `asked` the questions, one a line), changes one, or removes it. The next round's kind and format shape the interview kit: its opening, which kinds are written first and how many scripts the deck prints. `was` is the round as the form that changes it started from (`{kind, format, at, asked, notes}`): when another window has changed a field since and this change would write other words over it, the answer is 400 `round_changed` and nothing is overwritten; with no `was` a change is kept as sent. A recorded round counts as an interview reached. The questions asked lead the job's question map (kind `asked`), so the next scripts answer them first |
| `/api/v1/tracker/clear_day` | `{day}` | Empties the stage days equal to `day` on the applications added that day that carry it as a stage's day, when five or more were added at once (a list brought in stamps its day on every card: `tracker.batch_day`). A `day` that is not that batch's changes nothing. One undo step; answers `{cleared}`, the ids changed |
| `/api/v1/tracker/next` | `{job}` | A card moved one column on |
| `/api/v1/reminders` | `{job, at, text}`, or `{job, id, done}` or `{job, id, remove: true}` | Adds a reminder (`at` is `YYYY-MM-DD` or `YYYY-MM-DDTHH:MM`), marks it done, or removes it |
| `/api/v1/interview/kit` | `{job, lang}` | Makes the job's interview kit folder and its question map, with no model; an undo step of its own (`undo_map`). Answers `{questions, step}` |
| `/api/v1/interview/carry` | `{job, from, korean, names}` | Another application's interview kit into this one's (`src/interview/carry.py`, [INTERVIEW.md](INTERVIEW.md#carrying-a-kit)): scenes naming the earlier company stay behind, ids this kit uses move to the hundreds, English scenes are turned round for a Korean interview (`korean`, else from the posting). Answers `{files, moved, alts, left, questions, korean}`; `no_kit` when the other application has none |
| `/api/v1/interview/scripts` | `{job, lang, ids}` | Writes the next 10 scripts, the likeliest questions first, or a script for each of the map's entries named in `ids` (up to 30, such as an earlier round's questions that no script answers) (task `scripts:<job>`, with `done` and `total`) |
| `/api/v1/interview/start` | `{job}` | Serves the job's kit (search view, deck, cue cards, practice) on a port of its own in this process, reached at the panel's `/kit/<job>/`; the four jobs' kits used last stay up, with their decks' data, the one used longest ago going first, and the memory of a kit let go goes back to the system |
| `/api/v1/interview/talk/brief` | `{job, brief}` | Keeps the brief of a presentation interview, merged into the one kept: `topics` (in the interviewers' order), `minutes`, `when`, `format`, `where`, `request` (their words), `lang`, and the other keys of [The talk](INTERVIEW.md#the-talk), which gives their defaults. A brief that is not an object, or whose topics all lack a title, is refused (`bad_brief`). Answers `{brief}` |
| `/api/v1/interview/talk` | `{job, lang}` | Makes the talk: its deck from the job's portfolio and its own slides, and its script (task `talk:<job>`; [INTERVIEW.md](INTERVIEW.md#the-talk)) |
| `/api/v1/interview/talk/deliver` | `{job}` | Puts the talk's slides and script (PDF) on the Desktop, read back against their bytes, under the names [The talk](INTERVIEW.md#the-talk) gives. Answers `{files}` |
| `/api/v1/translate` | `{job}` | The English profile for English editions (task `translate`, needs the agent). When the job's resume draft holds English, only what the draft does not hold is translated, and the profile is marked partial |
| `/api/v1/engine/setup` | `{}` | Installs the typesetting libraries (task `setup`, the one step that uses the network) |
| `/api/v1/settings` | `{lang, theme, motion, backend, agent, llm_url, llm_model, form, deck_style, corners, photo, style, export_extras, export_pptx, desk_portfolio, deck_max_mb, langs, deck, doc_theme, editions}` | The settings. `langs` is `["ko"]`, `["en"]` or both, the editions a run makes and drafts (both when absent), else refused with `langs`; `deck` (on when absent) makes the portfolio with a run; `doc_theme` is the documents' colour set (`mono` when absent), one of the state's `themes`; `editions` is `{"ko": {...}, "en": {...}}`, each edition's own choice of `form`, `photo`, `about`, `motivation`, `service`, `highlight`, `max_pages` (1 to 7), `date_style`, `heads_en` and `paper`, merged into the ones kept, `null` taking a key back to the edition's default, refused whole with `editions` when a language, key or value is not one an edition takes ([Each edition's defaults](DOCUMENTS.md#each-editions-defaults-srcmarketpy)); the state's `looks` says what each edition prints now. `lang` is `auto`, `ko` or `en`; `theme` is `auto`, `light` or `dark`; `motion` is `auto`, `on` or `off`; the three are absent from the state's `settings` until one is picked, and then every browser of the panel follows them (until then each keeps its own); `form` is the resume's form, `detailed`, `compact` or `table` ([Resume forms](DOCUMENTS.md#resume-forms-srcresume_formjs-job-setting-form)); `deck_style` is the deck's look, `classic` or `clean` ([The portfolio deck](DOCUMENTS.md#the-portfolio-deck)); `corners` (absent by default, `null` takes it away) is `square` for square corners on the figures, the logo tiles and the built-in deck, handed to each build, its live figures and its live deck as `OFFEROWL_CORNERS=square`, or `round` for the rounded ones they always had ([Figures and logo tiles](DOCUMENTS.md#figures-and-logo-tiles-srcoverview_figurespy)); `photo` puts the photo on the resume or takes it off; `style` is the writing rules, `default` or a pack of the workspace's `style/`. `backend` is `auto`, `claude-code`, `codex`, `openai-compat` or `none`. `agent` is the switch: `off`, or `on` to go back to the backend chosen before. `OFFEROWL_LLM`, `OFFEROWL_LLM_URL` and `OFFEROWL_LLM_MODEL`, set when Offerowl starts, win over saved settings until the menu changes them. `export_extras` and `export_pptx` (off by default) add the Word and text files and the PowerPoint file to the export; `desk_portfolio` (off by default) keeps the general edition's portfolio on the Desktop after every build of it that passes, and when turned on copies one that passed already; `deck_max_mb` (absent by default, `null` takes it away) keeps that copy under a size in MB of 1,000,000 bytes, made smaller with no visible change first ([The latest portfolio kept on the Desktop](APP.md#documents-the-live-canvas)), above 0 and up to 1000, else refused with `deck_max_mb`; `llm_url` is an `http://` or `https://` address, or empty, else refused with `llm_url` |
| `/api/v1/onboarding` | `{step, done}` | Where the workspace's first run stands, kept with it (`prefs.json`). The panel's setup guide opens by itself, in every browser, while `state.onboarding.done` is false, and closing it posts `{done: true}`; `{done: false}` asks for it again. A workspace with no record counts as done once it holds files, facts or applications. `step` is one of the guide's own steps (`agent`, `typeset`, `look`, `start`), kept for a program that resumes it, or `null` to forget it; the state says it, or `null`. A `step` that is not text and a `done` that is not true or false are refused with their names |
| `/api/v1/agent/login` | `{}` | Starts the agent CLI's own sign-in, which opens the browser |
| `/api/v1/agent/refresh` | `{}` | Reads the agent card again now |
| `/api/v1/open` | `{what: workspace\|desktop}` | Shows a folder in the file manager. The folder's path never reaches the page |

### What is sent to the agent

| Call | Sent |
|---|---|
| `/materials/read` | The text of each file in parts of up to 12,000 characters; a profile file sends nothing |
| `/jobs/analyze` | The posting (up to 8,000 characters) and the names of the skill groups, strengths and projects |
| `/jobs/write` | The kept facts as evidence blocks and the posting, part by part ([Stages and calls](WRITING.md#stages-and-calls)) |
| `/jobs/figures` | Each printed project's evidence and its pages' card heads ([Drafting figures](DOCUMENTS.md#drafting-figures-srcfigure_draftpy)) |
| `/jobs/tailor` | What `/jobs/analyze`, `/jobs/write` and the scripts below send, and the cover letter's calls: the posting's lines with an index of the profile, then each paragraph's evidence ([The four steps](DOCUMENTS.md#the-four-steps)) |
| `/interview/scripts`, and the scripts of `/jobs/tailor` | Once per job, the posting and the resume, for the expected questions; for each script, the passages of your profile, confirmed facts, stories, documents and research that share its question's rare words (up to 18,000 characters) |
| `/interview/talk` | The brief and its pasted words, the posting and the company research notes, the titles of the talk's slides, and the blocks of your profile for the projects the talk shows; for the script, each slide's own words and the blocks it rests on |
| `/jobs/questions/write` | Each question, the posting (up to 3,000 characters) and the kept facts that share its rare words (up to 7,000 characters) |
| `/sentences/regenerate` | The sentence and its evidence |
| `/translate` | The profile's text fields in Korean, in batches; with a resume draft, only those the draft does not hold |
| `/ask` | Your words, and what the agent reads through Offerowl's own tools |
| `/autopilot` | What its steps send: each file as `/materials/read` does, the resume, the translation and the figures, and with a posting the analysis, the cover letter and ten scripts |
| Everything else | Nothing. Adding a job, the fit, the question map, the canvas, the tracker and the checks run on this PC |

## The renderer

Offerowl can typeset every document with the browser that is already on the PC: Edge on Windows, Chrome or Chromium
anywhere, or the Chromium that Playwright downloads. It needs no Docker and no LibreOffice, so the desktop app can make
documents on a PC that has neither. This section says how it works, what it needs, how it was checked against the
container, and what still differs.

### Two renderers, one switch

| `OFFEROWL_RENDERER` | What typesets | Needs |
|---|---|---|
| `container` | LibreOffice turns the DOCX into a PDF and Chromium prints the deck, inside the render container (`render/run.sh`) | Docker, bash |
| `html` | the PC's own Chrome or Edge prints both, on the host | a browser, Node.js, Python with Pillow |

```bash
OFFEROWL_RENDERER=html ./offerowl build examples/sample_ko.json      # resume and deck with the PC's browser
python3 src/render_html/render.py doctor                            # what this PC has for each renderer
python3 src/render_html/render.py docx in.docx out.pdf               # one DOCX of src/layout.js to PDF
python3 src/render_html/browser.py --list                           # the browsers found, the one in use first
```

Unset, it uses the container where Docker is here and the browser where it is not, and on Windows always the browser
(see "Which renderer runs").
An unknown value stops with a message; it never falls back to the other renderer by itself.

Where the switch is wired in: `src/resume.py` (`build`, `build_deck`, the document check, `selftest`), so `./offerowl build`
and `./offerowl selftest` follow it, and `src/cover.py build`, which prints the letter with the browser through
`render.fit_pages`, the same density loop as the container's script.

### How it works

The design keeps one source. [src/layout.js](../src/layout.js) writes every resume and cover letter as DOCX, for both
renderers, and the DOCX is the export format. The html renderer then does with that DOCX what LibreOffice does in the
container:

1. `src/render_html/docx2html.py` reads the DOCX (paragraphs, runs, tab stops, borders, shading, tables, inline and
   floating pictures, hyperlinks, page size and margins, the footer with its page fields) and writes one HTML page with
   the same structure. It needs only the Python standard library.
2. `src/render_html/page.js` runs in that page before printing and applies LibreOffice's layout rules: line heights,
   tab stops, floating pictures, page breaks and the footer on every page.
3. `src/render_html/browser.py` finds a browser and prints the page headless to PDF, at the page size of the DOCX.
4. The deck is HTML already (`src/deck_slides.js`): the same driver prints it and reads the deck's own measurement out
   of the page (`.probe.json`), as the container did with a second Chromium run.

Writing the design twice, once as DOCX and once as HTML templates, was the alternative. That was rejected: the same code in two
files drifts apart, and a bug fixed in one comes back from the other.
Converting the DOCX means a change to layout.js reaches the PDF and the DOCX export together.

#### Fonts

The page never relies on fonts installed on the PC. Every family a document asks for becomes an `@font-face` rule that
points at a font file (`src/render_html/fonts.py`), under a private name, so two PCs typeset the same letters with the
same widths and break lines in the same places. The files come from the repository's `fonts/` (Pretendard, which the
resume, the cover letter and the deck use), then the folders in `OFFEROWL_FONT_DIRS`, then the system font folders of
Windows, macOS and Linux. Palatino Linotype resolves to TeX Gyre Pagella as fontconfig does in the container. Each rule
carries the vertical metrics LibreOffice uses (the typographic ones when the font asks for them, else hhea) as
`ascent-override` and `descent-override`, so line boxes and baselines come out the same on every system.

#### LibreOffice's rules, measured

Each rule below was found by measuring LibreOffice's PDF of the same DOCX, word by word, with a small test document or
with the examples (tests/render/compare.py lists word positions with `--words`):

- A `w:line` without `w:lineRule` is an exact line height in twips, not 240ths of a line (LibreOffice 7.4 reads it that
  way; the docx package never writes the rule). `line="264"` gave lines 13.2pt apart at 8, 9 and 12pt. Every line of an
  exact paragraph is that high, with the baseline at 80% of it.
- Single spacing: a line is as high as the largest ascent plus the largest descent of the letters on it.
- Between two paragraphs the larger of the spacing after and the spacing before counts, not their sum (a section title
  sat 12.5pt below a paragraph with 3pt after). CSS margins collapse the same way.
- At the top of a page after a natural break the spacing before is dropped.
- A left border sits outside the indent; the text stays at the indent.
- Every cell of a table row takes the largest top margin and the largest bottom margin in that row (layout.js notes it
  for the photo header). Left and right margins are measured from the grid line, so half of a border lies inside them;
  top and bottom margins start inside the border. A table's outer borders lie inside its height.
- The empty paragraph that Word needs after a table at the end of a cell is dropped.
- Hangul next to a Latin letter or a digit gets a gap of a fifth of the font size; a WORD JOINER stops it (save.js
  writes them). A non-breaking hyphen is drawn as a plain hyphen.
- A paragraph keeps at least two lines on each side of a page break. Keep-with-next moves a title with the block after
  it, unless the chain starts the page. Header rows of a table repeat on the next page.
- The footer sits at the footer distance from the bottom edge and grows upwards. LibreOffice's PDF places everything
  0.1pt right of and below the DOCX position; the page does the same.
- When a run names different Latin and East Asian fonts, spaces, digits and punctuation take the script of the letter
  before them, as LibreOffice splits script runs.

Two browser roundings would undo that precision: Chrome snaps baselines and line boxes to whole CSS pixels, keeps glyph
advances in 1/64 pixel and floors border widths to whole pixels. The page is therefore laid out at 24 times its size and
drawn back at 1/24 when printed. A pixel is then 1/32pt, and every OOXML border width (a multiple of 1/8pt) is a whole
number of pixels. Line heights are written as numbers, never `normal`, which the browser rounds to whole pixels.

#### Finding the browser

`browser.py` tries, in order:

1. `OFFEROWL_BROWSER`, a path the person chose;
2. Edge and Chrome where their installers put them on Windows (`Program Files`, `Program Files (x86)`, `LOCALAPPDATA`),
   Chrome, Edge and Chromium in `/Applications` and `~/Applications` on macOS (then their Beta, Dev and Canary), and `google-chrome`, `chromium`,
   `microsoft-edge` on PATH elsewhere;
3. the Chromium that Playwright keeps (`PLAYWRIGHT_BROWSERS_PATH`, else its cache folder of each system): its headless
   shell first, then the full build, the newest of each first. `python -m playwright install chromium` puts both there.
   On Linux the headless shell printed the full Korean example in 0.4 s, pixel for pixel the same PDF as Google Chrome;
   Playwright's full Chromium never finished a print and is only the last resort.

Without `OFFEROWL_BROWSER`, each browser found is tried in turn until one prints, so a browser that fails or hangs (a
print gives up after 90 seconds) does not stop the build. Each print uses a throwaway profile folder, never the person's
own, and runs headless. The sandbox stays on except as root or in a container, where Chromium cannot start it. On
Windows the browser is never started just to learn its version (`msedge.exe --version` opens a window there); the
version is read from the folder named after it next to the program.

### What the html renderer needs

| Part | Why | Without it |
|---|---|---|
| A Chromium-family browser | prints the pages | the build stops: "is missing on this PC: Chrome or Edge" |
| Node.js | `resume_form.js`, `deck_slides.js` and `cover_form.js` write the DOCX and the deck page | the build stops and names Node.js |
| Python with Pillow | `overview_figures.py` draws the timeline and the hierarchy figures | the build stops and names Pillow |
| `node_modules` | the docx package (`OFFEROWL_NET=1 render/run.sh npm ci` once) | the build stops and names the libraries |
| A PDF reader: poppler, or pypdfium2 with Pillow (`python3 -m pip install pypdfium2 pillow`; the desktop app carries it) | the document check, the page previews and the self-test read the PDF (`src/pdftools.py`) | the check cannot run on that PC |
| LibreOffice, only for a Word file you bring in as an edition's own and for the pages of a job's Word or PowerPoint material | turns them into PDF on this PC | that edition's build stops and names LibreOffice; the material's preview answers `no_tools` |

`render.py doctor` (and `resume.renderers()` from Python) reports the browser, Node.js, Pillow, the fonts and `node_modules`
for the html renderer, and Docker for the container.

### Settings

| Setting | Meaning | Default |
|---|---|---|
| `OFFEROWL_RENDERER` | `html` or `container` | `container` where Docker is here, else `html` where a browser can typeset; `html` on Windows |
| `OFFEROWL_BROWSER` | the browser to use | the search order above |
| `OFFEROWL_FONT_DIRS` | more font folders, separated like PATH | none |
| `OFFEROWL_KEEP_HTML` | `1` keeps the HTML page next to the PDF (`render.py docx`) for a look in a browser | off |
| `PLAYWRIGHT_BROWSERS_PATH` | where Playwright keeps its browsers | Playwright's own |

`render/run.sh` hands `OFFEROWL_RENDERER` to the scripts in the container too; there `html` prints with the container's
Chromium.

A blind edition's three switches go the same way, per build: `OFFEROWL_BLIND=1`, `OFFEROWL_BLIND_LANG` (`ko` or `en`) and
`OFFEROWL_BLIND_TABLE`, a table inside the repository (the panel stages the workspace's `blind.json` under `output/_inputs` and takes
it away after the build). `src/blind.js` reads them for the Word file and the deck, `src/blind.py` for the figures, the page-one band
and the document check. With the html renderer they reach the same scripts on the PC, through the environment the build is given,
and the browser draws a bar's horizontal scale (`w:w`, written only on the bars) and the band anchored to the page as LibreOffice does.

Square corners go the same way: `OFFEROWL_CORNERS=square` when the person's setting `corners` says so, set by the panel for each build,
its live figures and its live deck, and never taken from the server's own environment. `render/run.sh` hands it to the container;
`src/corners.py` reads it for the figures, the logo tiles and a blind edition's bars, `src/corners.js` for the deck.

### The parity gate

`tests/render/compare.py` compares two PDFs of one document page by page:

- **Pages:** the same count.
- **Text layer:** every line of the old PDF must be in the new one with the same characters in the same order, and no
  line may be extra. This catches any changed line break and any changed word order. Lines are matched as a set, each
  to the nearest line with the same text, because pdftotext's reading order across table columns depends on tiny
  position differences. Spaces are not compared: pdftotext splits letter-spaced text into words differently per
  producer.
- **Pixels, strict:** the share of pixels whose grey value differs by more than 40 of 255 at 60 dpi, the metric the
  parts test uses. The rasters are aligned at the page's top-left corner and cropped to the common area: Chrome
  prints A4 as 594.96pt wide and LibreOffice as 595.30pt, and stretching one onto the other instead shifts the right
  edge by a whole pixel.
- **Pixels within one pixel:** a pixel counts only when no pixel within one pixel of it in the other image is that close,
  in either direction. A letter that moved by a fraction of a pixel does not count; a missing, extra or recoloured part
  still does.

How sensitive the strict share is: LibreOffice's own PDF against itself moved by 0.12pt scores 0.00%, moved by 0.24pt
0.99%. A strict share above 1% therefore means letters sit about a quarter of a point from LibreOffice's.

`tests/render/parity.py --container` builds every fictional example with both renderers under their own output names
(the usual outputs are never overwritten) and compares the resume, the deck and the cover letter. Its last line reads
`parity: N documents, P pages, worst page X% strict / Y% within 1px, text same|differs`.

#### Results on the fictional examples (2026-11-06)

Container: LibreOffice 7.4 and Chromium 156 in `offerowl-render`. html: Google Chrome 151 on the host (Linux).

| Example | Document | Pages (container / html) | Lines the same | Worst page, strict | Worst page, within 1px | Per page, strict |
|---|---|---|---|---|---|---|
| sample_ko | resume | 2 / 2 | 128 / 128 | 1.04% | 0.08% | 0.87, 1.04 |
| sample_ko | deck | 6 / 6 | 137 / 137 | 0.00% | 0.00% | 0.00, 0.00, 0.00, 0.00, 0.00, 0.00 |
| sample_full_ko | resume | 3 / 3 | 168 / 168 | 1.24% | 0.09% | 0.58, 1.24, 0.52 |
| sample_full_ko | deck | 13 / 13 | 519 / 519 | 0.00% | 0.00% | 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00 |
| sample_full_en | resume | 3 / 3 | 179 / 179 | 1.66% | 0.15% | 1.25, 1.66, 1.21 |
| sample_full_en | deck | 13 / 13 | 528 / 528 | 0.00% | 0.00% | 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00 |
| export_shape | resume | 1 / 1 | 71 / 71 | 0.64% | 0.06% | 0.64 |
| export_shape | deck | 3 / 3 | 52 / 52 | 0.00% | 0.00% | 0.00, 0.00, 0.00 |
| cover_ko | cover | 1 / 1 | 28 / 28 | 0.92% | 0.06% | 0.92 |
| cover_en | cover | 1 / 1 | 33 / 33 | 1.67% | 0.09% | 1.67 |

Every document has the same page count and the same lines in both renderers. The decks are pixel-identical: they were
HTML in both, and only the browser changed. Within one pixel every page differs by 0.15% or less. The strict share
is under 1% on 5 of the 11 resume and letter pages.

#### What still differs

- **Glyph positions within a line.** LibreOffice places each glyph on its own grid, so words of the same length in its
  PDF are up to 0.09pt wider or narrower than in the browser's, and positions wander by up to 0.2pt along a line. That is
  a fraction of a pixel at 60 dpi, but it moves anti-aliased letter edges past the strict threshold. Korean pages have it
  too, and it is what keeps the strict share near 1% on them.
- **Justified Latin lines.** On every justified English line LibreOffice adds about 0.045pt less per space than the line
  needs, so its lines end 0.5 to 1.4pt short of the margin; Korean justified lines fill the margin. The browser fills
  every line, so `page.js` gives an English paragraph its lines' average shortfall as a right padding (strict share 2.81%
  to 1.67% on the English letter, 2.13% to 1.66% on the English resume). A line's own shortfall would mean cutting up its
  runs, so what is left is the difference between a line and its paragraph's average. A paragraph whose lines would break
  elsewhere with the padding keeps its full width, because LibreOffice breaks its lines first and falls short after.
- **Keep-with-next before a picture.** LibreOffice can leave a section title alone at the bottom of a page and move
  only its picture to the next one; in the test documents it moves both, as the browser does. The rule behind the
  exception is not known yet.

#### Which renderer runs

Offerowl judges the two renderers by what a reader can see: the same pages, the same lines, and within one pixel. The
strict share measures how far letters sit from LibreOffice's glyph grid, a fraction of a pixel that no reader sees, and
closing it would mean copying that grid into `page.js`.

So with `OFFEROWL_RENDERER` unset, the container runs where Docker is here, so that nothing changes for someone who has
it, and the browser runs where it is not, so a PC with no Docker just works. On Windows the browser runs even with Docker:
the container is started by `render/run.sh`, a shell script Windows cannot run, and `container` set there says so and
points to the browser or to WSL. A value that is set always decides. The desktop app always uses the browser.

### Tests

```bash
python3 -m unittest tests/render/test_render.py -v     # the converter's rules, fonts, the browser search, the switch (seconds)
python3 tests/render/compare.py old.pdf new.pdf --words 10 --diff --images DIR   # one document, with what moved
python3 tests/render/parity.py --container --md table.md                        # every example both ways (minutes, needs Docker)
python3 tests/render/parity.py --md table.md                                    # the browser side again, against the last container run
```

Without `--container` the parity script compares with the container's PDFs of the last `--container` run and warns when a
file under `src/` or `examples/` is newer than them: a difference may then come from the changed inputs. `test_render.py`
needs nothing but Python for most tests; one prints a small DOCX with a real browser (skipped when there
is none, or with `OFFEROWL_TEST_BROWSER=0`) and compares it with itself through poppler (skipped without poppler).

## Design decisions

1. **One AI backend at a time.** You pick one, and every task uses it. There is no routing between a local model and a cloud
   agent: an application is a few long documents, so steady quality matters more than the cost per call. Prompts and schemas are
   the same for every backend.
2. **Facts before words.** A model may only write from evidence a person confirmed. This is why reading files and writing
   sentences are separate steps, and why a sentence cites ids rather than free text.
3. **Rules first, models where only a model can.** Typesetting, the fact check, the layout checks, search and the fit by words need
   no model. So Offerowl stays useful with no AI at all, and its checks cannot be talked out of a result.
4. **Local first.** Profiles, sources and outputs stay on the PC. The panel is open to that PC only, and with an agent on, every
   action that sends something says so.
5. **No terminal for normal use, and nothing to click in between.** Files or a folder are dropped, and one run makes every
   document. Nothing asks for a key or a command. The command line stays for automation and tests.
6. **One design language.** The envelope mark in navy and amber; frosted glass cards and bar on a desk lit by a lamp, printed pages
   and what is read opaque, the highlighter on evidence, Pretendard, light and dark, Korean and English. Colour carries meaning: blue stays on this PC, orange goes to the AI backend, yellow is the
   evidence, red is stopped by a check, green is ready or done.
7. **Checks you can run.** Every claim in these docs about quality comes from a script: the tests, `tools/measure.py` for the
   pictures, and `tests/decide/evaluate.py` for [decision models](DECISIONS.md). Fictional people only, so anyone can run them.

## What it leaves out

- It does not search for jobs, fill in application forms or send anything. Other tools do that well.
- It does not judge what makes a document good: which project leads, what the story is. It follows the posting and your style
  pack, and you decide.
- It has no accounts and no server of its own. A shared instance is outside what it is built to protect, because the panel has no
  login.
