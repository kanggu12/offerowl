# Roadmap

Each phase closes on checks that can be run, not on review alone.

The quality floor is a set of hand-tuned reference documents: a resume, a portfolio, cover letters and a recent
interview kit. A phase that makes Offerowl's version of any of them worse does not close.

| Phase | Work | Closes when |
|---|---|---|
| 0 | Name, repository, design. The generic engine comes into this repository without personal data | **Done 2026-11-04.** The personal-data scan finds 0 personal words; DESIGN.md and this file |
| 1 | Foundation: module layout, the `offerowl` command, `OFFEROWL_*` settings (old `RESUME_*` names still read), English comments, CI with a stand-in backend | The self-test is green; the personal-data scan finds 0 personal words; the example's golden baseline is stable |
| 2 | Resume and portfolio at the level of the hand-tuned editions. The generic path gains the parts only those editions have today: the overview timeline and hierarchy figures, project cards, core competencies with evidence, logos, introduction and motivation, figure templates, the drafting step with evidence ids and a style pack, and translation | A real profile run through Offerowl is equal to or better than its hand-tuned editions: parity checks, a review by the profile's owner, and unchanged golden baselines for the editions already submitted |
| 3 | Cover letter as a document type: posting duties to evidence, draft step, one-page layout | A cover letter made from the profile and the posting passes the fact check with 0 flags |
| 4 | Interview kit: question map, scene drafting, coverage and consistency audits, search view, per-company eval, mock interview | On a full workspace: 0 card defects at 2560x1300 and 1440x900; eval 30/30 first and top three; the audits find the same issues as a manual audit of the same scenes |
| 5 | Panel and desktop app: a three-pane workspace on one HTTP API (navigation; a canvas that shows the document as it prints, with the evidence of each sentence on click; an inspector for fit, style and history), the job view, the interview studio, the tracker, agent card, first-run guide, one-file app | A scripted UI test, then one person who does not use a terminal, makes a resume and an interview kit with no help |
| 6 | Flip: the hand-tuned reference editions move onto the Offerowl engine as one workspace | Every existing document's golden baseline is byte-identical |

## In the code when phase 0 closed

- Profile schema `resume-profile/0.1` and an example profile of a fictional person.
- Ingest:
  - text from PDF, DOCX and PPTX, with OCR for image-only files;
  - fact candidates with quotes, discarded when the quote is not in the source;
  - the review screen.
- Backends: claude-code, codex, openai-compat and none, chosen with one setting.
- Drafts (write, posting analysis, translate, figures). Every suggestion goes through the fact check.
- Generic resume and deck with themes, and checks for both.

## Status (2026-11-04)

| Area | State on main | Still open |
|---|---|---|
| Command, settings, CI | Done | CI has not run on GitHub (no remote yet) |
| Resume and deck typesetting | With the reference text, pages match within a fraction of a percent | The deck's figure library |
| Drafting step, claim-strength check, JSON Resume | Done | Project choice, page-1 density and narrative against the reference |
| Cover letter | Done | The English-communication line is cut by the line budget |
| Interview kit (view, checks, eval, plan, draft, audit, practice) | Done | Audit recall against a human answer key is 18 of 30 |
| Panel (three panes) and HTTP API | Done | Editing in place on the canvas; a live deck view |
| Renderer without Docker | Works; lines and pages match | English justified lines differ slightly, so the container stays the default |
| App image, Helm chart, pip package, doctor | Done | Desktop app making documents |
| Comments and docs in plain English | Done | |
| README, docs site, pictures | Logo done | Measured pictures and the README |
| Decision models for decision steps | Planned (OVERHAUL 2b) | Evaluation started on the branch; no results table yet |

## Next, in order

1. Finish each part and merge it:
   - the deck figures, gated on 0 deck defects and the parity tests;
   - the decision layer, gated on the evaluation table and Korean support;
   - the pictures and the README, gated on rerunnable numbers;
   - the desktop app's documents, gated on an end-to-end run with no Docker.
2. Re-run the render checks after the comment pass: the self-test with both renderers and the parity tests.
3. Finish the README, the user guide with screenshots, the architecture page and the contributor files.
4. Have one person who does not use a terminal make a resume and an interview kit with no help.
5. Decide the license and when the repository goes public.
