# The overhaul (before any public release)

The roadmap's phases build the parts: the command, the interview kit, the panel and app, the cover letter, and
parity for the resume and the deck. Before the project goes public it needs an overhaul that changes it in kind, not
in degree. This page sets the targets for it.

## 0. Where Offerowl stands (a survey of similar projects, 2026-11-04)

Other open-source projects already have some of what Offerowl was planned around:
- running inside the user's signed-in coding agent;
- a local-model option;
- a fact gate on generated PDFs;
- Korean support;
- cover letters and interview practice.

The closest one triages and applies to jobs and writes a CV and a cover letter. Others match resumes to postings, or
build per-job resumes from one profile. So those features are table stakes, not the pitch.

What no one else does, and what Offerowl leads with:
1. A 16:9 portfolio deck from the same profile as the resume.
2. An interview kit built from your own documents:
   - a question map from the posting, the resume and the portfolio;
   - dialogue scripts with translation and speech marks;
   - a search view over your scripts;
   - audits of coverage and consistency.
3. Evidence quotes checked at import, not only at export.
4. One claim stated the same way across resume, deck, cover letter and interview kit, with an audit that proves it.
5. A desktop app for people who never open a terminal, plus a container and a Helm chart.

The lane in one line: other tools find and triage jobs; Offerowl prepares the documents and the interview for the
ones you pick.

Learned from others and added below:
- **A claim-strength check.** It flags "led", "designed" or "built" when the evidence says "helped", "proposed" or
  "the team".
- **Interop:** JSON Resume import and export, so people can move in and out.
- **More templates** for the resume and the deck.
- **Spoken practice good enough** to stand next to dedicated practice apps.

## 1. The panel is the product

The panel is the main way people use Offerowl, so it gets the most attention.

- **First result in three minutes.**
  - Steps: welcome, then language, then the AI connection (found by itself, one click to confirm), then drop files,
    then the first resume preview.
  - No step asks for a path, a key or a command.
- **One workspace with three panes.**
  - Left: navigation for profile, jobs, documents, interview and tracker.
  - Center: a live canvas showing the document as it will print. You edit in place.
  - Right: an inspector for fit to the job, style, theme and history.
- **Evidence on click.**
  - Click any sentence to see its evidence, with the source quote and file.
  - You can edit it, regenerate it from the evidence, or lock it so later drafts keep it.
  - A sentence with no evidence is marked and cannot be exported.
- **Job view.**
  - Paste a posting or a link. Offerowl shows a fit score, each line of the posting rated strong, weak or none with
    the evidence that covers it, and the gaps.
  - One action tailors the resume, the cover letter and the interview kit together.
- **Interview studio.**
  - A board of the question map by category, and script cards with English first and the translation below.
  - A practice mode with a timer, voice recording, transcript, and feedback on length, pauses and departures from
    your facts.
  - The search view, printable cue cards, and a phone layout.
- **Tracker.** A board and a timeline of applications, with reminders on the PC.
- **Design system.**
  - Sidenote Classic tokens shared as one package, with components for cards, pills, toggles, chips and the note box.
  - Calm motion, full keyboard use, labels for screen readers, contrast checked in light and dark, and layouts from a
    phone to a 2560-pixel screen.

## 2. Features

- **Inputs:** PDF, DOCX, PPTX, images (OCR), LinkedIn export, GitHub repositories (a summary of your own work in
  them) and web pages.
- **Outputs:**
  - Resume in both forms.
  - Portfolio deck.
  - Cover letter.
  - Interview kit.
  - A one-page brief.
  - A LinkedIn "About" text.
  - A static personal site.
  - A plain ATS version.
- **Quality:**
  - Fact check and style pack.
  - Keyword coverage against the posting.
  - Page fill, line ends and overflow.
  - The same claim stated the same way across every document.
  - A diff between editions, and golden snapshots of finished editions.
- **AI:**
  - One backend at a time.
  - A versioned prompt library.
  - A graded set per task, with a score per backend shown in the app.
  - A meter for time and use.
  - The app stays useful with no AI at all.
- **Sharing:** export and import a workspace bundle, and a comment mode for a friend's notes.

## 2b. Fast decisions with small decision models (to evaluate)

Many of Offerowl's steps are decisions, not writing:
- the kind of a posting line (duty, requirement, preferred);
- strong, weak or none for each posting line against the evidence;
- the strength of a claim against its evidence;
- whether an extracted candidate is a fact about the person;
- the category of a question;
- whether two statements contradict each other.

Non-autoregressive "System 1" decision models now do this kind of typed decision in tens of milliseconds on a CPU.
Two current examples:

| Model | Maker | How you get it | Notes |
|---|---|---|---|
| Laya | ConvAI Innovations, September 2026 | Open weights, Apache 2.0 | About 421M parameters. English, multilingual and typed-decision checkpoints, and an ONNX build |
| Jev | TypeSafe AI | A closed, hosted API only: early access, also through OpenRouter and Vercel AI Gateway | No published weights. The vendor quotes 70 to 500 ms per decision |

The order Offerowl takes:
1. **Laya first.** It runs on the PC, which keeps the local-first promise.
2. **Jev only as an opt-in decision backend** reached through a gateway key. The panel says plainly that the decision
   inputs leave the PC.
3. **The same pattern on the backend you already have.** Ask the chosen agent or a local model for typed JSON
   decisions under a schema. It is measured on the same sets, with the caveat that schema-constrained output does
   not reproduce a calibrated decision model.

The plan:
- **Scope.** Writing stays with the one chosen AI backend. A decision model may take only decision steps, as an
  option the user turns on. This keeps the "one backend, no hybrid routing" rule for what gets written.
- **Gate.** Measure each decision step on the graded sets that already exist: the interview audit's answer key, the
  posting-coverage judgments, the claim-strength cases, and the eval questions. Compare against the agent and the
  rules. A decision model replaces a step only where it matches the agent's accuracy within a few points, and only in
  Korean as well as English, since its makers say it is a base to specialise, not a zero-shot engine.
- **Gain.** Instant feedback in the panel (fit while you paste a posting), fewer agent calls, and decisions that work
  offline.
- **Cost.**
  - A model download of under 2 GB.
  - CPU memory.
  - Possibly a small fine-tune on Offerowl's own labeled data, which would need a license check for any data used.

## 3. Architecture

- **Packages:** core, ingest, write, render, check and apps, with a typed data model (JSON Schema) for the profile,
  the job and each document.
- **One pipeline graph with caching:**
  - Only changed parts rebuild, and renders run in parallel.
  - Every step writes an event, which gives undo and history for free.
- **Plugins** through entry points: themes, document templates, figure types, AI backends and checks.
- **One HTTP API** that the panel uses and that the command line wraps. The panel never shells out.
- **One renderer:** HTML and CSS to PDF through the browser engine, for the resume, the cover letter and the deck.
  - One design system then covers all three.
  - It needs no LibreOffice, so the desktop app does not need Docker.
  - DOCX and PPTX stay as export formats.
  - The switch happens only when the golden checks pass.
- **Packaging:** a one-file app for Windows, macOS and Linux; a container image; a Helm chart; and a Python package.
  `offerowl doctor` checks what is missing.

## 4. Docs that show the project

- **README:**
  - The logo in light and dark, badges and a one-line pitch.
  - A short screen recording of the panel.
  - Measured charts: time to the first resume, the share of sentences with evidence, unsupported claims stopped by
    the fact check, documents from one profile, and build time.
  - A comparison with similar tools (from the survey in section 0), a quick start for each install path, and links.
- **A docs site in Korean and English:**
  - A user guide with screenshots.
  - The architecture with diagrams.
  - Contributor guides for adding a theme, a template, a figure type, a backend and a check.
- **Every number on a chart comes from a script in the repository** run on the public example, so anyone can
  reproduce it.
- **Pictures:** diagrams, charts, infographics, screenshots and a short demo, in Sidenote's house style, light and
  dark. The full set and the rules are in [VISUALS.md](VISUALS.md).

## Order

1. Review the parts the roadmap's phases built.
2. Data model and API.
3. Unified renderer, gated on golden checks.
4. Panel redesign on the API.
5. Features in the order of the list above.
6. Docs and charts last, from the real thing.
