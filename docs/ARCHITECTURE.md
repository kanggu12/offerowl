# Architecture

This page says how Offerowl is built and why. To use it, read the [user guide](README.md). To change it, read
[CONTRIBUTING.md](../CONTRIBUTING.md).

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
| API | `apps/api` | One HTTP API that does everything the panel does ([API.md](API.md)). The command line can call the same table in its own process. |
| Desktop app | `apps/desktop` | One file that starts the server as a child process, restarts it if it stops, opens the panel and keeps an icon in the notification area. |
| Engine | `src` | Reading files, drafting, typesetting, checks. Flat modules that also run from the command line. |
| Interview kit | `src/interview` | The question map, scenes, audits, search view, practice and cue cards ([INTERVIEW.md](INTERVIEW.md)). |
| Schemas | `core/schema` | JSON Schema for the profile, the job and each document. |
| Packaging | `deploy` | The app image, the Helm chart and the Python package ([INSTALL.md](INSTALL.md)). |

## The way of a sentence

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagram-sentence-dark.svg">
  <img alt="How one sentence is made. A fact you confirmed carries the source&#x27;s own words. The AI backend drafts the sentence from that evidence and cites its ids. The fact check holds every number, name, tool and claim against the evidence: a sentence that fails is stopped, rewritten once from the same evidence, and dropped if it still fails. The style pack checks the wording. The page is typeset, the layout is checked, and then it can be exported" src="assets/diagram-sentence-light.svg">
</picture>

1. **Evidence.** `src/ingest.py` turns files into text (PDF, DOCX, PPTX, images through Windows' own OCR or Tesseract; `apps/api/workspace.py` opens zip files and LinkedIn's data export into them) and asks the backend for fact
   candidates, each with a quote. A candidate whose quote is not in the source is dropped. A person keeps, edits or drops
   the rest, and only kept facts reach the profile.
2. **Draft.** `src/write_resume.py`, `src/cover.py`, `src/interview/draft.py` and `src/figure_draft.py` ask for typed JSON
   whose sentences cite evidence ids. A model never sees more than a step needs, and every call goes through `src/llm.py`.
   The panel keeps a resume draft with its job (`apps/api/drafts.py`): the draft owns the sentences it wrote, and names, dates and skills
   stay with the facts. With no agent the resume is the kept facts' own sentences.
3. **Fact check.** `src/factcheck.py` compares each sentence with the evidence it cites: numbers and counted words, names,
   tools, and how strongly it states the person's part. A sentence that fails gets one repair call from the same evidence,
   and is dropped if it still fails.
4. **Style pack.** Banned words and patterns, lengths and highlight rules (`src/style/`, or your own).
5. **Render.** `src/layout.js` writes the DOCX and a renderer makes the PDF ([RENDER.md](RENDER.md)). The deck is HTML printed
   by a browser.
6. **Layout checks.** Page fill, line ends, overflow and, on slides, overlap, arrow ends, small text and contrast
   (`src/check_render.py`, `src/check_documents.py`, the deck's browser probe).
7. **Export.** The PDF and the DOCX. A sentence with no evidence blocks the export. "Lock when submitted" keeps exact copies
   with their hashes.

A locked sentence keeps its words: Edit, Regenerate and the rewrite buttons are refused until it is unlocked, and a new draft puts it back in its place.

## The modules

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagram-modules-dark.svg">
  <img alt="The modules. The desktop app starts the panel&#x27;s server, which serves the page and Offerowl&#x27;s one HTTP API; the page only calls the API. The API and the offerowl command call the engine in src: ingest reads files into fact candidates; the writing modules call the one AI backend through llm.py; the renderers typeset the resume, the deck and the cover letter; the checks hold every sentence and page to its evidence and layout; the interview package builds the kit; decide answers typed questions. core/schema describes the files they share" src="assets/diagram-modules-light.svg">
</picture>

Where to start reading:

| To understand | Read |
|:---|:---|
| How one call reaches a model | `src/llm.py`, then a prompt in `src/prompts/` |
| How the resume is made | `src/profile_loader.js` (the loader), `src/resume_form.js`, `src/layout.js`, `src/save.js` |
| How the deck is made | `src/deck_slides.js`, `src/deck_structure.js`, `src/deck_figures.js`, `src/portfolio/draw.js` |
| What the panel can do | `apps/api/routes.py`: every endpoint in one table |
| How the kit is made | `src/interview/cli.py`, then `plan.py`, `draft.py`, `audit.py` and `server.py` |
| Which fields a document reads | [PARTS.md](PARTS.md) and [profile.schema.md](profile.schema.md) |

The Python and JavaScript modules import each other by their place in the folder, so the same code runs from a checkout, in
the container, in the Python package and inside the one-file app.

## The ways to run

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagram-ways-dark.svg">
  <img alt="Four ways to run Offerowl. The app is one file that starts the panel and its server on your PC and typesets with the browser you already have. The container runs the panel, the engine, the interview view and the typesetting tools together, with a volume for your files. The Helm chart runs the same in one pod with a volume claim, reached by a port-forward. The Python package gives the offerowl command and the panel, and typesets with Docker or with the browser already on your PC" src="assets/diagram-ways-light.svg">
</picture>

The code is the same in each. What differs is who starts the server and what typesets:

- **The app** is built with PyInstaller. It carries Python, the engine, Node.js (unpacked once into the data folder), the
  typesetting libraries and PDFium for reading PDFs, and it prints with the PC's own Chrome or Edge. When the engine starts one of its helper scripts, the
  app stands in for Python.
- **The container** holds LibreOffice and Chromium, so its PDFs are the reference for the checks.
- **The chart** runs that image in one pod with a volume claim.
- **The Python package** installs the whole engine folder as data and starts the launcher from there. It typesets with Docker,
  or with the PC's browser when `OFFEROWL_RENDERER=html` is set.

## Your workspace

All in the data folder (`%LOCALAPPDATA%\Offerowl`, `~/Library/Application Support/Offerowl`, `~/.local/share/offerowl`, or
wherever `OFFEROWL_DATA_DIR` points):

| Folder | What it holds |
|:---|:---|
| `workspace/profile/` | `profile.json` built from the confirmed facts, `evidence.json` (which facts each part rests on), your own details |
| `workspace/sources/` | The files you added, the fact candidates, what you kept or dropped, your edits and locked sentences |
| `workspace/jobs/<job>/` | `posting.md`, the plan, the resume draft, the card and its reminders, each edition's PDFs and checks, the interview kit, and frozen copies with hashes when you submit |
| `workspace/out/interview/<job>/` | The question map, the drafted scripts and the practice sessions |
| `workspace/.history/` | The last 50 undo steps |
| `logs/` | Each log capped in size, with one older file kept |
| `settings.json` | The language, the theme and the agent |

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
6. **One design language.** The envelope mark in navy and amber; paper sheets and glass cards on a dotted desk, the
   highlighter, Pretendard, light and dark, Korean and English. Colour carries meaning: blue stays on this PC, orange goes to the AI backend, yellow is the
   evidence, red is stopped by a check.
7. **Checks you can run.** Every claim in these docs about quality comes from a script: the tests, `tools/measure.py` for the
   pictures, and `tests/decide/evaluate.py` for [decision models](DECISIONS.md). Fictional people only, so anyone can run them.

## What it leaves out

- It does not search for jobs, fill in application forms or send anything. Other tools do that well.
- It does not judge what makes a document good: which project leads, what the story is. It follows the posting and your style
  pack, and you decide.
- It has no accounts and no server of its own. A shared instance is outside what it is built to protect, because the panel has no
  login.
