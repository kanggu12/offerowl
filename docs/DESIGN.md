# Offerowl design

Offerowl is a tool for preparing job applications. You give it your material once. For each job it builds a resume,
a portfolio deck, a cover letter and an interview kit. Each output is grounded in facts you confirmed and checked
before you get it.

This document fixes the decisions made so far (2026-11-04) and the reasons for them. [ROADMAP.md](ROADMAP.md) has the
order of work and the checks that close each step.

## Decisions

1. **Name.** Lowercase `offerowl` for the wordmark, the command, the package and the repository. "Offerowl" in
   running text. The owl stays up all night preparing and brings back the offer.
2. **Quality floor.** Offerowl's output may not be worse than the author's current hand-tuned documents: the resume,
   the 32-page portfolio, the cover letters and the most recent interview kit (636 scenes). The author's own
   documents keep coming from the private toolchain, byte for byte, until Offerowl reproduces them or does better.
   Golden baselines guard both sides. Nothing moves over on trust.
3. **One AI backend at a time.** The user picks one backend and every task uses it. The options are the Claude Code
   CLI the user is signed in to (the default), the Codex CLI, or a local OpenAI-compatible server (Ollama, vLLM,
   LM Studio). Unlike Sidenote, there is no hybrid routing between a local model and a cloud agent. Applications are
   few and long, so cost per call matters less than steady quality. The prompts and the JSON schemas are the same for
   every backend, and a small graded set reports each backend's quality.
4. **Local first.** Profiles, sources and outputs stay on the PC. The panel shows what is sent to the agent for each
   task.
5. **No terminal for normal use.** A desktop app, like Sidenote's, starts the local server, opens the panel in the
   browser and puts an icon in the notification area. It finds the signed-in agent by itself and needs no API key.
   The command line stays for automation and tests.
6. **One design language.** Sidenote Classic: paper cards on a dotted desk, the red margin, the highlighter, glass
   status cards, Pretendard, light and dark, Korean and English. The interview search view already uses it.

## What it makes

| Output | Built from | Checked by |
|---|---|---|
| Resume (DOCX, PDF), Korean and English | profile, job plan, style pack, theme | fact check (numbers, names, evidence ids), layout checks (page fill, line ends, overflow), golden baseline |
| Portfolio deck (PDF, PPTX) | profile, figure templates (timeline, flow, before and after bars, hierarchy, charts) | deck checks (overflow, footer, figure defects), golden baseline |
| Cover letter (PDF, DOCX) | profile, the posting's duty list, the resume of the same job | fact check, "no resume line repeated", one-page fit |
| Interview kit | profile, posting, the submitted resume and portfolio, company research | scene checks (alternation, translation present, grounded numbers and names, length), coverage audit, consistency audit, search eval |
| Application board | job workspaces | dates and next step per job |

### Interview kit

The kit follows what worked for the author's most recent interview:
- **Question map.** It collects the likely questions:
  - one or more per line of the posting;
  - "tell me about this line" for each resume line;
  - follow-ups for each portfolio page;
  - every abbreviation and term in your own documents;
  - behavioral and company questions;
  - the opening logistics (greeting, sound check, sharing the portfolio).
- **Scenes.** Each scene is a dialogue: interviewer lines, my lines, and a Korean translation under each line, with
  key-point and caution notes.
  - My lines carry speech marks: ` / ` for a breath, ` // ` for a sentence end, **stress**, and one ==key phrase==.
  - Answers are 2 to 4 sentences of 18 to 35 words. The one-minute self-introduction stays one minute.
  - Facts come only from evidence. A general explanation is labeled as general.
- **Audits.**
  - Posting coverage: each line is rated strong, weak or none.
  - Consistency: each scene is compared with the submitted resume and with the portfolio.
  - Banned wording comes from the style pack.
- **Search view.** Keyword search over the scenes: English first, the translation below as a note, the interviewer
  dimmed. It is measured with a per-company set of questions.
- **Mock interview.** For practice only. The agent asks the questions, you answer aloud, and it points out length,
  pauses and departures from your facts.

### Cover letter

- It shares the resume's header and prose styles.
- It maps the posting's duties, in the posting's order, to your evidence, and does not repeat resume sentences.
- It has no numbers unless the style pack allows them, and it fits one page.

The private toolchain already builds cover letters this way (one script per job). Offerowl turns that into a document
type with a draft step.

## Modules

```
core/      profile schema (evidence ids), job workspace, posting analysis (posting lines to evidence, strong and weak layers)
ingest/    files to text (PDF, DOCX, PPTX, OCR), fact candidates with quotes, the review screen
write/     backends (claude-code, codex, openai-compat, none), prompts, style packs, drafts (resume items,
           cover letter paragraphs, interview scenes), translation
render/    resume (layout engine, forms, themes), deck (figure templates), cover letter, interview sheets and search index
check/     fact check, layout and deck checks, golden baselines, scene checks, search eval
apps/      cli (offerowl ...), panel (web UI), desktop (one-file app)
```

The exported code still has the private toolchain's flat `src/` layout. It moves into these modules in phase 1, with
the self-test passing at every step:

| Module | Code today |
|---|---|
| core | `docs/profile.schema.md`, `src/review.py` |
| ingest | `src/ingest.py`, `src/probe_extract.py`, `src/ocr_selfcheck.py`, `src/ui/` |
| write | `src/llm.py`, `src/draft.py`, `src/style/` |
| render | `src/layout.js`, `src/generic_form.js`, `src/generic_deck.js`, `src/generic_figs.py`, `src/portfolio/`, `src/themes.json` |
| check | `src/factcheck.py`, `src/check_generic.py`, `src/check_render.py` |
| apps | `src/resume.py` (the entry point today) |

## A user's workspace

```
profile/      person, roles, projects, claims with evidence ids, skills, photo and logos
sources/      raw material and the facts confirmed from it
style/        style pack (banned words, spelling rules, tone) and hand edits that must survive regeneration
jobs/<job>/   posting.md, plan.json, resume/, cover/, interview/, submitted/ (frozen copies and hashes)
stories.md    behavioral stories with evidence
```

The app keeps the workspace in its data folder (`%LOCALAPPDATA%\Offerowl` on Windows). A path setting points it
anywhere else.

## Desktop app

The desktop app follows Sidenote's `desktop/app.py`:
- One program starts the server as a child process and restarts it if it stops. It opens the panel and keeps logs
  with a size cap in the data folder.
- `--check` starts it on a free port with a stand-in backend and stops.
- Agent detection and the usage card follow Sidenote's `server/agents.py`.
- Open question: Offerowl renders in a container today (LibreOffice for DOCX to PDF, Chromium for the deck). The app
  needs a path without Docker: Chromium printing for PDF, and the DOCX writer kept for the DOCX copy. That path must
  pass the same golden checks before it replaces the container.

## Relation to the private toolchain

- A private project holds the author's facts and sentences. It keeps building them.
- It exports the generic engine to this repository with `src/export_tool.py`. That script copies only allow-listed
  files, blanks the personal data files, neutralizes names in comments, and fails if any personal word is left. This
  repository started as that export: 44 files and 0 personal words on 2026-11-04.
- Later the direction flips. The private repository becomes one workspace that uses the Offerowl engine, with its
  golden baselines unchanged.

## Open decisions

- License: MIT, as Sidenote, or another OSI license.
- When the GitHub repository goes public.
- The panel's default language.
