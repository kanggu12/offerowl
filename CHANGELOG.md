# Changelog

Notable changes, newest first. Versions follow [semantic versioning](https://semver.org).

## Unreleased

The first release. Offerowl reads your files, keeps the facts you confirm and, for each job, makes a resume, a 16:9 portfolio deck, a
cover letter and an interview kit from them.

- **Panel:** Make, where files or a folder dropped on the page (or a pasted path) start one run that reads them, keeps the facts, writes,
  translates, typesets, checks and copies the PDFs to the Desktop with nothing to click, and a posting given with them or later tailors the
  documents to it; the agent's panel (the account, the model, the day's requests, their time and tokens); the resume written from your facts,
  per job or in general; evidence on click; typing over a sentence on the canvas; slides as they will print, without a PDF; job fit; interview
  studio; tracker. Rows and columns line up, and what changes moves once (the menu's Motion turns it off).
- **Documents:** resume in Korean and English (DOCX, PDF, and plain words for job sites), deck with a library of figures drawn from data and a cover drafted from the
  evidence, cover letter, interview kit with a question map that also holds the scenario and technical questions the agent expects, dialogue
  scripts written from the passages that share a question's rare words and using the resume's English names, audits, search, spoken practice
  and cue cards.
- **Forms:** the resume in three forms (detailed, one column, tables), the deck in two looks, six colour sets for both, a photo in the
  resume's header (a JPEG or a PNG, in both languages), and a page limit up to six.
- **Application questions:** a job's own questions with their limits in characters or words, answered from the facts that speak to
  each one, checked, edited in place, copied or saved as one text file, and answered by a run for the job.
- **Your own rules:** a style pack added and chosen in the panel, used by every draft, rewrite, answer and check.
- **Delivery:** PDFs only unless Word files are asked for; only what passed its checks, byte for byte, each copy read back; every PDF
  and Word file titled and signed with the person's name, never a build name.
- **Checks:** quotes checked on import; numbers, names, tools and claim strength checked before a document comes out; page, overflow and
  slide checks; a search eval and card checks for the kit.
- **AI backends:** Claude Code and Codex through your own sign-in, a local OpenAI-compatible server, or none.
- **Ways to run:** an app for Windows, macOS and Linux that starts with a double-click and needs no Docker, a container image, a Helm chart
  and a Python package, which typesets in Docker where it is installed and with the PC's browser where it is not.
- **Closed networks:** every way to run works with no route out, with a local model or no AI; what cannot work there is listed in docs/OFFLINE.md.
- **Interop:** JSON Resume in and out, and a whole workspace as one backup file.
- **English editions:** with a resume draft, the English edition needs only what the draft does not hold translated; a ledger's tables
  are translated cell by cell.
