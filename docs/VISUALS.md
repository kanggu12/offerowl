# Visuals

The brand, and the pictures of the README and the docs.

## The brand

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand-dark.svg">
  <img alt="The Offerowl mark at three sizes, its lockup with the wordmark, and its four colours: navy, amber, ink and paper" src="assets/brand-light.svg">
</picture>

- **The mark** is an envelope with two ear tufts and two amber eyes under its flap: the envelope is the offer. It is five shapes
  on a 64-unit grid, so it still reads at 16 pixels, in a browser tab or by the clock.
- **The wordmark** is `offerowl` in lowercase, in Pretendard at a weight of 780 with tracking of minus two percent, outlined so it
  needs no font. Beside the mark, the mark's body sits on the baseline and its ear tufts reach the height of the `f` and the `l`.
  In a sentence the name is written Offerowl.
- **Colours:**

  | Name | Light | Dark | Where |
  |:---|:---|:---|:---|
  | Navy | `#1B2E4B` | `#2A4A78` | the mark, and the resume's own colour (its default theme) |
  | Amber | `#F2C744` | `#F2C744` | the eyes, the evidence highlighter, the column numbers on Make |
  | Ink | `#1D1C1D` | `#E3E4E5` | the wordmark and the text |
  | Paper | `#FFFFFF` | `#E9EEF6` | the brow |

- **Type:** Pretendard everywhere: the wordmark, the panel, the pictures and the documents. JetBrains Mono for dates and paths.
- **Files:** `icon.svg` (the mark; its body turns to the dark navy when the system is dark), `logo-light.svg` and `logo-dark.svg`
  (the lockup), `brand-light.svg` and `brand-dark.svg` (this board). The desktop app draws the same mark in code for its icon by
  the clock and for the Windows and macOS app icons (`apps/desktop/app.py`, `tray_image`).
- **Leave room** around the lockup of at least the mark's eye width, and do not set it under 20 pixels high. Do not recolour the
  mark, stretch it, or set the wordmark in another typeface.

The panel's parts (keys, switches, status lamps, cards and the menu) share the look of Sidenote's Classic panel, the author's other
tool, read from that panel as it renders. Its layout is Offerowl's own: add your files, the progress, the finished documents.

## The house style of the pictures

The pictures look like the documents Offerowl makes.

- **Two copies of every picture:** `<name>-light.svg` and `<name>-dark.svg`. The README picks one with
  `<picture><source media="(prefers-color-scheme: dark)">`.
- **Format:**
  - Plain SVG with text as text, so it stays sharp and searchable. The exceptions are the wordmark and the mark, whose letters are
    outlines.
  - A useful `aria-label` on each SVG, and a full sentence in the README's `alt` that says what the picture shows.
- **Type:** Pretendard or the system sans, sizes between 12 and 40 pixels.
- **Parts of the documents.** Every shape is a part of the resume or the deck Offerowl prints, so the docs look like what they
  describe:
  - the README's first picture is the deck's cover: the name panel with the lockup and four proof tiles, the contact panel,
    the headline with its line on the highlighter, and a run drawn as the deck draws a career path, its stations pale to navy;
  - a step is the resume's project card, a title bar over the pale band, and a step with nothing to mark is the band alone
    with a navy title, as the resume's overview cards;
  - a finished document is a page with a folded corner;
  - a group of parts is a column under a rule, as the deck's focus columns;
  - a chart's title is the resume's section title: a short blue bar, the title in navy, a thin rule under it;
  - the comparison is the resume's table, its head on navy.
- Nearly square corners, arrows with short labels, and no colour without a meaning.
- **Color carries meaning, on a card's title bar, an arrow or a bar, with a legend:**
  - Navy means it stays on your PC. An arrow that stays on your PC is the plain gray one.
  - Amber (the highlighter) means the evidence.
  - Orange means sent to the AI backend.
  - Red means stopped by a check.
- **Real numbers only.**
  - Every number comes from a script in this repository run on the public example, never typed by hand.
  - `tools/measure.py` writes `docs/assets/data/*.json`, and `docs/assets/build.py` draws every SVG from them.
  - Running both rebuilds every picture. `build.py --check DIR` renders each one in Chrome and counts text that leaves
    its room or overlaps other text.
  - Drafting needs a model's words, so its numbers replay `docs/assets/data/recorded/`, the answers of one recorded run.
    `measure.py --record` records them again. A replay reports how many prompts still match the recording.
- **Screenshots** show the fictional person only, taken from the running panel with a stand-in agent. The agent panel's figures in
  them come from a demo call log, as a person's day of use would leave.
- **Composed pictures** (the four views of the panel and the guide's banner) set those screenshots and the example's pages on the
  navy, with rounded corners and a soft shadow, and number the views on amber circles as Make numbers its columns. They hold no
  words of their own beyond a short caption.

## The set

| File | What it shows | Data |
|---|---|---|
| `logo-light.svg`, `logo-dark.svg`, `icon.svg`, `brand-*.svg` | The lockup, the mark, and the brand board | drawn once |
| `cover` | The README's first picture, as the deck's cover: the lockup; four measured numbers as proof tiles (documents from one profile, printed sentences that cite their evidence, drafted texts the fact check stopped, seconds from one dropped file to the PDFs); where it runs; the headline; a run in four stations | measure.py on the example |
| `chart-factcheck` | Per task (resume items, cover letter, interview scenes): sentences drafted, kept, and stopped, with the reason (number, name, tool, style) | a draft run on the example, recorded |
| `diagram-pieces` | Your files and the panel on the left; the Offerowl server in the middle (ingest, profile, plan, write, render, check); the one AI backend on the right (Claude Code, Codex or a local model); outputs on the far right (resume, deck, cover letter, interview kit) | none |
| `diagram-sentence` | How one sentence is made: evidence, then draft, then fact check (stopped branch in red), then style pack, then render, then layout checks, then export | none |
| `diagram-interview` | From the posting, resume and portfolio to the question map, the scenes, the audits (coverage, consistency), the search view and practice | none |
| `diagram-ways` | Ways to run: the app, Docker, Kubernetes (Helm) and the Python package, each with what runs where | none |
| `diagram-modules` | The code as it is laid out: the programs a person starts, the engine by the part of the pipeline it serves, the interview kit | none |
| `chart-compare` | What each kind of tool covers, read from the comparison table in the README, so the two cannot differ | `README.md` |
| `chart-interview` | Search hit rate (first, top three) and card defects at two screen sizes for the example's interview kit | measure.py |
| `hero-light.png`, `hero-dark.png` | Four views of the panel (Make, Documents, a job, Interview) on the brand's navy, each with a numbered caption | the screenshots below, composed |
| `banner.png` | The user guide's banner: the lockup and the line on the navy, with three of the example's pages | the lockup and `gallery.png`, composed |
| `screenshot-light.png`, `screenshot-dark.png` | Make after a run: the files added, the agent's panel and the run's steps, the documents as tiles | the panel, scripted |
| `guide-*.png` | Each view for the user guide: Make before and during a run, the agent's panel, the documents with a sentence's evidence, the profile, a job's fit, the interview board, the tracker, the inspector's theme tab, a phone | the panel, scripted |
| `screenshot-interview-*.png` | The interview kit's search view | the kit's page, scripted |

## Where they go

- **README:** the cover (`cover`); how to start; the four views (`hero`); what you get back (`gallery.png`, `forms.png`);
  every sentence keeps its source (`chart-factcheck`, the documents screenshot); the interview scripts (`diagram-interview`, the
  search view, `chart-interview`); how it works (`diagram-pieces`, `diagram-sentence`); other ways to run it (`diagram-ways`); the
  comparison (`chart-compare` and its table).
- **docs/ARCHITECTURE.md:** `diagram-pieces`, `diagram-sentence` and `diagram-modules`.
- **User guide:** the banner, then a screenshot of each view.
