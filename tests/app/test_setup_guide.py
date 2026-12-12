#!/usr/bin/env python3
"""The setup guide on a new workspace, in a headless browser: it opens by itself while the workspace's first run is not done,
whatever a browser remembers of an earlier workspace; closing it records the first run as done for every browser, a
reload in the middle comes back to its step, and with storage refused the server decides; the theme and the language
picked in it are the person's settings; a tick means the step needs nothing more; step 1 says the agent's state
in one word, with no one company's agent standing for every agent, and with none found offers each agent's own install page
side by side, as the ask sheet names none alone; Tab stays in it
. The agent is off; an agent's other states are stood in by rewriting the state the page reads, so no CLI is asked and
nothing is signed in. Skipped where Playwright's Chromium is missing.

    python3 -m unittest tests/app/test_setup_guide.py -v
"""
import json  # the settings file and the API's bodies
import os  # environment
import pathlib  # paths
import shutil  # the temporary folder
import subprocess  # the panel's server
import sys  # the interpreter
import tempfile  # a data folder of its own
import time  # waiting for the server's record
import unittest  # the runner
import urllib.request  # the panel's API, as the page calls it

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository

try:  # the browser driver, when it is installed
    from playwright.sync_api import sync_playwright
except ImportError:  # no Playwright here
    sync_playwright = None

# a browser that saw an earlier workspace: its guide closed there, and Insights the last view it showed
OLD_BROWSER = "try { localStorage.setItem('offerowl-setup-seen', '1'); localStorage.setItem('offerowl-view', 'insights'); } catch (_) {}"
# a browser that refuses storage: every access throws, as a locked-down profile does
NO_STORAGE = """(() => { const no = { get() { throw new DOMException('denied', 'SecurityError'); } };
  Object.defineProperty(window, 'localStorage', no); Object.defineProperty(window, 'sessionStorage', no); })()"""
OPEN = "UI.setup != null && !!document.querySelector('#setup:not([hidden]) .setup')"  # the guide is up
IN_GUIDE = "!!(document.activeElement && document.activeElement.closest('#setup .setup'))"  # the keyboard is inside it
NAMES = ("Claude Code", "Codex")  # agents' names, which no state of no agent may use for all of them


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class SetupGuide(unittest.TestCase):
    """One panel on an empty workspace for the class; each test sets the first run back to not done through the panel's own
    route (the tour asked for again) and opens new browsers on it."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-guide-"))  # data, home, desktop
        (cls.tmp / "home").mkdir()
        data = cls.tmp / "data"
        data.mkdir()
        (data / "settings.json").write_text(json.dumps({"backend": "none"}), encoding="utf-8")  # no agent
        env = {**os.environ, "HOME": str(cls.tmp / "home"), "OFFEROWL_DESKTOP": str(cls.tmp / "Desktop"),
               "OFFEROWL_LLM_LOG": str(cls.tmp / "calls.jsonl"), "OFFEROWL_RENDERER": "html",  # the PDFs by the browser: no container asked about
               "PYTHONDONTWRITEBYTECODE": "1"}  # nothing of this PC's
        for k in ("OFFEROWL_PANEL_AGENT", "OFFEROWL_PANEL_BACKEND", "OFFEROWL_LLM"):
            env.pop(k, None)
        cls.srv = subprocess.Popen([sys.executable, str(ROOT / "apps" / "panel" / "server.py"), "--port", "0", "--data", str(data)],
                                   env=env, stdout=subprocess.PIPE, text=True, encoding="utf-8")  # its first line is the address
        cls.base = cls.srv.stdout.readline().strip()  # the panel's address
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch()  # headless
        except Exception as exc:  # noqa: BLE001  Playwright without its browser
            cls.pw.stop()
            cls.srv.terminate()
            cls.srv.wait(timeout=20)  # a skipped class has no tearDownClass: the server is reaped here
            cls.srv.stdout.close()
            raise unittest.SkipTest(f"no Chromium for Playwright: {exc}")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.terminate()
        cls.srv.wait(timeout=20)
        cls.srv.stdout.close()  # the pipe its address came through goes with it
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.errors = []  # the pages' errors, for the end of each test
        self.post("/api/v1/onboarding", {"done": False})  # a first run to make, as on a new workspace
        self.post("/api/v1/settings", {"theme": "auto", "lang": "auto"})  # each browser's own look, as before anyone chose one

    def tearDown(self):
        self.assertEqual([], self.errors)  # no page error, no console error, no refused request

    # ---------------------------------------------------------------- helpers

    def post(self, path, body):
        """A write as the page makes it."""
        req = urllib.request.Request(self.base.rstrip("/") + path, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "Origin": self.base.rstrip("/")})
        with urllib.request.urlopen(req, timeout=30) as r:  # a hung server fails the test
            return json.loads(r.read())

    def state(self):
        """The state as the page polls it."""
        with urllib.request.urlopen(self.base.rstrip("/") + "/api/v1/state", timeout=30) as r:
            return json.loads(r.read())

    def until(self, test, what, seconds=10):
        """Until the server says so: a write from the page is on its way."""
        end = time.time() + seconds
        while time.time() < end:
            if test(self.state()):
                return
            time.sleep(0.1)
        self.fail(f"the server never said {what}")

    def page(self, path="?lang=en", init=None, storage=True, locale="ko-KR", requests=None, state=None):
        """A new browser on the panel, at the page's first state: `init` runs before its scripts, `state` rewrites each state
        it polls (an agent's state stood in), `requests` collects the API's addresses it asked for."""
        ctx = self.browser.new_context(viewport={"width": 1440, "height": 900}, locale=locale, bypass_csp=True)
        self.addCleanup(ctx.close)  # its pages go with it
        if not storage:
            ctx.add_init_script(NO_STORAGE)
        if init:
            ctx.add_init_script(init)
        if state:  # the state as the server would answer it in another situation
            def stood_in(route):
                # the whole answer each time: an unchanged state is a 304 with no body, and a route that could not read it never answered
                r = route.fetch(headers={k: v for k, v in route.request.headers.items() if k != "if-none-match"})
                body = r.json()
                st = body if "/api/v1/state" in route.request.url else body.get("state")  # a write's answer carries the state too
                if st:
                    state(st)  # changed in place
                route.fulfill(response=r, json=body)
            for path_of in ("state", "onboarding"):  # the poll, and the guide's closing, whose own answer could land after a poll's
                ctx.route(f"**/api/v1/{path_of}*", stood_in)
        p = ctx.new_page()
        p.on("pageerror", lambda e: self.errors.append("page: " + str(e)))
        p.on("console", lambda m: self.errors.append("console: " + m.text) if m.type == "error" and "net::ERR_NETWORK_CHANGED" not in m.text else None)   # but the browser's own word that the PC's network changed under a request (another program's network came or went): the next poll asks again
        p.on("response", lambda r: self.errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        if requests is not None:
            p.on("request", lambda r: requests.append(r.url) if "/api/v1/" in r.url else None)
        p.goto(self.base + path)
        self.ready(p)
        return p

    def ready(self, p):
        """The page drew its first state (the guide is drawn in that same pass)."""
        p.wait_for_function("typeof S !== 'undefined' && S && S.agent && S.agent.state !== 'checking'", timeout=60000)
        p.wait_for_timeout(400)  # a note, a redraw the first state asked for

    def reload(self, p):
        p.reload()
        self.ready(p)

    def closed_by(self, p, way):
        """The guide closed one of the ways a person closes it."""
        if way == "esc":
            p.keyboard.press("Escape")
        elif way == "key":
            p.click("#setup .setup-close")
        else:  # the last step's Done
            p.click('[data-key="setup-step-start"]')
            p.click('[data-key="setup-next"]')
        p.wait_for_function("document.getElementById('setup').hidden")

    # ---------------------------------------------------------------- the tests

    def test_an_old_browser_meets_the_new_workspace_s_guide_on_make(self):
        # starting over, a browser that saw the old workspace opened the new, empty one on Insights with no guide, and
        # an old address of an application's scripts there said it "may be in the Trash"
        asked = []
        p = self.page("?job=gone-application&show=scripts", init=OLD_BROWSER, requests=asked)
        self.assertTrue(p.evaluate(OPEN))  # the server says the first run is not done: that wins
        self.assertEqual(("make", "make"), tuple(p.evaluate("[UI.view, localStorage.getItem('offerowl-view')]")))  # the view the guide leads to
        self.assertEqual("", p.evaluate("location.search"))  # the earlier workspace's address is gone
        self.assertFalse(p.evaluate("document.getElementById('toast').classList.contains('show')"))  # with no note about it
        self.assertFalse([u for u in asked if "/api/v1/insights" in u])  # the remembered view was never drawn under the guide

    def test_a_state_from_before_the_closing_does_not_open_it_again(self):
        # a poll that went out before the guide was closed, answered after: "done, and now not" read as a new first run
        p = self.page()
        self.assertTrue(p.evaluate(OPEN))
        held = []  # the one poll whose answer waits: its route and the real answer, read before the closing

        def hold(route):
            if held:  # every other one goes through
                route.continue_()
                return
            held.append((route, route.fetch(headers={k: v for k, v in route.request.headers.items() if k != "if-none-match"})))
        p.route("**/api/v1/state*", hold)
        p.evaluate("void refresh()")  # the poll
        for _ in range(100):
            if held:
                break
            p.wait_for_timeout(50)
        self.assertIs(False, held[0][1].json()["onboarding"]["done"])  # its answer is from before
        self.closed_by(p, "esc")
        p.wait_for_function("S.onboarding.done === true")  # the closing was answered
        held[0][0].fulfill(response=held[0][1])  # now the late one lands
        p.wait_for_timeout(700)
        self.assertFalse(p.evaluate(OPEN))  # still closed
        self.assertIs(True, p.evaluate("S.onboarding.done"))  # and the page holds the newer state

    def test_closing_it_records_the_first_run_for_every_browser(self):
        # closing the guide changed only this browser's flag: another browser, and this one with its storage cleared,
        # opened it again
        for way in ("esc", "key", "done"):
            with self.subTest(way=way):
                self.post("/api/v1/onboarding", {"done": False})  # again not done
                p = self.page()
                self.assertTrue(p.evaluate(OPEN))
                self.closed_by(p, way)
                self.until(lambda st: st["onboarding"]["done"] is True, "the first run is done")  # recorded with the workspace
                self.reload(p)
                self.assertFalse(p.evaluate(OPEN))  # a reload agrees
                self.assertFalse(self.page().evaluate(OPEN))  # and so does another browser

    def test_a_reload_in_the_middle_comes_back_to_its_step(self):
        # the flag was written as the guide opened: a reload on step 3 lost the guide and the step
        p = self.page()
        p.click('[data-key="setup-step-look"]')
        self.reload(p)
        self.assertTrue(p.evaluate(OPEN))
        self.assertEqual(2, p.evaluate("UI.setup"))  # the step it was on
        self.assertEqual("true", p.get_attribute('[data-key="setup-step-look"]', "aria-selected"))
        self.assertFalse(self.state()["onboarding"]["done"])  # still not done: only closing it says so

    def test_with_storage_refused_the_server_decides(self):
        # with nothing to remember it by, the guide never opened in a browser that refuses storage
        p = self.page(storage=False)
        self.assertEqual("refused", p.evaluate("(() => { try { localStorage.length; return 'kept'; } catch (_) { return 'refused'; } })()"))
        self.assertTrue(p.evaluate(OPEN))  # not done: it opens
        self.closed_by(p, "esc")
        self.until(lambda st: st["onboarding"]["done"] is True, "the first run is done")
        self.assertFalse(self.page(storage=False).evaluate(OPEN))  # done: it does not

    def test_a_page_left_open_meets_the_guide_when_the_first_run_is_to_make_again(self):
        # starting over behind a page left open (the server stopped, its data folder emptied, started again): the page checked
        # once per load, and the new workspace's first run came with no guide until a reload
        p = self.page()
        self.closed_by(p, "esc")
        self.until(lambda st: st["onboarding"]["done"] is True, "the first run is done")
        p.evaluate("go('insights')")  # somewhere else meanwhile
        self.post("/api/v1/onboarding", {"done": False})  # the workspace says its first run is to make, as a new one does
        p.evaluate("refresh()")  # the page's next poll
        p.wait_for_function(OPEN)
        self.assertEqual("make", p.evaluate("UI.view"))  # on the view the guide leads to

    def test_a_guide_that_opened_by_itself_stays_closed_once_done_elsewhere(self):
        a, b = self.page(), self.page()  # two browsers, the guide up in both
        b.click('[data-key="setup-step-look"]')  # b on its third step
        self.closed_by(a, "esc")  # a closes it: the first run is done
        self.until(lambda st: st["onboarding"]["done"] is True, "the first run is done")
        self.reload(b)
        self.assertFalse(b.evaluate(OPEN))  # b's guide was not asked for: it stays closed
        b.click("#more")
        b.click("#menu .item >> nth=0")  # the setup guide, asked for from the menu
        b.click('[data-key="setup-step-typeset"]')
        self.reload(b)
        self.assertEqual(1, b.evaluate("UI.setup"))  # asked for: it comes back at its step

    def test_the_look_picked_in_it_is_the_person_s_setting(self):
        # the language was the server's, the theme this browser's: a theme picked in the guide was gone in another browser
        a = self.page()
        a.click('[data-key="setup-step-look"]')
        a.click('[data-key="setup-theme-dark"]')
        self.until(lambda st: st["settings"].get("theme") == "dark", "the theme is dark")
        b = self.page(path="")  # another browser, with no choice of its own
        self.assertEqual(("dark", "dark"), tuple(b.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeChoice]")))
        a.click('[data-key="setup-lang-en"]')
        self.until(lambda st: st["settings"].get("lang") == "en", "the language is English")
        b.evaluate("refresh()")  # its next poll
        b.wait_for_function("LANG === 'en' && document.documentElement.lang === 'en'")  # followed: a Korean browser now in English
        a.click('[data-key="setup-theme-auto"]')  # Auto is a choice too, kept as such
        self.until(lambda st: st["settings"].get("theme") == "auto", "the theme is auto")

    def test_the_motion_picked_is_the_person_s_setting(self):
        # the theme and the language were the person's, kept by the server, while Motion was this browser's own: turned off
        # in one browser, it played on in the next
        a = self.page()
        try:
            self.closed_by(a, "esc")
            a.evaluate("UI.menu = true; render()")
            a.click('[data-key="m-motion-off"]')
            self.until(lambda st: st["settings"].get("motion") == "off", "the motion is off")
            b = self.page(path="")  # another browser, with no choice of its own
            self.assertEqual(("off", "off"), tuple(b.evaluate("[document.documentElement.dataset.motion, document.documentElement.dataset.motionChoice]")))
        finally:
            self.post("/api/v1/settings", {"motion": "on"})  # on, as the panel starts
        self.post("/api/v1/settings", {"motion": "sideways"})  # a choice the page does not offer: ignored, as a stale page's
        self.assertEqual("on", self.state()["settings"].get("motion"))

    def test_on_a_phone_back_and_next_stay_where_the_thumb_is(self):
        # on a phone the sheet stood at the window's top, each step as tall as it is: Back and Next moved by up to 154 px
        p = self.page()
        p.set_viewport_size({"width": 390, "height": 844})
        p.wait_for_timeout(400)
        spots = []
        for i in range(5):  # every step of the guide
            p.evaluate(f"setupGo({i})")
            p.wait_for_timeout(300)
            spots.append(p.evaluate("""() => { const n = document.querySelector('[data-key="setup-next"]').getBoundingClientRect(), b = document.querySelector('[data-key="setup-back"]');
              return [Math.round(n.top), b ? Math.round(b.getBoundingClientRect().top) : null, Math.round(document.querySelector('#setup > .setup').getBoundingClientRect().height)]; }"""))
        self.assertEqual(1, len({x[0] for x in spots}), spots)  # Next in one place on every step
        self.assertEqual(1, len({x[1] for x in spots[1:]}), spots)  # and Back
        self.assertGreater(len({x[2] for x in spots}), 1, spots)  # each step still as tall as it is: no empty band under a short one
        self.assertLessEqual(max(x[0] for x in spots), 844)

    def test_a_tick_says_the_step_needs_nothing_more(self):
        # "Look" always wore a tick, a choice with no state to be ready
        p = self.page()
        steps = dict((k, (st, n)) for k, st, n in p.evaluate("""[...document.querySelectorAll('#setup .setup-step')].map((e) =>
          [e.dataset.key, e.dataset.state, e.querySelector('.n svg') ? 'tick' : e.querySelector('.n').textContent])"""))
        self.assertEqual(("idle", "3"), steps["setup-step-look"])  # its number, never a tick
        self.assertEqual(("idle", "1"), steps["setup-step-agent"])  # the agent off: a choice, with nothing to fix
        self.assertEqual(("idle", "4"), steps["setup-step-documents"])  # a choice with a default, nothing to fix
        self.assertEqual(("idle", "5"), steps["setup-step-start"])  # no files in yet
        ready = not self.state()["engine"]  # the typesetting tools as this PC has them
        self.assertEqual(("ok", "tick") if ready else ("warn", "2"), steps["setup-step-typeset"])  # a tick only when it needs nothing

    def test_step_one_says_the_agent_s_state_in_one_word(self):
        # with the agent off the card said "Off" and the list "No agent"; on "Find it automatically" with no agent on
        # the PC it said Claude Code was not installed, one company's agent standing for every agent
        p = self.page()
        card = p.evaluate("""[document.querySelector('#setup .setup-card .pill').textContent, document.querySelector('[data-key=s-backend]').selectedOptions[0].textContent,
          [...document.querySelectorAll('#setup .setup-act .btn')].map((e) => e.textContent)]""")
        self.assertEqual(["Off", "Off", ["Turn it on"]], card)  # one word for the state, and the key that changes it

        pages = {"claude-code": "https://code.claude.com/docs/en/setup", "codex": "https://developers.openai.com/codex/cli"}  # each agent's own page, as the card carries them

        def none_found(st):  # "Find it automatically" with nothing on this PC, as the server's card says it (test_choices)
            st["agent"] = {"backend": "auto", "state": "missing", "email": "", "plan": "", "found": [], "install": "", "signing_in": False,
                           "installs": [{"backend": k, "url": u} for k, u in pages.items()]}
            st["settings"]["backend"] = "auto"
        p = self.page(state=none_found)
        card = p.evaluate("""[document.querySelector('#setup .setup-card b').textContent, document.querySelector('#setup .setup-card .pill').textContent,
          document.querySelector('[data-key=s-backend]').selectedOptions[0].textContent]""")
        self.assertEqual(["AI agent", "Not found", "Find it automatically"], card)  # the choice and what it found
        # the keys that move a person with no agent on: each agent's own install page, side by side and of one weight, so no one
        # of them stands for the agent and neither is the sheet's main key (the step had no key at all before)
        keys = p.evaluate("""[...document.querySelectorAll('#setup .setup-act a.btn')].map((e) => [e.textContent, e.href, e.classList.contains('primary'),
          Math.round(e.getBoundingClientRect().top)])""")
        self.assertEqual([["How to get Claude Code", pages["claude-code"], False], ["How to get Codex", pages["codex"], False]], [k[:3] for k in keys])
        self.assertEqual(1, len({k[3] for k in keys}))  # side by side
        self.assertTrue(p.evaluate("document.querySelector('#setup [data-key=\"setup-next\"]').classList.contains('primary')"))  # the main key stays Next
        said = p.evaluate("document.querySelector('#setup .setup-card').innerText")
        self.assertIn(sum(n in said for n in NAMES), (0, len(NAMES)), said)  # the agents named together or not at all, never one alone
        self.assertFalse([n for n in NAMES if n in p.evaluate("document.querySelector('.barchip').getAttribute('aria-label')")])  # the bar's chip names none
        self.closed_by(p, "esc")  # the guide closed: the agent's sheet from the bar, and Make's agent card, offer the same keys
        p.evaluate("refresh()")  # a poll: the stood-in card again
        p.click(".barchip")
        for where in (".barpop .pop", "#canvas .agentcard"):
            links = p.evaluate(f"[...document.querySelectorAll('{where} .ag-get a.btn')].map((e) => [e.textContent, e.href])")
            self.assertEqual([["How to get Claude Code", pages["claude-code"]], ["How to get Codex", pages["codex"]]], links, where)
            said = p.evaluate(f"document.querySelector('{where}').innerText")
            self.assertIn(sum(n in said for n in NAMES), (0, len(NAMES)), said)  # together there too

    def test_the_ask_sheet_names_no_one_agent(self):
        # the sheet said requests need "Claude Code or Codex", leaving out the local model it also works with
        self.post("/api/v1/onboarding", {"done": True})  # the guide is not the subject here
        p = self.page()
        if p.evaluate(OPEN):  # a page that opens it whatever the server says (before 0.16.3): closed first
            self.closed_by(p, "esc")
        p.keyboard.press("Control+k")  # the ask sheet
        p.wait_for_selector("#askpanel .ask-need")
        said = p.evaluate("document.getElementById('askpanel').innerText + ' ' + document.querySelector('#askpanel .ask-input .btn').title")
        self.assertFalse([n for n in NAMES if n in said], said)  # the agent off: no agent's name stands for all of them

        def local(st):  # a local model chosen and answering, which cannot use the tools
            st["agent"] = {"backend": "openai-compat", "state": "ready", "email": "", "plan": "m", "found": [], "install": "", "signing_in": False}
            st["settings"]["backend"] = "openai-compat"
        p = self.page(state=local)
        if p.evaluate(OPEN):
            self.closed_by(p, "esc")
        p.keyboard.press("Control+k")
        p.wait_for_selector("#askpanel .ask-need")
        self.assertEqual("A local model cannot act through Offerowl's tools, so it cannot answer here.", p.inner_text("#askpanel .ask-need p"))  # said of the one chosen

    def test_tab_stays_in_the_guide(self):
        # Tab went through the page behind the guide once between Next and the close key
        p = self.page()
        p.wait_for_function(IN_GUIDE)  # the keyboard starts on its title
        for key in ("Tab", "Shift+Tab"):
            for i in range(12):  # past the end, round again
                p.keyboard.press(key)
                self.assertTrue(p.evaluate(IN_GUIDE), f"{key} {i + 1}: {p.evaluate('document.activeElement.outerHTML.slice(0, 80)')}")

    def test_the_documents_step_asks_the_editions_and_the_deck(self):
        # every run made Korean and English editions and a deck: a person applying in one country, or a nurse who sends the
        # resume alone, had nowhere to say so
        fresh = "langs" not in self.state()["settings"]  # never answered in this class's workspace
        p = self.page(path="?lang=ko")
        p.evaluate("setupGo(3)")  # the fourth step
        p.wait_for_selector('[data-key="setup-langs-ko"]')
        if fresh:  # the page's language shown, and kept as shown: the run makes what the step says
            self.until(lambda st: st["settings"].get("langs") == ["ko"], "Korean alone")
            self.assertEqual("true", p.get_attribute('[data-key="setup-langs-ko"]', "aria-pressed"))
        p.click('[data-key="setup-langs-both"]')
        self.until(lambda st: st["settings"].get("langs") == ["ko", "en"], "both languages")
        self.assertEqual("true", p.get_attribute('[data-key="setup-deck-on"]', "aria-pressed"))  # a deck until someone says otherwise
        p.click('[data-key="setup-deck-off"]')
        self.until(lambda st: st["settings"].get("deck") is False, "no deck")
        p.wait_for_function("document.querySelector('[data-key=\"setup-deck-off\"]').getAttribute('aria-pressed') === 'true'")
        self.post("/api/v1/settings", {"deck": True})  # as the other tests expect it

    def test_the_example_key_reads_the_person_picked(self):
        # the Korean page offered a thinner engineer than the English one, and only the engineer; now a list of people, the
        # closest to the editions first, and the key reads the one picked
        self.post("/api/v1/settings", {"langs": ["ko"]})  # the setup's answer: Korean
        sent = []  # what the key asked for

        p = self.page(path="?lang=ko")
        p.route("**/api/v1/example", lambda r: (sent.append(json.loads(r.request.post_data)), r.fulfill(json={"material": None})))  # nothing added to the shared workspace
        p.evaluate("setupGo(4)")  # the last step
        sel = '#setup select[data-key="example-who-setup-example"]'
        p.wait_for_function(f"document.querySelector('{sel}') && document.querySelector('{sel}').options.length > 2")
        people = p.evaluate(f"[...document.querySelector('{sel}').options].map((o) => [o.value, o.selected])")
        self.assertIn("engineer", [x[0] for x in people])  # the engineer stays
        self.assertTrue(people[0][1])  # the closest one picked first
        self.assertNotIn(people[0][0], ("designer-en", "career-change-en"))  # a person who writes in Korean, for Korean editions
        p.evaluate(f"(() => {{ const s = document.querySelector('{sel}'); s.value = 'engineer'; s.dispatchEvent(new Event('change', {{ bubbles: true }})); }})()")
        p.click('[data-act="setup-example"]')
        p.wait_for_function("document.getElementById('setup').hidden")  # the guide gives way to the person's resume
        self.assertEqual([{"lang": "ko", "person": "engineer"}], sent)  # the one picked, in the page's language
        self.post("/api/v1/onboarding", {"done": False})  # the key recorded the first run: set back for the next test

    def test_the_agent_card_folds_the_developers_figures(self):
        # time to first token, tokens per second and dollars stood on Make for every person, as a developer reads them
        def answered(st):  # an agent that answered three requests today (fictional figures)
            st["agent"] = {"backend": "claude-code", "state": "ready", "email": "gildong.hong@example.com", "plan": "Pro", "found": [], "install": "", "signing_in": False}
            st["settings"]["backend"] = "claude-code"
            st["agent_calls"] = {"calls": 3, "median": 14.2, "ttft_avg": 2.1, "tps_avg": 75.0, "tok_in": 12000, "tok_out": 3000, "cost": 0.42, "errors": 0,
                                 "bars": [{"sec": 10, "ttft": 2}, {"sec": 14, "ttft": 2}, {"sec": 20, "ttft": 3}]}
        p = self.page(state=answered)
        if p.evaluate(OPEN):
            self.closed_by(p, "esc")
        card = "#canvas .agentcard"
        p.wait_for_selector(card + " .usage")
        self.assertEqual(["Requests today", "Median response"], p.eval_on_selector_all(card + " .usage > .usage-top .k", "(e) => e.map((x) => x.textContent)"))  # in view
        for words in ("Time to first token", "Tokens per second", "$0.42"):
            self.assertFalse(p.get_by_text(words, exact=True).first.is_visible(), words)  # folded
        p.click(card + " .ag-more > summary")
        self.assertTrue(p.get_by_text("Time to first token", exact=True).first.is_visible())  # one key away
        p.evaluate("render()")  # the next state's redraw
        self.assertTrue(p.evaluate(f"document.querySelector('{card} .ag-more').open"))  # stays open


@unittest.skipIf(shutil.which("node") is None, "the page's words are read with Node.js")
class ComputerWords(unittest.TestCase):
    """The page calls the computer what its person calls it: this PC, and on a Mac this Mac."""

    def words(self, platform: str, system: str, lang: str, texts: list) -> list:
        """Each text as the page shows it: the browser's platform first, then the state's word for where Offerowl runs."""
        js = r"""
const fs = require("fs"), vm = require("vm"), [dir, platform, system, lang, texts] = process.argv.slice(1);
const page = { navigator: { platform, language: lang, languages: [lang] }, localStorage: { getItem: () => null }, location: { search: "" }, URLSearchParams,
  document: { documentElement: {} }, UI: {} };
vm.createContext(page);
for (const f of ["i18n.js", "i18n/ko.js"]) vm.runInContext(fs.readFileSync(dir + "/" + f, "utf8"), page);
const core = fs.readFileSync(dir + "/core.js", "utf8"), at = core.indexOf("function ownJob(");
vm.runInContext(core.slice(at, core.indexOf("\n}", at) + 2), page);
if (system) vm.runInContext("ownJob({ system: " + JSON.stringify(system) + ", jobs: [] })", page);
process.stdout.write(JSON.stringify(JSON.parse(texts).map((x) => vm.runInContext("t", page)(...x))));
"""
        static = ROOT / "apps" / "panel" / "static"
        out = subprocess.run(["node", "-e", js, str(static), platform, system, lang, json.dumps(texts)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual("", out.stderr)
        return json.loads(out.stdout)

    def test_a_mac_is_called_a_mac_in_both_languages(self):
        texts = [["Stays on this PC"], ["This PC ran out of memory while typesetting."], ["This PC did not let a file of the documents be written."], ["GPU & HPC"],
                 ["The PDFs are made on this PC."]]
        self.assertEqual(["이 Mac에만 둠", "조판하는 동안 이 Mac의 메모리가 모자랐습니다.", "이 Mac이 서류 파일을 쓰지 못하게 막았습니다.", "GPU·HPC", "PDF를 이 Mac에서 만듭니다."],
                         self.words("MacIntel", "mac", "ko", texts))
        self.assertEqual(["Stays on this Mac", "This Mac ran out of memory while typesetting.", "This Mac did not let a file of the documents be written.", "GPU & HPC",
                          "The PDFs are made on this Mac."], self.words("MacIntel", "mac", "en", texts))

    def test_the_word_follows_where_offerowl_runs_and_never_a_persons_own_words(self):
        self.assertEqual(["이 PC에만 둠"], self.words("MacIntel", "linux", "ko", [["Stays on this PC"]]))  # a Mac's browser on a panel in a container
        self.assertEqual(["Stays on this PC"], self.words("Win32", "win", "en", [["Stays on this PC"]]))
        self.assertEqual(["예: PC는 이 PC"], self.words("MacIntel", "mac", "ko", [["e.g. {x}", {"x": "PC는 이 PC"}]]))  # what goes into a sentence stays as written


if __name__ == "__main__":
    unittest.main()
