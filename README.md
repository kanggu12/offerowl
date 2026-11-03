# offerowl

**From one evidence-backed profile to a resume, a portfolio, a cover letter and an interview kit.**

Offerowl reads the material you already have (old resumes, portfolios, reports, notes), keeps only the facts you confirm,
and builds every document of a job application from them: a resume, a 16:9 portfolio deck, a cover letter, and an
interview kit with likely questions, dialogue scripts, a search view for your scripts and mock-interview practice.
Every sentence points to the evidence it came from, and checks reject numbers and names that the evidence does not hold.

It runs on your own PC, and it uses the AI agent you are already signed in to (Claude Code or Codex) or a local model.

> Status: early. The code here was exported from a private toolchain that has produced real applications;
> the plan to turn it into an app anyone can use is in [docs/DESIGN.md](docs/DESIGN.md) and [docs/ROADMAP.md](docs/ROADMAP.md).
> Today it builds a resume and a deck from a profile file on the command line ([docs/USAGE.md](docs/USAGE.md)).

## Usage

You need Docker (the typesetting runs in a container), Python 3.10 or newer and bash (on Windows, WSL). For the AI
steps, be signed in to Claude Code or Codex, or run a local model. Without one, building and checking still work and you
fill in the facts yourself.

```bash
OFFEROWL_NET=1 ./run.sh npm ci      # once: the typesetting libraries (the only step that needs the network)
./offerowl selftest                 # build the fictional example end to end and check it
./offerowl init ~/my-application    # copy the example profile and settings, then edit them
./offerowl build ~/my-application/profile.json ~/my-application/job.json
./offerowl --help                   # every command in plain words
```

The commands are `init`, `ingest`, `draft`, `build`, `selftest` and `llm`, plus `cover`, `interview` and `panel` as
those parts arrive (see [docs/ROADMAP.md](docs/ROADMAP.md)). One AI backend is used at a time: the Claude Code you are
signed in to, else Codex, else none, or the one you name with `OFFEROWL_LLM`. The older `RESUME_*` setting names still
work. The commands, the settings and the usual order of work are in [docs/USAGE.md](docs/USAGE.md).

## Naming

The name is written in lowercase, `offerowl`, as a wordmark, a command and a package. In running text it is a noun: Offerowl.
