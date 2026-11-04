# Visuals

Offerowl's pictures follow those of Sidenote, the sibling project whose design Offerowl uses: its README and its
docs/assets are the reference.

## The house style

- **Two copies of every picture:** `<name>-light.svg` and `<name>-dark.svg`. The README picks one with
  `<picture><source media="(prefers-color-scheme: dark)">`.
- **Format:**
  - Plain SVG with text as text, so it stays sharp and searchable. The exceptions are the wordmark and the icon,
    whose letters are outlines.
  - A useful `aria-label` on each SVG, and a full sentence in the README's `alt` that says what the picture shows.
- **Type:** Pretendard or the system sans for labels, Instrument Sans for display numbers, sizes between 12 and 28
  pixels.
- **Shapes:**
  - Boxes with rounded corners, a pale fill and a thin border.
  - A bold title on the first line and gray description lines under it.
  - Arrows with short labels.
- **Color carries meaning, with a legend:**
  - Blue means it stays on your PC.
  - Owl yellow (the highlighter) means the evidence.
  - Orange means sent to the AI backend.
  - Red means stopped by a check.
  - Gray is everything else.
- **Numbers sit on a highlighter stroke**, as in Sidenote's stats strip.
- **Real numbers only.**
  - Every number comes from a script in this repository run on the public example, never typed by hand.
  - `tools/measure.py` writes `docs/assets/data/*.json`, and `docs/assets/build.py` draws every SVG from them.
  - Running both rebuilds every picture. `build.py --check DIR` renders each one in Chrome and counts text that leaves
    its room or overlaps other text.
  - Drafting needs a model's words, so its numbers replay `docs/assets/data/recorded/`, the answers of one recorded run.
    `measure.py --record` records them again. A replay reports how many prompts still match the recording.

## The set

| File | What it shows | Data |
|---|---|---|
| `logo-light.svg`, `logo-dark.svg`, `icon.svg` | Wordmark and app icon | Done (2026-11-04) |
| `stats` | Four measured numbers: documents from one profile, the share of sentences with evidence, unsupported claims stopped by the fact check, minutes to the first resume | measure.py on the example |
| `chart-factcheck` | Per task (resume items, cover letter, interview scenes): sentences drafted, kept, and stopped, with the reason (number, name, tool, style) | a draft run on the example, recorded |
| `diagram-pieces` | Your files and the panel on the left; the Offerowl server in the middle (ingest, profile, plan, write, render, check); the one AI backend on the right (Claude Code, Codex or a local model); outputs on the far right (resume, deck, cover letter, interview kit) | none |
| `diagram-sentence` | How one sentence is made: evidence, then draft, then fact check (stopped branch in red), then style pack, then render, then layout checks, then export; a locked sentence skips the draft | none |
| `diagram-interview` | From the posting, resume and portfolio to the question map, the scenes, the audits (coverage, consistency), the search view and practice | none |
| `diagram-ways` | Ways to run: the app, Docker, Kubernetes (Helm) and the Python package, each with what runs where | none |
| `diagram-modules` | The code as it is laid out: the programs a person starts, the engine by the part of the pipeline it serves, the interview kit | none |
| `chart-interview` | Search hit rate (first, top three) and card defects at two screen sizes for the example's interview kit | measure.py |
| `screenshot-light.png`, `screenshot-dark.png` | The panel with a resume on the canvas and the job inspector open, example person only | the panel, scripted |
| `screenshot-interview-*.png` | The interview studio: question board, a scene card, practice mode | the panel, scripted |
| `demo.gif` (or `.webm`) | 20 to 30 seconds: drop files, confirm two facts, paste a posting, get the resume | scripted run |

## Where they go

- **README:**
  - logo;
  - one-line pitch;
  - badges;
  - screenshot;
  - stats;
  - "Why Offerowl" with `chart-factcheck`;
  - quick start with `diagram-ways`;
  - "How it works" with `diagram-pieces` and `diagram-sentence`;
  - the interview kit with `diagram-interview` and `chart-interview`;
  - the comparison table;
  - links.
- **docs/ARCHITECTURE.md:** `diagram-pieces`, `diagram-sentence`, and a module map (made in the same style when the
  module layout lands).
- **User guide:** screenshots of each view of the workspace (navigation, canvas, inspector, job view, studio, tracker).
