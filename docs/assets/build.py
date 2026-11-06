#!/usr/bin/env python3
"""Draw the pictures of Offerowl's docs from docs/assets/data, each in a light and a dark copy (docs/VISUALS.md).

    python3 docs/assets/build.py                every SVG, light and dark, into docs/assets/
    python3 docs/assets/build.py --check DIR    also render each SVG to DIR/<name>.png in Chrome and measure text that
                                                leaves its box or overlaps other text (needs Playwright with Chromium)

The numbers come from tools/measure.py, which writes docs/assets/data/*.json; nothing here is typed by hand. The house
style is the look of the documents Offerowl makes: owl navy for titles, the resume's pale blue band for boxes with its
blue-gray rule, nearly square corners, Pretendard throughout, numbers on the resume's straight amber highlight, arrows
with short labels, and colour that means one thing everywhere:

  blue    stays on your PC              orange  sent to the AI backend
  yellow  the evidence (the highlighter) red    stopped by a check
  gray    everything else

Text widths are measured with the Pretendard files in fonts/, the first font the pictures ask for, so the layout is the
same on every machine. Every text keeps 8 percent of room to spare for the wider system fonts a viewer may fall back to.
"""
from __future__ import annotations  # `str | None` hints on Python 3.10

import argparse  # the command line
import json  # the data files
import math  # arrow geometry
import pathlib  # paths
import re  # the <img> tags of the docs
import sys  # exit codes
from html import escape  # text inside SVG

from PIL import ImageFont  # text widths from the font files

HERE = pathlib.Path(__file__).resolve().parent  # docs/assets
ROOT = HERE.parent.parent  # the repository
DATA = HERE / "data"  # tools/measure.py writes here
FONTS = ROOT / "fonts"  # Pretendard, which the documents use too

SANS = "Pretendard, -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"  # labels
DISPLAY = SANS  # display numbers: Pretendard too, the brand's one typeface
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"  # file and module names
SPARE = 1.08  # room kept for fonts wider than Pretendard (Segoe UI, Noto Sans)

# The two themes: the colours of the resume Offerowl prints (owl navy, its pale blue band and blue-gray rule, the amber of
# its highlight), and the meaning colours. The red and the orange were checked apart for colour-blind readers in both
# themes; every use also has a word beside it.
THEMES = {
    "light": {"bg": "#ffffff", "ink": "#1b2e4b", "muted": "#566175", "box": "#eef3f9", "line": "#c9d4e3", "arrow": "#7f8ca1",
              "grid": "#eef3f9", "gray": "#8d98ab", "blue": "#2f6eba", "orange": "#d9622b", "red": "#c8102e",
              "redsoft": "#f0a7b3", "gold": "#b7860b", "hl": "#f6d35b", "hlsoft": "rgba(246,211,91,.45)"},
    "dark": {"bg": "#111722", "ink": "#e8edf5", "muted": "#a3afc2", "box": "#18212f", "line": "#34435c", "arrow": "#6f7d95",
             "grid": "#1c2636", "gray": "#6f7c91", "blue": "#6fa3e8", "orange": "#e8834f", "red": "#ff8a8a",
             "redsoft": "#7d3b3f", "gold": "#d4a72c", "hl": "rgba(242,199,68,.8)", "hlsoft": "rgba(242,199,68,.34)"},
}


# measuring text

_FONT_CACHE = {}  # (weight, mono, size) -> PIL font


def font(size: float, weight: int = 400, mono: bool = False):
    """The Pretendard cut closest to a weight, at a size (the mono width is approximated by a fixed advance)."""
    name = "Pretendard-Bold.ttf" if weight >= 700 else "Pretendard-SemiBold.ttf" if weight >= 600 else "Pretendard-Regular.ttf"  # three cuts ship in fonts/
    key = (name, round(size * 4))  # quarter pixels are enough
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(str(FONTS / name), size=max(1, round(size * 4)))  # four times the size, for fine widths
    return _FONT_CACHE[key]


def width(text: str, size: float, weight: int = 400, mono: bool = False) -> float:
    """The width of a text in pixels, with room to spare for wider fallback fonts."""
    if mono:  # monospace: 0.6 of the size per character in the common mono fonts
        return len(text) * size * 0.61 * SPARE
    return font(size, weight).getlength(text) / 4 * SPARE  # measured at four times the size


def wrap(text: str, size: float, maxw: float, weight: int = 400) -> list[str]:
    """Greedy line breaks so that every line fits maxw; a single word that cannot fit is an error."""
    lines, cur = [], ""  # finished lines; the line being filled
    for word in text.split():
        trial = f"{cur} {word}".strip()  # the line with one more word
        if width(trial, size, weight) <= maxw:  # it still fits
            cur = trial
            continue
        if not cur:  # one word wider than the space: the picture must change
            raise ValueError(f"'{word}' does not fit in {maxw:.0f} px at {size}px")
        lines.append(cur)  # the line is full
        cur = word  # the word starts the next one
    if cur:
        lines.append(cur)
    return lines


def num(n: float) -> str:
    """A number as the pictures print it: thousands with commas, no needless decimals."""
    if isinstance(n, float) and not n.is_integer():  # a measured time
        return f"{n:,.1f}"
    return f"{int(n):,}"


# a figure

class Fig:
    """One picture as a list of shapes with colour names; render() writes it once per theme, so the light and the dark
    copy always have the same geometry."""

    def __init__(self, w: float, h: float, label: str, pad: float = 3, bg: bool = False):  # the drawing area and its alt text
        self.w, self.h, self.label, self.pad, self.bg = w, h, label, pad, bg  # size, accessible name, margin, a filled card
        self.items = []  # shapes in drawing order
        self.texts = []  # (x0, y0, x1, y1) of every text box, for the overlap check while building

    # basic shapes
    def rect(self, x, y, w, h, fill="box", stroke=None, sw=1, rx=10, dash=None, extra=""):
        """A rectangle: fill and stroke are colour names of the theme (or None)."""
        self.items.append(("rect", dict(x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, sw=sw, rx=rx, dash=dash, extra=extra)))

    def path(self, d, stroke="arrow", sw=1.6, fill=None, dash=None, extra=""):
        """A path: a line, a connector or a filled shape."""
        self.items.append(("path", dict(d=d, stroke=stroke, sw=sw, fill=fill, dash=dash, extra=extra)))

    def text(self, x, y, s, size=12.5, weight=400, fill="muted", anchor="start", family=SANS, box=None, mono=False):
        """One line of text at a baseline. box = (x0, x1) is the room the text may use; it is checked here and kept in
        the SVG (data-box) for the check in the browser."""
        w = width(s, size, weight, mono)  # its measured width, with room to spare
        x0 = x if anchor == "start" else x - w / 2 if anchor == "middle" else x - w  # where it starts
        if box is not None and (x0 < box[0] - 0.5 or x0 + w > box[1] + 0.5):  # it leaves its room
            raise ValueError(f"text '{s}' ({x0:.0f} to {x0 + w:.0f}) leaves its box {box[0]:.0f} to {box[1]:.0f}")
        self.texts.append((x0, y - size * 0.8, x0 + w, y + size * 0.25, s))  # its box, for overlaps
        self.items.append(("text", dict(x=x, y=y, s=s, size=size, weight=weight, fill=fill, anchor=anchor,
                                        family=MONO if mono else family, box=box)))
        return w

    def hl(self, x, y, w, h=15):
        """The highlight under a number or a word: a straight band, as the resume prints its result phrases."""
        self.items.append(("hl", dict(x=x, y=y, w=w, h=h)))

    # composite parts
    def box(self, x, y, w, h, title, lines=(), color=None, size=15, sub=12.5, mono_title=False, wrap_lines=True, hl_title=False):
        """A rounded box with a bold title and gray lines under it, centred as a block. color names a meaning colour
        for a 2 px border; without it the border is the thin gray line. Returns the box's edges as a dict."""
        self.rect(x, y, w, h, fill="box", stroke=color or "line", sw=2 if color else 1, rx=4)
        inner = (x + 14, x + w - 14)  # the text's room inside the box
        body = []  # the gray lines, wrapped to the box
        for ln in lines:
            body += wrap(ln, sub, inner[1] - inner[0]) if wrap_lines else [ln]
        gap1, gap = size * 1.27, sub * 1.4  # title to first line; line to line
        block = size * 0.72 + (gap1 + (len(body) - 1) * gap + sub * 0.22 if body else 0)  # cap of the title to the last line's foot
        ty = y + (h - block) / 2 + size * 0.72  # the title's baseline
        if hl_title:  # the title sits on the highlighter: it is evidence
            self.hl(x + 12, ty - size * 0.22, width(title, size, 600, mono_title) / SPARE + 6, size * 0.42)
        self.text(x + 14, ty, title, size=size, weight=600, fill="ink", box=inner, mono=mono_title)
        for i, ln in enumerate(body):  # the gray lines under it
            self.text(x + 14, ty + gap1 + i * gap, ln, size=sub, fill="muted", box=inner)
        if ty - size * 0.8 < y + 4 or (ty + gap1 + (len(body) - 1) * gap if body else ty) + 4 > y + h:  # the block must fit the box's height
            raise ValueError(f"box '{title}' is too short for its {len(body)} lines")
        return {"x": x, "y": y, "w": w, "h": h, "l": x, "r": x + w, "t": y, "b": y + h, "cx": x + w / 2, "cy": y + h / 2}

    def arrow(self, pts, color="arrow", label=None, label_xy=None, head=True, dash=None, label_anchor="middle", label_box=None):
        """A connector through points, with a head at the last point and a short label. The line stops where the head
        starts, so the tip is sharp."""
        (x1, y1), (x2, y2) = pts[-2], pts[-1]  # the last segment points the head
        ang = math.atan2(y2 - y1, x2 - x1)  # its direction
        L = 9 if head else 0  # head length
        end = (x2 - math.cos(ang) * (L - 1.5), y2 - math.sin(ang) * (L - 1.5)) if head else (x2, y2)  # the line ends under the head
        d = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in list(pts[:-1]) + [end])  # the polyline
        self.path(d, stroke=color, sw=1.6, dash=dash, extra='stroke-linejoin="round"')
        if head:  # a filled triangle at the tip
            bx, by = x2 - math.cos(ang) * L, y2 - math.sin(ang) * L  # the middle of its base
            px, py = -math.sin(ang) * 4.5, math.cos(ang) * 4.5  # half its width, across the line
            self.path(f"M{x2:.1f},{y2:.1f} L{bx + px:.1f},{by + py:.1f} L{bx - px:.1f},{by - py:.1f} Z", stroke=None, fill=color)
        if label:  # a short label beside the line
            lines = label if isinstance(label, (list, tuple)) else [label]  # one or two lines
            lx, ly = label_xy  # the first line's baseline
            for i, ln in enumerate(lines):
                self.text(lx, ly + i * 13, ln, size=12, fill="muted", anchor=label_anchor, box=label_box)

    def legend(self, x, y, entries, right=None):
        """Swatches and words in one row: (colour name, words, 'box' or 'bar'). Returns the row's end."""
        for color, words, kind in entries:
            if kind == "box":  # a small box with the meaning border, as the diagrams draw it
                self.rect(x, y, 22, 10, fill="box", stroke=color, sw=2, rx=3)
                sw = 30
            elif kind == "hl":  # a stroke of the highlighter
                self.hl(x, y + 1, 22, 9)
                sw = 30
            else:  # a filled bar swatch, as the charts draw it
                self.rect(x, y - 1, 12, 12, fill=color, stroke=None, rx=3)
                sw = 18
            w = self.text(x + sw, y + 9, words, size=12, fill="muted", box=(x + sw, right or self.w))
            x += sw + w + 20  # the next entry
        return x

    # writing the SVG
    def render(self, theme: str) -> str:
        """The SVG text in one theme."""
        T = THEMES[theme]  # colour names to colours
        col = lambda c: T.get(c, c) if c else "none"  # a colour name, a literal colour, or none
        p = self.pad  # the margin around the drawing, so strokes at the edge are not cut
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-p:g} {-p:g} {self.w + 2 * p:g} {self.h + 2 * p:g}" '
               f'width="{self.w + 2 * p:g}" height="{self.h + 2 * p:g}" font-family="{escape(SANS, quote=True)}" role="img" '
               f'aria-label="{escape(self.label, quote=True)}">']
        if self.bg:  # charts sit on a card of the page's own colour
            out.append(f'<rect x="{-p:g}" y="{-p:g}" width="{self.w + 2 * p:g}" height="{self.h + 2 * p:g}" rx="6" fill="{T["bg"]}"/>')
        for kind, a in self.items:
            if kind == "rect":
                dash = f' stroke-dasharray="{a["dash"]}"' if a["dash"] else ""
                stroke = f' stroke="{col(a["stroke"])}" stroke-width="{a["sw"]:g}"' if a["stroke"] else ""
                out.append(f'<rect x="{a["x"]:.1f}" y="{a["y"]:.1f}" width="{a["w"]:.1f}" height="{a["h"]:.1f}" rx="{a["rx"]:g}" '
                           f'fill="{col(a["fill"])}"{stroke}{dash}{(" " + a["extra"]) if a["extra"] else ""}/>')
            elif kind == "path":
                dash = f' stroke-dasharray="{a["dash"]}"' if a["dash"] else ""
                stroke = f' stroke="{col(a["stroke"])}" stroke-width="{a["sw"]:g}"' if a["stroke"] else ""
                out.append(f'<path d="{a["d"]}" fill="{col(a["fill"])}"{stroke}{dash}{(" " + a["extra"]) if a["extra"] else ""}/>')
            elif kind == "hl":  # the highlight: straight and nearly square, as on the printed resume
                out.append(f'<rect x="{a["x"]:.1f}" y="{a["y"]:.1f}" width="{a["w"]:.1f}" height="{a["h"]:.1f}" rx="1.5" fill="{T["hl"]}"/>')
            elif kind == "text":
                fam = "" if a["family"] == SANS else f' font-family="{escape(a["family"], quote=True)}"'  # the root's family is the default
                weight = f' font-weight="{a["weight"]}"' if a["weight"] != 400 else ""
                anchor = f' text-anchor="{a["anchor"]}"' if a["anchor"] != "start" else ""
                box = f' data-box="{a["box"][0]:.1f},{a["box"][1]:.1f}"' if a["box"] else ""
                out.append(f'<text x="{a["x"]:.1f}" y="{a["y"]:.1f}" font-size="{a["size"]:g}"{weight}{fam} fill="{col(a["fill"])}"{anchor}{box}>'
                           f'{escape(a["s"])}</text>')
        out.append("</svg>")
        return "\n".join(out) + "\n"

    def overlaps(self) -> list:
        """Pairs of texts whose boxes cross, as measured while building."""
        bad = []
        for i, a in enumerate(self.texts):
            for b in self.texts[i + 1:]:
                if a[0] < b[2] - 1 and b[0] < a[2] - 1 and a[1] < b[3] - 1 and b[1] < a[3] - 1:  # a pixel of slack on each side
                    bad.append((a[4], b[4]))
        return bad


# the diagrams (no data)

LEGEND_PC = ("blue", "stays on your PC", "box")  # the legend entries the diagrams share
LEGEND_AI = ("orange", "sent to the AI backend", "box")
LEGEND_EV = ("gold", "the evidence", "box")
LEGEND_STOP = ("red", "stopped by a check", "box")


def diagram_pieces() -> Fig:
    """Your files and the panel; the Offerowl server; the one AI backend; the documents."""
    f = Fig(900, 392, "Your files and the panel in your browser go to the Offerowl server on your PC. The server reads the files, "
                      "keeps the facts their quotes back, plans each job, has the one AI backend you chose write from "
                      "that evidence, typesets and checks. It sends the AI backend the text of the files you add, the posting and the evidence of the part being written, and gives "
                      "back a resume, a portfolio deck, a cover letter and an interview kit, all on your PC")
    f.box(0, 18, 170, 92, "Your files", ["old resumes, portfolios, notes, reports"])
    f.box(0, 214, 170, 112, "Panel", ["in your browser: follow the run, change any sentence"])
    steps = ["reads your files", "keeps facts with quotes", "plans each job", "writes from evidence", "typesets", "checks every page"]
    f.box(250, 18, 200, 308, "Offerowl server", steps, color="blue", wrap_lines=False)  # the steps, one gray line each
    f.box(530, 120, 170, 112, "AI backend", ["the one you choose: Claude Code, Codex or a local model"], color="orange")
    outs = [("Resume", "Korean, English"), ("Portfolio deck", "16:9 slides"), ("Cover letter", "one page"), ("Interview kit", "questions, scripts")]
    for i, (t, s) in enumerate(outs):  # the four documents, stacked on the right
        f.box(770, 18 + i * 78, 130, 66, t, [s], size=14, sub=12)
    f.arrow([(170.5, 64), (249, 64)], color="blue", label="your files", label_xy=(210, 56), label_box=(173, 247))
    f.arrow([(170.5, 250), (249, 250)], color="blue", label="your edits", label_xy=(210, 242), label_box=(173, 247))
    f.arrow([(249.5, 292), (171.5, 292)], color="blue", label=["evidence of", "a sentence"], label_xy=(210, 309), label_box=(173, 247))
    f.arrow([(450.5, 152), (529, 152)], color="orange", label=["file text,", "evidence,", "the posting"], label_xy=(490, 113), label_box=(453, 527))
    f.arrow([(529.5, 200), (451.5, 200)], color="orange", label=["drafts", "citing it"], label_xy=(490, 217), label_box=(453, 527))
    f.path("M450.5,51 H745 V285", stroke="blue", sw=1.6, extra='stroke-linejoin="round"')  # the trunk the four branches leave from
    for i in range(4):  # the trunk to each document
        y = 18 + i * 78 + 33
        f.arrow([(745, y), (769, y)], color="blue")
    f.text(598, 43, "checked documents", size=12, anchor="middle", box=(455, 740))
    f.legend(0, 368, [LEGEND_PC, LEGEND_AI])
    return f


def diagram_sentence() -> Fig:
    """How one sentence is made, from the evidence to the export, with the stopped branch."""
    f = Fig(900, 378, "How one sentence is made. A fact you confirmed carries the source's own words. The AI backend drafts "
                      "the sentence from that evidence and cites its ids. The fact check holds every number, name, tool and claim "
                      "against the evidence: a sentence that fails is stopped, rewritten once from the same evidence, and dropped "
                      "if it still fails. The style pack checks the wording. The page is typeset, the layout is checked, and then "
                      "it can be exported")
    f.box(0, 18, 180, 104, "Evidence", ["a fact you confirmed, with the source's own words"], color="gold", hl_title=True)
    f.box(240, 18, 180, 104, "Draft", ["the AI backend writes from the evidence and cites its ids"], color="orange")
    f.box(480, 18, 180, 104, "Fact check", ["numbers, names, tools and claim strength"])
    f.box(720, 18, 180, 104, "Style pack", ["banned words and patterns, lengths, highlights"])
    f.box(480, 162, 180, 64, "Stopped", ["one rewrite, else dropped"], color="red", size=14, sub=12)
    f.box(720, 270, 180, 92, "Render", ["DOCX and PDF from one layout"])
    f.box(480, 270, 180, 92, "Layout checks", ["page fill, line ends, overflow"])
    f.box(240, 270, 180, 92, "Export", ["the PDF and DOCX you send"], color="blue")
    f.arrow([(180.5, 70), (239, 70)], color="orange", label="sent", label_xy=(210, 62), label_box=(183, 237))
    f.arrow([(420.5, 70), (479, 70)], color="arrow", label="draft", label_xy=(450, 62), label_box=(423, 477))
    f.arrow([(660.5, 70), (719, 70)], color="arrow", label="passes", label_xy=(690, 62), label_box=(663, 717))
    f.arrow([(810, 122.5), (810, 269)], color="arrow", label="passes", label_xy=(818, 200), label_anchor="start", label_box=(818, 900))
    f.arrow([(719.5, 316), (661, 316)], color="arrow")
    f.arrow([(479.5, 316), (421, 316)], color="arrow", label="passes", label_xy=(450, 308), label_box=(423, 477))
    f.arrow([(570, 122.5), (570, 161)], color="red", label="fails", label_xy=(578, 146), label_anchor="start", label_box=(578, 660))
    f.arrow([(479.5, 194), (330, 194), (330, 123)], color="red", label="rewrite", label_xy=(338, 186), label_anchor="start", label_box=(338, 476))
    f.legend(0, 270, [LEGEND_EV], right=200)  # the legend in the empty corner, one entry a line
    f.legend(0, 292, [LEGEND_AI], right=200)
    f.legend(0, 314, [LEGEND_STOP], right=200)
    f.legend(0, 336, [LEGEND_PC], right=200)
    return f


def diagram_interview() -> Fig:
    """From the posting, the resume and the portfolio to the question map, the scenes, the audits, the search view and
    practice."""
    f = Fig(900, 394, "The interview kit. The posting, the resume and the portfolio you sent, and your confirmed facts, give the "
                      "question map: questions for each posting line, resume line, portfolio page and term, plus behavioral, company "
                      "and opening questions. Each question gets a scene, a short dialogue in English with the Korean translation "
                      "under each line and speech marks, drafted by the AI backend from your evidence and checked. Audits rate how "
                      "well the scenes cover the posting and compare them with what you sent. The search view finds a scene by "
                      "keyword on your PC, practice mode asks the questions and gives feedback, and cue cards print the scenes")
    inputs = [("Posting", "each line a question"), ("Resume you sent", "each line a question"), ("Portfolio you sent", "each page a question"),
              ("Your facts", "the only evidence")]
    for i, (t, sub) in enumerate(inputs):  # four inputs down the left
        f.box(0, 8 + i * 88, 170, 72, t, [sub], size=14, sub=12, color="gold" if t == "Your facts" else None, hl_title=t == "Your facts")
    kinds = ["posting lines", "resume lines", "portfolio pages", "terms you used", "behavioral", "company", "opening logistics"]
    f.box(230, 8, 190, 336, "Question map", kinds, color="blue", wrap_lines=False)  # the kinds of question, one line each
    f.box(480, 8, 196, 160, "Scenes", ["English lines with the Korean translation under each, speech marks, one key phrase"], color="orange")
    f.box(480, 204, 196, 140, "Audits", ["posting coverage: strong, weak or none", "consistency with what you sent"])
    f.box(736, 8, 164, 100, "Search view", ["a scene by keyword, on your PC"], color="blue", size=14, sub=12)
    f.box(736, 126, 164, 100, "Practice", ["timer, your voice, feedback on your facts"], size=14, sub=12)
    f.box(736, 244, 164, 100, "Cue cards", ["one scene per card, to print"], size=14, sub=12)
    for i in range(4):  # each input into the map
        y = 8 + i * 88 + 36
        f.arrow([(170.5, y), (229, y)], color="blue")
    f.arrow([(420.5, 88), (479, 88)], color="orange", label="draft", label_xy=(450, 80), label_box=(424, 476))
    f.arrow([(578, 168.5), (578, 203)], color="arrow", label="checked", label_xy=(586, 190), label_anchor="start", label_box=(586, 676))
    f.arrow([(420.5, 274), (479, 274)], color="arrow", label="gaps", label_xy=(450, 266), label_box=(424, 476))
    f.arrow([(676.5, 58), (735, 58)], color="blue")
    f.arrow([(676.5, 124), (706, 124), (706, 176), (735, 176)], color="arrow")
    f.arrow([(676.5, 150), (690, 150), (690, 294), (735, 294)], color="arrow")
    f.legend(0, 372, [LEGEND_PC, LEGEND_AI, LEGEND_EV])
    return f


def diagram_ways() -> Fig:
    """The four ways to run Offerowl, with what runs where in each."""
    f = Fig(900, 452, "Four ways to run Offerowl. The app is one file that starts the panel and its server on your PC and typesets "
                      "with the browser you already have. The container runs the panel, the engine, the interview view and the typesetting tools "
                      "together, with a volume for your files. The Helm chart runs the same in one pod with a volume claim, reached by "
                      "a port-forward. The Python package gives the offerowl command and the panel, and typesets with Docker or with "
                      "the browser already on your PC")
    cols = [("The app", "apps/desktop", [("Panel and server", "the app's own Python"), ("Your browser", "opens the panel"),
                                                    ("AI backend", "Claude Code or Codex on this PC, or a local model"), ("Typesetting", "your own Chrome or Edge")]),
            ("Docker", "deploy/docker", [("One container", "panel, engine, interview view"), ("Typesetting", "LibreOffice and Chromium inside"),
                                        ("AI backend", "a local model server, or none"), ("Your files", "a volume")]),
            ("Kubernetes", "deploy/helm/offerowl", [("One pod", "the same image as Docker"), ("Port-forward", "the panel on 127.0.0.1"),
                                                   ("AI backend", "a model server in the cluster, or none"), ("Your files", "a volume claim")]),
            ("Python package", "pyproject.toml", [("offerowl", "every command and the panel"), ("Typesetting", "Docker, or the PC's own browser"),
                                               ("AI backend", "Claude Code, Codex or a local model"), ("Your files", "the data folder")])]
    cw, gap = 210, 20  # column width and the space between columns
    for c, (title, code, parts) in enumerate(cols):
        x = c * (cw + gap)  # the column's left edge
        f.text(x, 20, title, size=16, weight=600, fill="ink", box=(x, x + cw))
        f.text(x, 42, code, size=12.5, fill="muted", mono=True, box=(x, x + cw))
        for i, (t, s) in enumerate(parts):  # the parts of this way, top to bottom
            y = 62 + i * 92  # each part's top
            color = "orange" if t == "AI backend" else ("blue" if i == 0 else None)  # the AI backend is the one part that may leave the PC
            f.box(x + 26, y, cw - 26, 80, t, [s], size=14, sub=12.5, color=color, mono_title=(t == "offerowl"))
            f.arrow([(x + 6, y + 40), (x + 25, y + 40)], color="arrow")
        f.path(f"M{x + 6},54 V{62 + 3 * 92 + 40}", stroke="arrow", sw=1.6)  # the spine the parts hang from
    f.legend(0, 434, [("blue", "on your PC (or your server)", "box"), LEGEND_AI])
    return f


def diagram_modules() -> Fig:
    """The code as it is laid out today, grouped by the part of the pipeline each file serves."""
    f = Fig(900, 616, "The modules. The desktop app starts the panel's server, which serves the page and Offerowl's one HTTP API; "
                      "the page only calls the API. The API and the offerowl command call the engine in src: ingest reads files "
                      "into fact candidates; the writing modules call the one AI backend through llm.py; the renderers typeset the "
                      "resume, the deck and the cover letter; the checks hold every sentence and page to its evidence and layout; "
                      "the interview package builds the kit; decide answers typed questions. core/schema describes the files they share")
    top = [("apps/desktop", "the one-file app"), ("apps/panel", "the page and its server"), ("apps/api", "one HTTP API"), ("offerowl", "the command line")]
    for i, (t, sub) in enumerate(top):  # the programs a person starts, left to right as they call each other
        f.box(i * 228, 0, 216, 64, t, [sub], size=13.5, sub=12.5, mono_title=True)
    f.arrow([(216.5, 32), (227, 32)], color="arrow")  # the app starts the panel's server
    f.arrow([(444.5, 32), (455, 32)], color="arrow")  # the page calls the API
    f.path("M564,64.5 V96 M792,64.5 V96 M108,96 H792", stroke="arrow", sw=1.6)  # the API and the command reach the engine on one line
    for x in (108, 336, 564, 792):  # into each group of the engine
        f.arrow([(x, 96), (x, 119)], color="arrow")
    f.text(450, 90, "call the engine in src/", size=12, anchor="middle", box=(340, 560))
    groups = [("INGEST", 0, ["ingest.py", "review.py", "probe_extract.py", "ocr_selfcheck.py"],
               ["files to fact candidates", "merge the facts you keep", "deck measurements", "scanned pages"]),
              ("WRITE", 228, ["llm.py", "write_resume.py", "cover.py", "draft.py"],
               ["the one door to the AI", "resume parts", "cover letters", "fit, translation, figures"]),
              ("RENDER", 456, ["layout.js", "resume_form.js", "deck_slides.js", "render_html/"],
               ["resume and letter DOCX", "the resume's parts", "the 16:9 deck", "typeset with your browser"]),
              ("CHECK", 684, ["factcheck.py", "check_documents.py", "check_render.py", "style/"],
               ["numbers, names, claims", "resume and deck checks", "layout of the pages", "style packs"])]
    for name, x, files, notes in groups:  # four groups of the engine, side by side
        f.rect(x, 120, 216, 330, fill=None, stroke="line", sw=1.5, rx=14, dash="5 5")
        f.text(x + 14, 438, name, size=11, weight=600, fill="muted", box=(x + 14, x + 202))
        for i, (fn, note) in enumerate(zip(files, notes)):
            color = "orange" if fn == "llm.py" else "red" if fn == "factcheck.py" else None  # the door to the AI and the fact rules
            f.box(x + 12, 132 + i * 72, 192, 62, fn, [note], size=13.5, sub=12.5, color=color, mono_title=True)
    f.rect(0, 478, 544, 104, fill=None, stroke="line", sw=1.5, rx=14, dash="5 5")
    f.text(14, 570, "INTERVIEW KIT, src/interview/", size=11, weight=600, fill="muted", box=(14, 530))
    for i, (t, sub) in enumerate([("plan.py", "question map"), ("draft.py", "scenes"), ("audit.py", "audits"), ("server.py", "search, practice")]):
        f.box(12 + i * 132, 490, 124, 62, t, [sub], size=13.5, sub=12.5, mono_title=True)
    f.box(556, 478, 166, 104, "decide/", ["typed decisions: rules, the agent, small models"], size=13.5, sub=12.5, mono_title=True)
    f.box(734, 478, 166, 104, "core/schema", ["the profile, job and document shapes"], size=13.5, sub=12.5, mono_title=True)
    f.legend(0, 604, [LEGEND_AI, LEGEND_STOP])  # llm.py sends to the AI backend; factcheck.py holds the rules that stop a text
    return f


# the check in a browser

MEASURE = """(force) => {
  // every text of the SVG: its rendered box against the room it was given (data-box), and against every other text
  const svg = document.querySelector('svg');
  if (force) { const st = document.createElementNS('http://www.w3.org/2000/svg', 'style'); st.textContent = force; svg.prepend(st); }
  const vb = svg.viewBox.baseVal;
  const texts = [...svg.querySelectorAll('text')].map((t) => { const b = t.getBBox(); return { s: t.textContent, x0: b.x, x1: b.x + b.width, y0: b.y, y1: b.y + b.height, box: t.getAttribute('data-box') }; });
  const out = { texts: texts.length, overflow: [], overlap: [], outside: [] };
  for (const t of texts) {
    if (t.box) { const [l, r] = t.box.split(',').map(Number); if (t.x0 < l - 2 || t.x1 > r + 2) out.overflow.push(`${t.s} [${t.x0.toFixed(1)}..${t.x1.toFixed(1)} in ${l}..${r}]`); }
    if (t.x0 < vb.x || t.x1 > vb.x + vb.width || t.y0 < vb.y || t.y1 > vb.y + vb.height) out.outside.push(t.s);
  }
  for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
    const a = texts[i], b = texts[j];
    if (a.x0 < b.x1 - 1 && b.x0 < a.x1 - 1 && a.y0 < b.y1 - 2 && b.y0 < a.y1 - 2) out.overlap.push(`${a.s} | ${b.s}`);
  }
  return out;
}"""
WIDE = "text { font-family: 'DejaVu Sans', sans-serif !important; }"  # a wide fallback font, as a stress test


def check(paths: list, out_dir: pathlib.Path) -> int:
    """Render every SVG in Chrome to a PNG at twice the size, on its theme's page colour, and count the texts that leave
    their room, overlap another text or leave the picture: with the fonts this PC has, and again with a wide fallback
    font. The first count must be zero; the second is reported."""
    from playwright.sync_api import sync_playwright  # pip install playwright && python3 -m playwright install chromium
    out_dir.mkdir(parents=True, exist_ok=True)  # the previews go here
    problems, stress = 0, 0  # with this PC's fonts; with the wide font
    with sync_playwright() as pw:
        browser = pw.chromium.launch()  # headless
        page = browser.new_page(device_scale_factor=2)  # sharp previews
        for path in paths:
            theme = "dark" if path.stem.endswith("-dark") else "light"  # the page colour behind the picture
            svg = path.read_text(encoding="utf-8")
            page.set_content(f'<html><body style="margin:0;padding:16px;background:{THEMES[theme]["bg"]}">{svg}</body></html>')
            el = page.locator("svg")  # the picture
            el.screenshot(path=str(out_dir / f"{path.stem}.png"))  # the preview to look at
            got = page.evaluate(MEASURE, "")  # measured as rendered here
            n = len(got["overflow"]) + len(got["overlap"]) + len(got["outside"])
            problems += n
            page.set_content(f'<html><body style="margin:0;padding:16px;background:{THEMES[theme]["bg"]}">{svg}</body></html>')
            wide = page.evaluate(MEASURE, WIDE)  # measured again with the wide font
            m = len(wide["overflow"]) + len(wide["overlap"]) + len(wide["outside"])
            stress += m
            print(f"{path.name:32} texts {got['texts']:3}  overflow {len(got['overflow'])}  overlap {len(got['overlap'])}  "
                  f"outside {len(got['outside'])}   wide font: {m}")
            for k in ("overflow", "overlap", "outside"):  # the details of anything found
                for x in got[k][:4]:
                    print(f"    {k}: {x}")
        browser.close()
    print(f"check: {len(paths)} pictures, {problems} problems with this PC's fonts, {stress} with a wide fallback font; previews in {out_dir}")
    return problems


# the pictures with numbers

def load(name: str) -> dict:
    """One data file of tools/measure.py; a missing file stops with the command that makes it."""
    p = DATA / f"{name}.json"
    if not p.is_file():
        raise SystemExit(f"{p.relative_to(ROOT)} is missing: run `python3 tools/measure.py` first")
    return json.loads(p.read_text(encoding="utf-8"))


def stats() -> Fig:
    """Four measured numbers on the highlighter."""
    B, E, D, R = load("build"), load("evidence"), load("drafts"), load("firstrun")  # the measured parts
    drafted = sum(t["drafted"] for t in D["tasks"])  # every drafted text, scenes once each
    share = round(100 * E["with_evidence"] / E["printed"])  # printed sentences that cite evidence
    cols = [(str(B["kinds"]), "documents from one profile", ["resume, deck, cover letter,", f"interview kit: {B['seconds']:.0f} s to typeset"]),
            (f"{share}%", "sentences with evidence", [f"{E['with_evidence']} of {E['printed']} printed; the", f"other {E['printed'] - E['with_evidence']} frame the letter"]),
            (str(D["stopped"]), "texts the check stopped", [f"of {drafted} drafted: a name or", "number the evidence lacks"]),
            (f"{R['median']:.0f} s", "from one file to the PDFs", [f"{R['files']} files on the Desktop after", "one drop, with no AI"])]
    label = "; ".join(f"{n} {l}" for n, l, _ in cols)  # the strip's accessible name
    f = Fig(900, 150, label, pad=0)
    for c, (n, head, lines) in enumerate(cols):
        x = c * 225 + (0 if c == 0 else 20)  # the first column starts at the edge, the others after their rule
        right = (c + 1) * 225 - 12  # the column's room
        nw = width(n, 40, 700) / SPARE  # the number's own width, for the band under it
        f.hl(x - 2, 46, nw + 4)
        f.text(x, 58, n, size=40, weight=700, fill="ink", family=DISPLAY, box=(x - 2, right))
        f.text(x, 92, head, size=13, weight=600, fill="ink", box=(x - 2, right))
        for i, ln in enumerate(lines):
            f.text(x, 114 + i * 18, ln, size=12.5, fill="muted", box=(x - 2, right))
        if c:  # a rule between columns
            f.path(f"M{c * 225},8 V142", stroke="line", sw=1)
    return f


def bar(f: Fig, x, y, w, h, color, left_round=False):
    """A bar from a baseline at x, with a 4 px rounded data end on the right (square at the baseline)."""
    if w <= 0:
        return
    r = min(4, w / 2, h / 2)  # the rounding never exceeds the bar
    if left_round:  # a segmented bar's first part has no baseline
        f.path(f"M{x + r:.1f},{y:.1f} H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} V{y + h - r:.1f} Q{x + w:.1f},{y + h:.1f} {x + w - r:.1f},{y + h:.1f} "
               f"H{x + r:.1f} Q{x:.1f},{y + h:.1f} {x:.1f},{y + h - r:.1f} V{y + r:.1f} Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f} Z", stroke=None, fill=color)
        return
    f.path(f"M{x:.1f},{y:.1f} H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} V{y + h - r:.1f} Q{x + w:.1f},{y + h:.1f} {x + w - r:.1f},{y + h:.1f} H{x:.1f} Z",
           stroke=None, fill=color)


def chart_factcheck() -> Fig:
    """Per task: texts drafted, passed as written, and stopped (rewritten or dropped); and why the stopped ones were stopped."""
    D = load("drafts")
    T = {t["task"]: t for t in D["tasks"]}  # the tasks by name
    f = Fig(860, 392, "", pad=0, bg=True)
    f.text(24, 38, "The fact check stops what the evidence does not hold", size=20, weight=700, fill="ink", box=(24, 836))
    dates = sorted({t.get('recorded') for t in D['tapes'].values() if t.get('recorded')})  # the tapes may have been recorded on different days
    when = dates[0] if len(dates) == 1 else ', '.join(dates[:-1]) + ' and ' + dates[-1]  # each day once
    sub = (f"Drafts for the fictional example, written by the AI backend on {when} and replayed by tools/measure.py. "
           f"A text is a sentence, a title or a card line; a scene counts once.")
    for i, ln in enumerate(wrap(sub, 13.5, 812)):
        f.text(24, 62 + i * 19, ln, size=13.5, fill="muted", box=(24, 836))
    rows = [("resume", "Resume"), ("cover", "Cover letter"), ("interview", "Interview")]
    x0, bw = 24, 400  # the bars' left edge and full width
    f.text(x0, 120, "What happened to each drafted text", size=13, weight=600, fill="ink", box=(x0, x0 + bw))
    for i, (key, name) in enumerate(rows):
        t = T[key]  # this task's counts
        y = 140 + i * 72  # the row's top
        unit = "scenes" if t["unit"] == "scenes" else "sentences" if key == "cover" else "texts"  # what was counted
        f.text(x0, y + 12, f"{name}, {t['drafted']} {unit}", size=12.5, weight=600, fill="ink", box=(x0, x0 + bw))
        gone = t.get("dropped", 0)  # still failing after the rewrite
        fixed = t["stopped"] - gone  # rewritten from the same evidence and passed
        if t["kept"] + t["stopped"] != t["drafted"]:  # a bar longer than its row is a wrong number, not a wrong drawing
            raise SystemExit(f"chart-factcheck: {key}: {t['kept']} kept + {t['stopped']} stopped is not {t['drafted']} drafted")
        parts = [p for p in [(t["kept"], "gray"), (fixed, "red"), (gone, "redsoft")] if p[0] > 0]  # parts at zero draw nothing
        x = x0
        for j, (n, color) in enumerate(parts):
            w = bw * n / max(1, t["drafted"]) - (2 if j < len(parts) - 1 else 0)  # a 2 px gap between parts
            bar(f, x, y + 21, w, 16, color, left_round=True)
            x += w + 2
        words = f"{t['kept']} passed as written, {fixed} stopped and rewritten, {gone} dropped" if t["stopped"] else f"{t['kept']} passed as written, none stopped"
        f.text(x0, y + 54, words, size=12, fill="muted", box=(x0, x0 + bw))
    X, XR = 488, 836  # the second panel's edges
    f.text(X, 120, f"Why the {D['stopped']} were stopped", size=13, weight=600, fill="ink", box=(X, XR))
    reasons = [("name", "a name the cited evidence lacks"), ("number", "a number the cited evidence lacks"),
               ("tool", "a tool the profile does not show"), ("claim", "a claim stronger than the evidence"), ("style", "wording the style pack bans")]
    counts = {k: sum(t["reasons"].get(k, 0) for t in D["tasks"]) for k, _ in reasons}  # over every task
    top = max(1, max(counts.values()))  # the longest bar
    for i, (k, words) in enumerate(reasons):
        y = 140 + i * 44
        f.text(X, y + 12, words, size=12.5, fill="ink", box=(X, XR - 40))
        f.text(XR, y + 12, str(counts[k]), size=12.5, weight=600, fill="ink", anchor="end", box=(XR - 40, XR))
        bar(f, X, y + 20, (XR - X) * counts[k] / top, 10, "red", left_round=True)  # nothing at zero
    f.legend(24, 366, [("gray", "passed as written", "bar"), ("red", "stopped, then rewritten from the same evidence", "bar"),
                       ("redsoft", "stopped and dropped", "bar")], right=836)
    f.label = (f"Texts drafted for the fictional example, by task. Resume: {T['resume']['drafted']} texts, {T['resume']['kept']} passed as written, "
               f"{T['resume']['stopped'] - T['resume'].get('dropped', 0)} stopped and rewritten from the same evidence, {T['resume'].get('dropped', 0)} dropped. Cover letter: "
               f"{T['cover']['drafted']} sentences, {T['cover']['stopped']} stopped. Interview scenes: {T['interview']['drafted']}, "
               f"{T['interview']['stopped']} stopped. Why: " + ", ".join(f"{counts[k]} for {w}" for k, w in reasons))
    return f


COMPARE = [  # the README table's rows this chart shows, with the words it has room for: first what Offerowl was made for, then what others do better
    ("Resume and cover letter from one profile", "Resume and cover letter from one profile"),
    ("A 16:9 portfolio deck from the same profile", "A portfolio deck from the same profile"),
    ("Interview scripts with translation and speech marks", "Interview scripts from your documents"),
    ("Each sentence linked to its evidence", "Each sentence linked to its evidence"),
    ("Fact candidates checked against their source on import", "Facts checked against their source"),
    ("Numbers and names checked before a document comes out", "Numbers and names checked first"),
    ("An audit across resume, portfolio and interview answers", "An audit across resume, deck and answers"),
    ("Useful with no AI at all", "Useful with no AI at all"),
    ("No terminal needed", "No terminal needed"),
    ("Container and Helm chart", "Container and Helm chart"),
    ("Spoken practice", "Deep spoken practice"),
    ("Help during a live interview", "Help during a live interview"),
    ("Resume templates", "Many resume templates"),
    ("Finds and scores jobs for you", "Finds and scores jobs for you"),
]


def compare_mark(cell: str) -> int:
    """2 for a full mark, 1 for a partial one, 0 for none, from the words of the README table's cell."""
    w = cell.strip().lower()  # the cell
    if re.match(r"(\d+ to\b|both\b)", w) or w == "yes" or w.startswith("yes,"):  # a plain yes, every option, or a count of many
        return 2
    return 0 if w == "no" or w.startswith("no,") else 1  # no, or something between


def chart_compare() -> Fig:
    """The README's comparison table as a chart, read from the table itself, so the two cannot differ."""
    text = (ROOT / "README.md").read_text(encoding="utf-8").partition("## How it compares")[2]  # the section
    table = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in text.splitlines() if ln.startswith("|")]  # its rows and cells
    heads, rows = table[0], {r[0]: r[1:] for r in table[2:]}  # the column names, and the rows by their first cell
    kinds = [re.sub(r"\s*\(.*\)", "", h) for h in heads[1:]]  # the kinds of tool, without the examples
    x0, cw, top, rh = 330, 102, 104, 27  # where the first column starts, a column's width, the first row, a row's height
    f = Fig(860, top + rh * len(COMPARE) + 46, "", pad=0, bg=True)
    f.text(24, 38, "What each kind of tool covers", size=20, weight=700, fill="ink", box=(24, 836))
    f.rect(x0, 54, cw, top - 54 + rh * len(COMPARE) - 4, fill="hlsoft", rx=8)  # the band over Offerowl's column
    for c, name in enumerate(kinds):  # the column heads
        for i, ln in enumerate(wrap(name, 12, cw - 8)):  # at most two lines
            f.text(x0 + cw * c + cw / 2, 72 + i * 15, ln, size=12, weight=700 if c == 0 else 600, fill="ink", anchor="middle", box=(x0 + cw * c, x0 + cw * (c + 1)))
    words = []  # the picture's text, for its alt
    for r, (title, short) in enumerate(COMPARE):  # each row
        cells = rows[title]  # the table's cells
        y = top + rh * r  # its top
        if r:  # a rule between rows
            f.path(f"M24,{y - 4} H836", stroke="grid", sw=1)
        f.text(24, y + 14, short, size=13, weight=600 if r < len(COMPARE) - 4 else 400, fill="ink", box=(24, x0 - 6))
        marks = [compare_mark(c) for c in cells]  # one mark per kind
        for c, m in enumerate(marks):  # each kind's mark
            cx, cy = x0 + cw * c + cw / 2, y + 10  # its center
            circle = f"M{cx - 7:.1f},{cy} a7,7 0 1,0 14,0 a7,7 0 1,0 -14,0"  # the whole circle
            if m == 2:  # a full mark
                f.path(circle, stroke="ink", sw=1.5, fill="ink")
            elif m == 1:  # the left half filled
                f.path(circle, stroke="muted", sw=1.5)
                f.path(f"M{cx},{cy - 7} a7,7 0 0,0 0,14 Z", stroke="muted", sw=0.5, fill="muted")
            else:  # an empty ring
                f.path(circle, stroke="line", sw=1.5)
        words.append(f"{short}: " + ", ".join(f"{k} {'yes' if m == 2 else 'partly' if m == 1 else 'no'}" for k, m in zip(kinds, marks)))
    y = top + rh * len(COMPARE) + 12  # the key's line
    for x, m, word in ((24, 2, "yes"), (84, 1, "partly, or less of it"), (232, 0, "no")):  # one mark of each kind
        circle = f"M{x},{y + 2} a6,6 0 1,0 12,0 a6,6 0 1,0 -12,0"  # its circle
        if m == 2:
            f.path(circle, stroke="ink", sw=1.5, fill="ink")
        elif m == 1:
            f.path(circle, stroke="muted", sw=1.5)
            f.path(f"M{x + 6},{y - 4} a6,6 0 0,0 0,12 Z", stroke="muted", sw=0.5, fill="muted")
        else:
            f.path(circle, stroke="line", sw=1.5)
        f.text(x + 18, y + 6, word, size=12, fill="muted", box=(x + 18, x + 200))
    f.label = "What each kind of tool covers. " + "; ".join(words)
    return f


def chart_interview() -> Fig:
    """The example interview kit: search hit rate, cards without defects at three window sizes, the audit against the key."""
    I, D = load("interview"), load("drafts")
    f = Fig(860, 300, "", pad=0, bg=True)
    f.text(24, 38, "The example interview kit, measured", size=20, weight=700, fill="ink", box=(24, 836))
    sub = (f"The fictional kit in examples/interview: {I['scenes']} scenes and a map of {I['plan']['questions']} likely questions. "
           f"Search and cards measured in Chrome. The audits are scored against the kit's answer key; a flag is a line for you to read, and most flags are not findings.")
    for i, ln in enumerate(wrap(sub, 13.5, 812)):
        f.text(24, 62 + i * 19, ln, size=13.5, fill="muted", box=(24, 836))
    panels = [("Search finds the scene", [("first card", I["eval"]["top1"], I["eval"]["n"], "blue"), ("in the top three", I["eval"]["top3"], I["eval"]["n"], "blue")]),
              ("Cards with no defects", [(f"{c['w']} x {c['h']}", c["cards"] - c["bad"], c["cards"], "blue") for c in I["cards"]]),
              ("Audit against the answer key", [(f"rules alone, {I['key']['flags']} flags", I["key"]["found"], I["key"]["key"], "blue"),
                                             (f"with the AI pass, {D['audit']['flags']} flags", D["audit"]["found"], D["audit"]["key"], "orange")])]
    pw, gap = 254, 25  # panel width and the space between panels
    for p, (title, rows) in enumerate(panels):
        x = 24 + p * (pw + gap)
        f.text(x, 118, title, size=13, weight=600, fill="ink", box=(x, x + pw))
        for i, (name, n, of, color) in enumerate(rows):
            y = 138 + i * 44
            f.text(x, y + 12, name, size=12.5, fill="ink", box=(x, x + pw - 60))
            f.text(x + pw, y + 12, f"{n} of {of}", size=12.5, weight=600, fill="ink", anchor="end", box=(x + pw - 60, x + pw))
            f.rect(x, y + 20, pw, 10, fill="grid", stroke=None, rx=4)  # the track: the whole
            bar(f, x, y + 20, pw * n / max(1, of), 10, color, left_round=True)  # the part found
    f.legend(24, 274, [("blue", "measured on your PC, no AI", "bar"), ("orange", "with the AI backend (recorded answers)", "bar")], right=836)
    f.label = (f"The example interview kit: search finds the right scene first {I['eval']['top1']} of {I['eval']['n']} times and in the top three "
               f"{I['eval']['top3']} of {I['eval']['n']}; cards with no defects " + ", ".join(f"{c['cards'] - c['bad']} of {c['cards']} at {c['w']} by {c['h']}" for c in I["cards"])
               + f"; the audit finds {I['key']['found']} of the answer key's {I['key']['key']} findings by rules alone, with {I['key']['flags']} lines flagged to read, and "
               f"{D['audit']['found']} of {D['audit']['key']} with the AI consistency pass, with {D['audit']['flags']} flagged")
    return f


PICTURES = {  # every picture this script draws, in the order of the README
    "stats": stats, "chart-factcheck": chart_factcheck, "chart-interview": chart_interview, "chart-compare": chart_compare,
    "diagram-pieces": diagram_pieces, "diagram-sentence": diagram_sentence, "diagram-interview": diagram_interview,
    "diagram-ways": diagram_ways, "diagram-modules": diagram_modules,
}


def sync_alts(labels: dict) -> None:
    """Write each picture's text into the alt of its <img> in the docs, so the words change with the numbers."""
    pages = [ROOT / "README.md", ROOT / "CONTRIBUTING.md", *sorted((ROOT / "docs").glob("*.md"))]  # every page that shows a picture
    for page in pages:
        if not page.is_file():  # a page that was removed
            continue
        text = page.read_text(encoding="utf-8")  # as it is now
        new = re.sub(r'<img alt="[^"]*" src="((?:\.\./)?(?:docs/)?assets/([a-z-]+)-light\.svg)"',
                     lambda m: f'<img alt="{escape(labels[m.group(2)], quote=True)}" src="{m.group(1)}"' if m.group(2) in labels else m.group(0), text)
        if new != text:  # only a page that changed is written
            page.write_text(new, encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="build.py", description="Draw the docs' pictures from docs/assets/data, light and dark.")
    ap.add_argument("--check", metavar="DIR", help="render each SVG to DIR/<name>.png in Chrome and measure overflow and overlaps")
    ap.add_argument("--only", default="", help="pictures to draw, comma separated")
    a = ap.parse_args(argv)
    names = [x for x in a.only.split(",") if x] or list(PICTURES)
    written = []
    for name in names:
        fig = PICTURES[name]()  # the drawing, checked for text that leaves its box while it was built
        bad = fig.overlaps()  # texts on top of each other
        if bad:
            raise SystemExit(f"{name}: texts overlap: {bad[:3]}")
        for theme in THEMES:  # one copy per theme
            path = HERE / f"{name}-{theme}.svg"
            path.write_text(fig.render(theme), encoding="utf-8")
            written.append(path)
    sync_alts({name: PICTURES[name]().label for name in names})  # the docs say in words what the pictures now show
    if a.check:  # render and measure in a real browser
        problems = check(written, pathlib.Path(a.check))
        if problems:
            print(f"check: {problems} problems")
            return 1
    print(f"build: {len(written)} SVG files written to {HERE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
