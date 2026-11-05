<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img alt="offerowl" src="docs/assets/logo-light.svg" width="380">
  </picture>
</p>

<p align="center">
  <b>From one evidence-backed profile to a resume, a portfolio deck, a cover letter and an interview kit.</b><br>
  It reads the files you already have, keeps only the facts you confirm, and checks every document against them.
</p>

<p align="center">
  <a href="https://github.com/kanggu12/offerowl/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/kanggu12/offerowl/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/kanggu12/offerowl/releases"><img alt="Release" src="https://img.shields.io/github/v/release/kanggu12/offerowl?include_prereleases&sort=semver"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-2a78d6.svg"></a>
  <img alt="Runs on Windows, macOS and Linux" src="https://img.shields.io/badge/runs%20on-Windows%20%7C%20macOS%20%7C%20Linux-555.svg">
  <img alt="AI: Claude Code, Codex, a local model or none" src="https://img.shields.io/badge/AI-Claude%20Code%20%7C%20Codex%20%7C%20local%20%7C%20none-555.svg">
  <img alt="Documents in Korean and English" src="https://img.shields.io/badge/documents-Korean%20%7C%20English-555.svg">
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> |
  <a href="#why-offerowl">Why Offerowl</a> |
  <a href="#what-it-makes">What it makes</a> |
  <a href="#how-it-compares">How it compares</a> |
  <a href="docs/README.md">User guide</a> |
  <a href="docs/ARCHITECTURE.md">Architecture</a> |
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/screenshot-dark.png">
    <img alt="The Offerowl panel: a resume on the canvas as it will print, one sentence selected, and on the right the source's own words that sentence rests on, with the file they came from" src="docs/assets/screenshot-light.png">
  </picture>
</p>

Offerowl prepares the documents and the interview for the jobs you pick. Give it what you already have: old resumes,
portfolios, reports, notes. It pulls out fact candidates, each with a quote from its source, and you confirm the ones
that are true. For each job it then makes a resume, a 16:9 portfolio deck, a cover letter and an interview kit from those
facts, and it checks them before you get them.

It runs on your own PC and uses the AI agent you are already signed in to (Claude Code or Codex), a local model, or no AI
at all. It does not search for jobs and it does not apply for you.

## Before you send anything

Offerowl checks numbers, names, tools and how strongly a sentence states your part. It cannot check everything a
sentence means, so read what it writes: the panel shows each sentence with its evidence for that reason.

## Why Offerowl

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/stats-dark.svg">
  <img alt="4 documents from one profile; 99% sentences with evidence; 23 texts the check stopped; 1.8 s to the first resume" src="docs/assets/stats-light.svg">
</picture>

<sub>Measured on the fictional example by `tools/measure.py`, on one PC, typesetting in the container. Drafts replay one
recorded run of the AI backend, so anyone can get the same counts. Timings change a little from run to run.</sub>

Most AI writing tools ask you to trust the result. Offerowl makes each sentence show where it came from, and it stops the
ones whose evidence does not hold.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/chart-factcheck-dark.svg">
  <img alt="Texts drafted for the fictional example, by task. Resume: 184 texts, 164 passed as written, 20 stopped and rewritten from the same evidence, 0 dropped. Cover letter: 18 sentences, 0 stopped. Interview scenes: 6, 3 stopped. Why: 16 for a name the cited evidence lacks, 3 for a number the cited evidence lacks, 2 for a tool the profile does not show, 0 for a claim stronger than the evidence, 2 for wording the style pack bans" src="docs/assets/chart-factcheck-light.svg">
</picture>

- **Every sentence has a source.** Click a sentence of the resume or the letter on the canvas to see the source's own
  words and the file they came from. A resume sentence can be edited, regenerated from that evidence, or locked against
  both. A sentence with no evidence is marked, and it cannot be exported.
- **Checked at both ends.** A fact candidate whose quote is not in its file is dropped when it is read. Before a document
  reaches you, every number, name and tool must be in the evidence the sentence cites, and "led" cannot stand where the
  evidence says "helped".
- **Four documents, one set of facts.** The resume, the deck and the cover letter read the same profile, and the
  interview audit compares each script with the resume and the portfolio you submitted.
- **An interview kit from your own documents.** Likely questions from the posting, your resume, your portfolio and every
  term you used. Dialogue scripts with a translation and speech marks, a search view over them, and spoken practice that
  points out departures from your facts.
- **Uses the agent you already have.** Claude Code and Codex run through their own CLI and your sign-in, so no API key is
  needed, and Offerowl never opens their login files. A local OpenAI-compatible server works too. One backend writes
  everything, and with none you still get typesetting, checks, search and the tracker.
- **Local first.** The panel is open to your own PC only. Your files stay on it, and with an agent on, every action that
  sends something says so.
- **No terminal needed, and ready for a server.** An app for Windows, macOS and Linux that starts with a double-click, plus a
  container and a Helm chart from the same code.
- **Open source.** MIT licensed, and CI runs the test suite on pushes to main and on pull requests.

## Quick start

Pick one. They all open the same panel at <http://127.0.0.1:8797>.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagram-ways-dark.svg">
  <img alt="Four ways to run Offerowl. The app is one file that starts the panel and its server on your PC and typesets with the browser you already have. The container runs the panel, the engine, the interview view and the typesetting tools together, with a volume for your files. The Helm chart runs the same in one pod with a volume claim, reached by a port-forward. The Python package gives the offerowl command and the panel, and typesets with Docker or with the browser already on your PC" src="docs/assets/diagram-ways-light.svg">
</picture>

### The app: no terminal

No Docker, Python or Node.js needed. PDFs print with the Chrome or Edge you already have.

1. Download the file for your system from the [latest release](https://github.com/kanggu12/offerowl/releases/latest):
   `Offerowl-windows-x64.exe`, `Offerowl-macos-arm64.zip`, `Offerowl-macos-x64.zip` or `Offerowl-linux-x64`.
2. Start it with a double-click. The files are not signed yet, so the system asks you once:
   [what to choose on each system](docs/INSTALL.md#1-the-desktop-app). On Windows it is **More info**, then **Run anyway**.
3. The panel opens in your browser and walks you through five short steps. Drop your files, or choose **Try with an example
   person**, and your first resume is on the screen.
4. For the writing steps, sign in to [Claude Code](https://code.claude.com/docs/en/overview) or
   [Codex](https://github.com/openai/codex) once. Offerowl finds it by itself and asks you to confirm with one click. Then
   **Write the resume** and **Draw the figures** write and draw from your facts, and **Tailor all three** does it for a job.

### Docker

```bash
git clone https://github.com/kanggu12/offerowl && cd offerowl
docker compose -f deploy/docker/compose.yaml up -d --build
```

Open <http://127.0.0.1:8797>. The container carries the typesetting tools, and your files live in a volume.

### Kubernetes

```bash
helm install offerowl oci://ghcr.io/kanggu12/charts/offerowl --namespace offerowl --create-namespace
kubectl --namespace offerowl port-forward svc/offerowl 8797:8797 8796:8796
```

One pod with a volume claim and a NetworkPolicy, under the `restricted` Pod Security level. The panel has no login, so the
chart exposes nothing by itself.

### Python

```bash
pipx install https://github.com/kanggu12/offerowl/releases/download/v0.1.0/offerowl-0.1.0-py3-none-any.whl
offerowl doctor            # what this PC has, and how to fix what is missing
offerowl panel --open
```

[docs/INSTALL.md](docs/INSTALL.md) has the details of each way, how to update and how to remove it.
[docs/OFFLINE.md](docs/OFFLINE.md) says what to carry to a closed network, and what cannot work there.
[docs/USAGE.md](docs/USAGE.md) has every command for scripts and automation.

## What it makes

<img alt="A resume page, two slides of a portfolio deck and a cover letter, made by Offerowl for the same fictional person" src="docs/assets/gallery.png">

<sub>Typeset from the fictional person in `examples/`, with no edits to the pages.</sub>

The resume comes in three forms from the same facts: a detailed career description, one column for job sites that read a file, and tables like a
standard Korean application. The deck comes in two looks, and both take any of six colour sets. You choose in the panel, and nothing is written again.

<img alt="The same fictional resume in the detailed form, the one-column form and the table form, and the deck's cover in its classic look in navy and its light look in wine" src="docs/assets/forms.png">

| Document | Formats | Checked by |
|:---|:---|:---|
| **Resume**, Korean and English | DOCX, PDF, and a plain one-column DOCX and text for job sites that read a file | fact check, claim strength, page fill, line ends, overflow |
| **Portfolio deck**, 16:9, with figures drawn from data | PDF | overflow, overlap, arrow ends, small text, contrast |
| **Cover letter**, the posting's duties in the posting's order | DOCX, PDF | fact check, no resume sentence repeated, one page |
| **Interview kit**, a question map, scripts, search, practice, cue cards | a local page, PDF | scene form, grounded numbers and names, posting coverage, consistency with what you submitted |
| **Application board**, dates, next steps and reminders | a local page, iCalendar | |

JSON Resume files go in and come out, so you can bring your data with you and take it elsewhere.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagram-pieces-dark.svg">
  <img alt="Your files and the panel in your browser go to the Offerowl server on your PC. The server reads the files, keeps the facts you confirm with their evidence, plans each job, has the one AI backend you chose write from that evidence, typesets and checks. It sends the AI backend the text of the files you add, the posting and the evidence of the part being written, and gives back a resume, a portfolio deck, a cover letter and an interview kit, all on your PC" src="docs/assets/diagram-pieces-light.svg">
</picture>

Your files and the panel talk to one local server. It sends the one AI backend you chose the text of the files you add, the
posting and the evidence of the part being written, and takes back fact candidates and drafts that cite that evidence. A
drafted sentence then goes this way:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagram-sentence-dark.svg">
  <img alt="How one sentence is made. A fact you confirmed carries the source&#x27;s own words. The AI backend drafts the sentence from that evidence and cites its ids. The fact check holds every number, name, tool and claim against the evidence: a sentence that fails is stopped, rewritten once from the same evidence, and dropped if it still fails. The style pack checks the wording. The page is typeset, the layout is checked, and then it can be exported" src="docs/assets/diagram-sentence-light.svg">
</picture>

In the panel this is the way of **Write the resume**, **Tailor all three**, **Regenerate**, the cover letter and the interview scripts.
With no agent, the resume keeps the sentences of the facts you confirmed, in your own words.

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) has the modules, the data and the reasons behind the design.

## The interview kit

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagram-interview-dark.svg">
  <img alt="The interview kit. The posting, the resume and the portfolio you sent, and your confirmed facts, give the question map: questions for each posting line, resume line, portfolio page and term, plus behavioral, company and opening questions. Each question gets a scene, a short dialogue in English with the Korean translation under each line and speech marks, drafted by the AI backend from your evidence and checked. Audits rate how well the scenes cover the posting and compare them with what you sent. The search view finds a scene by keyword on your PC, practice mode asks the questions and gives feedback, and cue cards print the scenes" src="docs/assets/diagram-interview-light.svg">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/screenshot-interview-dark.png">
  <img alt="The kit's search view after typing a word from a question: the English script first with speech marks, stress and one key phrase, and the Korean translation in a note box under it" src="docs/assets/screenshot-interview-light.png">
</picture>

Type a word from the question and the scene comes up: the English first, the translation in a note under it, the
interviewer dimmed. Breaths, sentence ends, stress and one key phrase are marked in each answer. The search runs in the
page with no model.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/chart-interview-dark.svg">
  <img alt="The example interview kit: search finds the right scene first 15 of 15 times and in the top three 15 of 15; cards with no defects 18 of 18 at 2560 by 1300, 18 of 18 at 1440 by 900, 18 of 18 at 390 by 844; the audit finds 2 of the answer key&#x27;s 3 findings by rules alone, with 25 lines flagged to read, and 3 of 3 with the AI consistency pass, with 26 flagged" src="docs/assets/chart-interview-light.svg">
</picture>

## How it compares

Good open source tools cover parts of this, and each kind does something better: job search agents find the jobs, Reactive
Resume has 18 templates and a hosted site, practice apps go deeper on speech. Offerowl's part is one profile with its sources
behind four documents, a portfolio deck among them, on your own PC with no terminal.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/chart-compare-dark.svg">
  <img alt="What each kind of tool covers. Resume and cover letter from one profile: Offerowl yes, Job search agents yes, Resume tailoring yes, Resume suites yes, Interview practice apps no; A portfolio deck from the same profile: Offerowl yes, Job search agents no, Resume tailoring no, Resume suites no, Interview practice apps no; Interview scripts from your documents: Offerowl yes, Job search agents partly, Resume tailoring partly, Resume suites partly, Interview practice apps no; Each sentence linked to its evidence: Offerowl yes, Job search agents partly, Resume tailoring yes, Resume suites partly, Interview practice apps no; Facts checked against their source: Offerowl yes, Job search agents partly, Resume tailoring yes, Resume suites partly, Interview practice apps no; Numbers and names checked first: Offerowl yes, Job search agents yes, Resume tailoring yes, Resume suites partly, Interview practice apps no; An audit across resume, deck and answers: Offerowl yes, Job search agents partly, Resume tailoring no, Resume suites no, Interview practice apps no; Useful with no AI at all: Offerowl yes, Job search agents partly, Resume tailoring partly, Resume suites yes, Interview practice apps no; No terminal needed: Offerowl yes, Job search agents no, Resume tailoring no, Resume suites partly, Interview practice apps partly; Container and Helm chart: Offerowl yes, Job search agents partly, Resume tailoring partly, Resume suites partly, Interview practice apps no; Deep spoken practice: Offerowl partly, Job search agents partly, Resume tailoring no, Resume suites partly, Interview practice apps yes; Help during a live interview: Offerowl no, Job search agents no, Resume tailoring no, Resume suites no, Interview practice apps yes; Many resume templates: Offerowl partly, Job search agents partly, Resume tailoring yes, Resume suites yes, Interview practice apps no; Finds and scores jobs for you: Offerowl no, Job search agents yes, Resume tailoring partly, Resume suites partly, Interview practice apps no" src="docs/assets/chart-compare-light.svg">
</picture>

<sub>Drawn from the table below. Tools listed are examples of each kind, as their own pages described them on 2026-11-05. A mark
in a column means at least one of its tools does it; the words say which.</sub>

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

## Choosing the AI backend

| `OFFEROWL_LLM` | Uses | Sign in |
|:---|:---|:---|
| `claude-code` (first choice when signed in) | the Claude Code CLI with this PC's login | `claude` once |
| `codex` | the Codex CLI with this PC's login | `codex login` |
| `openai-compat` | a server with an OpenAI-compatible address: Ollama, vLLM, LM Studio | `OFFEROWL_LLM_URL` and, when it asks for one, `OFFEROWL_LLM_KEY` |
| `none` | no model: you fill in the facts, and building and checking still work | |

The panel finds the agent by itself and has one switch to use it or not. One backend at a time writes everything a person
reads. [docs/DECISIONS.md](docs/DECISIONS.md) measures whether a small local decision model could take over the steps that
only decide, and none has passed yet.

## Privacy

Your files, your profile and your documents stay in a folder on your PC. With an agent on, these go to it: the text of a file you add; your facts and the posting when you write the resume or tailor
a job; each project's evidence when you draw the deck's figures; the evidence of the sentence or part being written; the passages of your materials that speak to a question when it writes an interview script; the words of your profile that a draft does not hold when you ask for the English edition; and, in
practice, your answers. They go to Anthropic for Claude Code, to OpenAI for Codex, and only to the server you named for a
local model. Adding a job and making PDFs send
nothing. With an agent on, the panel marks each action that sends something, and practice says so beside its agent switch.
Offerowl sends no telemetry.

Offerowl starts the CLI you installed and signed in to, unchanged, for your own use on your own PC, and the terms of your plan
apply to what you send through it. Anthropic describes what its plans allow on its
[legal and compliance page](https://code.claude.com/docs/en/legal-and-compliance). To use an API key instead, set
`ANTHROPIC_API_KEY`, which Claude Code reads by itself. Claude Code and Codex are products of Anthropic and OpenAI. Offerowl is an
independent project, not made or endorsed by either.

The panel has no login, so it is open to your own PC only: the app and the Python package listen on 127.0.0.1, the compose file
publishes its ports on 127.0.0.1, and the Helm chart's Service stays inside the cluster until you forward it.

## Documentation

- [User guide](docs/README.md): the panel from the first run to a finished application, with pictures.
- [Installing](docs/INSTALL.md), [closed networks](docs/OFFLINE.md) and [the command line](docs/USAGE.md).
- [Architecture](docs/ARCHITECTURE.md): the pieces, the modules, the data and the design decisions.
- [The interview kit](docs/INTERVIEW.md), [the portfolio deck](docs/DECK.md), [cover letters](docs/COVER.md) and
  [drafting from evidence](docs/WRITING.md).
- [Resume and deck parts](docs/PARTS.md), [the profile format](docs/profile.schema.md), [the HTTP API](docs/API.md) and
  [the renderer](docs/RENDER.md).
- [Roadmap](docs/ROADMAP.md).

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
