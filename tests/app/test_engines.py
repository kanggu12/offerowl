#!/usr/bin/env python3
"""The panel's keys as Chrome and Safari send them, on a Mac: an Enter or Escape that belongs to a Korean syllable still being
put together, shortcuts on a Korean layout and with Option held, and the names the keys are shown by. And what each engine
would draw its own way.

A browser driven by a script has no input method, so the events one makes are sent in each browser's own order. Every check
runs in Chromium and in WebKit (Safari's engine); an engine that is not installed or cannot start here is skipped. On the
fictional example only.

    python3 -m unittest tests/app/test_engines.py -v
"""
import json  # the settings file
import os  # environment
import pathlib  # paths
import shutil  # the temporary folder
import subprocess  # the panel's server
import sys  # the interpreter
import tempfile  # a data folder of its own
import time  # how long a check waits
import threading  # the kit's own server, beside the test
import unittest  # the runner
import urllib.request  # the panel's own route that records the first run as done

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
EXAMPLE = ROOT / "examples" / "interview" / "jobs" / "gamma-platform"  # the fictional interview kit
POSTING = ROOT / "tests" / "app" / "fixtures" / "posting_ko.md"  # a fictional posting

sys.path.insert(0, str(ROOT / "src"))  # the kit's own server
from interview import cue, server as kit_server  # noqa: E402
from interview.job import Job  # noqa: E402

try:  # the browser driver, when it is installed
    from playwright.sync_api import sync_playwright
except ImportError:  # no Playwright here
    sync_playwright = None

# what each browser sends when Enter or Escape is pressed with a syllable still open. Chrome gives the key to the input method
# inside the composition, ends it, then sends the key again as the page's own. Safari ends the composition first, then sends
# the key with the code of a key its input method used, no longer composing
HELPERS = """
  Object.defineProperty(navigator, 'platform', { get: () => 'MacIntel' });      // an Apple keyboard, as Safari says it
  if (navigator.userAgentData) Object.defineProperty(navigator, 'userAgentData', { get: () => ({ platform: 'macOS' }) });   // and Chrome
  window.keyTo = (el, key, how) => {                                             // one key press; how: what the input method made of it. True when the page took it
    const e = new KeyboardEvent('keydown', Object.assign({ key, bubbles: true, cancelable: true }, how));
    if (how && how.keyCode) Object.defineProperty(e, 'keyCode', { get: () => how.keyCode });
    el.dispatchEvent(e); return e.defaultPrevented;
  };
  window.syllable = (el, order, key) => {                                        // a syllable, then the key that ends it; true when the page acted on the input method's key
    el.focus();
    el.dispatchEvent(new CompositionEvent('compositionstart', { data: '', bubbles: true }));
    el.dispatchEvent(new CompositionEvent('compositionupdate', { data: '\\uD55C', bubbles: true }));
    const end = () => el.dispatchEvent(new CompositionEvent('compositionend', { data: '\\uD55C', bubbles: true }));
    if (order === 'safari') { end(); return keyTo(el, key, { keyCode: 229 }); }
    const took = keyTo(el, key, { keyCode: 229, isComposing: true }); end(); return took;
  };
"""
ORDERS = ("safari", "chrome")  # both are checked in both engines: the page must be right whichever sends which


def until(p, js, seconds=60):
    """Waits until the page answers yes. Playwright's own wait evaluates its words inside the page, which the panel's policy refuses in WebKit."""
    end = time.monotonic() + seconds
    while not p.evaluate(js):
        if time.monotonic() > end:
            raise AssertionError(f"still not so after {seconds} s: {js}")
        p.wait_for_timeout(50)


class Keys:
    """The checks, run by one class per engine below."""
    ENGINE = ""  # the engine's name in Playwright

    @classmethod
    def setUpClass(cls):
        if sync_playwright is None:
            raise unittest.SkipTest("Playwright is not installed")
        cls.pw = sync_playwright().start()
        try:
            cls.browser = getattr(cls.pw, cls.ENGINE).launch()  # headless
        except Exception as exc:  # noqa: BLE001  the engine is not installed, or the system lacks a library of its own
            cls.pw.stop()
            raise unittest.SkipTest(f"no {cls.ENGINE} for Playwright: {str(exc).splitlines()[0]}")
        cls.errors = []
        cls.srv = None
        cls.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-engines-"))  # data, home, desktop
        try:  # a class whose start fails gets no tearDownClass: what it began is ended here
            (cls.tmp / "home").mkdir()
            data = cls.tmp / "data"
            data.mkdir()
            (data / "settings.json").write_text(json.dumps({"backend": "none"}), encoding="utf-8")  # no agent
            env = {**os.environ, "HOME": str(cls.tmp / "home"), "OFFEROWL_DESKTOP": str(cls.tmp / "Desktop"),
                   "OFFEROWL_LLM_LOG": str(cls.tmp / "calls.jsonl"), "PYTHONDONTWRITEBYTECODE": "1"}  # nothing of this PC's
            for k in ("OFFEROWL_PANEL_AGENT", "OFFEROWL_PANEL_BACKEND", "OFFEROWL_LLM"):
                env.pop(k, None)
            cls.srv = subprocess.Popen([sys.executable, str(ROOT / "apps" / "panel" / "server.py"), "--port", "0", "--data", str(data)],
                                       env=env, stdout=subprocess.PIPE, text=True, encoding="utf-8")  # its first line is the address
            cls.base = cls.srv.stdout.readline().strip()
            at = cls.base.rstrip("/")
            urllib.request.urlopen(urllib.request.Request(at + "/api/v1/onboarding", data=b'{"done": true}', method="POST",
                                                          headers={"Content-Type": "application/json", "Origin": at}), timeout=30).close()  # the setup guide is not the subject: the first run marked done
            ctx = cls.browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR")
            ctx.add_init_script(HELPERS)
            p = cls.page = ctx.new_page()
            p.on("pageerror", lambda e: cls.errors.append(str(e)))
            p.goto(cls.base + "?lang=en")
            until(p, "document.querySelector('[data-act=example]')")
            p.evaluate("document.querySelector('[data-act=example]').click()")  # the fictional person's resume
            until(p, "document.getElementById('canvas').dataset.ready === 'resume'")
            p.evaluate("go('jobs')")
            p.wait_for_selector("[data-key=j-posting]")
            p.fill("[data-key=j-posting]", POSTING.read_text(encoding="utf-8"))  # and one application, for the interview's parts
            p.evaluate("document.querySelector('[data-key=j-posting]').closest('form').requestSubmit()")
            until(p, "S.jobs.length === 1 && fitOf(S.job) !== null")
        except BaseException:
            sys.stderr.write(f"the page did not start: errors {cls.errors[:5]}\n")  # what the page raised, for the reader of the log
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        if cls.srv is not None:
            cls.srv.terminate()
            cls.srv.wait(timeout=20)
            cls.srv.stdout.close()  # the pipe its address came through goes with it
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def view(self, name, more=""):
        """One view drawn, with nothing else open."""
        self.page.evaluate(f"UI.sel = null; UI.askOpen = false; UI.factAdd = false; UI.factEdit = null; UI.nextEdit = null; {more}; go('{name}'); render()")
        self.page.wait_for_timeout(400)

    def kit(self):
        """The scripts' search in view, with the fictional example's scripts in it (made once for the class)."""
        p = self.page
        if not p.evaluate("!!(boardOf(S.job) && boardOf(S.job).ready)"):
            p.evaluate("act('/api/v1/interview/kit', { job: S.job, lang: 'ko' })")  # the question map and the kit's files, no model
            until(p, "boardOf(S.job) && boardOf(S.job).ready")
            scripts = (EXAMPLE / "interview" / "qa.md").read_text(encoding="utf-8")  # the fictional example's scripts
            self.assertEqual(200, p.evaluate("""async (text) => (await fetch('/api/v1/interview/scenes?job=' + encodeURIComponent(S.job), { method: 'POST', body: new Blob([text]),
                headers: { 'Content-Type': 'application/octet-stream', 'X-File-Name': 'qa.md' } })).status""", scripts))
        self.view("interview", "UI.ivPart = 'search'")
        p.wait_for_selector("#canvas .kit .kit-q", timeout=120000)

    # ------------------------------------------------------------ a syllable being put together
    def test_1a_the_ask_box_is_not_sent_by_the_enter_that_ends_a_syllable(self):
        p = self.page
        for order in ORDERS:
            with self.subTest(order):
                self.view("make")
                p.evaluate("window.__sent = []; window.askSend = (b) => window.__sent.push(b.value); askToggle(true)")
                p.wait_for_selector("#askbox")
                p.wait_for_timeout(100)
                p.evaluate("$('askbox').value = '\\uBA74\\uC811 \\uD55C'")
                self.assertFalse(p.evaluate("(o) => syllable($('askbox'), o, 'Enter')", order))
                self.assertEqual([], p.evaluate("window.__sent"))  # the syllable's Enter sends nothing
                self.assertTrue(p.evaluate("keyTo($('askbox'), 'Enter', { keyCode: 13 })"))
                self.assertEqual(1, p.evaluate("window.__sent.length"))  # the next one sends, once
                self.assertFalse(p.evaluate("(o) => syllable($('askbox'), o, 'Escape')", order))
                self.assertTrue(p.evaluate("UI.askOpen"))  # and a syllable's Escape keeps the sheet with the words in it
                p.evaluate("askToggle(false)")

    def test_1b_the_make_box_is_not_sent_by_the_enter_that_ends_a_syllable(self):
        p = self.page
        for order in ORDERS:
            with self.subTest(order):
                got = p.evaluate("""(order) => { const sent = []; const box = field('t-box', 'words', () => sent.push(1)).querySelector('textarea');
                    document.body.append(box); box.value = '\\uACBD\\uB825 \\uD55C';
                    const took = syllable(box, order, 'Enter'); const during = sent.length; keyTo(box, 'Enter', { keyCode: 13 });
                    box.remove(); return [took, during, sent.length]; }""", order)
                self.assertEqual([False, 0, 1], got)

    def test_1c_a_sentence_typed_over_stays_open_through_a_syllable(self):
        p = self.page
        for order in ORDERS:
            for key in ("Enter", "Escape"):
                with self.subTest(f"{order} {key}"):
                    self.view("documents", "UI.doc = 'resume'")
                    p.wait_for_selector(".sheet .s[data-sid]")
                    p.evaluate("editInPlace(document.querySelectorAll('.sheet .s[data-sid]')[2].dataset.sid)")
                    until(p, "UI.inplace")
                    self.assertFalse(p.evaluate("([o, k]) => syllable(document.querySelector('.s[contenteditable]'), o, k)", [order, key]))
                    self.assertTrue(p.evaluate("!!UI.inplace && !!document.querySelector('.s[contenteditable]')"))  # still being typed
                    p.evaluate("keyTo(document.querySelector('.s[contenteditable]'), 'Escape', { keyCode: 27 })")  # put back, for the next
                    until(p, "!UI.inplace")

    def test_1d_a_fact_s_form_keeps_its_words_through_a_syllable_s_escape(self):
        p = self.page
        for order in ORDERS:
            with self.subTest(order):
                self.view("profile", "UI.factAdd = true")
                p.wait_for_selector("form.add-fact input[name=title]")
                p.evaluate("(o) => syllable(document.querySelector('form.add-fact input[name=title]'), o, 'Escape')", order)
                self.assertTrue(p.evaluate("UI.factAdd"))  # the new fact's form
                until(p, "factCache.rows && factCache.rows.length")  # the facts read for this view
                self.view("profile", "UI.factEdit = factCache.rows[0].cid")
                p.wait_for_selector("[data-key='f-title']")
                p.evaluate("(o) => syllable(document.querySelector(\"[data-key='f-title']\"), o, 'Escape')", order)
                self.assertTrue(p.evaluate("!!UI.factEdit"))  # and a fact's own: Escape there throws its words away
        self.view("profile")

    def test_1e_the_kit_s_question_box_leaves_a_syllable_s_keys_alone(self):
        p = self.page
        self.kit()
        p.fill("#canvas .kit .kit-q", "argo")
        p.wait_for_timeout(500)
        for order in ORDERS:
            for key in ("Enter", "Escape", "ArrowDown"):
                with self.subTest(f"{order} {key}"):
                    self.assertFalse(p.evaluate("([o, k]) => syllable(document.querySelector('#canvas .kit-q'), o, k)", [order, key]))
        self.assertTrue(p.evaluate("keyTo(document.querySelector('#canvas .kit-q'), 'Enter', { keyCode: 13 })"))  # its own Enter still searches now

    def test_1f_the_kit_s_own_page_leaves_a_syllable_s_keys_alone(self):
        p = self.page.context.new_page()  # the page the kit's own server gives (src/interview/page.html): its keys are its own code
        srv, _ = kit_server.make_server(Job(EXAMPLE), port=0, cache_dir=str(self.tmp / "vectors"))  # the fictional example, keyword search only
        threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True).start()
        try:
            p.goto(f"http://127.0.0.1:{srv.server_address[1]}/")
            p.wait_for_selector("#cards > *", timeout=30000)
            p.fill("#q", "argo")
            p.wait_for_timeout(500)
            for order in ORDERS:
                for key in ("Enter", "Escape", "ArrowDown"):
                    with self.subTest(f"{order} {key}"):
                        self.assertFalse(p.evaluate("([o, k]) => syllable(document.getElementById('q'), o, k)", [order, key]))
            self.assertTrue(p.evaluate("keyTo(document.getElementById('q'), 'Enter', { keyCode: 13 })"))  # its own Enter still searches now
            self.assertEqual(["\u23251", "\u23252", "\u23253"], p.evaluate("[...document.querySelectorAll('.seg button[data-lang]')].map((b) => b.title)"))  # its keys as a Mac names them
            p.evaluate("document.activeElement.blur()")
            p.evaluate("keyTo(document.body, '\\u314F', { code: 'KeyK', metaKey: true })")  # Command+K with a Korean layout on
            self.assertEqual("q", p.evaluate("document.activeElement.id"))
        finally:
            p.close()
            srv.shutdown()
            srv.server_close()

    def test_1g_a_redraw_waits_for_the_syllable_in_the_ask_box(self):
        # an answer that lands while the next request is being typed draws the sheet again: the box kept its words but lost
        # the keyboard, and a syllable half made was cut
        p = self.page
        self.view("make")
        p.evaluate("askToggle(true)")
        p.wait_for_selector("#askbox")
        p.wait_for_timeout(100)
        p.evaluate("""() => { const b = $('askbox'); b.focus(); b.value = 'ab\\uD55C'; b.dispatchEvent(new Event('input', { bubbles: true })); b.setSelectionRange(2, 2);
            b.__mark = 1; b.dispatchEvent(new CompositionEvent('compositionstart', { data: '', bubbles: true })); $('askbar')._key = null; render(); }""")
        self.assertEqual(1, p.evaluate("$('askbox').__mark || 0"))  # the same box through the redraw
        p.evaluate("$('askbox').dispatchEvent(new CompositionEvent('compositionend', { data: '', bubbles: true }))")
        until(p, "!$('askbox').__mark")  # drawn once it ended
        self.assertEqual(["askbox", 2, "ab한"], p.evaluate("[document.activeElement.id, $('askbox').selectionStart, $('askbox').value]"))  # the keyboard, the caret and the words
        p.evaluate("askToggle(false)")

    def test_1j_a_syllable_safari_does_not_announce_is_not_split_by_a_redraw(self):
        # macOS's own Korean input method in Safari 27.2, as a real Mac sent it: keydown with the code 229, not composing, and
        # no composition event at all. A box drawn anew between two letters made 하ㄴ of 한
        if self.ENGINE != "webkit":
            self.skipTest("Safari alone leaves the composition unsaid")
        p = self.page
        self.view("profile", "UI.factAdd = true;")
        mark = "$('canvas').querySelector('form.add-fact textarea, form.add-fact input')"
        redraw = "$('canvas')._key = null; render();"
        same = f"!!{mark}.__mark"
        for ends in ("keyTo(b, 'a', { keyCode: 65 })", "keyTo(b, 'Enter', { keyCode: 13, metaKey: true })", "document.body.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))", "b.blur()"):
            with self.subTest(ends=ends):
                p.evaluate(f"(() => {{ const b = {mark}; b.focus(); b.__mark = 1; keyTo(b, '\u314e', {{ keyCode: 229 }}); {redraw} }})()")
                self.assertTrue(p.evaluate(same))  # held: the same box
                p.evaluate(f"(() => {{ const b = {mark}; {ends}; }})()")
                until(p, f"!({same})", 10)  # what waited is drawn
        self.view("profile", "UI.factAdd = false;")

    def test_1h_a_box_taken_away_mid_syllable_holds_no_later_redraw(self):
        p = self.page
        self.view("profile", "UI.factAdd = true")
        p.wait_for_selector("form.add-fact input[name=title]")
        p.evaluate("""() => { const b = document.querySelector('form.add-fact input[name=title]'); b.focus();
            b.dispatchEvent(new CompositionEvent('compositionstart', { data: '', bubbles: true })); b.remove();
            const keep = $('canvas').querySelector('button, input'); keep.focus(); UI.factAdd = false; $('canvas')._key = null; render(); }""")  # its compositionend is never heard
        self.assertEqual(0, p.evaluate("document.querySelectorAll('form.add-fact').length"))  # the view is drawn all the same

    def test_1i_the_board_s_next_step_stays_open_through_a_syllable(self):
        p = self.page
        self.view("jobs", "UI.jobsMode = 'board'")
        box = "document.querySelector('[data-key=\"b-' + S.jobs[0].id + '-next\"]')"
        for order in ORDERS:
            for key in ("Enter", "Escape"):
                with self.subTest(f"{order} {key}"):
                    p.evaluate("editNext(S.jobs[0].id)")
                    until(p, f"!!{box}")
                    p.evaluate(f"([o, k]) => syllable({box}, o, k)", [order, key])
                    p.wait_for_timeout(50)
                    self.assertTrue(p.evaluate(f"!!{box} && document.activeElement === {box}"))  # the words go on
        p.evaluate(f"keyTo({box}, 'Enter', {{ keyCode: 13 }})")
        until(p, "!UI.nextEdit")  # its own Enter ends it
        self.view("jobs", "UI.jobsMode = 'list'")

    # ------------------------------------------------------------ shortcuts on a Mac
    def test_2a_option_and_a_digit_go_to_the_view(self):
        p = self.page
        for code, typed in (("Digit2", "™"), ("Digit1", "¡"), ("Digit3", "3")):  # Option+2 types a trade mark on a Mac, Alt+3 a 3 elsewhere
            with self.subTest(code):
                p.evaluate("document.activeElement.blur()")
                p.evaluate("([k, c]) => keyTo(document.body, k, { code: c, altKey: true })", [typed, code])
                self.assertEqual(p.evaluate("(n) => VIEWS[n - 1][0]", int(code[-1])), p.evaluate("UI.view"))
        p.evaluate("keyTo(document.body, '\u00b2', { code: 'Digit2', altKey: true, ctrlKey: true })")  # AltGr+2 of a German keyboard on Windows: a character, no shortcut
        self.assertEqual("jobs", p.evaluate("UI.view"))

    def test_2b_command_k_and_z_work_on_a_korean_layout(self):
        p = self.page
        self.view("make")
        p.evaluate("keyTo(document.body, '\\u314F', { code: 'KeyK', metaKey: true })")
        self.assertTrue(p.evaluate("UI.askOpen"))
        p.evaluate("askToggle(false)")
        p.evaluate("document.activeElement.blur(); window.__undone = 0; window.__undo = window.undo; window.undo = () => { window.__undone++; }; 0")  # the 0: a script that ends in a function has it called
        p.evaluate("keyTo(document.body, '\\u314B', { code: 'KeyZ', metaKey: true })")
        self.assertEqual(1, p.evaluate("window.__undone"))
        p.evaluate("window.undo = window.__undo; 0")

    def test_2c_the_keys_are_shown_by_a_mac_s_names(self):
        p = self.page
        self.assertEqual(["⌘K", "⌥1"], p.evaluate("[keyName('Ctrl', 'K'), keyName('Alt', '1')]"))
        self.kit()
        said = p.evaluate("[...document.querySelectorAll('[title], [aria-label]')].map((e) => `${e.title} ${e.getAttribute('aria-label') || ''}`).filter((w) => /Ctrl|Alt\\+/.test(w))")
        self.assertEqual([], said)  # no other keyboard's name on the view

    def test_2d_typing_goes_to_the_question_after_a_click_on_the_scripts(self):
        # a click on a script's words (and in Safari on any key, which takes no focus there) left the keyboard on the page
        # around the view, and what was typed next went nowhere
        p = self.page
        self.kit()
        p.fill("#canvas .kit-q", "argo")
        until(p, "document.querySelectorAll('#canvas .kit .kit-card p').length > 0")
        p.wait_for_timeout(700)  # the answers drawn, and the page where it stops
        at = p.locator("#canvas .kit-card p").first.bounding_box()
        p.mouse.click(at["x"] + 4, at["y"] + 6)
        self.assertNotIn("kit-q", p.evaluate("document.activeElement.className"))
        p.keyboard.press("k")
        self.assertIn("kit-q", p.evaluate("document.activeElement.className"))
        self.assertEqual("k", p.input_value("#canvas .kit-q"))  # a new question in the old one's place

    def test_2e_tab_goes_through_every_key_of_a_sheet_on_a_mac(self):
        # Safari gives Tab to the text boxes alone unless its setting says otherwise: from a sheet's key the next stop was a
        # box on the page behind it. A key sent by a script moves nothing by itself, so what moves here is the panel's doing
        p = self.page
        sheets = (("make", "UI.menu = true; render()", "#menu"),
                  ("make", "S.agent = { ...S.agent, backend: 'claude-code', state: 'ready' }; S.agent_calls = { calls: 3 }; UI.agentPop = true; render()", ".barpop .pop"),
                  ("make", "askToggle(true)", "#askpanel"), ("make", "openSetup(3, true)", "#setup .setup"))
        for view, opens, sheet in sheets:
            with self.subTest(sheet):
                self.view(view)
                p.evaluate(opens + "; 0")
                p.wait_for_selector(sheet)
                p.wait_for_timeout(100)
                seen, n = set(), p.evaluate("(s) => sheetKeys(document.querySelector(s)).length", sheet)
                self.assertGreater(n, 1)
                p.evaluate("document.activeElement.blur()")  # as a click on a key leaves it in Safari
                for i in range(n + 1):  # every key once, then the first again
                    p.evaluate("keyTo(document.activeElement, 'Tab', { keyCode: 9 })")
                    at = p.evaluate("(s) => sheetKeys(document.querySelector(s)).indexOf(document.activeElement)", sheet)
                    self.assertEqual(i % n, at)
                    seen.add(at)
                self.assertEqual(n, len(seen))
                p.evaluate("keyTo(document.activeElement, 'Tab', { keyCode: 9, shiftKey: true })")
                self.assertEqual(n - 1, p.evaluate("(s) => sheetKeys(document.querySelector(s)).indexOf(document.activeElement)", sheet))  # and back round
                if sheet == ".barpop .pop":  # the figures folded under Details: their line is a key, what it folds away is none
                    self.assertTrue(p.evaluate("(s) => sheetKeys(document.querySelector(s)).some((k) => k.tagName === 'SUMMARY')", sheet))
                p.evaluate("UI.menu = false; UI.agentPop = false; UI.setup = null; UI.askOpen = false; lockPage(); render(); 0")

    def test_2f_the_keyboard_stays_in_the_settings_when_the_bar_is_drawn_again(self):
        # the sheet's first key is a sign with no words, and an answer that came a moment after the sheet opened drew the bar
        # again without it in hand: the keyboard fell to the page
        p = self.page
        self.view("make")
        p.click("#more")
        until(p, "document.getElementById('menu') && document.getElementById('menu').contains(document.activeElement)")
        p.evaluate("$('top')._key = null; render(); 0")  # drawn again, as for an answer
        self.assertTrue(p.evaluate("document.getElementById('menu').contains(document.activeElement)"))
        p.keyboard.press("Escape")

    # ------------------------------------------------------------ what each engine draws its own way
    def test_3a_a_search_s_cross_stands_in_the_middle_of_its_box(self):
        # Safari hung it from the top of the box: a press where the eye expects it, level with the words, cleared nothing
        p = self.page
        self.kit()
        for view, more, key in (("interview", "UI.ivPart = 'search'", f"kit-q-{p.evaluate('S.job')}"), ("library", "", "lib-q"), ("profile", "", "fq")):
            with self.subTest(view):
                self.view(view, more)
                box = f"[data-key='{key}']"
                p.wait_for_selector(box, timeout=60000)
                p.fill(box, "a")
                p.wait_for_timeout(700)  # the search answered, and the page where it stops
                at = p.locator(box).bounding_box()
                p.mouse.click(at["x"] + at["width"] - 8 - p.evaluate("(b) => parseFloat(getComputedStyle(document.querySelector(b)).paddingRight)", box), at["y"] + at["height"] / 2 + 3)
                self.assertEqual("", p.input_value(box))

    def test_3b_the_cue_cards_columns_begin_on_one_line(self):
        p = self.page.context.new_page()
        try:
            p.set_content(cue.page(Job(EXAMPLE)))  # the page the cards are printed from
            p.wait_for_timeout(200)
            tops = p.evaluate("""() => { const at = {}; for (const c of document.querySelectorAll('.cue')) { const b = c.getBoundingClientRect(); at[Math.round(b.left)] = Math.min(at[Math.round(b.left)] ?? 1e9, Math.round(b.top)); }
                return Object.values(at); }""")
            self.assertEqual(2, len(tops))
            self.assertEqual(tops[0], tops[1])
        finally:
            p.close()

    def test_3c_a_list_s_longest_words_never_widen_the_page(self):
        # the browser's own list waits unseen behind each of the panel's; in Safari its words reached out of it when they
        # changed with the language, and a phone's page slid sideways by as much
        p = self.page
        self.view("make")
        p.set_viewport_size({"width": 390, "height": 844})
        try:
            wide = p.evaluate("""async () => {
                const drawn = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
                const list = h("select", { class: "input" }, h("option", { value: "a", text: "a" })), at = h("div", { style: "padding-left:120px" }, list);
                $("canvas").prepend(at); window.comboDress(at); await drawn();
                list.options[0].textContent = "Haneul Lee, a new graduate in marketing: two internships and a capstone"; await drawn();   // its words in the other language
                const w = document.documentElement.scrollWidth; at.remove(); return w; }""")
            self.assertEqual(390, wide)
        finally:
            p.set_viewport_size({"width": 1440, "height": 900})

    def test_3d_a_fold_carries_the_panel_s_own_mark(self):
        # each browser draws a triangle of its own size before a line that folds: the panel draws one mark for all of them
        self.view("make")
        marks = self.page.evaluate("""() => ["ag-more", "pr-ko"].map((kind) => {
            const box = h("details", { class: kind }, h("summary", { text: "Details" }), h("p", { text: "what it holds" })); $("canvas").append(box);
            const line = box.querySelector("summary"), own = getComputedStyle(line, "::before"), got = [getComputedStyle(line).listStyleType, own.content !== "none", own.width];
            box.remove(); return got; })""")
        self.assertEqual([["none", True, "5px"]] * 2, marks)

    def test_3e_the_scripts_contents_begin_level_in_every_column(self):
        # Safari carried the room under a section into the next column, whose first section then stood 12 px lower
        p = self.page
        self.kit()
        p.evaluate("UI.kit.view.search(''); 0")                                       # the contents, not the answers to an earlier question
        for wide in (2560, 1440):                                                       # three columns, then two
            p.set_viewport_size({"width": wide, "height": 900})
            p.wait_for_timeout(400)
            tops = p.evaluate("""() => { const first = {};
                for (const b of document.querySelectorAll("#canvas .kit-tg")) for (const r of b.getClientRects()) { const x = Math.round(r.left); first[x] = Math.min(first[x] ?? 1e9, Math.round(r.top)); }
                return Object.values(first); }""")
            self.assertGreater(len(tops), 1, wide)
            self.assertEqual(1, len(set(tops)), (wide, tops))
        p.set_viewport_size({"width": 1440, "height": 900})

    def test_3f_a_request_s_box_grows_with_its_words_in_an_older_safari(self):
        # Safari before 26.2 does not know field-sizing, so five lines were typed into a box that showed two and a half;
        # the property is taken away here to stand in for it
        p = self.page.context.new_page()
        try:
            p.add_init_script("""const knows = CSS.supports.bind(CSS); CSS.supports = (a, b) => !/field-sizing/.test(a) && (b === undefined ? knows(a) : knows(a, b));
                addEventListener("DOMContentLoaded", () => { const s = document.createElement("style"); s.textContent = "textarea { field-sizing: fixed !important; }"; document.head.append(s); });""")
            p.goto(self.page.url)
            until(p, "typeof S !== 'undefined' && !!S && !!document.querySelector('#askbar .ask-fab')")
            p.evaluate("askToggle(true); 0")
            until(p, "document.activeElement.id === 'askbox'")
            one = p.evaluate("$('askbox').offsetHeight")
            self.page.evaluate("askToggle(true); $('askbox').value = ''; 0")  # the same box where the browser sees to it
            self.assertEqual(self.page.evaluate("$('askbox').offsetHeight"), one)
            self.page.evaluate("askToggle(false); 0")
            p.keyboard.type("one")
            self.assertEqual(one, p.evaluate("$('askbox').offsetHeight"))  # one line: as it began
            for word in ("two", "three", "four", "five"):
                p.keyboard.press("Shift+Enter")
                p.keyboard.type(word)
            high, words = p.evaluate("[$('askbox').clientHeight, $('askbox').scrollHeight]")
            self.assertGreaterEqual(high, words)  # every line in view
            p.evaluate("drawAsk(); 0")  # an answer came: drawn again with the words kept
            self.assertEqual([high, words], p.evaluate("[$('askbox').clientHeight, $('askbox').scrollHeight]"))
            p.fill("#askbox", "")
            self.assertEqual(one, p.evaluate("$('askbox').offsetHeight"))  # and small again
        finally:
            p.close()

    def test_9_no_page_errors(self):
        self.assertEqual([], self.errors)


class ChromiumKeys(Keys, unittest.TestCase):
    ENGINE = "chromium"


class WebkitKeys(Keys, unittest.TestCase):
    ENGINE = "webkit"


if __name__ == "__main__":
    unittest.main()
