#!/usr/bin/env python3
"""The panel's first run from an empty data folder, in a headless browser (0.16.3, the first-run review): a page with
nothing in it is one state and the key that adds what is missing (Documents' tabs, Insights, the Library, Make on a phone),
a key that cannot do anything yet waits with its reason beside it, a band says only what is still true, a note under a
phone's bar goes at a tap, and the example says it is the example on Make and Profile until it is removed. The example
person is the only data (fictional); the agent is off and nothing is typeset. Skipped where Playwright's Chromium is missing.

    python3 -m unittest tests/app/test_empty_pages.py -v
"""
import json  # the settings file
import os  # environment
import pathlib  # paths
import shutil  # the temporary folder
import subprocess  # the panel's server
import sys  # the interpreter
import tempfile  # a data folder of its own
import time  # a note's time on screen
import unittest  # the runner

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository

try:  # the browser driver, when it is installed
    from playwright.sync_api import sync_playwright
except ImportError:  # no Playwright here
    sync_playwright = None


def start_panel(tmp: pathlib.Path, extra: dict | None = None) -> subprocess.Popen:
    """A panel on an empty data folder of the test's own, the agent off, nothing of this PC's (its Desktop is the folder's)."""
    (tmp / "home").mkdir()
    data = tmp / "data"
    data.mkdir()
    (data / "settings.json").write_text(json.dumps({"backend": "none"}), encoding="utf-8")  # no agent
    env = {**os.environ, "HOME": str(tmp / "home"), "OFFEROWL_DESKTOP": str(tmp / "Desktop"),
           "OFFEROWL_LLM_LOG": str(tmp / "calls.jsonl"), "PYTHONDONTWRITEBYTECODE": "1", **(extra or {})}
    for k in ("OFFEROWL_PANEL_AGENT", "OFFEROWL_PANEL_BACKEND", "OFFEROWL_LLM"):
        env.pop(k, None)
    return subprocess.Popen([sys.executable, str(ROOT / "apps" / "panel" / "server.py"), "--port", "0", "--data", str(data)],
                            env=env, stdout=subprocess.PIPE, text=True, encoding="utf-8")  # its first line is the address


def open_page(browser, base: str, lang: str, width: int = 1440, height: int = 900, errors: list | None = None):
    """A page on the panel with the setup guide closed the way the product closes it: the server told the first run is done
    (POST /api/v1/onboarding), and this browser's own flag for a panel that reads it."""
    ctx = browser.new_context(viewport={"width": width, "height": height}, locale="ko-KR" if lang == "ko" else "en-US", bypass_csp=True,
                              has_touch=width < 600)
    ctx.add_init_script("try { localStorage.setItem('offerowl-setup-seen', '1'); } catch (_) {}")
    page = ctx.new_page()
    if errors is not None:
        page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{base}?lang={lang}")
    page.wait_for_function("typeof S !== 'undefined' && S && S.agent", timeout=60000)
    page.evaluate("api('/api/v1/onboarding', { done: true }).then(() => { closeSetup(); })")   # the guide closed for good, as its Done does
    page.wait_for_timeout(300)
    return page


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class EmptyPages(unittest.TestCase):
    """One panel on an empty folder for the class: the empty pages first, then the example (the checks share its state)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-empty-"))  # data, home, desktop
        cls.srv = start_panel(cls.tmp)
        cls.base = cls.srv.stdout.readline().strip()
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch()  # headless
        except Exception as exc:  # noqa: BLE001  Playwright without its browser
            cls.pw.stop()
            cls.srv.terminate()
            cls.srv.wait(timeout=20)  # a skipped class has no tearDownClass: the server is reaped here
            cls.srv.stdout.close()
            raise unittest.SkipTest(f"no Chromium for Playwright: {exc}")
        cls.errors, cls.console = [], []
        try:  # a class whose start fails gets no tearDownClass: without this its server and browser outlived the run
            cls.page = open_page(cls.browser, cls.base, "en", errors=cls.errors)
            cls.page.on("console", lambda m: cls.console.append(m.text) if m.type == "error" else None)
        except BaseException:
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.terminate()
        cls.srv.wait(timeout=20)
        cls.srv.stdout.close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def view(self, v: str, doc: str | None = None, wait: int = 900):
        p = self.page
        p.evaluate("([v, d]) => { if (d) { UI.doc = d; UI.sel = null; } go(v); }", [v, doc])
        p.wait_for_timeout(wait)

    def test_1_documents_with_nothing_kept_offer_one_state_and_no_key_for_a_missing_document(self):
        # the letter's tab said the resume's words ("Your resume starts with your files"), the inspector said its own
        # heading again, and the head kept the blind edition, export and lock keys for documents that did not exist, and
        # Make PDFs was pressed with nothing to typeset, and the build ended on the missing name
        p = self.page
        p.set_viewport_size({"width": 1440, "height": 900})
        heads = []
        for doc in ("resume", "cover", "deck"):
            self.view("documents", doc, 1200)
            got = p.evaluate("""() => {
              const head = document.getElementById('dochead'), body = document.getElementById('docbody');
              const keys = [...head.querySelectorAll('.docacts button, .docacts .toggle')].filter((k) => k.getBoundingClientRect().width);
              const make = head.querySelector('[data-key=doc-make]'), why = head.querySelector('.docwhy');
              const mid = (e) => { const r = e.getBoundingClientRect(); return (r.top + r.bottom) / 2; };
              return { keys: keys.map((k) => k.textContent.trim()), make: make ? make.disabled : null, why: why ? why.textContent : null,
                       aligned: make && why ? Math.abs(mid(make) - mid(why)) <= 2 : null, views: !!head.querySelector('.viewseg'),
                       empties: body.querySelectorAll('.docempty').length, title: (body.querySelector('.docempty h3') || {}).textContent,
                       bodyKeys: [...body.querySelectorAll('button')].map((b) => b.textContent), paras: body.querySelectorAll('.docempty p').length,
                       side: document.getElementById('side').hidden, toggle: !!head.querySelector('.insp-toggle'),
                       wide: Math.round(document.getElementById('canvas').getBoundingClientRect().width), work: Math.round(document.getElementById('work').getBoundingClientRect().width),
                       height: Math.round(head.getBoundingClientRect().height) }; }""")
            heads.append(got["height"])
            self.assertEqual(1, got["empties"], doc)  # one state
            self.assertEqual(0, got["paras"], doc)  # no sentence of how to use the page under it
            self.assertFalse(got["views"], doc)  # no Live or Typeset PDF for a page that is not there
            self.assertTrue(got["side"], doc)  # no inspector: its five tabs spoke of sentences that are not there
            self.assertFalse(got["toggle"], doc)  # nor a key that opens it
            self.assertGreater(got["wide"], got["work"] - 120, doc)  # the state takes the page's width, not a column beside an empty rail
            if doc == "cover":
                self.assertEqual("A cover letter is written for one job", got["title"])
                self.assertEqual(["Add a job"], got["bodyKeys"])  # the key that does it
            else:
                self.assertEqual("Your resume starts with your files" if doc == "resume" else "Your portfolio deck starts with your files", got["title"])
                self.assertEqual(["Add material"], got["bodyKeys"])
            # the head's keys are the edition's, the same on every tab (a tab with none kept an empty row): no blind edition,
            # parts, depth, export or lock key while nothing can be made, and Make PDFs waits with its reason beside it
            self.assertEqual(["Make PDFs"], got["keys"], doc)
            self.assertTrue(got["make"], doc)  # it waits: nothing to typeset
            self.assertEqual("No facts kept yet", got["why"], doc)  # with its reason beside it
            self.assertTrue(got["aligned"], doc)  # on the key's line
        self.assertEqual(1, len(set(heads)), heads)  # the head keeps one height on every tab: the tabs never move under the pointer

    def test_2_insights_with_nothing_to_count_is_one_state(self):
        # seven cards of zeros, a 0 to 1 axis and a 0 to 100 one, and the same hint twice
        p = self.page
        self.view("insights", wait=1500)
        got = p.evaluate("""() => ({ empty: [...document.querySelectorAll('#canvas .ins-empty')].map((e) => e.innerText.replace(/\\n+/g, ' | ')),
          tiles: document.querySelectorAll('#canvas .ins-tile, #canvas .ins-kpi').length })""")
        self.assertEqual(["No facts or applications yet | Add material"], got["empty"])  # what is missing, and the key to add it
        self.assertEqual(0, got["tiles"])  # no card before its data

    def test_3_a_library_that_never_held_a_file_is_one_state(self):
        # the head read "0 files," (a dangling comma) over a filter row and a table head above "No file matches."
        p = self.page
        self.view("library", wait=1500)
        got = p.evaluate("""() => ({ filters: !!document.querySelector('.lib-filters'), head: !!document.querySelector('.lib-headrow'),
          sum: [...document.querySelectorAll('.lib-sum p')].map((e) => e.textContent), empty: (document.querySelector('.lib-empty') || {}).innerText || '',
          backup: !!document.querySelector('.lib-acts a[href="/api/v1/workspace/backup"]') })""")
        self.assertFalse(got["filters"])
        self.assertFalse(got["head"])
        self.assertTrue(all(not s.rstrip().endswith(",") for s in got["sum"]), got["sum"])  # no count hung on a comma
        self.assertEqual("No files yet\nAdd material", got["empty"].strip())
        self.assertFalse(got["backup"])  # nothing to back up yet: no key that would save an empty workspace
        self.assertTrue(p.evaluate("!!document.querySelector('.lib-acts input[type=file][accept=\".zip\"]')"))  # a restore is one way to start: its key stays

    def test_3b_an_empty_profile_says_its_counts_once_and_shows_no_empty_preview(self):
        # the head's line said "0 kept, 0 to confirm, 0 dropped" over four tabs of zeros that said it again; under each
        # field that carries highlights, "How it reads" stood over an empty preview drawn as a lone thin rule; the add form
        # opened on "Other", the last kind, with fields shaped for a job
        p = self.page
        self.view("profile", wait=1200)
        got = p.evaluate("""() => ({ sub: !!document.querySelector('#canvas .viewhead .sub'), tabs: document.querySelectorAll('#canvas .fact-tabs button').length,
          previews: [...document.querySelectorAll('#canvas .md-preview, #canvas .md-label')].filter((e) => e.getClientRects().length).length,
          empty: (document.querySelector('#canvas .factlist .empty') || {}).textContent })""")
        self.assertEqual({"sub": False, "tabs": 0, "previews": 0, "empty": "No facts here yet."}, got)
        try:
            p.fill("[data-key=d-headline]", "Builds ==payments==")  # words: how they read, under them
            p.wait_for_timeout(300)
            shown = p.evaluate("[...document.querySelectorAll('#canvas .md-preview, #canvas .md-label')].filter((e) => e.getClientRects().length).map((e) => e.textContent)")
            self.assertEqual(["How it reads", "Builds payments"], shown)
            p.fill("[data-key=d-headline]", "")  # emptied: gone again
            p.wait_for_timeout(300)
            self.assertEqual(0, p.evaluate("[...document.querySelectorAll('#canvas .md-preview, #canvas .md-label')].filter((e) => e.getClientRects().length).length"))
        finally:
            p.wait_for_timeout(900)  # the field's pause is saved: empty again
        p.click("[data-key=fact-add]")
        p.wait_for_selector("[data-key=f-add-kind]", timeout=5000)
        self.assertEqual("role", p.evaluate("document.querySelector('[data-key=f-add-kind]').value"))  # the first kind, a job held
        p.evaluate("UI.factAdd = false; forget('f-add-'); render()")

    def test_3c_the_library_s_rows_say_what_a_person_reads(self):
        # a sent copy's row printed its fingerprint ("English · sha256 ce274ff009d4"); the Trash's photo row said
        # "Resume photo" over "Resume photo"
        p = self.page
        got = p.evaluate("""() => ({ sent: rowWords({ group: 'sent', lang: 'en', date: '2026-11-07 10:00', note: { sha256: 'ce274ff009d4' } }),
          photo: [trashName({ kind: 'photo', note: { ext: 'jpg' } }), trashWhat({ kind: 'photo', note: { ext: 'jpg' } })] })""")
        self.assertEqual("English · Sent 2026-11-07", got["sent"])  # its language and the day it went
        self.assertNotEqual(got["photo"][0], got["photo"][1])  # the name once

    def test_4_a_phone_s_empty_make_starts_with_its_drop_zone(self):
        # four tiles of zeros came first and the drop zone started under the fold (y 715 of 844); the steps were
        # numbered in blue, rust and green; the version was 10 px on a phone
        p = self.page
        p.set_viewport_size({"width": 390, "height": 844})
        try:
            self.view("make", wait=1200)
            p.evaluate("window.scrollTo(0, 0)")
            got = p.evaluate("""() => ({ chain: !!document.querySelector('#canvas .pipe'), drop: Math.round(document.querySelector('#canvas .drop').getBoundingClientRect().top),
              steps: [...document.querySelectorAll('#canvas .colhead h2')].map((e) => getComputedStyle(e, '::before').color),
              ver: parseFloat(getComputedStyle(document.querySelector('.brand-ver')).fontSize), verShown: document.querySelector('.brand-ver').getBoundingClientRect().width > 0 })""")
            self.assertFalse(got["chain"])  # the zeros wait until one is not
            self.assertLess(got["drop"], 844 - 120)  # the first step in the first screen, with its keys
            self.assertEqual(3, len(got["steps"]))
            self.assertEqual(1, len(set(got["steps"])), got["steps"])  # one quiet colour for the three numbers
            self.assertTrue(got["verShown"])
            self.assertGreaterEqual(got["ver"], 11)
        finally:
            p.set_viewport_size({"width": 1440, "height": 900})

    def test_4b_a_first_try_that_cannot_run_is_said_in_words_and_nothing_is_refused(self):
        # "Make this job's documents" with no fact, a path with nothing readable and a link that does not open were each
        # sent, refused with a 400 and logged as a console error; an empty posting was a toast, a short one a note under
        # the box, a link that did not open a toast gone in 4 s: now the note under the box says each, and no request is refused
        p = self.page
        refused = []
        listen = lambda r: refused.append(f"{r.status} {r.url}") if r.status >= 400 else None
        p.on("response", listen)
        self.console.clear()
        try:
            p.evaluate("UI.adding = true; UI.jobsMode = 'list'; go('jobs')")
            p.wait_for_selector("[data-key=j-posting]", timeout=10000)
            note = "() => { const b = document.querySelector('[data-key=j-posting]'), n = b && b.closest('.field').querySelector('.fnote'); return n ? n.textContent : ''; }"
            shown = "() => document.getElementById('toast').classList.contains('show') ? document.getElementById('toast').innerText : ''"
            for typed, words in (("", "Paste the posting, or a link to it."), ("Too short.", "Too short for a posting: paste its whole text, or a link to it."),
                                 ("http://127.0.0.1:9/posting", "That link cannot be read. Paste the posting's text instead.")):   # a link to this PC is never read
                p.evaluate("document.getElementById('toast').classList.remove('show')")
                p.fill("[data-key=j-posting]", typed)
                p.click("form[aria-label] button[type=submit]")
                p.wait_for_function(f"({note})() !== ''", timeout=10000)
                self.assertEqual(words, p.evaluate(note), typed)  # said under the box
                self.assertEqual("", p.evaluate(shown), typed)  # and nowhere else
            p.fill("[data-key=j-posting]", (ROOT / "tests" / "app" / "fixtures" / "posting_ko.md").read_text(encoding="utf-8"))
            p.click("form[aria-label] button[type=submit]")
            p.wait_for_function("S.jobs.length === 1", timeout=20000)
            jid = p.evaluate("S.jobs[0].id")
            p.evaluate("(jid) => openApplication(jid, 'fit')", jid)
            p.wait_for_timeout(900)
            key = p.evaluate("""() => { const k = document.querySelector('[data-act=job-make]'), w = document.querySelector('[data-key=job-make-why]');
              return { disabled: k.disabled, why: w ? w.textContent : null }; }""")
            self.assertEqual({"disabled": True, "why": "No facts kept yet"}, key)  # it waits, its reason beside it: nothing to send
            p.evaluate("UI.pathOpen = true; go('make')")
            p.wait_for_selector("[data-key=mk-paths]", timeout=10000)
            p.fill("[data-key=mk-paths]", "/no/such/folder/for/offerowl")
            p.press("[data-key=mk-paths]", "Enter")
            path_note = "() => { const n = document.querySelector('.mk-pathfield .fnote'); return n ? n.textContent : ''; }"
            p.wait_for_function(f"({path_note})() !== ''", timeout=10000)
            self.assertEqual("Nothing readable was found at those paths.", p.evaluate(path_note))
            self.assertEqual([], refused)  # no request was refused
            self.assertEqual([], [c for c in self.console if "Failed to load resource" in c])  # so none logged a console error
        finally:
            p.remove_listener("response", listen)
            p.evaluate("UI.pathOpen = false; forget('mk-'); S.jobs.length && api('/api/v1/jobs/remove', { job: S.jobs[0].id })")   # the job leaves: the next checks count none
            p.wait_for_timeout(600)

    def test_5_a_band_goes_with_its_cause_and_a_phone_s_note_with_a_tap(self):
        # a build that ended on the missing name kept its band after the example filled the name in, and on a phone the
        # example's note (two lines under the bar) hid the page's title for 8 s and more, and a tap went through it
        p = self.page
        p.set_viewport_size({"width": 390, "height": 844})
        try:
            p.evaluate("api('/api/v1/jobs/build', { job: '-general', lang: 'en', theme: 'auto', maxPages: 2, cover: false })")   # as an older page or a program sent it
            p.wait_for_function("refresh().then(() => true) && task('build:-general').state === 'error'", timeout=20000)
            self.view("documents", "resume", 1200)
            band = "() => [...document.querySelectorAll('#canvas > .band:not(.docnotes)')].map((e) => e.innerText)"   # a failure's band; the notes' room has its own
            self.assertTrue(any("name" in b.lower() for b in p.evaluate(band)), p.evaluate(band))  # the cause holds: said
            self.view("make", wait=900)
            p.click("[data-act=example]")  # the example, by its key on Make
            p.wait_for_function("document.getElementById('canvas').dataset.ready === 'resume'", timeout=60000)
            note = p.evaluate("() => { const n = document.getElementById('toast'); return { shown: n.classList.contains('show'), band: n.classList.contains('barfoot') }; }")
            self.assertEqual({"shown": True, "band": True}, note)  # the example's note, in the band under the bar
            self.assertEqual([], p.evaluate("S.problems"))  # the name and the rest are filled now
            self.assertEqual([], p.evaluate(band))  # and the band of the build that ended on it is gone
            box = p.evaluate("(() => { const r = document.querySelector('#toast .toast-w').getBoundingClientRect(); return [r.left + 4, r.top + r.height / 2]; })()")
            p.mouse.click(box[0], box[1])  # a tap on its words
            p.mouse.move(380, 830)  # the pointer off it: a note under a mouse stays to be read (a phone has none)
            p.wait_for_timeout(400)
            self.assertFalse(p.evaluate("document.getElementById('toast').classList.contains('show')"))  # closed
            # a note with a key that is not Undo leaves once it is read; one with Undo stays for its key to be reached
            p.evaluate("toast('Saved: the posting is in.', { words: 'Open it', run() {} }, 'info')")
            t0 = time.time()
            p.wait_for_function("!document.getElementById('toast').classList.contains('show')", timeout=8000)
            self.assertLess(time.time() - t0, 6.8)
            p.evaluate("toast('Removed a file.', { words: t('Undo'), run() {} })")
            p.wait_for_timeout(6800)
            self.assertTrue(p.evaluate("document.getElementById('toast').classList.contains('show')"))
            p.evaluate("clearTimeout(toast.tm); document.getElementById('toast').classList.remove('show', 'keyed')")
        finally:
            p.set_viewport_size({"width": 1440, "height": 900})

    def test_6_the_example_says_so_until_it_is_removed(self):
        # the example became the workspace's identity with nothing saying so, "Try an example" was gone, and the only way
        # out was the Library. While its facts are all there is, Make and Profile say so in one line with the key that removes it
        p = self.page
        line = "() => [...document.querySelectorAll('#canvas .exline')].filter((e) => e.getBoundingClientRect().width).map((e) => e.innerText.replace(/\\s+/g, ' ').trim())"
        for v in ("make", "profile"):
            self.view(v, wait=1500)
            self.assertEqual(["These facts are the example's. Remove the example"], p.evaluate(line), v)
        self.assertEqual([], p.evaluate("[...document.querySelectorAll('#canvas button')].filter((b) => /Try an example/.test(b.textContent)).map((b) => b.textContent)"))
        p.click("#canvas [data-key=example-out]")
        p.wait_for_function("S.facts.counts.kept === 0", timeout=20000)
        self.assertIn("Removed the example.", p.evaluate("document.getElementById('toast').innerText"))
        self.view("make", wait=900)
        self.assertEqual([], p.evaluate(line))  # nothing of the example's left to say
        self.assertTrue(p.evaluate("!!document.querySelector('[data-act=example]')"))  # and it is offered again
        p.evaluate("undoOnly(S.undo_id)")  # the note's Undo: the example back, facts and all
        p.wait_for_function("S.facts.counts.kept > 0", timeout=20000)
        self.view("make", wait=1500)
        self.assertEqual(["These facts are the example's. Remove the example"], p.evaluate(line))

    def test_6b_make_says_states_never_how_to(self):
        # with the example's facts kept and no PDF, the documents' tile said "The PDFs show here." and the third column
        # "Your resume already reads in Documents ... Make the PDFs there once it reads right."
        p = self.page
        self.view("make", wait=1500)
        got = p.evaluate("""() => ({ tiles: [...document.querySelectorAll('#canvas .pipe-step')].map((e) => e.innerText),
          card: [...document.querySelectorAll('#canvas .flow-col:nth-child(3) .card')].map((e) => e.innerText).join(' '),
          bars: [...document.querySelectorAll('#canvas .pipe-step')].map((e) => !!e.querySelector('.vb-track')) })""")
        self.assertEqual(4, len(got["tiles"]))
        for words in ("show here", "Drop your files below", "cites its facts", "already reads in Documents", "Make the PDFs there"):
            self.assertNotIn(words, " ".join(got["tiles"]) + " " + got["card"])
        self.assertEqual([True] * 4, got["bars"])  # a count of none is its bar, empty

    def test_7_the_example_s_pages_count_only_what_they_have(self):
        # the cards come with their data (the facts' and the career's before any application); a Library with a file
        # has its filters and its table; Make's facts bar in its step's one hue; the figures' axis labels 11 px
        p = self.page
        self.view("insights", wait=2500)
        got = p.evaluate("""() => ({ kpis: [...document.querySelectorAll('.ins-kpi .ins-kpi-w')].map((e) => e.textContent), funnel: !!document.querySelector('.ins-funnel'),
          career: !!document.querySelector('.ins-career'), ax: [...new Set([...document.querySelectorAll('.ins-svg .ax')].map((e) => getComputedStyle(e).fontSize))] })""")
        self.assertEqual(["Facts kept", "Career length"], got["kpis"])  # no zero of applications there are none of
        self.assertFalse(got["funnel"])
        self.assertTrue(got["career"])
        self.assertEqual(["11px"], got["ax"])
        self.view("library", wait=1500)
        got = p.evaluate("() => ({ filters: !!document.querySelector('.lib-filters'), sum: [...document.querySelectorAll('.lib-sum p')].map((e) => e.textContent) })")
        self.assertTrue(got["filters"])
        self.assertEqual(1, len(got["sum"]))
        self.assertRegex(got["sum"][0], r"^1 file, \d+ KB$")
        self.view("make", wait=1500)
        colours = p.evaluate("[...document.querySelectorAll('.pipe-step[data-kind=facts] .vb-seg, .pipe-step[data-kind=facts] .vb-key')].map((e) => e.getAttribute('style') || '')")
        self.assertGreater(len(colours), 2)  # the bar and its legend are there
        kinds = [c for c in colours if "--blue-bar" in c or "--violet-bar" in c or "--green-bar" in c or "--rose-bar" in c or "--teal-bar" in c]
        self.assertEqual([], kinds, colours)  # none of the kinds' colours: a legend only where a list of facts wears them

    def test_8_a_korean_label_keeps_its_space(self):
        # the inspector's "내가 고침" read as one word: Pretendard's space was 3 px between two syllable blocks
        page = open_page(self.browser, self.base, "ko")
        try:
            page.evaluate("UI.doc = 'resume'; UI.tab = 'evidence'; UI.sel = null; go('documents')")
            page.wait_for_function("[...document.querySelectorAll('dl.kv dt')].some((e) => /고침/.test(e.textContent))", timeout=20000)
            got = page.evaluate("""() => { const dt = [...document.querySelectorAll('dl.kv dt')].find((e) => /고침/.test(e.textContent)), tn = dt.firstChild;
              const i = tn.textContent.indexOf(' '), r = document.createRange(); r.setStart(tn, i); r.setEnd(tn, i + 1);
              return [tn.textContent, r.getBoundingClientRect().width / parseFloat(getComputedStyle(dt).fontSize)]; }""")
            self.assertEqual("내가 고침", got[0])
            self.assertGreaterEqual(got[1], 0.4)  # a space a reader sees: 5 px and more at 13 px
        finally:
            page.context.close()

    def test_9_the_page_raised_nothing(self):
        self.assertEqual([], self.errors)


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
@unittest.skipIf(not shutil.which("node"), "Node.js is not installed")
class ExamplePdfs(unittest.TestCase):
    """The example person's first PDFs, typeset by this PC's browser (OFFEROWL_RENDERER=html), as a new person makes them: the
    general edition, three pages at most, the navy look."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-expdf-"))
        cls.srv = start_panel(cls.tmp, {"OFFEROWL_RENDERER": "html"})  # the PC's browser typesets: no container is started
        cls.base = cls.srv.stdout.readline().strip()
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch()
        except Exception as exc:  # noqa: BLE001  Playwright without its browser
            cls.pw.stop()
            cls.srv.terminate()
            cls.srv.wait(timeout=20)
            cls.srv.stdout.close()
            raise unittest.SkipTest(f"no Chromium for Playwright: {exc}")
        cls.errors = []
        try:
            cls.page = open_page(cls.browser, cls.base, "ko", errors=cls.errors)
            if cls.page.evaluate("S.engine"):  # this PC cannot typeset with its browser: nothing to measure
                raise unittest.SkipTest("the browser renderer is not ready here: " + str(cls.page.evaluate("S.engine")))
        except BaseException:
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.terminate()
        cls.srv.wait(timeout=20)
        cls.srv.stdout.close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def built(self, lang: str) -> dict:
        """The general edition's PDFs in a language once its build has ended: their record, notes and checks."""
        p = self.page
        p.wait_for_function("refresh().then(() => true) && task('build:-general').state !== 'running'", timeout=240000, polling=1000)
        self.assertEqual("done", p.evaluate("task('build:-general').state"), p.evaluate("task('build:-general')"))
        return p.evaluate("(lang) => S.general.builds[lang]", lang)

    def test_1_the_korean_example_s_first_pdfs_have_no_notes_and_the_page_never_moves(self):
        # the example's own first PDF came with "Worth a look before you send them:" and two lines that end on one word,
        # and the box pushed the page 125 px down when it came. Its words are fixed by its words (the same meaning in other
        # words), and the notes have a room above the page that is there from the view's first draw, one height in every
        # state (it came with the first build and moved the page from 257 to 337 px at 1440 px)
        p = self.page
        p.evaluate("go('make')")
        p.wait_for_timeout(600)
        p.click("[data-act=example]")
        p.wait_for_function("document.getElementById('canvas').dataset.ready === 'resume'", timeout=60000)
        top = "(() => { const e = document.querySelector('#docbody .pages'); return e ? Math.round(e.getBoundingClientRect().top + scrollY) : null })()"
        room = "(() => { const e = document.querySelector('[data-key=doc-notes]'); return e ? Math.round(e.getBoundingClientRect().height) : null })()"
        seen = {}  # per width: the page's tops and the room's heights while the PDFs are made and once they are
        for run, width in ((1, 1440), (2, 1440), (3, 360)):  # a wide window, then a narrow phone, where the head's keys wrap
            p.set_viewport_size({"width": width, "height": 900 if width > 600 else 740})
            p.wait_for_timeout(600)
            tops, rooms = seen.setdefault(width, (set(), set()))
            tops.add(p.evaluate(top))  # before any PDF too: the room is there from the view's first draw
            rooms.add(p.evaluate(room))
            p.click("#dochead .docacts button:has-text('PDF')")  # Make PDFs, by its words (the key had no name of its own before)
            p.wait_for_function("task('build:-general').state === 'running'", timeout=20000)
            while p.evaluate("task('build:-general').state") == "running":
                tops.add(p.evaluate(top))
                rooms.add(p.evaluate(room))
                tops.discard(None)  # a redraw's frame before its pages are laid out: no place yet, not a move
                p.wait_for_timeout(200)
            b = self.built("ko")
            p.wait_for_timeout(800)
            tops.add(p.evaluate(top))
            rooms.add(p.evaluate(room))
            self.assertEqual([], b["polish"], run)  # nothing worth a look
            self.assertEqual([], b["checks"], run)  # and nothing that keeps them home
        p.set_viewport_size({"width": 1440, "height": 900})
        for width, (tops, rooms) in seen.items():
            self.assertEqual(1, len(tops), (width, tops))  # the page stood still
            self.assertEqual(1, len(rooms), (width, rooms))  # the room kept its height, busy and done
        self.assertEqual("다듬을 곳 없음", p.evaluate("document.querySelector('[data-key=doc-notes]').innerText.trim()"))  # the room says so: "Nothing to polish"
        self.assertEqual([], self.errors)

    def test_2_the_english_example_s_first_pdfs_have_no_notes(self):
        # the English example's first PDFs had thirteen notes (four highlights broken over two lines, five paragraphs ending on one word, a paragraph
        # the check could not find, three slides with a one-word last line). A workspace of its own: a person using the panel in
        # English starts from the English example alone (beside the Korean example's PDFs the checks would compare two people)
        page = open_page(self.browser, self.other(), "en", errors=self.errors)
        try:
            page.evaluate("go('make')")
            page.wait_for_timeout(600)
            page.click("[data-act=example]")
            page.wait_for_function("document.getElementById('canvas').dataset.ready === 'resume'", timeout=60000)
            page.click("#dochead .docacts button:has-text('PDF')")   # Make PDFs, as a new person presses it
            page.wait_for_function("task('build:-general').state === 'running'", timeout=20000)
            page.wait_for_function("refresh().then(() => true) && task('build:-general').state !== 'running'", timeout=240000, polling=1000)
            self.assertEqual("done", page.evaluate("task('build:-general').state"), page.evaluate("task('build:-general')"))
            b = page.evaluate("S.general.builds.en")
            self.assertEqual([], b["polish"])
            self.assertEqual([], b["checks"])
            self.assertEqual([], self.errors)
        finally:
            page.context.close()

    def other(self) -> str:
        """A second panel on an empty folder of its own, stopped with the class."""
        tmp = self.tmp / "en"
        tmp.mkdir()
        srv = start_panel(tmp, {"OFFEROWL_RENDERER": "html"})
        self.addCleanup(lambda: (srv.terminate(), srv.wait(timeout=20), srv.stdout.close()))
        return srv.stdout.readline().strip()


if __name__ == "__main__":
    unittest.main()
