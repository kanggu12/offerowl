#!/usr/bin/env python3
"""The panel in a headless browser, for what the walk's pictures cannot show: where the keyboard and the page stay when the
panel draws itself again, typed words that must all be saved, a choice in a list kept across a redraw, the tabs of an
application, and a file dropped on the board. On the fictional example only; skipped where Playwright's Chromium is missing.

    python3 -m unittest tests/app/test_panel_keys.py -v
"""
import datetime  # days before today
import json  # the settings file
import os  # environment
import pathlib  # paths
import shutil  # the temporary folder
import subprocess  # the panel's server
import sys  # the interpreter
import tempfile  # a data folder of its own
import unittest  # the runner
import urllib.request  # the panel's own route that records the first run as done

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
POSTING = ROOT / "tests" / "app" / "fixtures" / "posting_ko.md"  # a fictional posting

try:  # the browser driver, when it is installed
    from playwright.sync_api import sync_playwright
except ImportError:  # no Playwright here
    sync_playwright = None


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class PanelKeys(unittest.TestCase):
    """One panel and one page for the class: the example, then each check in order (they share the page's state)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-keys-"))  # data, home, desktop
        (cls.tmp / "home").mkdir()
        data = cls.tmp / "data"
        data.mkdir()
        (data / "settings.json").write_text(json.dumps({"backend": "none", "form": "detailed"}), encoding="utf-8")  # no agent; the long detailed form (an English edition's own is one column), so the pages scroll
        env = {**os.environ, "HOME": str(cls.tmp / "home"), "OFFEROWL_DESKTOP": str(cls.tmp / "Desktop"),
               "OFFEROWL_LLM_LOG": str(cls.tmp / "calls.jsonl"), "PYTHONDONTWRITEBYTECODE": "1"}  # nothing of this PC's
        for k in ("OFFEROWL_PANEL_AGENT", "OFFEROWL_PANEL_BACKEND", "OFFEROWL_LLM"):
            env.pop(k, None)
        cls.srv = subprocess.Popen([sys.executable, str(ROOT / "apps" / "panel" / "server.py"), "--port", "0", "--data", str(data)],
                                   env=env, stdout=subprocess.PIPE, text=True, encoding="utf-8")  # its first line is the address
        base = cls.base = cls.srv.stdout.readline().strip()  # kept for the tests that open a second window
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch()  # headless
        except Exception as exc:  # noqa: BLE001  Playwright without its browser
            cls.pw.stop()
            cls.srv.terminate()
            cls.srv.wait(timeout=20)  # a skipped class has no tearDownClass: the server is reaped here
            cls.srv.stdout.close()
            raise unittest.SkipTest(f"no Chromium for Playwright: {exc}")
        cls.errors = []
        try:  # a class whose start fails gets no tearDownClass: without this its server and browser outlived the run
            urllib.request.urlopen(urllib.request.Request(base.rstrip("/") + "/api/v1/onboarding", data=b'{"done": true}', method="POST",
                                                          headers={"Content-Type": "application/json", "Origin": base.rstrip("/")}), timeout=30).close()   # the setup guide is not the subject here: the first run marked done, as closing the guide does (setup.js)
            ctx = cls.browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR", bypass_csp=True)
            cls.page = ctx.new_page()
            cls.page.on("pageerror", lambda e: cls.errors.append(str(e)))
            cls.page.goto(base + "?lang=en")
            cls.page.wait_for_function("document.querySelector('[data-act=example]')", timeout=60000)
            cls.page.click("[data-act=example]")  # the fictional person's resume
            cls.page.wait_for_function("document.getElementById('canvas').dataset.ready === 'resume'", timeout=60000)
            cls.page.wait_for_timeout(600)
        except BaseException:
            sys.stderr.write(f"the page did not start: errors {cls.errors[:5]}\n")  # what the page raised, for the reader of the log
            cls.tearDownClass()  # the browser, the server and the folder go as at the end
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.terminate()
        cls.srv.wait(timeout=20)
        cls.srv.stdout.close()  # the pipe its address came through goes with it
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_1_a_redraw_keeps_the_reader_s_place_and_the_sentence(self):
        p = self.page
        # every page of the resume laid out first: on a slow run the document was still 1,607 px tall and the scroll stopped at 707
        p.wait_for_function("document.documentElement.scrollHeight >= 1800 + window.innerHeight", timeout=30000)
        p.evaluate("window.scrollTo(0, 1800)")
        p.wait_for_timeout(300)
        self.assertEqual(1800, p.evaluate("Math.round(window.scrollY)"))  # the place the redraw must keep
        p.evaluate("$('canvas')._key = null; render()")  # the same document drawn again, as a state change does
        p.wait_for_timeout(700)
        self.assertEqual(1800, p.evaluate("Math.round(window.scrollY)"))  # not thrown back to the top
        sid = p.evaluate("document.querySelectorAll('.sheet .s[data-sid]')[6].dataset.sid")
        p.focus(f'.sheet .s[data-sid="{sid}"]')
        p.keyboard.press("Enter")  # its evidence, by the keyboard
        p.wait_for_timeout(800)
        # a document that lands meanwhile draws the pages again, and the keyboard comes back to the sentence two frames later:
        # read until it has, for up to two seconds (a read at a fixed moment could fall between the two)
        p.wait_for_function("(sid) => (document.activeElement && document.activeElement.dataset && document.activeElement.dataset.sid) === sid", arg=sid, timeout=2000)
        self.assertEqual(sid, p.evaluate("document.activeElement.dataset.sid || ''"))  # the keyboard stays on it

    def test_2_escape_gives_the_keyboard_back(self):
        p = self.page
        p.evaluate("UI.sel = null; render()")
        p.focus("#more")
        p.keyboard.press("Enter")  # the settings menu
        p.wait_for_timeout(300)
        p.focus("#menu button.item")  # the keyboard inside it, on its first item
        p.keyboard.press("Escape")
        p.wait_for_timeout(300)
        self.assertEqual("more", p.evaluate("document.activeElement.id"))  # back on its key, not the top of the page
        p.click(".barchip")  # the agent's panel
        p.wait_for_timeout(300)
        p.focus(".barpop .pop button, .barpop .pop [role=switch]")  # a key inside it
        p.keyboard.press("Escape")
        p.wait_for_timeout(300)
        self.assertIn("barchip", p.evaluate("document.activeElement.className"))

    def test_3_a_fact_s_key_keeps_the_keyboard_on_that_fact(self):
        p = self.page
        p.evaluate("go('profile'); UI.filter = 'all'; render()")
        p.wait_for_timeout(700)
        keys = p.evaluate("[...document.querySelectorAll('[data-key^=\"fact-drop-\"]')].map(e => e.dataset.key)")
        target, first = keys[3], keys[0]
        p.focus(f'[data-key="{target}"]')
        p.keyboard.press("Enter")  # dropped: its key now reads otherwise
        p.wait_for_timeout(900)
        self.assertEqual(target, p.evaluate("document.activeElement.dataset.key"))  # still that fact's key, not the first "Drop"
        p.keyboard.press("Enter")  # pressed again: put back
        p.wait_for_timeout(900)
        self.assertEqual("false", p.evaluate(f"document.querySelector('[data-key=\"{first}\"]').getAttribute('aria-pressed')"))  # the first fact untouched

    def test_4_two_fields_typed_at_once_are_both_saved(self):
        p = self.page
        p.evaluate("UI.editDetails = true; render()")
        p.wait_for_timeout(500)
        p.fill('[data-key="d-name"]', "Gildong Hong")
        p.fill('[data-key="d-phone"]', "010-1111-2222")  # within the same pause, as autofill types
        p.wait_for_timeout(1600)
        self.assertEqual(["Gildong Hong", "010-1111-2222"], p.evaluate("[S.details.name, S.details.phone]"))

    def test_5_a_choice_in_a_list_survives_a_redraw(self):
        p = self.page
        p.evaluate("UI.editDetails = false; UI.factAdd = true; render()")
        p.wait_for_timeout(500)
        key = p.evaluate("document.querySelector('.add-fact select').dataset.key")
        last = p.evaluate("[...document.querySelectorAll('.add-fact select option')].map(o => o.value).pop()")
        p.select_option(f'[data-key="{key}"]', last)
        p.wait_for_timeout(200)
        p.evaluate("redrawAll()")  # as a resize or a state change draws it
        p.wait_for_timeout(400)
        self.assertEqual(last, p.evaluate(f"document.querySelector('[data-key=\"{key}\"]').value"))
        p.evaluate("UI.factAdd = false; forget('f-'); render()")

    def test_6_an_application_s_tabs_take_the_arrows(self):
        p = self.page
        p.evaluate("go('jobs')")
        p.wait_for_timeout(400)
        p.fill("[data-key=j-posting]", POSTING.read_text(encoding="utf-8"))
        p.click("form button[type=submit]")
        p.wait_for_function("S.jobs.length === 1 && fitOf(S.job) !== null", timeout=60000)
        p.evaluate("UI.jobTab = 'fit'; render()")
        p.wait_for_timeout(400)
        p.focus("#jtab-fit")
        p.keyboard.press("ArrowRight")
        p.wait_for_timeout(400)
        self.assertEqual(("docs", "jtab-docs"), (p.evaluate("UI.jobTab"), p.evaluate("document.activeElement.id")))
        self.assertEqual("-1,0,-1,-1,-1", p.evaluate("[...document.querySelectorAll('.jtabs [role=tab]')].map(b => b.tabIndex).join(',')"))  # one tab takes Tab

    def test_7_a_file_dropped_on_the_board_is_not_a_card(self):
        p = self.page
        p.evaluate("window.__calls = []; const a = api; api = (path, b) => { window.__calls.push(path); return a(path, b); }; 0")  # every request the page makes
        p.evaluate("UI.jobsMode = 'board'; render()")
        p.wait_for_timeout(500)
        p.evaluate("""() => { const col = document.querySelector('.board .col, .board [data-stage], .tcol'); const dt = new DataTransfer();
            dt.items.add(new File(['notes'], 'notes.txt', { type: 'text/plain' }));
            col.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true })); }""")
        p.wait_for_timeout(1200)
        self.assertNotIn("/api/v1/tracker/edit", p.evaluate("window.__calls"))  # no card moved with an empty name

    def test_7b_the_interview_tab_draws_its_parts_and_keeps_the_question_typed(self):
        # the contents, the search and the script cards (kit.js), the deck and practice (interview.js) are drawn by the panel:
        # no frame on the tab, and the view itself is kept through a document fetched for another view (Insights, three seconds
        # after the page), a window dragged narrower and a visit to another part, with the question typed into it
        p = self.page
        p.evaluate("UI.jobsMode = 'list'; render()")
        p.evaluate("act('/api/v1/interview/kit', { job: S.job, lang: 'ko' })")  # the question map and the kit's files, no model
        p.wait_for_function("boardOf(S.job) && boardOf(S.job).ready", timeout=60000)
        scripts = (ROOT / "examples" / "interview" / "jobs" / "gamma-platform" / "interview" / "qa.md").read_text(encoding="utf-8")  # the fictional example's scripts
        sent = p.evaluate("""async (text) => (await fetch('/api/v1/interview/scenes?job=' + encodeURIComponent(S.job), { method: 'POST', body: new Blob([text]),
            headers: { 'Content-Type': 'application/octet-stream', 'X-File-Name': 'qa.md' } })).status""", scripts)   # as the "Add scenes you wrote" key sends a file
        self.assertEqual(200, sent)
        p.evaluate("go('interview'); UI.ivPart = 'search'; render()")
        p.wait_for_selector("#canvas .kit .kit-q", timeout=120000)
        self.assertEqual(0, p.evaluate("document.querySelectorAll('#canvas iframe').length"))  # the panel's own parts, no page in a frame
        p.evaluate("document.querySelector('#canvas .kit').__mark = 'kept'")  # a view made again loses this
        p.fill("#canvas .kit .kit-q", "argo cd")
        p.wait_for_timeout(700)
        self.assertGreater(p.evaluate("document.querySelectorAll('#canvas .kit .kit-card').length"), 0)  # the answers on the board
        held = "() => [document.querySelector('#canvas .kit').__mark, document.querySelector('#canvas .kit .kit-q').value]"  # the view and its question
        p.evaluate("UI.docsVer++; render()")  # a document for another view arrived
        p.wait_for_timeout(500)
        self.assertEqual(["kept", "argo cd"], p.evaluate(held))
        p.set_viewport_size({"width": 1300, "height": 900})  # the window dragged narrower
        p.wait_for_timeout(700)
        self.assertEqual(["kept", "argo cd"], p.evaluate(held))
        p.set_viewport_size({"width": 1440, "height": 900})
        p.wait_for_timeout(700)
        p.evaluate("UI.ivPart = 'deck'; render()")  # the deck, drawn by the panel too
        p.wait_for_selector("#canvas .ivdeck .deck-page > *", timeout=60000)  # its first tab drawn (the posting's table, or the first part)
        self.assertEqual(0, p.evaluate("document.querySelectorAll('#canvas iframe').length"))
        p.evaluate("UI.ivPart = 'search'; render()")  # back to the scripts: the same view, the question still in its box
        p.wait_for_selector("#canvas .kit .kit-q", timeout=20000)
        self.assertEqual(["kept", "argo cd"], p.evaluate(held))
        p.evaluate("UI.ivPart = 'map'; render()")  # and a part with no view of its own draws on every change again
        p.wait_for_timeout(500)
        before = p.evaluate("$('canvas')._key")
        p.evaluate("UI.docsVer++; render()")
        self.assertNotEqual(before, p.evaluate("$('canvas')._key"))

    def test_7c_a_large_kit_s_contents_fit_one_screen_and_name_a_split_section_again(self):
        # a kit of some 180 scripts at 1920 x 1080 and 2560 x 1300: the contents fold their largest groups until they fit the
        # view with no scroll, and a section that runs on into another column says its name again at that column's top. The
        # section keys' row above them is never squeezed while they are fitted (a tall contents took 21 px of its height, so
        # the folding was measured in a room the view did not have, and the contents scrolled)
        p = self.page
        words = ["로그 확인", "배포 되돌리기", "노드 교체", "알림 정리", "디스크 부족", "인증서 만료", "메모리 누수", "느린 질의",
                 "캐시 무효화", "권한 요청", "작업 대기열", "백업 복구"]  # fictional script titles
        parts = []
        for k, letter in enumerate("BCFGHIJLMNPSTVW"):  # letters the example kit does not use
            parts.append(f"## {letter}. 묶음 {letter}: {words[k % len(words)]}와 그 밖의 상황\n")
            for n in range(1, 9 + (k * 5) % 9):  # 8 to 16 scripts a section
                t = words[(k + n) % len(words)]
                parts.append(f"### {letter}{n}. {t}, 그리고 {words[(k * n) % len(words)]}이 겹칠 때 / When {n} things meet\n"
                             f"**면접관** What would you do first?\n**해석** 무엇부터 하겠어요?\n**나** I would read the logs.\n**해석** 로그부터 읽겠습니다.\n")
        sent = p.evaluate("""async (text) => (await fetch('/api/v1/interview/scenes?job=' + encodeURIComponent(S.job), { method: 'POST', body: new Blob([text]),
            headers: { 'Content-Type': 'application/octet-stream', 'X-File-Name': 'more.md' } })).status""", "\n".join(parts))
        self.assertEqual(200, sent)
        state = """() => { const el = document.querySelector('#canvas .kit-cards'), toc = el && el.querySelector('.kit-toc'); if (!toc) return null;
            const menu = document.querySelector('#canvas .kit-menu'), key = menu.querySelector('.btn');
            const runs = [...toc.querySelectorAll('.kit-tg')].reduce((n, b) => n + Math.max(0, b.getClientRects().length - 1), 0);
            return { fits: toc.offsetHeight <= el.clientHeight - 4, scroll: el.style.overflowY || '', runs, named: toc.querySelectorAll('.kit-cont').length,
                     squeezed: Math.round(menu.getBoundingClientRect().height) < Math.round(key.getBoundingClientRect().height) }; }"""
        try:
            for w, h in ((1920, 1080), (2560, 1300)):
                p.set_viewport_size({"width": w, "height": h})
                p.evaluate("go('interview'); UI.ivPart = 'map'; render()")  # away, so the scripts' part is drawn anew with the new file
                p.wait_for_timeout(300)
                p.evaluate("go('interview'); UI.ivPart = 'search'; render()")
                p.wait_for_selector("#canvas .kit .kit-home", timeout=60000)
                p.evaluate("document.querySelector('#canvas .kit .kit-home').click()")  # the contents
                p.wait_for_function("!!document.querySelector('#canvas .kit-toc') && !!document.querySelector('#canvas .kit-menu [data-g^=\"W.\"]')", timeout=60000)   # the new file's sections are in
                p.wait_for_timeout(900)  # fitted again once the fonts are in
                got = p.evaluate(state)
                self.assertEqual(got["scroll"], "", (w, h, got))  # one screen, no scroll
                self.assertTrue(got["fits"], (w, h, got))
                self.assertFalse(got["squeezed"], (w, h, got))  # the keys' row keeps its height
                self.assertEqual(got["runs"], got["named"], (w, h, got))  # every run into another column names its section there
        finally:
            p.set_viewport_size({"width": 1440, "height": 900})

    def test_7d_a_round_s_length_comes_from_its_notes(self):
        # the "today's interview" line ends a round when its length has passed: read from its notes as people write them
        got = self.page.evaluate("""() => ["15:00~15:30, a call", "1시간 30분 기술 면접", "90분", "2h panel", "45 min",
            "10분 전 입장, 60분", "10분 전 입장", ""].map((notes) => roundMinutes({ notes }))""")
        self.assertEqual([30, 90, 90, 120, 45, 60, 60, 60], got)  # "10분 전 입장" is when to be there, not how long; none: an hour

    def test_7e_a_draw_asked_for_inside_another_waits_for_it(self):
        # a board card's next-step box has the keyboard when the page draws again (a poll, a change of look): taking the box
        # away blurs it, and its blur asks for a draw inside that draw; the page stopped half drawn with an error before
        p = self.page
        p.evaluate("UI.jobsMode = 'board'; go('jobs')")
        p.wait_for_timeout(500)
        p.evaluate("editNext(S.jobs[0].id)")  # the box open, as the card's key or its words open it
        p.wait_for_function("document.activeElement && document.activeElement.classList.contains('tnext')", timeout=5000)
        p.evaluate("redrawAll()")  # the whole page drawn again while the box has the keyboard (raised NotFoundError here)
        p.wait_for_timeout(300)
        self.assertEqual(1, p.locator(".tcard input.tnext").count())  # a redraw keeps the box open, the keyboard in it: typing goes on
        self.assertTrue(p.evaluate("document.activeElement && document.activeElement.classList.contains('tnext')"))
        p.evaluate("document.activeElement.blur()")  # the person leaves it
        p.wait_for_timeout(300)
        self.assertEqual(0, p.locator(".tcard input.tnext").count())  # then it closes
        p.evaluate("UI.jobsMode = 'list'; render()")

    def test_7f_a_window_opened_on_an_application_keeps_it_and_the_others_keep_theirs(self):
        # the Interview tab's "Open in a window" (/?job=<id>&show=scripts) and an old kit link (/kit/<id>/#practice, ?q=): the
        # window shows that application without choosing it for the whole server, so the first window stays on its own
        # application through its polls (it was switched within 6 s, its question emptied); an old link's part and question
        # are read (#practice was left in the address over the search, ?q= was dropped)
        p = self.page
        p.evaluate("UI.jobsMode = 'list'; go('interview'); UI.ivPart = 'search'; render()")
        first = p.evaluate("S.job")  # the application of test 6, whose kit test 7b made
        other = p.evaluate("""async (text) => (await act('/api/v1/jobs', { company: 'Delta Payments', role: 'SRE', posting: text })).job""", POSTING.read_text(encoding="utf-8"))
        p.evaluate("(jid) => openApplication(jid, 'interview')", first)  # the new job was put in view: the first one again, as the person had it
        p.wait_for_function("(jid) => S.job === jid", arg=first, timeout=10000)
        second = p.context.new_page()
        try:
            second.goto(self.base.rstrip("/") + f"/?job={other}&show=scripts&lang=en#practice")
            second.wait_for_function("(jid) => typeof S !== 'undefined' && S && S.job === jid && UI.view === 'jobs'", arg=other, timeout=30000)
            self.assertEqual(["practice", ""], second.evaluate("[UI.ivPart, location.hash]"))  # the part the old link named, and the address read
            p.evaluate("refresh()")  # the first window's poll
            p.wait_for_timeout(800)
            self.assertEqual(first, p.evaluate("S.job"))  # still its own application
            second.evaluate("refresh()")  # and the second window's poll keeps its own
            second.wait_for_timeout(800)
            self.assertEqual(other, second.evaluate("S.job"))
            second.goto(self.base.rstrip("/") + f"/kit/{first}/?q=kubernetes")  # an old search link of the first application's kit
            second.wait_for_function("() => !!document.querySelector('#canvas .kit .kit-q')", timeout=60000)
            second.wait_for_timeout(600)
            self.assertEqual("kubernetes", second.evaluate("document.querySelector('#canvas .kit .kit-q').value"))   # asked in its scripts
            self.assertEqual("", second.evaluate("location.search.includes('q=') ? location.search : ''"))  # and read once
            second.evaluate("(jid) => openApplication(jid, 'fit')", other)  # an application chosen in that window: the server's choice from now on
            second.wait_for_function("(jid) => S.job === jid && !UI.ownJob", arg=other, timeout=10000)
        finally:
            second.close()
        p.evaluate("(jid) => openApplication(jid, 'interview')", first)  # as the later tests expect it
        p.wait_for_function("(jid) => S.job === jid", arg=first, timeout=10000)

    def test_7o_an_email_that_is_no_address_waits_marked_and_is_never_sent(self):
        # it was saved as typed and printed on the resumes; its note pushed the name beside it 10 px down; Esc
        # pressed on the page left the form open
        p = self.page
        p.evaluate("go('profile'); UI.factAdd = false; UI.editDetails = true; render()")
        p.wait_for_timeout(500)
        before = p.evaluate("S.details.email || ''")  # what the resumes print now
        p.fill('[data-key="d-email"]', "gildong.example")  # no @: no address
        p.locator('[data-key="d-email"]').blur()  # the person leaves the field
        p.wait_for_timeout(1600)  # past the save's pause
        self.assertEqual(before, p.evaluate("S.details.email || ''"))  # never sent
        self.assertEqual("true", p.evaluate("document.querySelector('[data-key=d-email]').getAttribute('aria-invalid')"))  # marked, its words under it
        tops = p.evaluate("['d-name', 'd-email'].map((k) => Math.round(document.querySelector(`[data-key=${k}]`).getBoundingClientRect().top))")
        self.assertEqual(tops[0], tops[1], tops)  # the first row lined up with the note under the email
        p.fill('[data-key="d-phone"]', "010-3333-4444")  # another field saved: the state comes back and the form is drawn again
        p.wait_for_timeout(1600)
        self.assertEqual(["gildong.example", "true"], p.evaluate("['value', 'aria-invalid'].map((a) => a === 'value' ? document.querySelector('[data-key=d-email]').value : document.querySelector('[data-key=d-email]').getAttribute(a))"))   # the typed words and their mark kept
        p.evaluate("document.activeElement && document.activeElement.blur()")  # the keyboard on the page, not in the form
        p.keyboard.press("Escape")
        p.wait_for_timeout(400)
        self.assertEqual(0, p.locator('[data-key="d-email"]').count())  # closed as from inside
        p.evaluate("UI.editDetails = true; render()")
        p.wait_for_timeout(400)
        self.assertEqual("gildong.example", p.evaluate("document.querySelector('[data-key=d-email]').value"))  # opened again: the words still wait, marked
        p.fill('[data-key="d-email"]', "hong.gildong@example.org")  # an address
        p.wait_for_timeout(1600)
        self.assertEqual("hong.gildong@example.org", p.evaluate("S.details.email"))  # saved
        p.evaluate("UI.editDetails = false; render()")

    def test_7p_a_note_never_lies_over_the_bar_s_keys(self):
        # a long note took the room of the agent's chip, or of all the views, and hid them while it showed; on a phone every
        # note covered the wordmark and the keys
        p = self.page
        words = "Kept the fact: " + "a sentence long enough to need more than the bar's room " * 3
        try:
            for w, hgt in ((1440, 900), (1280, 800), (861, 700), (390, 844)):
                p.set_viewport_size({"width": w, "height": hgt})
                p.wait_for_timeout(500)
                p.evaluate("(t) => toast(t, { words: 'Undo', run: () => {} }, 'done')", words)
                p.wait_for_timeout(450)
                got = p.evaluate("""() => { const t = document.getElementById('toast').getBoundingClientRect();
                  const keys = [...document.querySelectorAll('#top .brand, #top .views button, #top .barchip, #top .actions > .btn')].filter((x) => x.getBoundingClientRect().width);
                  const over = keys.filter((x) => { const r = x.getBoundingClientRect(); return r.right > t.left && r.left < t.right && r.bottom > t.top && r.top < t.bottom; });
                  return { hidden: keys.filter((x) => x.closest('.under-toast')).length, over: over.length, below: t.top >= document.getElementById('top').getBoundingClientRect().bottom - 1 || t.bottom <= 60 }; }""")
                self.assertEqual({"hidden": 0, "over": 0, "below": True}, got, w)  # in the bar's free room, or along its foot
                p.evaluate("document.getElementById('toast').classList.remove('show')")
        finally:
            p.set_viewport_size({"width": 1440, "height": 900})
            p.wait_for_timeout(400)

    def test_7q_a_server_gone_is_said_once(self):
        # the bar's band said the server was not answering and a write's note said it again beside it
        p = self.page
        p.evaluate("go('make'); window.scrollTo(0, 0); document.getElementById('toast').classList.remove('show')")
        p.route("**/api/v1/**", lambda route: route.abort())  # every request of this page fails, as with the server gone
        try:
            p.evaluate("refresh()")
            p.wait_for_function("UI.offline === true", timeout=5000)
            p.evaluate("act('/api/v1/details', { fields: {} }, 'Saved')")  # a write, lost
            p.wait_for_timeout(500)
            self.assertEqual([True, False], p.evaluate("[!!document.querySelector('#top .bar-off .band'), document.getElementById('toast').classList.contains('show')]"))   # the band alone says it
        finally:
            p.unroute("**/api/v1/**")
            p.evaluate("refresh()")
            p.wait_for_function("UI.offline === false", timeout=10000)

    def test_7g_a_long_kit_action_is_one_request_and_one_step(self):
        # the map made again, a kit carried and a pick of scene files take seconds. Their key says it is
        # working from the click (disabled, its words), stays so through a poll's redraw, and more clicks send nothing: three
        # clicks on the map's key sent three requests and made three undo steps. The files of one pick are one undo step, with
        # Undo on the note whatever their number.
        p, sent = self.page, []
        watch = lambda r: r.method == "POST" and "/api/v1/interview/" in r.url and sent.append(r.url.split("/api/v1/interview/")[1].split("?")[0])  # noqa: E731
        steps = lambda: p.evaluate("async () => (await (await fetch('/api/v1/history')).json()).steps.map((s) => s.id)")  # noqa: E731  the undo steps, newest first
        key = "(sel) => { const k = document.querySelector(sel); return k ? [k.disabled, k.getAttribute('aria-busy'), k.querySelector('.kk-words > .on').textContent.trim()] : null; }"   # the words seen
        first = p.evaluate("S.job")  # the application whose kit tests 7b and 7c made
        other = p.evaluate("S.jobs.find((j) => j.company === 'Delta Payments').id")  # test 7f's, with no kit
        p.on("request", watch)
        try:
            p.evaluate("UI.jobsMode = 'list'; go('jobs'); openApplication(S.job, 'interview'); UI.ivPart = 'map'; render()")
            p.wait_for_selector("[data-key=iv-remake]", timeout=30000)
            before = steps()
            p.click("[data-key=iv-remake]")
            self.assertEqual([True, "true", "Making…"], p.evaluate(key, "[data-key=iv-remake]"))  # at once
            p.evaluate("render()")  # a poll draws the tab again meanwhile
            self.assertEqual([True, "true", "Making…"], p.evaluate(key, "[data-key=iv-remake]"))
            self.assertTrue(p.evaluate(key, "[data-key=iv-scenes]")[0])  # the application's other kit keys wait with it
            for _ in range(2):  # more clicks while it works
                p.click("[data-key=iv-remake]", force=True)
            p.wait_for_function("!kitBusy(S.job)", timeout=60000)
            self.assertEqual(["kit"], sent)  # one request
            made = [s for s in steps() if s not in before]
            self.assertLessEqual(len(made), 1)  # and at most one step (none when the map came out the same)
            for s in made:
                p.evaluate("(id) => api('/api/v1/undo', { only: id })", s)
            sent.clear()
            p.evaluate("(jid) => { openApplication(jid, 'interview'); UI.ivPart = 'map'; render(); }", other)  # a carry into the application with no kit
            p.wait_for_selector("[data-key=iv-carry-from]", state="attached", timeout=30000)
            p.evaluate("(jid) => { const s = document.querySelector('[data-key=iv-carry-from]'); s.value = jid; s.dispatchEvent(new Event('change')); }", first)
            before = steps()
            row = "() => [...document.querySelectorAll('.ivpart .part-keys button')].map((k) => { const r = k.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.width)]; })"
            idle = p.evaluate(row)  # every key of the row, where it stands and how wide
            p.click("[data-key=iv-carry]")
            self.assertEqual([True, "true", "Bringing…"], p.evaluate(key, "[data-key=iv-carry]"))
            self.assertEqual(idle, p.evaluate(row))  # the working key keeps its width: the keys after it stayed (they moved 22 px)
            p.evaluate("render()")
            self.assertEqual([True, "true", "Bringing…"], p.evaluate(key, "[data-key=iv-carry]"))
            p.click("[data-key=iv-carry]", force=True)
            p.wait_for_function("!kitBusy(S.job)", timeout=120000)
            self.assertEqual(["carry"], sent)
            made = [s for s in steps() if s not in before]
            self.assertEqual(1, len(made))
            p.evaluate("(id) => api('/api/v1/undo', { only: id })", made[0])
            sent.clear()
            folder = self.tmp / "picked"  # two scene files picked at once
            folder.mkdir(exist_ok=True)
            (folder / "one.md").write_text("### X1. 첫 장면 / First\n\n**면접관** Hi?\n**해석** 안녕하세요?\n**나** Hello.\n**해석** 안녕하세요.\n", encoding="utf-8")
            (folder / "two.txt").write_text("### X2. 둘째 장면 / Second\n\n**면접관** Why?\n**해석** 왜요?\n**나** Because.\n**해석** 그래서요.\n", encoding="utf-8")
            p.evaluate("(jid) => { openApplication(jid, 'interview'); UI.ivPart = 'map'; UI.scenesFor = jid; render(); }", first)
            before = steps()
            p.set_input_files("#scenepick", [str(folder / "one.md"), str(folder / "two.txt")])
            p.wait_for_function("!kitBusy(S.job) && document.getElementById('toast').textContent.includes('scenes added')", timeout=120000)
            self.assertEqual(["scenes", "scenes"], sent)  # a request a file
            made = [s for s in steps() if s not in before]
            self.assertEqual(1, len(made))  # one step for the pick
            self.assertEqual(1, p.locator("#toast .toast-key").count())  # its Undo on the note
            p.click("#toast .toast-key")
            p.wait_for_function("(id) => !document.getElementById('toast').textContent.includes('scenes added')", arg=made[0], timeout=30000)
            self.assertEqual(before, steps())  # both files taken back
        finally:
            p.remove_listener("request", watch)
        p.evaluate("(jid) => openApplication(jid, 'interview')", first)  # as the later tests expect it
        p.wait_for_function("(jid) => S.job === jid", arg=first, timeout=10000)

    def test_7ga_an_undone_carry_asks_for_no_scripts_that_are_gone(self):
        # a kit carried into an application that had none, its scripts on screen, then the carry undone: the page asked for the
        # scripts' view of a kit that was gone (a 404 and an error in the console)
        p, bad = self.page, []
        first = p.evaluate("S.job")  # the application whose kit tests 7b and 7c made
        other = p.evaluate("S.jobs.find((j) => j.company === 'Delta Payments').id")  # test 7f's, with no kit
        watch = lambda r: "/interview/view" in r.url and r.status >= 400 and bad.append(r.status)  # noqa: E731
        p.evaluate("(jid) => { openApplication(jid, 'interview'); UI.ivPart = 'map'; render(); }", other)
        p.wait_for_selector("[data-key=iv-carry-from]", state="attached", timeout=30000)
        p.evaluate("(jid) => { const s = document.querySelector('[data-key=iv-carry-from]'); s.value = jid; s.dispatchEvent(new Event('change')); }", first)
        p.click("[data-key=iv-carry]")
        p.wait_for_function("!kitBusy(S.job) && !!(S.jobs.find((j) => j.id === S.job) || {}).kit", timeout=120000)
        step = p.evaluate("async () => (await (await fetch('/api/v1/history')).json()).steps[0].id")  # the carry's own step
        p.evaluate("UI.ivPart = 'search'; render()")
        p.wait_for_selector("#canvas .kit .kit-q", timeout=60000)  # its scripts on screen
        p.on("response", watch)
        try:
            p.evaluate("(id) => undoOnly(id)", step)
            p.wait_for_function("(jid) => !(S.jobs.find((j) => j.id === jid) || {}).kit", arg=other, timeout=30000)
            p.wait_for_selector("#canvas .ivpart .empty", timeout=30000)  # the tab says there is no kit
        finally:
            p.remove_listener("response", watch)
        self.assertEqual([], bad)
        p.evaluate("(jid) => openApplication(jid, 'interview')", first)  # as the later tests expect it
        p.wait_for_function("(jid) => S.job === jid", arg=first, timeout=10000)

    def test_7gb_a_pick_of_scene_files_says_each_reason_apart_and_names_a_few_numbers(self):
        # the note folded an empty file, a file of too many scenes and one of too long a scene into "held no scenes", and named
        # every number that changed (2,000 of them filled the screen): each reason now has its own words, three numbers are
        # named and the rest counted
        p = self.page
        first = p.evaluate("S.job")  # the application whose kit tests 7b and 7c made
        folder = self.tmp / "picked-apart"
        folder.mkdir(exist_ok=True)
        (folder / "empty.md").write_text("", encoding="utf-8")
        (folder / "plain.md").write_text("Words with no scene in them.\n", encoding="utf-8")
        (folder / "many.md").write_text("## Z. Many\n\n" + "".join(f"### Z{n}. q{n}\n\n**나** a{n}\n\n" for n in range(1, 1002)), encoding="utf-8")
        (folder / "long.md").write_text("## Z. Long\n\n### Z1. q\n\n**나** " + "x" * 50_001 + "\n", encoding="utf-8")
        (folder / "dup.md").write_text("## X. Again\n\n" + "".join(f"### X7. 다시 {n} / Again {n}\n\n**면접관** Hi {n}?\n**나** Hello {n}.\n\n" for n in range(1, 7)), encoding="utf-8")   # one number six times: five change
        p.evaluate("(jid) => { openApplication(jid, 'interview'); UI.ivPart = 'map'; UI.scenesFor = jid; render(); }", first)
        p.set_input_files("#scenepick", [str(folder / n) for n in ("empty.md", "plain.md", "many.md", "long.md", "dup.md")])
        p.wait_for_function("!kitBusy(S.job) && document.getElementById('toast').textContent.includes('scenes added')", timeout=120000)
        said = p.evaluate("document.getElementById('toast').textContent")
        for words in ("6 scenes added.", "1 file was empty.", "1 file held no scenes.", "1 file holds more than 1,000 scenes.",
                      "1 file has a scene longer than 50,000 characters."):
            self.assertIn(words, said)
        self.assertIn("Numbers changed so that none is used twice: X7 → X7-2, X7 → X7-3, X7 → X7-4 and 2 more.", said)
        p.click("#toast .toast-key")  # its Undo takes the pick back
        p.wait_for_function("() => !document.getElementById('toast').textContent.includes('scenes added')", timeout=30000)

    def test_7h_a_question_nothing_is_close_to_shows_its_best_three_and_a_row(self):
        # a question no script is close to (one word of three in any script) gets the warning on its best card, its best
        # three cards and one row that opens the rest; the board drew 24 unrelated cards over 13 screens
        p = self.page
        p.evaluate("go('interview'); UI.ivPart = 'search'; render()")
        p.wait_for_selector("#canvas .kit .kit-q", timeout=60000)
        p.wait_for_function("UI.kit && UI.kit.stamp === (ivKitData(openJob()) || {}).stamp", timeout=60000)  # the view made from the scripts as they are now
        p.wait_for_timeout(800)
        p.fill("#canvas .kit .kit-q", "로그 없는단어 xyzqq")  # "로그" is in many of test 7c's scripts, the rest in none
        p.press("#canvas .kit .kit-q", "Enter")
        p.wait_for_function("document.querySelectorAll('#canvas .kit-cards .kit-card').length > 0", timeout=20000)
        p.wait_for_timeout(1200)  # the board's later screens placed
        got = p.evaluate("""() => ({ cards: document.querySelectorAll('#canvas .kit-cards .kit-card').length, weak: !!document.querySelector('#canvas .kit-card.best .kit-weak'),
            more: ((document.querySelector('#canvas .kit-rank [data-more=weak]') || {}).textContent || '').trim() })""")
        self.assertEqual(3, got["cards"], got)
        self.assertTrue(got["weak"], got)  # said on the best card
        self.assertRegex(got["more"], r"^\d+ more scripts?$")  # the one row that holds the rest
        p.click("#canvas .kit-rank [data-more=weak]")
        p.wait_for_timeout(700)
        self.assertGreater(p.evaluate("document.querySelectorAll('#canvas .kit-cards .kit-card').length"), 3)  # the rest on the board, as for any question
        self.assertEqual(0, p.locator("#canvas .kit-rank [data-more=weak]").count())
        p.evaluate("document.querySelector('#canvas .kit .kit-home').click()")  # the contents again

    def test_7hb_a_question_nothing_matches_is_said_with_the_key_to_the_contents(self):
        # a kit with no script for questions without one: a question no word of which is in any script left the board blank
        # (586 px of nothing at 1440, none at all on a phone); it says so where the answers stand, with the key back to the
        # contents, and the list beside it, with nothing to list, is not drawn
        p = self.page
        p.evaluate("go('interview'); UI.ivPart = 'search'; render()")
        p.wait_for_selector("#canvas .kit .kit-q", timeout=60000)
        p.fill("#canvas .kit .kit-q", "zzzxqj qqxzv")
        p.press("#canvas .kit .kit-q", "Enter")
        p.wait_for_function("!!document.querySelector('#canvas .kit-cards .kit-none')", timeout=20000)
        got = p.evaluate("""() => { const none = document.querySelector('#canvas .kit-cards .kit-none'), key = none.querySelector('button');
            return { words: none.querySelector('h3').textContent, key: key.textContent.trim(), cards: document.querySelectorAll('#canvas .kit-cards .kit-card').length,
                     list: getComputedStyle(document.querySelector('#canvas .kit-rank')).visibility }; }""")
        self.assertEqual({"words": "No script fits this question.", "key": "Contents", "cards": 0, "list": "hidden"}, got)
        p.click("#canvas .kit-cards .kit-none button")
        p.wait_for_selector("#canvas .kit-toc", timeout=10000)  # the contents again
        self.assertEqual("", p.evaluate("document.querySelector('#canvas .kit .kit-q').value"))

    def test_7hc_a_korean_letter_typed_on_a_key_goes_to_the_question_box(self):
        # "type anywhere to ask" took a key whose name is one letter; an input method sends "Process" for a Korean letter, so
        # Hangul typed with the keyboard on one of the view's keys stayed there
        p = self.page
        p.evaluate("go('interview'); UI.ivPart = 'search'; render()")
        p.wait_for_selector("#canvas .kit .kit-home", timeout=60000)
        typed = """() => { const k = document.querySelector('#canvas .kit .kit-home'); k.focus();
            k.dispatchEvent(new KeyboardEvent('keydown', { key: 'Process', bubbles: true, cancelable: true }));
            return document.activeElement === document.querySelector('#canvas .kit .kit-q'); }"""
        self.assertTrue(p.evaluate(typed))

    def test_7hd_the_cautions_in_english_only_read_at_4_5_to_1(self):
        # English only: the Korean cautions under a script were dimmed by opacity and read at 2.6:1 (3.4:1 in the dark); in the
        # quiet ink they read at 4.5:1 or more, the label too
        p = self.page
        p.evaluate("go('interview'); UI.ivPart = 'search'; render()")
        p.wait_for_selector("#canvas .kit .kit-q", timeout=60000)
        audit = (ROOT / "tests" / "app" / "audit.js").read_text(encoding="utf-8")  # the layout measurer's contrast, as the walk runs it
        try:
            p.click("#canvas .kit [data-lang=en]")  # English only
            p.fill("#canvas .kit .kit-q", "자기소개")  # the example's script with a caution under it
            p.press("#canvas .kit .kit-q", "Enter")
            p.wait_for_function("!!document.querySelector('#canvas .kit-cards .kit-card .fld.note')", timeout=20000)
            p.evaluate("document.querySelector('#canvas .kit-cards .kit-card .fld.note').scrollIntoView({ block: 'center' })")   # in sight: the measurer reads what is drawn
            p.wait_for_timeout(300)
            faint = [f for f in p.evaluate(audit, []).get("contrast", []) if any(w in f["el"] for w in ("Caution", "주의", "1분을"))]   # its label and its words
            self.assertEqual([], faint)
        finally:
            p.click("#canvas .kit [data-lang=both]")
            p.evaluate("document.querySelector('#canvas .kit .kit-home').click()")  # the contents again

    def test_7i_a_board_card_s_day_is_never_cut(self):
        # a card's foot holds its day, the "+" of a next step and the move key: from 900 to 1300 px the board's columns are
        # 145 to 245 px inside, and the day gave way to the keys ("Since 11-…") while English keys left the card
        p = self.page
        foot = """() => [...document.querySelectorAll('.board .tcard .tfoot')].filter((f) => f.offsetParent).map((f) => {
            const day = f.querySelector('.when'), card = f.closest('.tcard').getBoundingClientRect();
            return { cut: !!day.textContent && day.scrollWidth > day.clientWidth + 0.5,
                     out: [...f.querySelectorAll('button')].some((k) => k.getBoundingClientRect().right > card.right + 0.5) }; })"""
        try:
            p.evaluate("UI.jobsMode = 'board'; go('jobs')")
            for w in (900, 1000, 1100, 1300, 1440):
                p.set_viewport_size({"width": w, "height": 900})
                p.wait_for_timeout(400)
                feet = p.evaluate(foot)
                self.assertTrue(feet, w)  # the cards are on the board
                self.assertEqual([], [f for f in feet if f["cut"] or f["out"]], w)  # every day whole, every key inside its card
        finally:
            p.set_viewport_size({"width": 1440, "height": 900})
            p.evaluate("UI.jobsMode = 'list'; render()")

    def test_7j_a_refused_day_keeps_its_note_through_a_redraw(self):
        # the timeline's days table: a day typed wrong is said under its field; the first poll's redraw took the note away and
        # left the words. The note stays with the words until a new try, with the keyboard in the field or not
        p = self.page
        note = "(k) => { const box = document.querySelector(`[data-key=\"${k}\"]`), n = box && box.closest('.dt-cell').querySelector('.fnote'); return [box ? box.value : null, n ? n.textContent : ''] }"
        try:
            p.evaluate("UI.jobsMode = 'timeline'; UI.editDays = true; go('jobs')")
            p.wait_for_selector(".daystable input[data-key^='dt-']", timeout=10000)
            key = p.evaluate("document.querySelector(\".daystable input[data-key^='dt-']\").dataset.key")
            p.fill(f'[data-key="{key}"]', "2026-13-01")  # no such day
            p.press(f'[data-key="{key}"]', "Tab")  # read as it is left
            p.wait_for_timeout(300)
            said = p.evaluate(note, key)
            self.assertEqual("2026-13-01", said[0])
            self.assertTrue(said[1])  # the note under it
            p.evaluate("redrawAll()")  # a poll's redraw, the keyboard still in the field
            p.wait_for_timeout(400)
            self.assertEqual(said, p.evaluate(note, key))
            p.evaluate("document.activeElement.blur(); redrawAll()")  # and with the keyboard elsewhere
            p.wait_for_timeout(400)
            self.assertEqual(said, p.evaluate(note, key))
            p.fill(f'[data-key="{key}"]', "2026-11-02")  # a new try takes the note away
            p.press(f'[data-key="{key}"]', "Tab")
            p.wait_for_timeout(600)
            self.assertEqual(["2026-11-02", ""], p.evaluate(note, key))
        finally:
            p.evaluate("UI.editDays = false; forget('dt-'); UI.jobsMode = 'list'; render()")

    def test_7k_the_documents_head_keeps_its_words_and_its_keys(self):
        # the Documents head from 1400 px cut its subtitle to one line with an ellipsis and kept its keys on one row
        # that ran past the head, the page sliding sideways in English; at 700 px the lock left its export group
        p = self.page
        jid = p.evaluate("S.job")
        role = p.evaluate("(jid) => S.jobs.find((j) => j.id === jid).role || ''", jid)
        head = """() => { const d = document.getElementById('dochead'), r = d.getBoundingClientRect(), s = d.querySelector('.viewhead > .sub');
            const keys = [...d.querySelectorAll('.viewhead button, .viewhead .toggle')].filter((k) => k.getBoundingClientRect().width > 0);
            return { cut: s.scrollWidth > s.clientWidth + 1 || s.scrollHeight > s.clientHeight + 1, whole: s.title === s.textContent,
                     out: keys.filter((k) => k.getBoundingClientRect().right > r.right + 0.5).map((k) => k.textContent),
                     wide: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }"""
        try:
            p.evaluate("(jid) => act('/api/v1/tracker/edit', { job: jid, role: 'Senior Platform Engineer, Deployment and Reliability' })", jid)   # a role as long as postings have
            p.evaluate("go('documents')")
            for w in (700, 1000, 1400, 1440, 1600):
                p.set_viewport_size({"width": w, "height": 900})
                for doc in ("resume", "cover", "deck"):
                    p.evaluate(f"UI.doc = '{doc}'; UI.sel = null; render()")
                    p.wait_for_timeout(350)
                    got = p.evaluate(head)
                    self.assertEqual({"cut": False, "whole": True, "out": [], "wide": 0}, got, (w, doc))  # its words whole, every key inside, no sideways scroll
        finally:
            p.set_viewport_size({"width": 1440, "height": 900})
            p.evaluate("([jid, role]) => act('/api/v1/tracker/edit', { job: jid, role })", [jid, role])
            p.evaluate("UI.doc = 'resume'; go('jobs')")

    def test_7l_a_round_changed_in_another_window_is_never_written_over(self):
        # two windows edit one round's notes: the first saves, the second (its form opened before that save, a poll since
        # drawing the first one's notes under the words it then types) saved over them and said "Round kept.". Now the
        # second is refused in words and its form is drawn again from the round as it is
        p = self.page
        jid = p.evaluate("S.job")
        p.evaluate("(jid) => act('/api/v1/tracker/round', { job: jid, kind: 'first', at: '2026-11-20' })", jid)
        rid = p.evaluate("(jid) => S.jobs.find((j) => j.id === jid).rounds.slice(-1)[0].id", jid)
        notes = f'[data-key="i-{jid}-{rid}-notes"]'
        second = p.context.new_page()
        try:
            second.goto(self.base.rstrip("/") + "/?lang=en")
            second.wait_for_function("typeof S !== 'undefined' && S && S.jobs !== undefined", timeout=30000)
            for w in (p, second):  # both windows open the round's form
                w.evaluate("(jid) => { go('jobs'); openApplication(jid, 'progress'); }", jid)
                w.wait_for_selector(".round .round-h button.btn", timeout=10000)
                w.click(".round .round-h button.btn")
                w.wait_for_selector(notes, timeout=5000)
            p.fill(notes, "words of the first window")
            p.click(".round-form button[type=submit]")
            p.wait_for_function("(jid) => !UI.roundEdit", arg=jid, timeout=10000)  # kept, the form closed
            second.evaluate("refresh()")  # the second window's poll: its form now shows the first window's notes
            second.wait_for_timeout(600)
            second.fill(notes, "words of the second window")
            second.click(".round-form button[type=submit]")
            second.wait_for_timeout(1200)
            self.assertIn("This round was changed in another window", second.evaluate("document.getElementById('toast').textContent"))
            self.assertEqual("words of the first window", second.evaluate(f"document.querySelector('{notes}').value"))  # drawn again from the round as it is
            kept = p.evaluate("async ([jid, rid]) => (await (await fetch('/api/v1/state')).json()).jobs.find((j) => j.id === jid).rounds.find((r) => r.id === rid).notes", [jid, rid])
            self.assertEqual("words of the first window", kept)  # nothing written over them
        finally:
            second.close()
            p.evaluate("([jid, rid]) => act('/api/v1/tracker/round', { job: jid, id: rid, remove: true })", [jid, rid])
            p.evaluate("UI.roundEdit = null; forget('i-'); go('jobs')")

    def test_7m_one_day_s_applications_are_listed_the_newest_first(self):
        # the applications added on one day stood oldest first in the list (the day alone was compared), so a job just added
        # landed under the ones before it; test 6's and test 7f's were added on this run's day
        p = self.page
        p.evaluate("UI.jobsMode = 'list'; go('jobs')")
        p.wait_for_selector(".joblist .jobrow", timeout=10000)
        got = p.evaluate("""() => { const open = S.jobs.filter((j) => j.stage !== 'result');
            const day = (j) => [j.stage, j.created].join();
            const same = open.filter((j) => open.some((k) => k !== j && day(k) === day(j)));   // the ones sharing a stage and a day with another
            const rows = [...document.querySelectorAll('.joblist .jobrow')].map((r) => r.textContent);
            const at = (j) => rows.findIndex((w) => w.includes(j.company || j.role));
            return { n: same.length, listed: [...same].sort((a, b) => at(a) - at(b)).map((j) => j.seq), newest: [...same].sort((a, b) => b.seq - a.seq).map((j) => j.seq) }; }""")
        self.assertGreaterEqual(got["n"], 2)  # two of one day to order
        self.assertEqual(got["newest"], got["listed"])  # listed by when they were added, the newest first

    def test_7n_the_applications_list_is_one_tab_stop(self):
        # every row of the list took Tab, so the keyboard crossed 29 of them before the open application's tabs; now
        # the list is one stop, as the tabs are: the arrows move along it and Enter opens a row
        p = self.page
        opened = p.evaluate("S.job")
        extra = None if p.evaluate("S.jobs.length") > 1 else p.evaluate("async (text) => (await act('/api/v1/jobs', { company: 'Delta Labs', role: 'SRE', posting: text })).job", POSTING.read_text(encoding="utf-8"))   # two rows at least
        if extra:
            p.evaluate("(jid) => openApplication(jid, 'fit')", opened)  # the first one in view again
        p.evaluate("UI.jobsMode = 'list'; go('jobs')")
        p.wait_for_function("() => document.querySelectorAll('.joblist .jobrow').length > 1", timeout=10000)
        self.assertEqual(1, p.evaluate("[...document.querySelectorAll('.joblist .jobrow')].filter((r) => r.tabIndex === 0).length"))  # one row takes Tab
        p.focus('.joblist .jobrow[tabindex="0"]')
        start = p.evaluate("document.activeElement.dataset.key")
        p.keyboard.press("Home")  # the first row
        first = p.evaluate("document.activeElement.dataset.key")
        p.keyboard.press("ArrowDown")  # the next one
        nxt = p.evaluate("document.activeElement.dataset.key")
        self.assertNotEqual(first, nxt)  # the keyboard moved along the list
        self.assertTrue(first.startswith("jl-") and nxt.startswith("jl-"), (start, first, nxt))
        self.assertEqual(opened, p.evaluate("S.job"))  # moving opens nothing
        p.keyboard.press("Enter")  # this one opens
        p.wait_for_function("(k) => S.job === k.slice(3)", arg=nxt, timeout=10000)
        p.evaluate("(jid) => openApplication(jid, 'fit')", opened)  # as the tests before had it
        p.wait_for_function("(jid) => S.job === jid", arg=opened, timeout=10000)
        if extra:  # the row this test added goes
            p.evaluate("(jid) => act('/api/v1/jobs/remove', { job: jid })", extra)

    def test_7r_a_talk_s_minutes_go_as_typed(self):
        # the talk's form sent 30 for a minutes box holding 0, kept without a word while 9999 was refused: it sends what was
        # typed, and the minutes' own words say why it was not kept; an empty box keeps no minutes (the usual length)
        p = self.page
        jid = p.evaluate("S.job")
        got = p.evaluate("""(jid) => { UI.talkDraft = UI.talkDraft || {}; const kept = UI.talkDraft[jid];
            const sent = (m) => { UI.talkDraft[jid] = { topics: '소개', minutes: m, when: '', format: '', request: '' }; return talkBrief(jid).minutes; };
            const out = [sent('0'), sent(''), sent('30.5'), sent('45')];
            if (kept) UI.talkDraft[jid] = kept; else delete UI.talkDraft[jid];
            return out; }""", jid)
        self.assertEqual([0, None, 30.5, 45], got)
        refused = p.evaluate("(jid) => act('/api/v1/interview/talk/brief', { job: jid, brief: { topics: [{ title: '소개' }], minutes: 0 } })", jid)
        self.assertIsNone(refused)  # not kept
        p.wait_for_function("document.getElementById('toast').textContent.includes('A talk lasts 5 to 120 minutes, in whole minutes.')", timeout=10000)

    def test_7r_a_long_name_with_no_space_wraps_in_the_application_s_head(self):
        # a company of 28 Hangul letters with no space made the head's name 514 px wide on a 390 px phone and the whole page
        # scrolled 201 px sideways; at 1440 px a 56-letter one scrolled it 10 px
        p = self.page
        jid = p.evaluate("S.job")
        was = p.evaluate("(jid) => { const j = S.jobs.find((x) => x.id === jid); return [j.company || '', j.role || '']; }", jid)
        wide = "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"
        try:
            for company, w, h in (("가나다라마바사" * 4, 390, 844), ("가나다라마바사" * 8, 1440, 900)):
                p.evaluate("([jid, co]) => act('/api/v1/tracker/edit', { job: jid, company: co, role: 'Supercalifragilisticexpialidocious' + 'Engineer' })", [jid, company])
                p.set_viewport_size({"width": w, "height": h})
                for tab in ("fit", "progress"):
                    p.evaluate("([jid, tab]) => { UI.jobsMode = 'list'; go('jobs'); openApplication(jid, tab); }", [jid, tab])
                    p.wait_for_timeout(400)
                    self.assertEqual(0, p.evaluate(wide), (w, tab))  # no sideways scroll
                    name = p.evaluate("() => { const r = document.querySelector('.jd-title h2').getBoundingClientRect(); return r.right; }")
                    self.assertLessEqual(name, w)  # the name inside the window
        finally:
            p.set_viewport_size({"width": 1440, "height": 900})
            p.evaluate("([jid, co, ro]) => act('/api/v1/tracker/edit', { job: jid, company: co, role: ro })", [jid, was[0], was[1]])
            p.evaluate("(jid) => openApplication(jid, 'fit')", jid)

    def test_7s_the_documents_head_is_one_height_on_every_tab(self):
        # on a phone the head was 371 to 508 px on the resume's tab and 213 to 296 on the letter's, the document under the
        # first screen; on a wide window the letter's tab with no letter kept a row holding only a state at its right end
        p = self.page
        jid = p.evaluate("S.job")
        head = """() => { const d = document.getElementById('dochead');
            return { h: Math.round(d.getBoundingClientRect().height), keys: [...d.querySelectorAll('.docacts > button, .docacts > .expgrp > button')].filter((k) => k.getBoundingClientRect().width).map((k) => k.dataset.key || k.className),
                     tabs: Math.round(d.querySelector('.doctools .seg').getBoundingClientRect().top), wide: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }"""
        try:
            p.evaluate("(jid) => act('/api/v1/jobs/select', { job: jid }).then(() => { UI.doc = 'resume'; UI.mode = 'live'; go('documents'); })", jid)
            p.wait_for_timeout(1200)
            for w, h in ((390, 844), (700, 900), (1000, 900), (1440, 900)):
                p.set_viewport_size({"width": w, "height": h})
                got = []
                for doc in ("resume", "cover", "deck"):
                    p.evaluate(f"UI.doc = '{doc}'; UI.sel = null; render()")
                    p.wait_for_timeout(350)
                    got.append(p.evaluate(head))
                self.assertEqual(1, len({g["h"] for g in got}), (w, [g["h"] for g in got]))  # one height on every tab
                self.assertEqual([0, 0, 0], [g["wide"] for g in got], w)
                self.assertTrue(all("doc-make" in g["keys"] for g in got), (w, got))  # the edition's keys on the letter's tab too
                if w <= 1100:
                    self.assertTrue(all(g["keys"][0] == "doc-options" for g in got), (w, got))  # its switches and secondary keys behind one key
            p.set_viewport_size({"width": 390, "height": 844})
            p.evaluate("UI.doc = 'resume'; render()")
            p.wait_for_timeout(350)
            self.assertLess(p.evaluate(head)["h"], 300)  # the head leaves the first screen to the document
            tabs = p.evaluate(head)["tabs"]
            p.click("[data-key=doc-options]")
            p.wait_for_selector("#docopts", timeout=5000)
            self.assertEqual(tabs, p.evaluate(head)["tabs"])  # opened under the tabs: they never move
            self.assertTrue(p.evaluate("!!document.querySelector('#docopts .toggle')"))  # the switches are there
            p.keyboard.press("Escape")
            p.wait_for_timeout(300)
            self.assertFalse(p.evaluate("!!document.getElementById('docopts')"))
            self.assertEqual("doc-options", p.evaluate("document.activeElement && document.activeElement.dataset.key"))  # the keyboard back on its key
        finally:
            p.set_viewport_size({"width": 1440, "height": 900})
            p.evaluate("UI.docOpts = false; UI.doc = 'resume'; go('jobs')")

    def test_7t_a_failed_build_says_its_cause_in_words_with_a_note(self):
        # the band read "The documents could not be made. Cannot find module 'docx'" (the engine's English after the page's
        # words), no note came, and the blind edition's switch went back to off by itself
        p = self.page
        got = p.evaluate("""() => {
            const detail = "Cannot find module 'docx'", ed = edition().id, lang = docLang();
            const b = band('build_failed', { detail }).querySelector('p');
            const before = { ...S, tasks: { ...S.tasks, ['build:' + ed]: { state: 'running', run: 7 } } };
            const now = { ...S, tasks: { ...S.tasks, ['build:' + ed]: { state: 'error', run: 7, error: { code: 'build_failed', detail } } } };
            UI.blindAsk = { key: ed + '|' + lang, on: true };
            noteEnded(before, now);
            const n = document.getElementById('toast');
            return { band: b.textContent, hover: b.title, note: n.classList.contains('show') ? n.innerText.replace(/\\s+/g, ' ') : '', kind: n.dataset.kind, asked: UI.blindAsk }; }""")
        p.evaluate("clearTimeout(toast.tm); document.getElementById('toast').classList.remove('show', 'keyed')")
        self.assertEqual("The documents could not be made. A part of the typesetting tools is missing on this PC.", got["band"])  # in words
        self.assertEqual("Cannot find module 'docx'", got["hover"])  # the engine's own on hover
        self.assertIn("The blind edition's switch went back", got["note"])  # a note, saying why the switch went back
        self.assertIn("A part of the typesetting tools is missing on this PC.", got["note"])
        self.assertNotIn("Cannot find module", got["note"])
        self.assertEqual("bad", got["kind"])
        self.assertIsNone(got["asked"])  # said once

    def test_7u_an_application_with_no_company_says_so_and_leads_to_its_field(self):
        # a posting that named no company gave an application whose role stood as its name in the list, the board and the
        # head, the Progress tab's company box empty, and nothing that said a name was missing
        p = self.page
        jid = p.evaluate("S.job")
        was = p.evaluate("(jid) => S.jobs.find((x) => x.id === jid).company || ''", jid)
        try:
            p.evaluate("(jid) => act('/api/v1/tracker/edit', { job: jid, company: '' })", jid)
            p.evaluate("(jid) => { UI.jobsMode = 'list'; go('jobs'); openApplication(jid, 'fit'); }", jid)
            p.wait_for_timeout(500)
            got = p.evaluate("""(jid) => { const row = document.querySelector(`[data-key="jl-${jid}"] .co`), h2 = document.querySelector('.jd-title h2');
                return { row: row.textContent, missing: row.classList.contains('missing'), head: h2.textContent, key: !!h2.querySelector('[data-key=jd-company]'),
                         role: (document.querySelector('.jd-title .ro') || {}).textContent || '' }; }""", jid)
            self.assertEqual({"row": "No company name", "missing": True, "head": "No company name", "key": True}, {k: got[k] for k in ("row", "missing", "head", "key")})
            self.assertTrue(got["role"])  # the role on its own line, as any application's
            p.click("[data-key=jd-company]")  # the missing name opens the field that takes it
            p.wait_for_timeout(500)
            self.assertEqual(f"p-{jid}-company", p.evaluate("document.activeElement && document.activeElement.dataset.key"))
            self.assertEqual("progress", p.evaluate("UI.jobTab"))
        finally:
            p.evaluate("([jid, co]) => act('/api/v1/tracker/edit', { job: jid, company: co })", [jid, was])
            p.evaluate("(jid) => openApplication(jid, 'fit')", jid)

    def test_7v_an_opened_fact_on_a_phone_reads_before_its_keys(self):
        # on a phone an opened fact showed its keys between its title and its own words, and the tap left its whole
        # title underlined (a hover stays where a finger last was)
        p = self.page
        try:
            p.set_viewport_size({"width": 390, "height": 844})
            p.evaluate("UI.filter = 'kept'; UI.factQuery = ''; UI.factKind = ''; UI.factPage = 0; go('profile')")
            p.wait_for_timeout(800)
            cid = p.evaluate("""() => { const r = factRows().filter((x) => x.status === 'accepted').find((x) => String(x.statement || '').trim() && String(x.statement).trim() !== String(x.title || '').trim());
                return r ? r.cid : null; }""")
            self.assertTrue(cid)
            p.evaluate("(cid) => { UI.factOpen = cid; render(); }", cid)
            p.wait_for_timeout(400)
            row = p.locator(".factlist .fact.open > .fact-row")
            row.hover()  # the pointer, or a finger's last place, over the open row
            got = p.evaluate("""() => { const f = document.querySelector('.factlist .fact.open');
                return { body: Math.round(f.querySelector(':scope > .fact-body').getBoundingClientRect().top), keys: Math.round(f.querySelector(':scope > .acts').getBoundingClientRect().top),
                         line: getComputedStyle(f.querySelector('.fact-t')).textDecorationLine }; }""")
            self.assertLess(got["body"], got["keys"])  # its words first, then Keep, Edit and Drop
            self.assertEqual("none", got["line"])  # an open fact's title is not underlined
        finally:
            p.set_viewport_size({"width": 1440, "height": 900})
            p.evaluate("UI.factOpen = null; render()")

    def test_7w_a_phone_s_timeline_day_is_one_step_a_row_one_rhythm_apart(self):
        # a day of many applications wrapped two to a row here and one there, and 44 px keys around one line or two set
        # their words 21 and 31 px apart
        p = self.page
        opened = p.evaluate("S.job")
        extra = [p.evaluate("async ([text, co]) => (await act('/api/v1/jobs', { company: co, role: 'SRE', posting: text })).job", [POSTING.read_text(encoding="utf-8"), co])
                 for co in ("Ab", "Cd", "Epsilon Works International Holdings and Partners of the Northern Region")]   # two short names that shared a row, and one that wraps
        try:
            p.set_viewport_size({"width": 390, "height": 844})
            p.evaluate("UI.jobsMode = 'timeline'; UI.editDays = false; go('jobs')")
            p.wait_for_selector(".timeline .tl-day", timeout=10000)
            got = p.evaluate("""() => { const d = [...document.querySelectorAll('.timeline .tl-day')].sort((a, b) => b.querySelectorAll('.tl-ev').length - a.querySelectorAll('.tl-ev').length)[0];
                const evs = [...d.querySelectorAll('.tl-ev')].map((e) => { const r = e.getBoundingClientRect(), g = document.createRange(); g.selectNodeContents(e);
                  const tr = [...g.getClientRects()].filter((x) => x.width > 1); return { top: r.top, h: r.height, a: Math.min(...tr.map((x) => x.top)), b: Math.max(...tr.map((x) => x.bottom)) }; });
                const gaps = []; for (let i = 1; i < evs.length; i++) gaps.push(Math.round(evs[i].a - evs[i - 1].b));
                return { n: evs.length, rows: new Set(evs.map((e) => Math.round(e.top))).size, gaps, low: Math.min(...evs.map((e) => e.h)) }; }""")
            self.assertGreaterEqual(got["n"], 2, got)  # a day with more than one step to set
            self.assertEqual(got["n"], got["rows"], got)  # one step a row
            self.assertLessEqual(max(got["gaps"]) - min(got["gaps"]), 2, got)  # their words one rhythm apart
            self.assertGreaterEqual(got["low"], 44, got)  # each still a thumb's key
        finally:
            p.set_viewport_size({"width": 1440, "height": 900})
            for jid in extra:  # the rows this test added go
                p.evaluate("(jid) => act('/api/v1/jobs/remove', { job: jid })", jid)
            p.evaluate("(jid) => { UI.jobsMode = 'list'; openApplication(jid, 'fit'); }", opened)

    def test_7x_a_passed_interview_asks_for_its_result_until_something_is_written_about_it(self):
        # Make's Next line kept "Passed, write the result" beside a step that waits for the offer, for as long as the
        # application stood in its interview stage, with how the interview went already written on its round
        p = self.page
        opened = p.evaluate("S.job")
        jid = p.evaluate("async (text) => (await act('/api/v1/jobs', { company: 'Waits For Offer', role: 'SRE', posting: text })).job", POSTING.read_text(encoding="utf-8"))
        day = lambda back: (datetime.date.today() - datetime.timedelta(days=back)).isoformat()  # noqa: E731  a day before today
        asks = lambda: p.evaluate("""(jid) => { const all = S.jobs; S.jobs = all.filter((x) => x.id === jid);   // this application alone in the head
            try { return !!heroCard().querySelector('.until.past'); } finally { S.jobs = all; } }""", jid)  # noqa: E731
        round_ = lambda **kw: p.evaluate("(b) => act('/api/v1/tracker/round', b)", {"job": jid, **kw})["round"]["id"]  # noqa: E731
        try:
            p.evaluate("(b) => act('/api/v1/tracker/edit', b)", {"job": jid, "stage": "interview", "date": day(9), "next": "Waiting for the written offer"})
            self.assertTrue(asks())  # its day passed and nothing is written
            first = round_(kind="first", at=day(9) + "T14:00")
            self.assertTrue(asks())  # a round with no words says nothing yet
            round_(id=first, notes="Went well")
            self.assertFalse(asks())  # written: the line says the next step only
            second = round_(kind="second", at=day(2) + "T10:00")
            self.assertTrue(asks())  # a later one passed with nothing written: asked again
            round_(id=second, asked="When can you start?")
            self.assertFalse(asks())
        finally:
            p.evaluate("(jid) => act('/api/v1/jobs/remove', { job: jid })", jid)
            p.evaluate("(jid) => { UI.jobsMode = 'list'; openApplication(jid, 'fit'); }", opened)

    def test_8_no_page_errors(self):
        self.assertEqual([], self.errors)


if __name__ == "__main__":
    unittest.main(verbosity=2)
