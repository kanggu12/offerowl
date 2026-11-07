<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img alt="Offerowl" src="docs/assets/logo-light.svg" width="380">
  </picture>
</p>

<p align="center">
  <b>Your resume, portfolio deck, cover letter and interview scripts, from the files you already have.</b><br>
  Every sentence is written from a fact in your files and checked against it before a document comes out.
</p>

<p align="center">
  <a href="https://github.com/kanggu12/offerowl/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/kanggu12/offerowl/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/kanggu12/offerowl/releases"><img alt="Release v0.1.0" src="docs/assets/badges/release.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="docs/assets/badges/license.svg"></a>
  <img alt="Runs on Windows, Linux and macOS" src="docs/assets/badges/runs-on.svg">
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> |
  <a href="#why-offerowl">Why Offerowl</a> |
  <a href="#what-you-get-back">What you get back</a> |
  <a href="docs/README.md">User guide</a> |
  <a href="docs/ARCHITECTURE.md">Architecture</a> |
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/guide-documents-dark.png">
    <img alt="The Offerowl panel: a fictional person's resume as it will print, one sentence selected, and beside it the words of the file that sentence was written from" src="docs/assets/guide-documents-light.png" width="920">
  </picture>
</p>

Offerowl reads your old resumes, portfolios and notes, keeps every fact with the words of the file it came from, and makes
your documents from those facts. Give it a posting and it tailors them to that job. It runs on your PC with the AI agent
you already use, and the PDFs land on your Desktop.

## Quick start

| Your PC | What to do | What you need |
|:---|:---|:---|
| **Windows, macOS or Linux** | [Download the app and open it](#the-app) | Edge, Chrome or Chromium, to typeset |
| **Linux or WSL 2, with Docker** | [`docker compose up`](#with-docker) | Docker |
| **A Kubernetes cluster** | [`helm install`](#kubernetes) | Helm 3 |
| **Python 3.10 or newer** | [`pipx install`](#with-python) | Docker, or the browser above |

All of them run the same panel. For writing, sign in to [Claude Code](https://code.claude.com/docs/en/setup) once;
Offerowl uses that sign-in, so no API key is needed. Codex or a local model works too, and with no AI at all an Offerowl
profile file you already have still becomes PDFs. Not sure? Use the app.

### The app

1. Download it for [Windows](https://github.com/kanggu12/offerowl/releases/latest/download/Offerowl-windows-x64.exe),
   [macOS on Apple silicon](https://github.com/kanggu12/offerowl/releases/latest/download/Offerowl-macos-arm64.zip),
   [macOS on Intel](https://github.com/kanggu12/offerowl/releases/latest/download/Offerowl-macos-x64.zip) or
   [Linux](https://github.com/kanggu12/offerowl/releases/latest/download/Offerowl-linux-x64), and open it. The app is not
   signed yet, so your system warns you once: [here is what to choose](docs/INSTALL.md#1-the-desktop-app).
2. **Drop your files or a folder** on the page as they are: PDF, Word, PowerPoint, text, photos of documents, a JSON
   Resume, a zip of any of them, or LinkedIn's data export. Add a posting's link or text if you have one.
3. **Take the PDFs from your Desktop.** The run does the rest with nothing to click. Add a posting later and a second run
   tailors the documents to it from the facts already kept.

To stop, choose **Quit** in the icon's menu in the tray or the menu bar.

<details>
<summary>Checking a download</summary>

Each release lists the SHA-256 of its files in `SHA256SUMS`: run `sha256sum -c --ignore-missing SHA256SUMS` in the
download folder. GitHub also records where each file was built: `gh attestation verify FILE --repo kanggu12/offerowl`.
</details>

### With Docker

```bash
git clone https://github.com/kanggu12/offerowl && cd offerowl
docker compose -f deploy/docker/compose.yaml up -d --build
./offerowl open
```

The image brings the typesetting tools and keeps your files in a volume.

### Kubernetes

```bash
helm install offerowl oci://ghcr.io/kanggu12/charts/offerowl --namespace offerowl --create-namespace
kubectl --namespace offerowl port-forward svc/offerowl 8797:8797 8796:8796
```

The chart runs one pod with a volume claim and a NetworkPolicy, under the restricted Pod Security level. Its notes say how
to reach the panel.

### With Python

```bash
pipx install https://github.com/kanggu12/offerowl/releases/download/v0.1.0/offerowl-0.1.0-py3-none-any.whl
offerowl panel --open
```

`offerowl doctor` says what the PC has and how to fix what is missing.

<details>
<summary>Everyday use: starting, stopping, updating</summary>

| To | The app | Docker | Python |
|:---|:---|:---|:---|
| Start | double-click the file | `docker compose -f deploy/docker/compose.yaml up -d` | `offerowl panel --open` |
| Open the panel again | the icon in the tray or the menu bar | `./offerowl open` | `offerowl open` |
| Stop | **Quit** in the icon's menu | `docker compose -f deploy/docker/compose.yaml down` | Ctrl+C |
| Check that it works | `--check` | `docker compose -f deploy/docker/compose.yaml exec app offerowl-doctor` | `offerowl doctor` |
| Update | start the new file instead | `git pull`, then `up -d --build` | `pipx install --force` the new wheel |
| Find your files | the icon's menu opens the data folder | the `offerowl-data` volume | the data folder |

Updates keep your files. [docs/INSTALL.md](docs/INSTALL.md) has the details of each way and how to remove it.
</details>

## Why Offerowl

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/chart-factcheck-dark.svg">
  <img alt="Texts drafted for the fictional example, by task. Resume: 184 texts, 164 passed as written, 20 stopped and rewritten from the same evidence, 0 dropped. Cover letter: 18 sentences, 0 stopped. Interview scenes: 6, 3 stopped. Why: 16 for a name the cited evidence lacks, 3 for a number the cited evidence lacks, 2 for a tool the profile does not show, 0 for a claim stronger than the evidence, 2 for wording the style pack bans" src="docs/assets/chart-factcheck-light.svg" width="100%">
</picture>

<sub>Measured on the fictional person in `examples/` by `tools/measure.py`, replaying one recorded run of the AI backend.</sub>

A model that writes a resume writes what sounds good. Offerowl keeps a fact only when its words are found in its file,
and lets a document out only when every number, name and tool in it is in the evidence its sentence cites. "Led" cannot
stand where the evidence says "helped".

- **You never type your career again.** Files, a folder, a posting's link, a screenshot of the application form: the
  company, the role, the form's questions and their limits are read from them.
- **The whole application from one profile.** Resumes in Korean and English, a 16:9 portfolio deck, a cover letter, the
  form's answers and interview scripts, all from the same facts.
- **Every sentence shows its source.** Click a sentence in the panel to see the words of the file behind it, then change
  it, rewrite it from that evidence, or lock it. A sentence with no evidence cannot be exported.
- **Interview scripts from what you sent.** The ten likeliest questions for the posting get a short dialogue in English
  with the Korean under each line, searchable on your PC, with practice and printable cue cards.
- **Uses the agent you already have.** Claude Code or Codex with your own sign-in, or a local model.
- **Stays on your PC.** Your files and documents live in a folder on it, and only the text a step needs goes to the agent.
- **Open source.** MIT licensed, with the test suite run on every push.

## What you get back

<img alt="A resume page, two slides of a portfolio deck and a cover letter, made by Offerowl for the same fictional person" src="docs/assets/gallery.png">

<sub>Typeset from the fictional person in `examples/`, with no edits to the pages.</sub>

| Document | Formats | Checked by |
|:---|:---|:---|
| **Resume**, Korean and English, in three forms: a detailed career description, one column for job sites that read a file, and Korean application tables | DOCX, PDF, a plain one-column DOCX and text | fact check, claim strength, page fill, line ends, overflow |
| **Portfolio deck**, 16:9, with figures drawn from data, in two looks and six colour sets | PDF | overflow, overlap, arrow ends, small text, contrast |
| **Cover letter**, the posting's duties in the posting's order | DOCX, PDF | fact check, no resume sentence repeated, one page |
| **Interview kit**, a question map, scripts, search, practice, cue cards | a local page, PDF | scene form, grounded numbers and names, posting coverage, consistency with what you submitted |
| **Application board**, dates, next steps and reminders | a local page, iCalendar | |

JSON Resume files go in and come out, so you can bring your data with you and take it elsewhere.

## What it runs on

| | Needed | Recommended |
|:---|:---|:---|
| System | Windows 10 or 11 (64-bit), macOS on Apple silicon or Intel, or Linux on x86-64 with glibc 2.35 or newer (Ubuntu 22.04, Debian 12) | The apps are built and checked on Windows Server 2025, macOS 26 and 15, and Ubuntu 22.04 |
| Memory | 8 GB: typesetting uses up to 4 GB while it runs | more, by the size of the model, if a local model runs on the same PC |
| Disk | about 200 MB for the app and what it unpacks on its first start, plus your files | 4 GB free for Docker, whose typesetting image is about 1.5 GB |
| Browser, for the PDFs | Edge or Chrome on Windows and macOS, Chrome or Chromium on Linux | |
| AI | none, to typeset a profile file you already have | Claude Code with your sign-in; Codex, or a local model with an OpenAI-compatible address |
| Network | only to download, and to reach your AI agent | |

On a network with no internet, see [docs/OFFLINE.md](docs/OFFLINE.md) for what to carry and what cannot work there.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagram-pieces-dark.svg">
  <img alt="Your files and the panel in your browser go to the Offerowl server on your PC. The server reads the files, keeps the facts their quotes back, plans each job, has the one AI backend you chose write from that evidence, typesets and checks. It sends the AI backend the text of the files you add, the posting and the evidence of the part being written, and gives back a resume, a portfolio deck, a cover letter and an interview kit, all on your PC" src="docs/assets/diagram-pieces-light.svg" width="100%">
</picture>

Your files and the panel talk to one local server. It sends the one AI backend you chose the text of the files you add,
the posting and the evidence of the part being written, and takes back fact candidates and drafts that cite that evidence.
A drafted sentence then goes this way:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagram-sentence-dark.svg">
  <img alt="How one sentence is made. A fact you confirmed carries the source&#x27;s own words. The AI backend drafts the sentence from that evidence and cites its ids. The fact check holds every number, name, tool and claim against the evidence: a sentence that fails is stopped, rewritten once from the same evidence, and dropped if it still fails. The style pack checks the wording. The page is typeset, the layout is checked, and then it can be exported" src="docs/assets/diagram-sentence-light.svg" width="100%">
</picture>

The checks cover numbers, names, tools and how strongly a sentence states your part. Whether a sentence means what its
source means is for you to judge, so each one is shown beside its source.

## How it compares

Good open source tools cover parts of this, and each kind does something better: job search agents find the jobs, Reactive
Resume has more templates and a hosted site, practice apps go deeper on speech.

| | Offerowl | Job search agents | Resume tailoring | Resume suites | Interview practice apps |
|:---|:---:|:---:|:---:|:---:|:---:|
| Resume and cover letter from one profile | yes | yes | yes | yes, with AI | no |
| A 16:9 portfolio deck from the same profile | yes | no | no | no | no |
| Interview scripts from your own documents | yes | prep notes, role play | prep notes | a briefing | no |
| Each sentence linked to its evidence | yes | opt-in | yes | a pointer to check | no |
| Numbers and names checked before a document comes out | yes | yes | yes | flagged for you | no |
| Finds and scores jobs for you | no, by design | yes | some | search | no |
| Useful with no AI at all | yes | the job scan | some parts | yes | no |
| No terminal needed | yes, one-file app | no | no | a hosted site | hosted, closed |
| License | MIT | MIT, AGPL | Apache-2.0, AGPL-3.0 | MIT | closed |

<sub>Examples of each kind: career-ops, ai-job-search and JobOps; Resume Matcher, Dossier and JobCtrl; Reactive Resume and
RenderCV; Yoodli and Final Round AI. As their own pages described them on 2026-11-05.</sub>

## Choosing the AI backend

| `OFFEROWL_LLM` | Uses | Sign in |
|:---|:---|:---|
| `claude-code` (first choice when signed in) | the Claude Code CLI with this PC's login | `claude` once |
| `codex` | the Codex CLI with this PC's login | `codex login` |
| `openai-compat` | a server with an OpenAI-compatible address: Ollama, vLLM, LM Studio | `OFFEROWL_LLM_URL` and, when it asks for one, `OFFEROWL_LLM_KEY` |
| `none` | no model: a profile file still becomes PDFs, and building and checking still work | |

The panel finds the agent by itself and has one switch to use it or not. One backend at a time writes everything a person
reads. To use an API key instead of a sign-in, set `ANTHROPIC_API_KEY`, which Claude Code reads by itself.

## Privacy

- Your files, your profile and your documents stay in a folder on your PC, and the PDFs are copied to your Desktop.
- With an agent on, it gets only what the current step needs: the text of a file you add, your facts and the posting
  when it writes, the evidence of the part being written. They go to Anthropic for Claude Code, to OpenAI for Codex, and
  only to the server you named for a local model.
- Offerowl sends no telemetry and never opens the CLI's login files. The agent's panel counts the day's requests, their
  time and tokens on your PC.
- The panel has no login, so only this PC can open it: the app and the Python package listen on 127.0.0.1, the compose
  file publishes its ports on 127.0.0.1, and the Helm chart's Service stays inside the cluster until you forward it.

Offerowl starts the CLI you installed and signed in to, unchanged, and the terms of your plan apply to what you send
through it ([Anthropic's legal and compliance page](https://code.claude.com/docs/en/legal-and-compliance)). Claude Code
and Codex are products of Anthropic and OpenAI; Offerowl is an independent project, not made or endorsed by either. The
details are in [Security and privacy](docs/README.md#12-security-and-privacy).

## Documentation

- [User guide](docs/README.md): the panel from your first files to a finished application, with pictures.
- [Installing](docs/INSTALL.md) and [closed networks](docs/OFFLINE.md): each way to run it, updating and removing.
- [The command line](docs/USAGE.md): every command, for scripts and automation.
- [The documents](docs/DOCUMENTS.md): the resume's and the deck's parts, the deck's figures, cover letters and the profile
  format.
- [The interview kit](docs/INTERVIEW.md): the question map, the scripts, search, practice and cue cards.
- [Architecture](docs/ARCHITECTURE.md): the pieces, the modules, the data, the HTTP API, the renderer and the reasons
  behind them.
- [Drafting from evidence](docs/WRITING.md) and [design decisions](docs/DECISIONS.md): how every sentence is written, and
  what was measured for the steps that decide.
- [Changelog](CHANGELOG.md): what changed in each release.

The panel, the messages and the documents come in English and Korean. To add a language, see
[Contributing](CONTRIBUTING.md#add-a-language).

## Contributing

Most of Offerowl can be worked on with no model and no account: the tests run with stand-in backends and fictional people.
Start with [CONTRIBUTING.md](CONTRIBUTING.md): how the pieces fit, the setup, the tests, and recipes for adding a theme, a
figure, a check or an AI backend.

```bash
OFFEROWL_NET=1 ./run.sh npm ci     # the typesetting libraries, once
./offerowl selftest                # build the fictional example end to end and check it
python3 -m unittest discover -s tests/cli
```

## License

MIT ([LICENSE](LICENSE)). The libraries, fonts and programs Offerowl uses are listed with their licenses in
[THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md).
