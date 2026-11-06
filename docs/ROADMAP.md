# Roadmap

What is there, and what comes next. Plans change, and this page follows them. To suggest something, open a
[discussion](https://github.com/kanggu12/offerowl/discussions).

## What is there

| Area | State |
|:---|:---|
| Reading files, fact candidates with checked quotes, review | Works, with zip files, LinkedIn's data export, and OCR for scanned files and screenshots (Windows' own OCR on Windows, Tesseract elsewhere) |
| Resume in Korean and English, DOCX and PDF, and in plain words for job sites | Works; three forms, six colour sets |
| Portfolio deck, 16:9, with a library of figures drawn from data | Works; two looks, six colour sets |
| Cover letter from the posting's duties | Works |
| Interview kit: question map, scripts, audits, search, practice, cue cards | Works |
| Panel: one run from dropped files to PDFs on the Desktop, the agent's panel, the resume written from your facts, evidence on click, editing on the canvas, one-press rewrites, job fit, application questions read from the posting, a paste or a screenshot, tracker | Works; every state measured at 3 window sizes, light and dark, Korean and English |
| Drafting with a fact check, claim strength and style packs | Works |
| JSON Resume in and out | Works |
| Ways to run: the app, a container, a Helm chart, a Python package | Works; the app needs no Docker |
| Renderer | The container's LibreOffice is the reference; the PC's browser matches its lines and pages, and only English justified lines differ slightly |
| Decision models for steps that only decide | Measured, none adopted ([DECISIONS.md](DECISIONS.md)) |

## Next

**Documents**
- Figures from numbers. `figure_draft.py` asks about a project's measured numbers on their own (the measured step), and
  the panel keeps it off. On a real profile of 22 printed projects, whose numbers were sizes, settings and the ends of
  ranges, it rightly proposed no chart. On a fictional project with a before and an after, it drew the chart, and the
  facts check turned it down for a paraphrased word in a label. It needs a repair pass of its own before it is on.
- A one-page brief, a LinkedIn "About" text and a static personal site.
- PPTX export of the deck.

**Writing and checks**
- The choice of flagship projects, and the story of the opening and the motivation, which are still the weakest parts of a draft.
- Better recall for the interview audit, measured against answer keys from more than the one example job.
- A graded set per task, with a score per backend shown in the app.
- Reading your GitHub repositories and web pages.

**Sharing**
- A comment mode for a friend's notes on an edition.

**Renderer**
- Match LibreOffice's justification of English lines, then make the browser the default everywhere.

## How a change is judged

A change to what Offerowl produces comes with a check that can run: a test, a measurement on a fictional example, or both. A
document that gets worse on those checks does not ship, however good the idea behind it.
