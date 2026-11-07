# Using Offerowl on the command line

One command, `./offerowl`, runs everything. From one profile file (JSON) it builds a resume (DOCX, PDF) and a 16:9
portfolio deck (PDF), and it can ask an AI agent for fact candidates and first drafts. Typesetting and every check run in
a container, or with the PC's own browser, and never call a model.

`./offerowl --help` lists every command in plain words. `./offerowl <command> --help` explains one.

## What you need

- Docker. The typesetting (LibreOffice, Chromium, Tesseract, the fonts) runs in a container, so the host stays clean.
  Without Docker, `OFFEROWL_RENDERER=html` typesets with the Chrome or Edge on the PC and Node.js 22
  ([The renderer](ARCHITECTURE.md#the-renderer)).
- Python 3.10 or newer on the host. It only starts the container and talks to the AI agent; it needs no packages.
- bash. On Windows, use WSL.
- For the AI steps, one of: Claude Code signed in, the Codex CLI (`codex login`), or a local model server (Ollama, vLLM,
  LM Studio). Without any of them the typesetting and the checks work as usual; the AI steps stop with a clear message
  and you fill in the facts yourself.

## First time

```bash
OFFEROWL_NET=1 render/run.sh npm ci     # the typesetting libraries; the only step that needs the network
./offerowl selftest                     # build the fictional example end to end and check it
```

The first `render/run.sh` builds the container image, which takes several minutes. The self-test then typesets the example
resume and deck, runs the checks, plants a defect to see that the check catches it, and reads a scanned page with OCR.
It ends with one line that says PASS or FAIL. `./offerowl selftest --if-changed` skips the run when nothing it depends on
has changed since the last pass.

## The usual order of work

```bash
./offerowl init ~/my-application          # copy the example profile and settings; edit them from here
./offerowl ingest ~/my-material/          # (optional) fact candidates from old resumes, reports and slides; uses the AI backend
docker compose -f render/compose.yaml up -d ui   # (optional) review screen at http://127.0.0.1:8798: accept, drop and edit candidates
./offerowl draft write ~/my-application/profile.json   # (optional) first sentences -> profile.draft.json
./offerowl draft jd ~/my-application/profile.json posting.txt     # (optional) what the posting stresses: skills first, competencies to move back, project order
./offerowl draft translate ~/my-application/profile.json          # (optional) English profile -> profile.en.json
python3 src/figure_draft.py propose ~/my-application/profile.json   # (optional) the deck's figures from the evidence -> profile.figures.json
./offerowl build ~/my-application/profile.json ~/my-application/job.json   # resume and deck into output/, then the checks
```

- An AI suggestion never overwrites its input. It comes out as a new file next to it.
- A suggestion that holds a number, a tool name or a category that the evidence does not hold is dropped by the rules, and
  the reason is written to `output/_draft/`.
- A check result has two kinds of finding. "Things to polish" (a lone word on a line, an almost empty last page) go away
  when you tighten the text. "Defects" (a missing project, overflow, a broken figure) have to be fixed.
- The fields of a profile are described in [The profile format](DOCUMENTS.md#the-profile-format). The example is `examples/sample_ko.json`.
- `docker compose -f render/compose.yaml down` stops the review screen. It listens on 127.0.0.1 only and never restarts by itself.

## Commands

| Command | What it does | Needs |
|---|---|---|
| `init <folder> [--force] [--dry-run]` | Copies the example profile and a settings file into `<folder>`. Existing files are kept unless you add `--force`; `--dry-run` only lists what would be written | nothing |
| `ingest <folder or file>...` | Reads PDF, DOCX, PPTX and images (OCR) and proposes fact candidates, each with a quote that must really be in the source | AI backend |
| `draft write\|jd\|translate\|figures <profile.json>` | Asks the AI backend for sentences, job-posting fit, an English profile or figure data. Every suggestion goes through the fact check | AI backend |
| `build <profile.json> [job.json]` | Builds the resume and the deck into `output/`, and the resume in plain words for job sites that read a file (`<out>_plain.docx`, `<out>_plain.txt`), then runs the document check | Docker, or Chrome or Edge with `OFFEROWL_RENDERER=html` |
| `cover ...` | Builds a cover letter from a profile and a job posting | see `offerowl cover --help` |
| `interview ...` | Prepares the interview kit: question map, scenes, audits, search view | see `offerowl interview --help` |
| `panel` | Opens the local web panel | see `offerowl panel --help` |
| `open [--port N]` | Brings up the panel that runs on this PC (the app, a container, a port-forward or `panel`) in your browser, and prints its address; on a computer with no screen the address is the way in | a running panel |
| `api serve\|get\|post\|add-file\|wait ...` | Serves Offerowl's HTTP API alone, or calls one endpoint from the shell ([The HTTP API](ARCHITECTURE.md#the-http-api)) | see `offerowl api --help` |
| `import <resume.json> [-o profile.json]` | Reads a JSON Resume file into a new profile | nothing |
| `export <profile.json> [--lang ko\|en] [-o resume.json]` | Writes a profile as a JSON Resume file | nothing |
| `selftest [--if-changed]` | Builds the fictional example end to end and checks it | Docker, or Chrome or Edge with `OFFEROWL_RENDERER=html` |
| `llm [--list \| --probe <backend>]` | Shows which AI backend is in use and why; `--probe` makes one tiny test call | nothing |
| `doctor [--json] [--only ...]` | Checks what Offerowl needs on this PC and says what to do about what is missing | nothing |

`cover`, `interview`, `panel`, `api` and `doctor` are separate programs (`src/cover.py`, `src/interview/cli.py`,
`apps/panel/server.py`, `apps/api/__main__.py`, `src/doctor.py`), and `import` and `export` are `src/write_jsonresume.py`.
The launcher passes your arguments and the exit code through. When a file is missing it prints "not installed", names
the file, and exits with code 3.

Exit codes: 0 means done. The launcher itself uses 2 for a wrong command line and 3 for a command that is not installed
yet. Every other code comes from the command (for example `init` returns 1 when it refuses to overwrite files).

`python3 src/resume.py <command>` still works and runs the same code as `init`, `ingest`, `draft`, `build`, `selftest` and
`llm`.

## The AI backend

One backend is used at a time, and every task uses it. There is no mixing of a local model and a cloud agent.

| Backend | What it is | Set it with |
|---|---|---|
| `claude-code` | The Claude Code CLI you are signed in to (`claude -p`). No API key | `OFFEROWL_LLM=claude-code` |
| `codex` | The Codex CLI (`codex exec`, after `codex login`). Without an install: `OFFEROWL_CODEX_CMD="npx -y @openai/codex"` | `OFFEROWL_LLM=codex` |
| `openai-compat` | A local server with an OpenAI-compatible address: Ollama, vLLM, LM Studio | `OFFEROWL_LLM=openai-compat OFFEROWL_LLM_URL=http://127.0.0.1:11434 OFFEROWL_LLM_MODEL=<model>` |
| `none` | No model. The AI steps stop and you fill in the facts yourself | `OFFEROWL_LLM=none` |

Without `OFFEROWL_LLM` the default order is: Claude Code if it is installed and signed in, else Codex if it is
installed, else `none`. A Claude Code that is installed but signed out is skipped. If the sign-in state cannot be read,
as with an older CLI, Claude Code is still used. A backend that you chose by name is never replaced by another when
it fails: you see the reason.

`./offerowl llm` shows the four backends, which one is in use and what chose it:

```
* claude-code    available  /usr/local/bin/claude  [signed in]
  codex          missing    codex CLI not found (OFFEROWL_CODEX_CMD can point to npx)
  openai-compat  missing    OFFEROWL_LLM_URL is not set
  none           available  no model; a person fills in the facts

In use: claude-code (default order: signed-in Claude Code, else Codex, else none)
```

Offerowl starts the CLI as you installed it and never opens its login files. To use an API key with Claude Code, set
`ANTHROPIC_API_KEY`, which the CLI reads by itself. The terms of your plan apply to what you send through it
([Anthropic's page](https://code.claude.com/docs/en/legal-and-compliance)).

What goes to the agent: the text of the files you give `ingest`, and for `draft` the profile text, the fact candidates and
the posting, in small pieces. With `none` nothing leaves the PC. Every call appends one line to `output/_llm/calls.jsonl` with the
backend, the task, the seconds and the character counts; the text itself is never written.

## Settings

Settings are environment variables.

| Setting | Meaning | Default |
|:---|:---|:---|
| `OFFEROWL_LLM` | Backend: `claude-code`, `codex`, `openai-compat`, `none` | default order above |
| `OFFEROWL_LLM_MODEL` | Model name for `codex` (`-m`) and `openai-compat` | the backend's own |
| `OFFEROWL_LLM_URL` | Address of the `openai-compat` server; the scheme and a trailing `/v1` are optional | none |
| `OFFEROWL_LLM_KEY` | Bearer key, only for servers that ask for one | none |
| `OFFEROWL_LLM_REASONING` | `reasoning_effort` sent to `openai-compat`; an empty value sends nothing | `none` |
| `OFFEROWL_CODEX_CMD` | How to start Codex, for example `npx -y @openai/codex` | `codex` on PATH |
| `OFFEROWL_CODEX_PROFILE` | A profile from the Codex config file | none |
| `OFFEROWL_CODEX_OSS` | `ollama` or `lmstudio`: Codex talks to a local model | none |
| `OFFEROWL_LANG` | Language of messages, `ko` or `en` | from the locale, else English |
| `OFFEROWL_NET` | `1` opens the container's network (only `npm ci` needs it) | closed |
| `OFFEROWL_CPUS` | CPU cap of the container | 6 |
| `OFFEROWL_MEM` | Memory cap of the container | 4g |
| `OFFEROWL_ASSETS` | A folder of private assets (logos, screenshots) mounted read-only at `/offerowl-assets` | no mount |
| `OFFEROWL_THEME` | Colour set for the scripts in the container | the script's own |
| `OFFEROWL_THEME_FILE` | A JSON file with your own colour sets | none |
| `OFFEROWL_UID`, `OFFEROWL_GID` | User the review screen runs as; set them to `$(id -u)` and `$(id -g)` so its files stay yours | 0 and 0 |
| `OFFEROWL_UI_PORT` | Port of the review screen, on the host and in the container | 8798 |
| `OFFEROWL_DRY_RUN` | `1` makes `run.sh` print the docker command instead of running it | unset |
| `OFFEROWL_PDF_READER` | `pdfium` reads PDFs with PDFium even where poppler is installed | poppler when it is installed |
| `OFFEROWL_RENDERER` | `container` typesets in the render container, `html` with the PC's Chrome or Edge | `container` when Docker is there, else `html` when a browser can typeset |
| `OFFEROWL_BLIND` | `1` makes a blind edition (below) | unset |

`render/run.sh` hands `OFFEROWL_THEME`, `OFFEROWL_THEME_FILE`, `OFFEROWL_RENDERER`, `OFFEROWL_PDF_READER` and
`OFFEROWL_BLIND` to the scripts in the container, along with `OFFEROWL_FRESH`, `OFFEROWL_NOLOGOS`, `OFFEROWL_PROFILE`,
`OFFEROWL_LANG` and `OFFEROWL_BLIND_LANG`.

Language: `OFFEROWL_LANG=ko ./offerowl --help` prints Korean. With no setting the locale decides (`ko_KR` gives Korean,
anything else English). Put the setting in your shell profile to keep it.

## The review screen and the assets

`docker compose -f render/compose.yaml up -d ui` starts the fact review screen at <http://127.0.0.1:8798>. Its image is built
from the same recipe as the one `render/run.sh` uses (add `--build` after the recipe changes), it listens on 127.0.0.1
only, and it runs under the project name `offerowl` (container `offerowl-ui-1`).

A folder of private assets is mounted only when you ask for it. Compose cannot skip a mount when a variable is unset, so
the variant with assets is a second service behind a profile:

```bash
OFFEROWL_ASSETS=~/my-assets docker compose -f render/compose.yaml --profile assets up -d ui-assets
docker compose -f render/compose.yaml --profile assets down
```

Set `OFFEROWL_ASSETS` to a full path before you use that profile (Compose reads a relative one from `render/`); without it
the profile mounts the repository, which does nothing useful.

## A blind edition

For a document that hides who you are, set `OFFEROWL_BLIND=1`. Text that matches the table in `src/blind.json` is covered by a bar of the
original width, a red band marks the first page, and the photo is left out. The words are covered, never replaced. Put the companies,
customers and contacts to hide in the table's `mask`, as regular expressions: the table ships empty, and an empty table hides nothing.

## Colours and style

- Colour sets are in `src/themes.json`. Add your own with `OFFEROWL_THEME_FILE=<json>` and name one in `job.json` as `theme`.
- A style pack lists the characters and patterns a document must not hold. `src/style/default.json` is empty. Make your own
  and name it in `job.json` as `style`; the fact check and the drafts both apply it.

## Tests

```bash
python3 tests/cli/lint.py                       # syntax and lint pass: Python, JSON, JavaScript, shell
python3 -m unittest discover -s tests/cli -v    # the command, settings, stand-in backends, run.sh, compose, messages
```

None of them starts a container or calls a model. They are the same commands `.github/workflows/ci.yml` runs, followed by the
self-test with `OFFEROWL_LLM=none`.
