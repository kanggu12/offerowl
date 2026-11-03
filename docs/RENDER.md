# One renderer without Docker

Offerowl can typeset every document with the browser that is already on the PC: Edge on Windows, Chrome or Chromium
anywhere, or the Chromium that Playwright downloads. It needs no Docker and no LibreOffice, so the desktop app can make
documents on a PC that has neither. This page says how it works, what it needs, how it was checked against the container,
and what still differs. It is the work behind section 3 of [OVERHAUL.md](OVERHAUL.md) ("One renderer") and the open
question of [DESIGN.md](DESIGN.md) ("Desktop app").

## Two renderers, one switch

| `OFFEROWL_RENDERER` | What typesets | Needs |
|---|---|---|
| `container` (the default) | LibreOffice turns the DOCX into a PDF and Chromium prints the deck, inside the render container (`./run.sh`) | Docker, bash |
| `html` | the PC's own Chrome or Edge prints both, on the host | a browser, Node.js, Python with Pillow |

```bash
OFFEROWL_RENDERER=html ./offerowl build examples/sample_ko.json      # resume and deck with the PC's browser
python3 src/render_html/render.py doctor                            # what this PC has for each renderer
python3 src/render_html/render.py docx in.docx out.pdf               # one DOCX of src/layout.js to PDF
python3 src/render_html/browser.py --list                           # the browsers found, the one in use first
```

The default stays `container` until the gate below passes on every document (see "Can html be the default").
An unknown value stops with a message; it never falls back to the other renderer by itself.

Where the switch is wired in today: `src/resume.py` (`build`, `build_deck`, the generic check, `selftest`), so
`./offerowl build` and `./offerowl selftest` follow it. `src/cover.py build` still runs the container; the parity script
builds the cover letter with the browser through `render.fit_pages`, the same density loop.

## How it works

The design keeps one source. [src/layout.js](../src/layout.js) writes every resume and cover letter as DOCX, as before,
and the DOCX stays the export format. The html renderer then does what LibreOffice did with that DOCX:

1. `src/render_html/docx2html.py` reads the DOCX (paragraphs, runs, tab stops, borders, shading, tables, inline and
   floating pictures, hyperlinks, page size and margins, the footer with its page fields) and writes one HTML page with
   the same structure. It needs only the Python standard library.
2. `src/render_html/page.js` runs in that page before printing and applies LibreOffice's layout rules: line heights,
   tab stops, floating pictures, page breaks and the footer on every page.
3. `src/render_html/browser.py` finds a browser and prints the page headless to PDF, at the page size of the DOCX.
4. The deck is HTML already (`src/generic_deck.js`): the same driver prints it and reads the deck's own measurement out
   of the page (`.probe.json`), as the container did with a second Chromium run.

Writing the design twice, once as DOCX and once as HTML templates, was the alternative. layout.js's own header records
why that was rejected before: the same code in two files drifted apart and bugs fixed in one came back from the other.
Converting the DOCX means a change to layout.js reaches the PDF and the DOCX export together.

### Fonts

The page never relies on fonts installed on the PC. Every family a document asks for becomes an `@font-face` rule that
points at a font file (`src/render_html/fonts.py`), under a private name, so two PCs typeset the same letters with the
same widths and break lines in the same places. The files come from the repository's `fonts/` (Pretendard, which the
resume, the cover letter and the deck use), then the folders in `OFFEROWL_FONT_DIRS`, then the system font folders of
Windows, macOS and Linux. Palatino Linotype resolves to TeX Gyre Pagella as fontconfig does in the container. Each rule
carries the vertical metrics LibreOffice uses (the typographic ones when the font asks for them, else hhea) as
`ascent-override` and `descent-override`, so line boxes and baselines come out the same on every system.

### LibreOffice's rules, measured

Each rule below was found by measuring LibreOffice's PDF of the same DOCX, word by word, with a small test document or
with the examples (tests/render/compare.py lists word positions with `--words`):

- A `w:line` without `w:lineRule` is an exact line height in twips, not 240ths of a line (LibreOffice 7.4 reads it that
  way; the docx package never writes the rule). `line="264"` gave lines 13.2pt apart at 8, 9 and 12pt. Every line of an
  exact paragraph is that high, with the baseline at 80% of it.
- Single spacing: a line is as high as the largest ascent plus the largest descent of the letters on it.
- Between two paragraphs the larger of the spacing after and the spacing before counts, not their sum (a section title
  sat 12.5pt below a paragraph with 3pt after). CSS margins collapse the same way.
- At the top of a page after a natural break the spacing before is dropped.
- A left border sits outside the indent; the text stays at the indent.
- Every cell of a table row takes the largest top margin and the largest bottom margin in that row (layout.js notes it
  for the photo header). Left and right margins are measured from the grid line, so half of a border lies inside them;
  top and bottom margins start inside the border. A table's outer borders lie inside its height.
- The empty paragraph that Word needs after a table at the end of a cell is dropped.
- Hangul next to a Latin letter or a digit gets a gap of a fifth of the font size; a WORD JOINER stops it (save.js
  writes them). A non-breaking hyphen is drawn as a plain hyphen.
- A paragraph keeps at least two lines on each side of a page break. Keep-with-next moves a title with the block after
  it, unless the chain starts the page. Header rows of a table repeat on the next page.
- The footer sits at the footer distance from the bottom edge and grows upwards. LibreOffice's PDF places everything
  0.1pt right of and below the DOCX position; the page does the same.
- When a run names different Latin and East Asian fonts, spaces, digits and punctuation take the script of the letter
  before them, as LibreOffice splits script runs.

Two browser roundings would undo that precision: Chrome snaps baselines and line boxes to whole CSS pixels, keeps glyph
advances in 1/64 pixel and floors border widths to whole pixels. The page is therefore laid out at 24 times its size and
drawn back at 1/24 when printed. A pixel is then 1/32pt, and every OOXML border width (a multiple of 1/8pt) is a whole
number of pixels. Line heights are written as numbers, never `normal`, which the browser rounds to whole pixels.

### Finding the browser

`browser.py` tries, in order:

1. `OFFEROWL_BROWSER`, a path the person chose;
2. Edge and Chrome where their installers put them on Windows (`Program Files`, `Program Files (x86)`, `LOCALAPPDATA`),
   Chrome, Edge and Chromium in `/Applications` and `~/Applications` on macOS, and `google-chrome`, `chromium`,
   `microsoft-edge` on PATH elsewhere;
3. the Chromium that Playwright keeps (`PLAYWRIGHT_BROWSERS_PATH`, else its cache folder of each system): its headless
   shell first, then the full build, the newest of each first. `python -m playwright install chromium` puts both there.
   On Linux the headless shell printed the full Korean example in 0.4 s, pixel for pixel the same PDF as Google Chrome;
   Playwright's full Chromium never finished a print and is only the last resort.

Without `OFFEROWL_BROWSER`, each browser found is tried in turn until one prints, so a browser that fails or hangs (a
print gives up after 90 seconds) does not stop the build. Each print uses a throwaway profile folder, never the person's
own, and runs headless. The sandbox stays on except as root or in a container, where Chromium cannot start it. On
Windows the browser is never started just to learn its version (`msedge.exe --version` opens a window there); the
version is read from the folder named after it next to the program.

## What the html renderer needs

| Part | Why | Without it |
|---|---|---|
| A Chromium-family browser | prints the pages | the build stops: "is missing on this PC: Chrome or Edge" |
| Node.js | `generic_form.js`, `generic_deck.js` and `generic_cover.js` write the DOCX and the deck page | the build stops and names Node.js |
| Python with Pillow | `generic_figs.py` draws the timeline and the hierarchy figures | the build stops and names Pillow |
| `node_modules` | the docx package (`OFFEROWL_NET=1 ./run.sh npm ci` once) | the build stops and names the libraries |
| poppler (`pdftotext`, `pdftoppm`) | the generic check and the self-test read the PDF | the check cannot run on that PC |

`render.py doctor` (and `resume.renderers()` from Python) reports all of these for both renderers.

## Settings

| Setting | Meaning | Default |
|---|---|---|
| `OFFEROWL_RENDERER` (older `RESUME_RENDERER`) | `html` or `container` | `container` |
| `OFFEROWL_BROWSER` | the browser to use | the search order above |
| `OFFEROWL_FONT_DIRS` | more font folders, separated like PATH | none |
| `OFFEROWL_KEEP_HTML` | `1` keeps the HTML page next to the PDF (`render.py docx`) for a look in a browser | off |
| `PLAYWRIGHT_BROWSERS_PATH` | where Playwright keeps its browsers | Playwright's own |

`./run.sh` hands `OFFEROWL_RENDERER` to the scripts in the container too; there `html` prints with the container's
Chromium.

## The parity gate

`tests/render/compare.py` compares two PDFs of one document page by page:

- **Pages:** the same count.
- **Text layer:** every line of the old PDF must be in the new one with the same characters in the same order, and no
  line may be extra. This catches any changed line break and any changed word order. Lines are matched as a set, each
  to the nearest line with the same text, because pdftotext's reading order across table columns depends on tiny
  position differences. Spaces are not compared: pdftotext splits letter-spaced text into words differently per
  producer.
- **Pixels, strict:** the share of pixels whose grey value differs by more than 40 of 255 at 60 dpi, the metric of the
  first wave ([PARITY.md](PARITY.md)). The rasters are aligned at the page's top-left corner and cropped to the common
  area: Chrome prints A4 as 594.96pt wide and LibreOffice as 595.30pt, and stretching one onto the other (the first
  wave's way) shifted the right edge by a whole pixel.
- **Pixels within one pixel:** a pixel counts only when no pixel within one pixel of it in the other image is that close,
  in either direction. A letter that moved by a fraction of a pixel does not count; a missing, extra or recoloured part
  still does.

How sensitive the strict share is: LibreOffice's own PDF against itself moved by 0.12pt scores 0.00%, moved by 0.24pt
0.99%. A strict share above 1% therefore means letters sit about a quarter of a point from LibreOffice's.

`tests/render/parity.py --container` builds every fictional example with both renderers under their own output names
(the usual outputs are never overwritten) and compares the resume, the deck and the cover letter. Its last line reads
`parity: N documents, P pages, worst page X% strict / Y% within 1px, text same|differs`.

### Results on the fictional examples (2026-11-04)

Container: LibreOffice 7.4 and Chromium 156 in `offerowl-render`. html: Google Chrome 151 on the host (Linux).

| Example | Document | Pages (container / html) | Lines the same | Worst page, strict | Worst page, within 1px | Per page, strict |
|---|---|---|---|---|---|---|
| sample_ko | resume | 2 / 2 | 128 / 128 | 1.04% | 0.08% | 0.88, 1.04 |
| sample_ko | deck | 6 / 6 | 137 / 137 | 0.00% | 0.00% | 0.00, 0.00, 0.00, 0.00, 0.00, 0.00 |
| sample_full_ko | resume | 3 / 3 | 169 / 169 | 1.22% | 0.09% | 0.59, 1.22, 0.65 |
| sample_full_ko | deck | 13 / 13 | 519 / 519 | 0.00% | 0.00% | 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00 |
| sample_full_en | resume | 3 / 3 | 179 / 179 | 2.13% | 0.17% | 1.31, 2.13, 1.51 |
| sample_full_en | deck | 13 / 13 | 528 / 528 | 0.00% | 0.00% | 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00 |
| export_shape | resume | 1 / 1 | 71 / 71 | 0.64% | 0.06% | 0.64 |
| export_shape | deck | 3 / 3 | 52 / 52 | 0.00% | 0.00% | 0.00, 0.00, 0.00 |
| cover_ko | cover | 1 / 1 | 28 / 28 | 0.92% | 0.06% | 0.92 |
| cover_en | cover | 1 / 1 | 33 / 33 | 2.81% | 0.12% | 2.81 |

Every document has the same page count and the same lines in both renderers. The decks are pixel-identical: they were
HTML in both, and only the browser changed. Within one pixel every page differs by 0.17% or less. The strict share
is under 1% on 6 of 13 resume and letter pages.

### What still differs

- **Glyph positions within a line.** LibreOffice places each glyph on its own grid, so words of the same length in its
  PDF are up to 0.09pt wider or narrower than in the browser's, and positions wander by up to 0.2pt along a line. That is
  a fraction of a pixel at 60 dpi, but it moves anti-aliased letter edges past the strict threshold.
- **Justified Latin lines.** On every justified English line LibreOffice adds about 0.045pt less per space than the line
  needs, so its lines end 0.5 to 1.4pt short of the margin; the browser fills the line. Korean justified lines fill the
  margin in both. This is most of the strict share of the English resume and letter. The same measuring difference makes
  LibreOffice break an English line one word earlier now and then (seen once, in a private document of the author); no
  fictional example shows it. Emulating it needs a justification step of our own in page.js.
- **The label form.** layout.js still has the older label form (Palatino with NanumGothic), which the generic path does
  not build. A private document in that form keeps its page count but breaks a sixth of its lines differently.
- **Keep-with-next before a picture.** In one private build LibreOffice left a section title alone at the bottom of a
  page and moved only its picture to the next one; in a test document it moved both, as the browser does. The rule
  behind the exception is not known yet.

### Can html be the default

Not yet. The text layers and page counts match on every example, the decks are identical, and within one pixel every
page is under 0.2%, but the strict share, the metric the gate names, is above 1% on most text pages, and one English
line in the author's documents breaks differently. Switching needs one of: a justification step that reproduces
LibreOffice's for Latin text (then the line breaks match and the strict share drops), or a decision to judge parity
within one pixel. Until then the container stays the default, and the desktop app can offer `html` where Docker is
missing.

## Tests

```bash
python3 -m unittest tests/render/test_render.py -v     # the converter's rules, fonts, the browser search, the switch (seconds)
python3 tests/render/compare.py old.pdf new.pdf --words 10 --diff --images DIR   # one document, with what moved
python3 tests/render/parity.py --container --md table.md                        # every example both ways (minutes, needs Docker)
python3 tests/render/parity.py --md table.md                                    # the browser side again, against the last container run
```

Without `--container` the parity script compares with the container's PDFs of the last `--container` run and warns when a
file under `src/` or `examples/` is newer than them: a difference may then come from the changed inputs. `test_render.py`
needs nothing but Python for most tests; one prints a small DOCX with a real browser (skipped when there
is none, or with `OFFEROWL_TEST_BROWSER=0`) and compares it with itself through poppler (skipped without poppler).
