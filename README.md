<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img alt="Offerowl" src="docs/assets/logo-light.svg" width="360">
  </picture>
</p>

<p align="center">
  <b>Put in the files you already have. Get the application back.</b><br>
  Old resumes, portfolios and notes go in. Resumes in Korean and English, a portfolio deck, a cover letter and interview
  scripts come out, every sentence checked against your files.
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-f2c744"></a>
  <a href="#quick-start"><img alt="Runs on Windows, macOS and Linux" src="https://img.shields.io/badge/runs%20on-Windows%20%7C%20macOS%20%7C%20Linux-1b2e4b"></a>
  <a href="#other-ways-to-run-it"><img alt="Docker Compose" src="https://img.shields.io/badge/Docker-Compose-1b2e4b?logo=docker&logoColor=white"></a>
  <a href="#other-ways-to-run-it"><img alt="Kubernetes with Helm" src="https://img.shields.io/badge/Kubernetes-Helm-1b2e4b?logo=helm&logoColor=white"></a>
  <a href="#choosing-the-ai-backend"><img alt="AI: Claude Code, Codex or a local model" src="https://img.shields.io/badge/AI-Claude%20Code%20%7C%20Codex%20%7C%20local-1b2e4b"></a>
  <a href="#what-comes-out"><img alt="Documents in Korean and English" src="https://img.shields.io/badge/documents-Korean%20%7C%20English-1b2e4b"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> &nbsp;|&nbsp;
  <a href="#why-offerowl">Why Offerowl</a> &nbsp;|&nbsp;
  <a href="#what-comes-out">What comes out</a> &nbsp;|&nbsp;
  <a href="#how-it-works">How it works</a> &nbsp;|&nbsp;
  <a href="docs/README.md">User guide</a> &nbsp;|&nbsp;
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.png">
    <img alt="Four views of the panel with a fictional person. 1, Make: the files dropped, the run's steps with the Claude Code panel, and the finished documents as tiles. 2, Documents: the resume as it prints, one sentence selected, and the words of the file it rests on. 3, A job: how the posting fits, line by line, with the evidence for each line. 4, Interview: the likely questions in columns, with scripts for them" src="docs/assets/hero-light.png" width="100%">
  </picture>
</p>

Offerowl reads your old resumes, portfolios and notes, keeps every fact with the words of the file it came from, and makes
your documents from those facts. Give it a posting and it tailors them to that job. It runs on your PC with the AI agent
you already use, and the PDFs land on your Desktop.

## Quick start

| Your computer | What to do | What you install |
|:---|:---|:---|
| **Windows 10 or 11** | [Download the app and double-click it](docs/INSTALL.md#1-the-desktop-app) | Nothing |
| **macOS**, Apple silicon or Intel | [Download the app and open it](docs/INSTALL.md#1-the-desktop-app) | Chrome or Edge, for the PDFs |
| **Linux** | [Download the app and run it](docs/INSTALL.md#1-the-desktop-app) | Chrome or Chromium, for the PDFs |
| **Any computer with Docker** | [`docker compose up`](docs/INSTALL.md#2-a-container-docker-compose) | Docker |
| **A Kubernetes cluster** | [`helm install`](docs/INSTALL.md#3-a-kubernetes-cluster-helm) | The chart |
| **Python 3.10 or newer** | [`pipx install`](docs/INSTALL.md#4-the-python-package) | The package |

The app is `Offerowl-windows-x64.exe`, `Offerowl-macos-arm64.zip`, `Offerowl-macos-x64.zip` or `Offerowl-linux-x64` on the
[latest release](https://github.com/kanggu12/offerowl/releases/latest). It is not signed yet, so the system asks once:
[what to choose on each system](docs/INSTALL.md#1-the-desktop-app). Then:

1. **Sign in to [Claude Code](https://code.claude.com/docs/en/setup) once**, if you have not. Offerowl finds it and uses
   that sign-in. Codex or a local model works too.
2. **Drop your files or a folder** on the page, or paste its path. Add a posting's link or text if you have one.
3. **Take the PDFs from your Desktop.** The run reads, keeps the facts, writes, translates, typesets and checks on its own,
   with nothing to click. A posting given later is tailored from the facts already kept.

## Why Offerowl

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/stats-dark.svg">
  <img alt="4 documents from one profile; 99% sentences with evidence; 23 texts the check stopped; 10 s from one file to the PDFs" src="docs/assets/stats-light.svg" width="100%">
</picture>

<sub>Measured on the fictional example by `tools/measure.py`, on one PC, typesetting in the container. Drafts replay one
recorded run of the AI backend, so anyone can get the same counts. Timings change a little from run to run.</sub>

- **Nothing to fill in.** Drop what you have, as it is: PDF, Word, PowerPoint, text, photos of documents, a JSON Resume, or a
  folder of them. The run finds your name and contact in them too.
- **Every sentence keeps its source.** A fact is kept only when its words are found in its file, and each sentence of a
  document cites the facts it rests on. Click a sentence in the panel to see them.
- **Checked before it comes out.** Every number, name and tool, and how strongly a sentence states your part, is held
  against that evidence. A sentence that fails is rewritten once, then dropped.
- **The whole application.** Resumes in three forms, a 16:9 portfolio deck, a cover letter for the posting, and interview
  scripts in English with the Korean under each line.
- **Uses the agent you already have.** Claude Code and Codex run through their own CLI and your sign-in, so no API key is
  needed. A local model works too, and with none at all a profile file still becomes PDFs.
- **On your PC.** Your files and documents stay in a folder of yours. The panel listens on 127.0.0.1 only, and Offerowl
  sends no telemetry.

## What comes out

<img alt="A resume page, two slides of a portfolio deck and a cover letter, made by Offerowl for the same fictional person" src="docs/assets/gallery.png">

<sub>Typeset from the fictional person in `examples/`, with no edits to the pages.</sub>

| Document | Formats | Checked by |
|:---|:---|:---|
| **Resume**, Korean and English, in three forms: a detailed career description, one column for job sites that read a file, and Korean application tables | DOCX, PDF, a plain one-column DOCX and text | fact check, claim strength, page fill, line ends, overflow |
| **Portfolio deck**, 16:9, with figures drawn from data, in two looks and six colour sets | PDF | overflow, overlap, arrow ends, small text, contrast |
| **Cover letter**, the posting's duties in the posting's order | DOCX, PDF | fact check, no resume sentence repeated, one page |
| **Interview kit**, a question map, scripts, search, practice, cue cards | a local page, PDF | scene form, grounded numbers and names, posting coverage, consistency with what you submitted |
| **Application board**, dates, next steps and reminders | a local page, iCalendar | |

<img alt="The same fictional resume in the detailed form, the one-column form and the table form, and the deck's cover in its classic look in navy and its light look in wine" src="docs/assets/forms.png">

JSON Resume files go in and come out, so you can bring your data with you and take it elsewhere.

## Every sentence keeps its source

A fact is kept only when its quote is found in its file, and a document comes out only when every number, name and tool
in it is in the evidence its sentence cites. "Led" cannot stand where the evidence says "helped". A sentence that fails is
rewritten once from the same evidence, and dropped if it fails again.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/chart-factcheck-dark.svg">
  <img alt="Texts drafted for the fictional example, by task. Resume: 184 texts, 164 passed as written, 20 stopped and rewritten from the same evidence, 0 dropped. Cover letter: 18 sentences, 0 stopped. Interview scenes: 6, 3 stopped. Why: 16 for a name the cited evidence lacks, 3 for a number the cited evidence lacks, 2 for a tool the profile does not show, 0 for a claim stronger than the evidence, 2 for wording the style pack bans" src="docs/assets/chart-factcheck-light.svg" width="100%">
</picture>

Click any sentence of the resume or the letter in the panel to see the words of the file behind it. Change it there,
regenerate it from that evidence, or lock it. A sentence with no evidence is marked, and it cannot be exported. The
checks cover numbers, names, tools and how strongly a sentence states your part; what a sentence means beyond that is
yours to read, which is why each one sits beside its source.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/guide-documents-dark.png">
  <img alt="The documents view: the resume as it will print, one sentence selected, and beside it the inspector with the words of the file that sentence rests on" src="docs/assets/guide-documents-light.png" width="100%">
</picture>

## The interview scripts

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagram-interview-dark.svg">
  <img alt="The interview kit. The posting, the resume and the portfolio you sent, and your confirmed facts, give the question map: questions for each posting line, resume line, portfolio page and term, plus behavioral, company and opening questions. Each question gets a scene, a short dialogue in English with the Korean translation under each line and speech marks, drafted by the AI backend from your evidence and checked. Audits rate how well the scenes cover the posting and compare them with what you sent. The search view finds a scene by keyword on your PC, practice mode asks the questions and gives feedback, and cue cards print the scenes" src="docs/assets/diagram-interview-light.svg" width="100%">
</picture>

With a posting, the run writes the scripts of the ten likeliest questions, and the interview view writes more. Each script
is a short dialogue in English with the Korean under each line, and its numbers and names come from your evidence.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/screenshot-interview-dark.png">
  <img alt="The kit's search view after typing a word from a question: the English script first with speech marks, stress and one key phrase, and the Korean translation in a note box under it" src="docs/assets/screenshot-interview-light.png" width="100%">
</picture>

Type a word from the question and the scene comes up: the English first, the translation in a note under it, the
interviewer dimmed. Breaths, sentence ends, stress and one key phrase are marked in each answer. The search runs in the
page with no model.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/chart-interview-dark.svg">
  <img alt="The example interview kit: search finds the right scene first 15 of 15 times and in the top three 15 of 15; cards with no defects 18 of 18 at 2560 by 1300, 18 of 18 at 1440 by 900, 18 of 18 at 390 by 844; the audit finds 2 of the answer key&#x27;s 3 findings by rules alone, with 25 lines flagged to read, and 3 of 3 with the AI consistency pass, with 26 flagged" src="docs/assets/chart-interview-light.svg" width="100%">
</picture>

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

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) has the modules, the data and the reasons behind the design.

## Other ways to run it

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagram-ways-dark.svg">
  <img alt="Four ways to run Offerowl. The app is one file that starts the panel and its server on your PC and typesets with the browser you already have. The container runs the panel, the engine, the interview view and the typesetting tools together, with a volume for your files. The Helm chart runs the same in one pod with a volume claim, reached by a port-forward. The Python package gives the offerowl command and the panel, and typesets with Docker or with the browser already on your PC" src="docs/assets/diagram-ways-light.svg" width="100%">
</picture>

They all open the same panel at <http://127.0.0.1:8797>.

```bash
# Docker: the typesetting tools come with it, and your files live in a volume
git clone https://github.com/kanggu12/offerowl && cd offerowl
docker compose -f deploy/docker/compose.yaml up -d --build

# Kubernetes: one pod with a volume claim and a NetworkPolicy, under the restricted Pod Security level
helm install offerowl oci://ghcr.io/kanggu12/charts/offerowl --namespace offerowl --create-namespace
kubectl --namespace offerowl port-forward svc/offerowl 8797:8797 8796:8796

# Python
pipx install https://github.com/kanggu12/offerowl/releases/download/v0.1.0/offerowl-0.1.0-py3-none-any.whl
offerowl doctor            # what this PC has, and how to fix what is missing
offerowl panel --open
```

<details>
<summary>Everyday use: starting, stopping, updating</summary>

| To | The app | Docker | Python |
|:---|:---|:---|:---|
| Start | double-click the file | `docker compose -f deploy/docker/compose.yaml up -d` | `offerowl panel --open` |
| Open the panel again | the icon by the clock | <http://127.0.0.1:8797> | <http://127.0.0.1:8797> |
| Stop | **Quit** in the icon's menu | `docker compose -f deploy/docker/compose.yaml down` | Ctrl+C |
| Check that it works | `--check` | `docker compose -f deploy/docker/compose.yaml exec app offerowl-doctor` | `offerowl doctor` |
| Update | start the new file instead | `git pull`, then `up -d --build` | `pipx install --force` the new wheel |
| Find your files | the icon's menu opens the data folder | the `offerowl-data` volume | the data folder |

Updates keep your files.
</details>

[docs/INSTALL.md](docs/INSTALL.md) has the details of each way, how to update and how to remove it.
[docs/OFFLINE.md](docs/OFFLINE.md) says what to carry to a closed network, and what cannot work there.
[docs/USAGE.md](docs/USAGE.md) has every command for scripts and automation.

## Your data

Your files, your profile and your documents stay in a folder on your PC, and the PDFs are copied to your Desktop. With an
agent on, it is sent only what the step at hand needs:

| Sent to the agent | When |
|:---|:---|
| The text of a file you add | when the file is read |
| Your facts and the posting | when it writes the resume or tailors a job |
| Each project's evidence | when it draws the deck's figures |
| The evidence of the sentence or part being written | when it writes or rewrites that part |
| The passages of your files that speak to a question | when it writes an interview script |
| The words of your profile that a draft does not hold | when it makes the English edition |
| Your answers | in practice |

They go to Anthropic for Claude Code, to OpenAI for Codex, and only to the server you named for a local model. Offerowl
sends no telemetry. The agent's panel shows the account, the model, and the day's requests with their time and tokens,
counted on your PC from Offerowl's own requests; Offerowl never opens the CLI's login files.

Offerowl starts the CLI you installed and signed in to, unchanged, for your own use on your own PC, and the terms of your
plan apply to what you send through it. Anthropic describes what its plans allow on its
[legal and compliance page](https://code.claude.com/docs/en/legal-and-compliance). To use an API key instead, set
`ANTHROPIC_API_KEY`, which Claude Code reads by itself. Claude Code and Codex are products of Anthropic and OpenAI.
Offerowl is an independent project, not made or endorsed by either.

The panel has no login, so it is open to your own PC only: the app and the Python package listen on 127.0.0.1, the
compose file publishes its ports on 127.0.0.1, and the Helm chart's Service stays inside the cluster until you forward it.

## How it compares

Good open source tools cover parts of this, and each kind does something better: job search agents find the jobs, Reactive
Resume has 18 templates and a hosted site, practice apps go deeper on speech. Offerowl's part is one profile with its
sources behind four documents, a portfolio deck among them, on your own PC with no terminal.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/chart-compare-dark.svg">
  <img alt="What each kind of tool covers. Resume and cover letter from one profile: Offerowl yes, Job search agents yes, Resume tailoring yes, Resume suites yes, Interview practice apps no; A portfolio deck from the same profile: Offerowl yes, Job search agents no, Resume tailoring no, Resume suites no, Interview practice apps no; Interview scripts from your documents: Offerowl yes, Job search agents partly, Resume tailoring partly, Resume suites partly, Interview practice apps no; Each sentence linked to its evidence: Offerowl yes, Job search agents partly, Resume tailoring yes, Resume suites partly, Interview practice apps no; Facts checked against their source: Offerowl yes, Job search agents partly, Resume tailoring yes, Resume suites partly, Interview practice apps no; Numbers and names checked first: Offerowl yes, Job search agents yes, Resume tailoring yes, Resume suites partly, Interview practice apps no; An audit across resume, deck and answers: Offerowl yes, Job search agents partly, Resume tailoring no, Resume suites no, Interview practice apps no; Useful with no AI at all: Offerowl yes, Job search agents partly, Resume tailoring partly, Resume suites yes, Interview practice apps no; No terminal needed: Offerowl yes, Job search agents no, Resume tailoring no, Resume suites partly, Interview practice apps partly; Container and Helm chart: Offerowl yes, Job search agents partly, Resume tailoring partly, Resume suites partly, Interview practice apps no; Deep spoken practice: Offerowl partly, Job search agents partly, Resume tailoring no, Resume suites partly, Interview practice apps yes; Help during a live interview: Offerowl no, Job search agents no, Resume tailoring no, Resume suites no, Interview practice apps yes; Many resume templates: Offerowl partly, Job search agents partly, Resume tailoring yes, Resume suites yes, Interview practice apps no; Finds and scores jobs for you: Offerowl no, Job search agents yes, Resume tailoring partly, Resume suites partly, Interview practice apps no" src="docs/assets/chart-compare-light.svg" width="100%">
</picture>

<sub>Drawn from the table below. Tools listed are examples of each kind, as their own pages described them on 2026-11-05. A mark
in a column means at least one of its tools does it; the words say which.</sub>

<details>
<summary>The table behind the chart, with the tools named</summary>

| | Offerowl | Job search agents (career-ops, ai-job-search, JobOps) | Resume tailoring (Resume Matcher, Dossier, JobCtrl) | Resume suites (Reactive Resume, RenderCV) | Interview practice apps (Yoodli, Final Round AI) |
|:---|:---:|:---:|:---:|:---:|:---:|
| Resume and cover letter from one profile | yes | yes | yes | yes, with AI | no |
| A 16:9 portfolio deck from the same profile | yes | no | no | no | no |
| Interview scripts with translation and speech marks | yes | prep notes, role play | prep notes | a briefing, in Reactive Resume | no |
| Search over your own scripts | yes | no | no | no | no |
| Each sentence linked to its evidence | yes | opt-in, in career-ops | yes, in JobCtrl | a pointer to check, in Reactive Resume | no |
| Fact candidates checked against their source on import | yes | opt-in, in career-ops | yes, in Dossier | keeps the quote, no check | no |
| Numbers and names checked before a document comes out | yes | yes | yes | flagged for you to check | no |
| An audit across resume, portfolio and interview answers | yes | partly | no | no | no |
| Spoken practice | timer, transcript, your facts | text, role play | no | record and feedback, in Reactive Resume | yes, and more of it |
| Help during a live interview | no | no | no | no | yes, in Final Round AI |
| Finds and scores jobs for you | no, by design | yes | some | search, in Reactive Resume | no |
| Resume templates | 3 forms, 6 colour sets | a few | 10 to 12 | 9 to 18 | no |
| Your Claude Code or Codex sign-in | yes | yes | yes | as a plugin or skill | no |
| A local model | yes | yes | yes | yes, in Reactive Resume | no |
| Useful with no AI at all | yes | the job scan | some parts | yes | no |
| No terminal needed | yes, one-file app | no | no | a hosted site | hosted, closed |
| Container and Helm chart | both | container | container | container | no |
| License | MIT | MIT, AGPL with a clause | Apache-2.0, AGPL-3.0 | MIT | closed |

</details>

## Choosing the AI backend

| `OFFEROWL_LLM` | Uses | Sign in |
|:---|:---|:---|
| `claude-code` (first choice when signed in) | the Claude Code CLI with this PC's login | `claude` once |
| `codex` | the Codex CLI with this PC's login | `codex login` |
| `openai-compat` | a server with an OpenAI-compatible address: Ollama, vLLM, LM Studio | `OFFEROWL_LLM_URL` and, when it asks for one, `OFFEROWL_LLM_KEY` |
| `none` | no model: a profile file still becomes PDFs, and building and checking still work | |

The panel finds the agent by itself and has one switch to use it or not. One backend at a time writes everything a person
reads. [docs/DECISIONS.md](docs/DECISIONS.md) measures whether a small local decision model could take over the steps that
only decide, and none has passed yet.

## Guides

| Using Offerowl | For |
|:---|:---|
| [User guide](docs/README.md) | The panel from your first files to a finished application, with pictures |
| [Installing](docs/INSTALL.md) | Each way to run it, the doctor, updating and removing |
| [Closed networks](docs/OFFLINE.md) | What to carry to a PC or cluster with no internet, and what cannot work there |
| [The command line](docs/USAGE.md) | Every command, for scripts and automation |
| [The interview kit](docs/INTERVIEW.md) | The question map, the scripts, search, practice and cue cards |
| [The portfolio deck](docs/DECK.md) | The deck's slides, its figure library, and how its figures are drafted |
| [Cover letters](docs/COVER.md) | How a letter answers a posting's lines, and its four rules |
| [The panel and the app](docs/APP.md) | Every view of the panel, the desktop app and its one-file build |

| Working on the code | For |
|:---|:---|
| [Architecture](docs/ARCHITECTURE.md) | The pieces, the modules, the data and the reasons behind them |
| [Drafting from evidence](docs/WRITING.md) | The step that writes every sentence from cited facts |
| [Design decisions](docs/DECISIONS.md) | The steps that decide rather than write, and what was measured for each |
| [Resume and deck parts](docs/PARTS.md) and [the profile format](docs/profile.schema.md) | What each part draws, and the file that holds a person's facts |
| [The HTTP API](docs/API.md) and [the renderer](docs/RENDER.md) | The one API the panel uses, and the two ways of typesetting |
| [The pictures and the brand](docs/VISUALS.md) | The mark, the colours, and how every picture here is made |
| [Roadmap](docs/ROADMAP.md) | What is there, and what comes next |

The panel, the messages and the documents come in English and Korean. To add a language, see
[Contributing](CONTRIBUTING.md#add-a-language).

## Contributing

You can work on most of Offerowl with no model and no account: the tests run with stand-in backends and fictional people.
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
