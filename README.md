<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img alt="Offerowl" src="docs/assets/logo-light.svg" width="380">
  </picture>
</p>

<p align="center">
  <b>Your files in. The whole application out. Every sentence cites them.</b><br>
  Resumes, a portfolio deck, a cover letter, the form's answers and interview scripts, written only from what your files say.
</p>

<p align="center">
  <a href=".github/workflows/ci.yml"><img alt="CI: GitHub Actions" src="docs/assets/badges/ci.svg"></a>
  <a href="https://github.com/kanggu12/offerowl/releases"><img alt="Release v0.17.1" src="docs/assets/badges/release.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="docs/assets/badges/license.svg"></a>
  <img alt="Runs on Windows, macOS and Linux" src="docs/assets/badges/runs-on.svg">
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> &nbsp;|&nbsp;
  <a href="#what-it-does">What it does</a> &nbsp;|&nbsp;
  <a href="#how-it-works">How it works</a> &nbsp;|&nbsp;
  <a href="#guides">Guides</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/screens-dark.png">
    <img alt="Four views of the panel with a fictional person, in one run. Make: the person's name and the application in progress, the band counting 1 source, 31 facts kept with their source's words and 38 sentences each citing the facts it rests on, and the agent's panel. Profile: every fact read from the file, to keep, edit or drop. Documents: a resume sentence selected, with the words of its source beside it. Applications: a posting rated line by line against the evidence" src="docs/assets/screens-light.png" width="100%">
  </picture>
</p>

Offerowl makes a job application's documents from the files you already have: an old resume, a transcript, certificates
or licences, internship and activity records, a portfolio, notes on what you did, a posting's link, a screenshot of the
application form. It reads them into facts that keep the words of their source, and your AI agent writes each document
from those facts alone. Little to type: your files first, then a few questions only you can answer. The PDFs land on
your Desktop.

## Quick start

Paste the line for your system: it installs Offerowl and opens it in your browser.

```powershell
# Windows (PowerShell)
irm https://github.com/kanggu12/offerowl/releases/download/v0.17.1/offerowl-0.17.1-windows-installer.ps1 | iex
```

```bash
# macOS (Apple silicon or Intel)
curl -fsSL https://github.com/kanggu12/offerowl/releases/download/v0.17.1/offerowl-0.17.1-macos-installer.sh | sh
```

```bash
# Linux (x86-64)
curl -fsSL https://github.com/kanggu12/offerowl/releases/download/v0.17.1/offerowl-0.17.1-linux-installer.sh | sh
```

It writes with the AI agent you are signed in to: [Claude Code](https://code.claude.com/docs/en/setup), which needs a paid
Claude plan or a Claude Console account, or [Codex](https://developers.openai.com/codex/cli), which needs a ChatGPT sign-in
or an OpenAI API key. A local model (Ollama, vLLM, LM Studio) needs neither; with no agent, a profile file still becomes
PDFs. Docker, Kubernetes, the source and [what it needs](docs/INSTALL.md#what-you-need): [Installing](docs/INSTALL.md).

## What it does

- **Little to type.** Files and folders are the input: PDF, Word, PowerPoint, text, photos of pages, a zip, LinkedIn's
  export, a posting's link, a screenshot of the form with its questions and limits. What no file says, you add as a fact.
- **Facts with their quotes.** A fact is kept only when its quote is found in its file, and you keep, edit or drop each one.
- **Every sentence cites them.** Click any sentence to see the source words it was written from, and the file they came from.
- **Tailored to a posting.** Each line of the posting is rated against your evidence, and every document is written for it
  from the same facts.
- **What you made stays yours.** A resume written for one job, a Word file, the PDF you sent, a portfolio you wrote as code:
  each comes in as it is ([editions you bring in](docs/DOCUMENTS.md#editions-you-bring-in): through the API, or the workspace's
  `deck/` folder), and what was sent stays byte for byte.
- **Depth, not only truth.** Each project item and slide is reviewed for what it leaves out (what made the work hard, the
  alternative set aside, why the result came about), rated strong, adequate or thin by what its words state, and gets a
  sentence from your evidence or a question only you can answer; thin items come first. An agent driving Offerowl follows a
  shipped [procedure](docs/MCP.md#the-procedure) that makes thin items a gate and keeps your corrections as rules.
- **Blind editions.** The names you choose under bars of their own width, and an export that refuses a PDF where one still shows.
- **Ready for Word and PowerPoint.** Word files with their fonts inside and the PDF's line heights, the deck as slides; where
  this PC has Office, each is opened there first and must come out with the same pages.
- **Ask in your own words.** **Ask the AI** at the window's bottom right (Ctrl+K, Cmd+K on a Mac) takes a request as Claude Code or Codex
  would, "the first call is done, write it down" or "a resume for this posting", and the agent carries it out through Offerowl's own tools only.
- **On your PC.** Your files, facts and documents stay in one folder; the agent sees only what the step in progress needs.

### Every sentence is checked

Each number, name and tool is held against the facts its sentence cites, and so is how strongly it states your part. What the
checks stopped when the AI backend drafted for the fictional example:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/chart-factcheck-dark.svg">
  <img alt="Texts drafted for the fictional example, by task. Resume: 184 texts, 164 passed as written, 20 stopped and rewritten from the same evidence, 0 dropped. Cover letter: 18 sentences, 0 stopped. Interview scenes: 6, 3 stopped. Why: 16 for a name the cited evidence lacks, 3 for a number the cited evidence lacks, 2 for a tool the profile does not show, 0 for a claim stronger than the evidence, 2 for wording the style pack bans" src="docs/assets/chart-factcheck-light.svg" width="100%">
</picture>

<sub>Measured by `tools/measure.py`, replaying one recorded run of the AI backend ([how each check works](docs/WRITING.md#the-checks)).</sub>

## How it works

1. **Sources.** Drop files or a folder. A posting's link or text is a source too, and so is a screenshot of the form.
2. **Facts with their quotes.** Each file is read into facts, and a fact is kept only when its quote is found in the file.
3. **Writing from your facts.** For each part of each document, Offerowl retrieves the facts that speak to it (to the posting,
   when there is one) and the agent writes from them, citing their ids.
4. **Checked before it leaves.** A sentence that fails is rewritten once from the same facts, and dropped if it fails again.
   Only checked PDFs are exported.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagram-sentence-dark.svg">
  <img alt="How one sentence is made. A fact you confirmed carries the source&#x27;s own words. The AI backend drafts the sentence from that evidence and cites its ids. The fact check holds every number, name, tool and claim against the evidence: a sentence that fails is stopped, rewritten once from the same evidence, and dropped if it still fails. The style pack checks the wording. The page is typeset, the layout is checked, and then it can be exported" src="docs/assets/diagram-sentence-light.svg" width="100%">
</picture>

## What it makes

| From your sources | Formats |
|:---|:---|
| Resume in Korean, English or both, in three forms: a detailed career description, one column for job sites, Korean application tables | PDF, DOCX with its fonts inside, plain text |
| Portfolio deck, when you want one: 16:9, with figures drawn from your facts, or from slides you wrote | PDF, PPTX |
| Cover letter, the posting's duties in the posting's order | PDF, DOCX with its fonts inside |
| Answers to the application form's questions, within each limit | text |
| Interview kit: the likely questions (what an earlier round asked first), scripts from your own documents, search, practice, cue cards and a deck to read before the day | a local page, PDF |
| A talk for an interview that starts with a presentation: your portfolio's pages among slides drawn for the talk, in the interviewers' order, and the script to say over each slide with its time | PDF, a local page |
| Application board: stages, dates, next steps, reminders | a local page, iCalendar |

<p align="center">
  <img alt="The fictional person's documents as they print: a resume page with its overview and career table, two portfolio slides with a timeline and a figure, and a cover letter" src="docs/assets/gallery.png" width="100%">
</p>

## Your data

Your files, facts and documents stay in a folder on your PC. The agent gets only what the current step needs: a file's
text while it is read, the facts and the posting while a document is written. Claude Code sends to Anthropic, Codex to
OpenAI, and a local model only to the server you name. Offerowl sends no telemetry, and the panel listens on this PC only.

| AI backend (`OFFEROWL_LLM`) | Sign in |
|:---|:---|
| `claude-code`, the first choice when signed in | `claude` once |
| `codex` | `codex login` |
| `openai-compat`: Ollama, vLLM, LM Studio | `OFFEROWL_LLM_URL`, and `OFFEROWL_LLM_KEY` when the server asks for one |
| `none`: no model; profile files still become PDFs | |

Offerowl starts the CLI you installed and signed in to, for your own use on your own PC, and the terms of your plan apply
([Anthropic's legal and compliance page](https://code.claude.com/docs/en/legal-and-compliance)). Claude Code and Codex are
products of Anthropic and OpenAI; Offerowl is an independent project.

## Guides

- [User guide](docs/README.md): the panel, from your first files to a finished application
- [Installing](docs/INSTALL.md) and [closed networks](docs/OFFLINE.md): every way to run it, updating and removing
- [Command line](docs/USAGE.md): every command, for scripts and automation, and the blind edition's table
- [Interview kit](docs/INTERVIEW.md): the question map, scripts, search, practice, cue cards, the interview deck and the talk
- [Documents](docs/DOCUMENTS.md): the resume's and the deck's parts, editions you bring in, the profile format
- [Drafting from evidence](docs/WRITING.md): how every sentence is retrieved, written and checked
- [Architecture](docs/ARCHITECTURE.md) and [decisions](docs/DECISIONS.md): the code, the data, the HTTP API and what was measured

## Contributing

Bug reports and changes are welcome: [CONTRIBUTING.md](CONTRIBUTING.md) has the setup, the tests and how a change reaches a release.

## License

MIT ([LICENSE](LICENSE)). The libraries, fonts and programs Offerowl uses are listed in
[THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md).
