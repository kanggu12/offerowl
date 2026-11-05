# Changelog

Notable changes, newest first. Versions follow [semantic versioning](https://semver.org).

## Unreleased

The first release. Offerowl reads your files, keeps the facts you confirm and, for each job, makes a resume, a 16:9 portfolio deck, a
cover letter and an interview kit from them.

- **Panel:** first run with no path, key or command; three panes; the resume written from your facts, per job or in general; evidence on click;
  typing over a sentence on the canvas; slides as they will print, without a PDF; job fit; tailoring; interview studio; tracker.
- **Documents:** resume in Korean and English (DOCX, PDF, and plain words for job sites), deck with a library of figures drawn from data and a cover drafted from the
  evidence, cover letter, interview kit with a question map that also holds the scenario and technical questions the agent expects, dialogue
  scripts written from the passages that share a question's rare words and using the resume's English names, audits, search, spoken practice
  and cue cards.
- **Forms:** the resume in three forms (detailed, one column, tables), the deck in two looks, six colour sets for both.
- **Checks:** quotes checked on import; numbers, names, tools and claim strength checked before a document comes out; page, overflow and
  slide checks; a search eval and card checks for the kit.
- **AI backends:** Claude Code and Codex through your own sign-in, a local OpenAI-compatible server, or none.
- **Ways to run:** an app for Windows, macOS and Linux that starts with a double-click and needs no Docker, a container image, a Helm chart
  and a Python package, which typesets in Docker where it is installed and with the PC's browser where it is not.
- **Closed networks:** every way to run works with no route out, with a local model or no AI; what cannot work there is listed in docs/OFFLINE.md.
- **Interop:** JSON Resume in and out, and a whole workspace as one backup file.
- **English editions:** with a resume draft, the English edition needs only what the draft does not hold translated; a ledger's tables
  are translated cell by cell.
