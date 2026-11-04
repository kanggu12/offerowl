# Roadmap

What is there, and what comes next. Plans change, and this page follows them. To suggest something, open a
[discussion](https://github.com/kanggu12/offerowl/discussions).

## What is there

| Area | State |
|:---|:---|
| Reading files, fact candidates with checked quotes, review | Works, with OCR for scanned files |
| Resume in Korean and English, DOCX and PDF | Works; one form, three colour sets |
| Portfolio deck, 16:9, with a library of figures drawn from data | Works |
| Cover letter from the posting's duties | Works |
| Interview kit: question map, scripts, audits, search, practice, cue cards | Works |
| Panel: first run, three panes, the resume written from your facts, evidence on click, editing on the canvas, job fit, tracker | Works; measured in 32 states at 3 window sizes, light and dark, Korean and English |
| Drafting with a fact check, claim strength and style packs | Works |
| JSON Resume in and out | Works |
| Ways to run: the app, a container, a Helm chart, a Python package | Works; the app needs no Docker |
| Renderer | The container's LibreOffice is the reference; the PC's browser matches its lines and pages, and only English justified lines differ slightly |
| Decision models for steps that only decide | Measured, none adopted ([DECISIONS.md](DECISIONS.md)) |

## Next

**The panel**
- A live view of the deck, as the resume has today.

**Documents**
- More resume forms and deck themes.
- Figures from numbers: on a real profile of 21 printed projects the drafting step drew zoned architectures, before-and-after and
  pipelines, and no racks or measured charts (metric, columns, trend), which a person draws where the evidence has the numbers.
- A career path line per role on the deck's cover, which a person writes by hand today.
- A one-page brief, a plain version for applicant tracking systems, a LinkedIn "About" text and a static personal site.
- PPTX export of the deck.

**Writing and checks**
- The choice of flagship projects, and the story of the opening and the motivation, which are still the weakest parts of a draft.
- Better recall for the interview audit, measured against answer keys from more than the one example job.
- A graded set per task, with a score per backend shown in the app.
- Reading a LinkedIn export, your GitHub repositories and web pages.

**Sharing**
- Export and import a workspace as one file.
- A comment mode for a friend's notes on an edition.

**Renderer**
- Match LibreOffice's justification of English lines, then make the browser the default everywhere.

## How a change is judged

A change to what Offerowl produces comes with a check that can run: a test, a measurement on a fictional example, or both. A
document that gets worse on those checks does not ship, however good the idea behind it.
