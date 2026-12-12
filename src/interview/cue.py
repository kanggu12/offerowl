"""Printable cue cards: one scene per card, the English lines with the key phrase highlighted, the translation small.

The search view serves them at /cue (?ids=A1,B2 or ?sec=A,B; ?roles=scenes,deep); the browser's print dialog makes the
paper copy. `cue` writes the same page to a file, and `cue --pdf` prints it to PDF with Playwright's Chromium.

    python3 src/interview/cli.py cue --job <dir> [--ids A1,A2] [--sec A,B] [--pdf]

A card holds the scene's title, then each exchange: the interviewer's line in small grey type, my line at full size
(' // ' starts a new line, ' / ' shows as a faint breath mark, **stress** in bold, the ==key phrase== on the yellow
highlighter, Korean stage notes in grey italics) and its 해석 under it in small type. Cards are cut along their
dashed edges; a card never splits between columns or pages unless it is longer than a page.
"""
import html  # escaping
import json  # the record
import re  # marks

from interview import check, corpus, i18n  # scenes; items; strings

# The print key, wired by a script of its own: a page under a script policy (src/interview/server.py page_policy) runs no
# handler written into an attribute, and the cards and the deck carry no other script.
PRINT_KEY = '<button type="button" id="print">{label}</button>'
PRINT_SCRIPT = '<script>document.getElementById("print").addEventListener("click", function () { print(); });</script>'

MAX_CARDS = 400  # the most cards one page holds (a whole kit prints in parts)


# kit.js REF_DEFAULT: the writer's own cross-references (a file, a project memory, the ledger in brackets, a script's sources
# "대본 근거: V2, V3." and an id in brackets "(Z13)"), taken out of every printed line as the search view does
REF_DEFAULT = [r"\s*\([^()]*\b[\w.-]+\.(?:md|txt|json)\b[^()]*\)", r"\s*\([^()]*\bproject_[\w-]+[^()]*\)", r"\s*\((?:[^()]*\s)?대장(?=[\s)\d에의])[^()]*\)",
               r"\s*(?:대본 근거|Script basis|Sources)\s*:\s*[A-Z]\d{1,3}(?:\s*,\s*[A-Z]\d{1,3})*\.?", r"\s*\(\s*[A-Z]\d{1,3}(?:\s*,\s*[A-Z]\d{1,3})*\s*\)"]


NOTE_RECORDS = re.compile(r"대장|기존 키트|\brules?\s*\d")  # kit.js NOTE_RECORDS: a 주의 note naming the writer's own records (the ledger, the kits before, a rule's number) is left out whole
NOTE_LABEL = re.compile(r"^(?:-\s+)?\*\*([^*]{1,12})\*\*")  # a note line's own label, such as **주의**
LIST_LINE = re.compile(r"^(?:[-*]|\d+\.)\s+")  # a list item, which ends the note above it as kit.js reads it


def drop_record_notes(lines, unref=lambda x: x):
    """A scene's note lines without its 주의 notes that name the writer's records, each with the lines that run on under it,
    read as the page shows them (unref: the cross-references taken out first, a bracketed "(대장 12)" among them), as the
    search view leaves them out; every other note stays as it is."""
    blocks = []  # [the note's own line, the lines that run on under it]
    for ln in lines:  # in order
        s = ln.strip()  # as the label is read
        if not blocks or not s or NOTE_LABEL.match(s) or (LIST_LINE.match(ln) and not ln.startswith("  ")) or not blocks[-1][-1].strip():
            blocks.append([ln])  # a note or a line of its own
        else:  # a line with words, under a note
            blocks[-1].append(ln)  # runs on under the note above
    keep = []  # the lines kept, in order
    for b in blocks:  # each note with its lines
        m = NOTE_LABEL.match(b[0].strip())  # its label
        if m and m.group(1).strip() == "주의" and NOTE_RECORDS.search(unref(" ".join(b))):  # about the writer's own records, as shown
            continue  # left out whole
        keep.extend(b)  # kept as it is
    return keep  # in their order


def _unref(kit):  # the kit's cross-reference patterns are JavaScript syntax, which Python reads the same way here
    """A function that removes the writer's cross-references, as the search view does."""
    pats = []  # the patterns that compile in Python
    for p in [*REF_DEFAULT, *(kit.get("strip") or [])]:  # the search view's own patterns first (kit.js REF_DEFAULT), then the kit's
        try:
            pats.append(re.compile(p))  # most JavaScript patterns are valid Python patterns
        except re.error:  # one that is not is skipped, not fatal
            continue

    def unref(s):  # applied to every title and line
        t = s or ""  # None reads as empty
        for q in pats:  # every pattern in turn
            t = q.sub("", t)  # the cross-reference removed
        return t
    return unref


def line_html(text):
    """One spoken line as HTML: breaths, sentence ends, stress, the key phrase and stage notes."""
    h = html.escape(text or "", quote=False)  # escaped first; the marks below are plain characters
    h = re.sub(r"==(.+?)==", r'<mark class="hl">\1</mark>', h)  # the key phrase on the highlighter
    h = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", h)  # stressed words in bold
    h = re.sub(r"`([^`]+)`", r"<code>\1</code>", h)  # commands and file names
    h = re.sub(r"(^|\s)\(([^()<>A-Za-z]*[가-힣][^()<>A-Za-z]*)\)", r'\1<span class="dir">(\2)</span>', h)  # Korean stage notes standing apart are not spoken; a gloss joined to its word ("PoC(Proof of Concept, 개념 검증)") is said (kit.js's rule)
    h = re.sub(r"\s+//\s+", "<br>", h)  # a sentence ends: a new line
    h = re.sub(r"\s+//\s*$", "", h)  # a mark at the very end
    return re.sub(r"\s/\s", ' <span class="br">/</span> ', h)  # a breath: a faint slash


def scene_cards(job, ids=None, sections=None, roles=("scenes",)):
    """[(item, [(speaker, english, translation)])] of the chosen scenes, in file order."""
    want = {i.strip() for i in ids.split(",") if i.strip()} if ids else None  # named ids
    secs = {s.strip().upper() for s in sections.split(",") if s.strip()} if sections else None  # section letters
    _, scenes = check.load_scenes(job, drafts=want is not None)  # every scene with its dialogue; a practice session's own scripts by id, drafts among them
    out = []  # cards
    for it, dialogue, _ in scenes:  # file order
        if want is not None:  # named ids win over the other filters
            if it["id"] not in want:  # not one of them
                continue
        elif it.get("role") not in roles or (secs and it["id"][:1] not in secs):  # the role and section filters
            continue
        pairs = []  # (speaker, english, translation)
        for who, txt, _ in dialogue:  # in file order
            if who == "해석" and pairs and not pairs[-1][2]:  # the translation of the line above
                pairs[-1] = (pairs[-1][0], pairs[-1][1], txt)  # attached to it
            elif who in ("면접관", "나"):  # an English line
                pairs.append((who, txt, ""))  # its translation follows
        if pairs:  # a scene with lines
            out.append((it, pairs))
        if len(out) >= MAX_CARDS:  # one printable page at most
            break
    return out


CSS = """
@font-face { font-family: "Pretendard Variable"; src: url("fonts/PretendardVariable.woff2") format("woff2-variations"); font-weight: 45 920; }
:root { --ink: #1d1c1d; --ink-2: #3f3e3f; --off: #767676; --rule: #bbbabb; --hl: rgba(240, 186, 20, .9); --red: #e8453f; --chip: #3f3e3f; }
* { box-sizing: border-box; }
html { background: #f2f2f3; }
body { margin: 0; padding: 18px; color: var(--ink); font: 400 10.5pt/1.5 "Pretendard Variable", Pretendard, "Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans KR", system-ui, sans-serif;
  word-break: keep-all; overflow-wrap: break-word; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.bar { display: flex; align-items: center; gap: 12px; max-width: 210mm; margin: 0 auto 14px; font-size: 10pt; color: var(--ink-2); }
.bar h1 { margin: 0; font-size: 13pt; font-weight: 750; }
.bar .n { color: var(--off); }
.bar button { margin-left: auto; height: 32px; padding: 0 14px; border: 1px solid rgba(0, 0, 0, .18); border-radius: 2px; cursor: pointer;
  background: #fff; box-shadow: 0 1px 1px rgba(0, 0, 0, .05); font: inherit; font-weight: 650; transition: background-color .15s, border-color .15s; }
.bar button:hover { background: #f5f5f5; border-color: rgba(0, 0, 0, .32); }
.sheet { max-width: 210mm; margin: 0 auto; column-count: 2; column-gap: 6mm; }
.cue { break-inside: avoid; margin: 0 0 6mm; padding: 4mm 4.5mm 3.5mm; background: #fff; border: 1px dashed var(--rule); border-radius: 2px; }
.slot { break-inside: avoid; }   /* a card with the room under it */
/* Safari (the one engine that knows this property) gives what is left of a margin at the foot of a column to the head of the
   next, and its first card stood lower than the first column's: the room is the slot's own there, and goes with its card */
@supports (hanging-punctuation: first) { .slot { padding-bottom: 6mm; } .cue { margin-bottom: 0; } }
.cue h2 { display: flex; gap: 6px; align-items: baseline; margin: 0 0 1.5mm; padding-bottom: 1.5mm; border-bottom: 1.5px solid var(--rule); font-size: 10.5pt; line-height: 1.35; font-weight: 720; }
.cue h2 .id { flex: none; padding: 0 5px; border-radius: 2px; font-size: 9pt; color: var(--chip); background: rgba(24, 24, 27, .07); }
.cue h2 .ko { display: block; font-size: 8pt; font-weight: 500; color: var(--off); }
.cue .q { margin: 2mm 0 .6mm; font-size: 8.5pt; line-height: 1.4; color: var(--off); }
.cue .q::before { content: attr(data-who) " "; font-weight: 700; }
.cue .a { margin: 0; font-size: 10.5pt; line-height: 1.5; font-weight: 500; }
.cue .tr { margin: .6mm 0 0; font-size: 7.5pt; line-height: 1.45; color: var(--off); }
.cue b { font-weight: 750; }
.cue mark.hl { color: inherit; padding: 0 .1em; background: linear-gradient(180deg, transparent 58%, var(--hl) 58%); font-weight: 750; }
.cue .br { color: var(--off); font-weight: 400; }   /* a breath mark, as the deck and the search view draw it (4.5:1 on the card) */
.cue .dir { color: var(--off); font-style: italic; font-size: .9em; }
.cue code { font: 500 .92em/1 "JetBrains Mono", Consolas, monospace; }
.empty { max-width: 210mm; margin: 40px auto; color: var(--off); }
@page { size: A4; margin: 10mm; }
@media print { html, body { background: #fff; padding: 0; } .bar { display: none; } .sheet { max-width: none; } }
@media (max-width: 720px) { body { padding: 10px; } .sheet { column-count: 1; } }
"""


def _company(job) -> str:
    """The company the deck's cover names, for the page's tab: two cue tabs are told apart."""
    try:
        from interview import deck  # the cover's naming
        return str(deck.company_role(job)[0] or "")
    except Exception:  # noqa: BLE001  a kit without its record: the title alone
        return ""


def page(job, ids=None, sections=None, roles=("scenes",), lang=None):
    """The cue card page as one HTML string."""
    strings = i18n.page(lang)  # the page's language
    labels = strings.get("labels", {})  # speaker names in that language
    unref = _unref(job.kit)  # the writer's cross-references are removed, as on the search view
    cards = scene_cards(job, ids, sections, roles)  # the chosen scenes
    body = []  # card HTML
    for it, pairs in cards:  # one card per scene
        first, other = (("tko", "ten") if strings["lang"] == "ko" else ("ten", "tko"))  # a Korean page names the Korean title first, as the search view does
        plain = lambda x: unref(x or "").replace("**", "").replace("==", "")  # a title without its marks and the writer's references
        title = html.escape(plain(it.get(first) or it.get(other) or it["id"]))  # the title in the page's language, or the other one
        sub = html.escape(plain(it.get(other))) if it.get(first) and it.get(other) else ""  # the other language's title under it
        rows = []  # the exchanges
        for who, en, ko in pairs:  # each line with its translation
            if who == "면접관":  # the interviewer: small and grey, a cue for what is being asked
                rows.append(f'<p class="q" data-who="{html.escape(labels.get("면접관", "면접관"))}">{line_html(unref(en))}</p>')
            else:  # my line: the main text, with the translation small under it
                rows.append(f'<p class="a">{line_html(unref(en))}</p>' + (f'<p class="tr">{line_html(unref(ko))}</p>' if ko else ""))
        body.append(f'<div class="slot"><article class="cue" data-id="{html.escape(it["id"])}"><h2><span class="id">{html.escape(it["id"])}</span>'
                    f'<span>{title}{f"<span class=ko>{sub}</span>" if sub else ""}</span></h2>{"".join(rows)}</article></div>')
    count = strings["cue_count"].format(n=len(cards))  # how many cards the page holds
    sheet = f'<main class="sheet">{"".join(body)}</main>' if body else f'<p class="empty">{html.escape(strings["cue_empty"])}</p>'  # the cards, or why there are none
    return (f'<!doctype html><html lang="{strings["lang"]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{html.escape(strings["cue_title"] + " " + _company(job))}</title><style>{CSS}</style></head><body>'
            f'<div class="bar"><h1>{html.escape(strings["cue_title"])}</h1><span class="n">{html.escape(count)}</span>'
            f'{PRINT_KEY.format(label=html.escape(strings["cue_print"]))}</div>{sheet}{PRINT_SCRIPT}</body></html>')


def main(job, ids=None, sections=None, roles="scenes", out=None, pdf=False):
    """Write cue_cards.html (and cue_cards.pdf with --pdf) to the output folder."""
    roles = tuple(r.strip() for r in (roles or "scenes").split(",") if r.strip())  # which kinds of item get cards
    text = page(job, ids, sections, roles)  # the page
    d = job.out_dir(out)  # the output folder
    f = d / "cue_cards.html"  # the file a browser prints
    f.write_text(text, encoding="utf-8")  # written in one go
    n = text.count('<article class="cue"')  # how many cards it holds
    print(i18n.t("cue_written", n=n, out=f))  # where it went
    if pdf:  # print it with the browser engine
        from interview import browser  # Playwright, optional
        pw = browser.playwright_or_none()  # installed?
        if pw is None:  # no browser engine
            print(i18n.t("need_playwright"))  # how to get it
            return 2
        import asyncio  # Playwright's async API

        async def to_pdf():  # one page, printed with the page's own @page rules
            async with pw() as p:  # the driver
                b = await p.chromium.launch()  # headless
                pg = await b.new_page()  # one page
                await pg.goto(f.as_uri(), wait_until="load")  # the written file
                await pg.pdf(path=str(d / "cue_cards.pdf"), prefer_css_page_size=True, print_background=True)  # A4 from @page
                await b.close()  # done
        asyncio.run(to_pdf())  # run it
        print(i18n.t("cue_written", n=n, out=d / "cue_cards.pdf"))  # the PDF too
    (d / "cue_cards.json").write_text(json.dumps({"cards": n, "ids": ids, "sections": sections, "roles": list(roles)}) + "\n", encoding="utf-8")  # what was printed
    return 0
