<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img alt="Offerowl" src="docs/assets/logo-light.svg" width="380">
  </picture>
</p>

<p align="center">
  <b>Put in the files you already have. Get the application back.</b><br>
  A resume, a portfolio deck, a cover letter and interview scripts, every sentence checked against your files.
</p>

<p align="center">
  <a href="https://github.com/kanggu12/offerowl/releases"><img alt="Release v0.1.0" src="docs/assets/badges/release.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="docs/assets/badges/license.svg"></a>
  <img alt="Runs on Windows, macOS and Linux" src="docs/assets/badges/runs-on.svg">
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/guide-documents-dark.png">
  <img alt="The Offerowl panel: a fictional person's resume as it will print, one sentence selected, and beside it the words of the file that sentence was written from" src="docs/assets/guide-documents-light.png" width="100%">
</picture>

<sub>Click a sentence and the words of the file it was written from appear beside it. The person is fictional.</sub>

Offerowl reads your old resumes, portfolios and notes, keeps every fact with the words of the file it came from, and makes
your documents from those facts. Give it a posting and it tailors them to that job. It runs on your PC with the AI agent
you already use, and the PDFs land on your Desktop. What it does differently:

- **You never type your career again.** Files, a folder, a posting's link, a screenshot of the application form: the
  company, the role, the form's questions and their limits are read from them. Fixing a sentence takes one button:
  **Shorter**, **Plainer**, **Result first** or **Regenerate from the evidence**.
- **The whole application from one profile.** Resumes in Korean and English, a 16:9 portfolio deck, a cover letter, the
  form's answers and interview scripts, all from the same facts.
- **Every sentence keeps its source**, and a document goes out only when the evidence holds every number, name and tool
  in it ([how](#every-sentence-keeps-its-source)).

## Quick start

Four steps from download to PDFs:

1. **Get the app** for [Windows](https://github.com/kanggu12/offerowl/releases/latest/download/Offerowl-windows-x64.exe),
   [macOS on Apple silicon](https://github.com/kanggu12/offerowl/releases/latest/download/Offerowl-macos-arm64.zip),
   [macOS on Intel](https://github.com/kanggu12/offerowl/releases/latest/download/Offerowl-macos-x64.zip) or
   [Linux](https://github.com/kanggu12/offerowl/releases/latest/download/Offerowl-linux-x64), and open it. The app is not
   signed yet, so your system warns you once: [here is what to choose](docs/INSTALL.md#1-the-desktop-app). Each release
   lists the SHA-256 of its files in `SHA256SUMS`.
2. **Sign in to [Claude Code](https://code.claude.com/docs/en/setup) once**, if you have not. Offerowl finds it and uses
   that sign-in, so no API key is needed. Codex or a local model works too, and with no AI at all an Offerowl profile
   file you already have still becomes PDFs.
3. **Drop your files or a folder** on the page, as they are: PDF, Word, PowerPoint, text, photos of documents, a JSON
   Resume, a zip of any of them, or LinkedIn's data export (only its career files are read). If you have a posting, add
   its link or text.
4. **Take the PDFs from your Desktop.** The run does the rest on its own, with nothing to click. Add a posting later and
   a second run tailors the documents to it from the facts already kept.

**What your computer needs**

| | Needed | Recommended |
|:---|:---|:---|
| System | Windows 10 or 11 (64-bit), macOS on Apple silicon or Intel, or Linux on x86-64 with glibc 2.35 or newer (Ubuntu 22.04, Debian 12) | The apps are built and checked on Windows Server 2025, macOS 26 and 15, and Ubuntu 22.04 |
| Memory | 8 GB: typesetting uses up to 4 GB while it runs | more, by the size of the model, if a local model runs on the same PC |
| Disk | about 200 MB for the app and what it unpacks on its first start, plus your files | 4 GB free for Docker, whose typesetting image is about 1.5 GB |
| Browser, for the PDFs | Edge or Chrome on Windows and macOS, Chrome or Chromium on Linux | |
| AI | none, to typeset a profile file you already have | Claude Code with your sign-in; Codex, or a local model with an OpenAI-compatible address |
| Network | only to download, to fetch a posting from its link, and to reach your AI agent | |

Rather run it as a container, on a cluster or from Python? Each runs the same panel, and `offerowl open` brings it up in your
browser. The container and the chart carry no Claude Code or Codex: they write with a local model server you name, or with
none.

```bash
# Docker
git clone https://github.com/kanggu12/offerowl && cd offerowl
docker compose -f deploy/docker/compose.yaml up -d --build
./offerowl open                 # needs python3 on this PC

# Kubernetes (Helm 3): its notes say how to reach the panel
helm install offerowl oci://ghcr.io/kanggu12/charts/offerowl --namespace offerowl --create-namespace
kubectl --namespace offerowl port-forward svc/offerowl 8797:8797 8796:8796

# Python 3.10 or newer
pipx install https://github.com/kanggu12/offerowl/releases/download/v0.1.0/offerowl-0.1.0-py3-none-any.whl
offerowl panel --open
```

[docs/INSTALL.md](docs/INSTALL.md) has each way in full, with updating and removing; [docs/OFFLINE.md](docs/OFFLINE.md) says
what to carry to a network with no internet.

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

## Every sentence keeps its source

A fact is kept only when its quote is found in its file, and a document comes out only when every number, name and tool
in it is in the evidence its sentence cites. "Led" cannot stand where the evidence says "helped". A sentence that fails is
rewritten once from the same evidence, and dropped if it fails again.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagram-sentence-dark.svg">
  <img alt="How one sentence is made. A fact you confirmed carries the source&#x27;s own words. The AI backend drafts the sentence from that evidence and cites its ids. The fact check holds every number, name, tool and claim against the evidence: a sentence that fails is stopped, rewritten once from the same evidence, and dropped if it still fails. The style pack checks the wording. The page is typeset, the layout is checked, and then it can be exported" src="docs/assets/diagram-sentence-light.svg" width="100%">
</picture>

What the check stopped when the AI backend drafted for the fictional example:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/chart-factcheck-dark.svg">
  <img alt="Texts drafted for the fictional example, by task. Resume: 184 texts, 164 passed as written, 20 stopped and rewritten from the same evidence, 0 dropped. Cover letter: 18 sentences, 0 stopped. Interview scenes: 6, 3 stopped. Why: 16 for a name the cited evidence lacks, 3 for a number the cited evidence lacks, 2 for a tool the profile does not show, 0 for a claim stronger than the evidence, 2 for wording the style pack bans" src="docs/assets/chart-factcheck-light.svg" width="100%">
</picture>

<sub>Measured by `tools/measure.py`, replaying one recorded run of the AI backend.</sub>

In the panel, change a sentence in place, rewrite it from its evidence, or lock it. A sentence with no evidence is marked and
cannot be exported. The checks cover numbers, names, tools and how strongly a sentence states your part; whether it means
what its source means is for you to judge, which is why each one is shown beside its source.

## The interview scripts

With a posting, the run writes the scripts of the ten likeliest questions, and the application's Interview tab writes
more. Each script is a short dialogue in English with the Korean under each line, and its numbers and names come from your
evidence.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/screenshot-interview-dark.png">
  <img alt="The kit's search view after typing a word from a question: the English script first with speech marks, stress and one key phrase, and the Korean translation in a note box under it" src="docs/assets/screenshot-interview-light.png" width="100%">
</picture>

Type a word from the question and the scene comes up: the English first, the translation in a note under it, the
interviewer dimmed. Breaths, sentence ends, stress and one key phrase are marked in each answer. The search runs on your PC
with no model, practice asks the questions and gives feedback, and cue cards print the scenes
([docs/INTERVIEW.md](docs/INTERVIEW.md)).

## Your data

Your files, your profile and your documents stay in a folder on your PC, and the PDFs are copied to your Desktop. With an
agent on, Offerowl sends it only what the current step needs:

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

Other tools cover parts of this, and each kind does something better: job search agents find the jobs, Reactive Resume
has more templates and a hosted site, practice apps go deeper on speech. Offerowl makes four documents, a portfolio
deck among them, from one profile with its sources, on your own PC and with no terminal.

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
reads. [docs/DECISIONS.md](docs/DECISIONS.md) measures whether a small local decision model could take over the steps that
only decide, and none has passed yet.

## Guides

| Using Offerowl | For |
|:---|:---|
| [User guide](docs/README.md) | The panel from your first files to a finished application, with pictures |
| [Installing](docs/INSTALL.md) and [closed networks](docs/OFFLINE.md) | Each way to run it, the doctor, updating and removing, and what works with no internet |
| [The command line](docs/USAGE.md) | Every command, for scripts and automation |
| [The interview kit](docs/INTERVIEW.md) | The question map, the scripts, search, practice and cue cards |
| [The documents](docs/DOCUMENTS.md) | The resume's and the deck's parts, the deck's figures, cover letters and the profile format |
| [The panel and the app](docs/APP.md) | Every view of the panel, the desktop app and its one-file build |

| Working on the code | For |
|:---|:---|
| [Architecture](docs/ARCHITECTURE.md) | The repository's layout, the modules, the data, the HTTP API and the renderer |
| [Drafting from evidence](docs/WRITING.md) | The step that writes every sentence from cited facts |
| [Design decisions](docs/DECISIONS.md) | The steps that decide rather than write, and what was measured for each |
| [Contributing](CONTRIBUTING.md) | The setup, the tests, recipes, the pictures and the roadmap |
| [Changelog](CHANGELOG.md) | What changed in each release |

The panel, the messages and the documents come in English and Korean. To add a language, see
[Contributing](CONTRIBUTING.md#add-a-language).

## Contributing

You can work on most of Offerowl with no model and no account: the tests run with stand-in backends and fictional people.
Start with [CONTRIBUTING.md](CONTRIBUTING.md): how the pieces fit, the setup, the tests, and recipes for adding a theme, a
figure, a check or an AI backend.

```bash
OFFEROWL_NET=1 render/run.sh npm ci     # the typesetting libraries, once
./offerowl selftest                     # build the fictional example end to end and check it
python3 -m unittest discover -s tests/cli
```

## License

MIT ([LICENSE](LICENSE)). The libraries, fonts and programs Offerowl uses are listed with their licenses in
[THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md).
