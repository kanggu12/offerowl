"""A browser walk through the panel's six steps on the fictional example, with the agent off (backend none), then the
agent's own states with the stand-in. At every state it measures the page (tests/app/audit.js) at 1440x900 and
2560x1440, light and dark, Korean and English, and keeps a screenshot of each.

    python3 tests/app/walk.py --out DIR [--no-render] [--keep]

--no-render skips step 4's typesetting (the one heavy part: it renders in the container). The panel runs on a free
port with a workspace of its own in a temporary folder, a fake home whose `claude` is the stand-in
(apps/panel/standin.py) with a fictional account, and no network. Exit 0 when every measure is zero.
The last line is the verdict: "walk: N states x M views, overflow 0, truncated 0, overlap 0, markup 0, paths 0".
"""
import argparse  # the command line
import json  # the report
import os  # environment
import pathlib  # paths
import shutil  # the temporary folder
import subprocess  # the panel's server
import sys  # the interpreter
import tempfile  # the temporary folder
import time  # waiting
from playwright.sync_api import sync_playwright  # the browser

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
sys.path.insert(0, str(ROOT))  # apps/ is found from here
from apps.panel import standin  # noqa: E402  the stand-in agent (usage address)

AUDIT = (ROOT / "tests" / "app" / "audit.js").read_text(encoding="utf-8")  # the in-page measure
SAMPLE = ROOT / "examples" / "sample_ko.json"  # the fictional example
POSTING = ROOT / "tests" / "app" / "fixtures" / "posting_ko.md"  # a fictional posting
NOTES = ROOT / "tests" / "app" / "fixtures" / "notes_ko.txt"  # fictional notes
VIEWS = [(1440, 900), (2560, 1440)]  # the two window sizes of the brief
THEMES = ("light", "dark")  # both looks are measured
LANGS = ("ko", "en")  # both languages are measured
NAMES = [SAMPLE.name, NOTES.name]  # the person's own file names, allowed on screen


def fake_home(tmp: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path]:
    """A home with a fictional Claude Code login and a `claude` that is the stand-in. Returns (home, bin folder)."""
    home, bin_ = tmp / "home", tmp / "bin"  # a HOME and a PATH folder of the walk's own
    (home / ".claude").mkdir(parents=True)  # where Claude Code keeps its login
    bin_.mkdir()  # the fake CLI goes here
    cred = {"claudeAiOauth": {"accessToken": "stand-in-token", "expiresAt": int((time.time() + 86400) * 1000),  # a day ahead, so usage is read
                              "subscriptionType": "pro", "rateLimitTier": "default_claude_pro"}}  # fictional
    (home / ".claude" / ".credentials.json").write_text(json.dumps(cred), encoding="utf-8")  # the card reads plan and token here
    script = bin_ / "claude"  # the stand-in CLI
    # a shell script that hands every call to standin.py
    script.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{ROOT / "apps" / "panel" / "standin.py"}" claude "$@"\n', encoding="utf-8")
    script.chmod(0o755)  # PATH lookups need it executable
    return home, bin_  # for the panel's environment


PLANTED = """<!doctype html><meta charset=utf-8><body style="margin:0;font:13px sans-serif">
<div style="width:80px;overflow:hidden;white-space:nowrap">a line far too long for its narrow box</div>
<div style="width:90px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">an ellipsis cuts this one short</div>
<div style="position:relative;height:30px"><span style="position:absolute;left:0">overlapping words</span><span style="position:absolute;left:10px">here too</span></div>
<p>a raw ==mark== left in</p><p>saved in /root/secret/folder by python3 tool.py</p></body>"""  # one defect of each kind


def audit_selftest(page) -> dict:
    """The audit on a page with one planted defect of each kind: every count must be above zero."""
    page.set_content(PLANTED)  # the planted page (no panel, no CSP)
    found = page.evaluate(AUDIT, [])  # no file names allowed here
    return {k: len(found[k]) for k in ("overflow", "truncated", "overlap", "markup", "paths")}  # one count per kind


class Walk:
    """The browser and the panel, and what was measured."""

    def __init__(self, page, out: pathlib.Path, base: str):  # what every step of the walk needs
        self.page, self.out, self.base = page, out, base  # the tab, the screenshots' folder, the panel's address
        self.report = []  # one entry per state and view
        self.n = 0  # the state counter

    def state(self):
        """The panel's state, as the page has it."""
        return self.page.evaluate("S")  # the page's own copy, as last drawn

    def wait(self, cond_js: str, timeout: float = 60):
        """Wait until a condition on the page's state holds (polling the page's own S)."""
        self.page.wait_for_function(cond_js, timeout=timeout * 1000, polling=250)  # Playwright counts milliseconds

    def view(self, lang: str, theme: str, w: int, h: int):
        """Switch the page to one language, theme and size without reloading (as a person would)."""
        self.page.set_viewport_size({"width": w, "height": h})  # the window size
        self.page.evaluate("([l, t]) => { setLang(l); localStorage.setItem('offerowl-theme', t); applyTheme(t); render();"  # the page's own switches
                           " const c = document.querySelector('.card.step.open'); if (c) c.scrollIntoView({ block: 'nearest' }); }", [lang, theme])
        self.page.wait_for_timeout(350)  # transitions settle; the open step is in view, as after a click

    def shoot(self, name: str):
        """Measure and keep a screenshot of the state in every view."""
        self.n += 1  # the state's number in the file names
        for lang in LANGS:  # every language
            for theme in THEMES:  # every look
                for w, h in VIEWS:  # every window size
                    self.view(lang, theme, w, h)  # the page as that person would see it
                    found = self.page.evaluate(AUDIT, NAMES)  # the in-page measure
                    file = self.out / f"{self.n:02d}_{name}_{lang}_{theme}_{w}x{h}.png"  # numbered, so the files sort in walk order
                    self.page.screenshot(path=str(file))  # kept for the eye's check
                    counts = {k: len(found[k]) for k in ("overflow", "truncated", "overlap", "markup", "paths")}  # one number per kind
                    self.report.append({"state": name, "lang": lang, "theme": theme, "size": f"{w}x{h}", "texts": found["texts"],  # one row per view
                                        **counts, "details": {k: found[k][:6] for k in counts if found[k]}})  # a few examples of each
                    bad = {k: v for k, v in counts.items() if v}  # only the kinds found
                    print(f"{self.n:02d} {name:22} {lang} {theme:5} {w}x{h}  texts {found['texts']:4}  " +  # one line per view as it runs
                          (" ".join(f"{k} {v}" for k, v in bad.items()) or "clean"), flush=True)
        self.view("ko", "light", 1440, 900)  # back to the walk's own view

    def click(self, selector: str):  # a click, then time for the redraw
        self.page.click(selector)  # as a person clicks
        self.page.wait_for_timeout(400)  # the answer arrives and the page redraws


def main() -> int:  # 0 only when nothing was found
    ap = argparse.ArgumentParser()  # the options of the docstring
    ap.add_argument("--out", required=True, type=pathlib.Path, help="where the screenshots and report.json go")  # always named
    ap.add_argument("--no-render", action="store_true", help="skip the typesetting of step 4")  # a quick walk
    ap.add_argument("--keep", action="store_true", help="keep the temporary workspace")  # for looking into a failed walk
    a = ap.parse_args()  # the options
    a.out.mkdir(parents=True, exist_ok=True)  # a new folder is fine
    for old in a.out.glob("*.png"):  # pictures from an earlier walk
        old.unlink()  # the last walk's pictures
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-walk-"))  # data, home, desktop
    home, bin_ = fake_home(tmp)  # the fictional login and the stand-in CLI
    usage = standin.serve(0)  # the plan's usage address for the fictional account
    env = {**os.environ, "HOME": str(home), "PATH": f"{bin_}{os.pathsep}{os.environ['PATH']}",  # the fake claude is found first
           "OFFEROWL_PANEL_BACKEND": "none", "OFFEROWL_DESKTOP": str(tmp / "Desktop"),
           "OFFEROWL_USAGE_URL": f"http://127.0.0.1:{usage.server_address[1]}/api/oauth/usage",
           "OFFEROWL_CPUS": os.environ.get("OFFEROWL_CPUS", "4"), "PYTHONDONTWRITEBYTECODE": "1"}  # the panel's world
    env.pop("OFFEROWL_PANEL_AGENT", None)  # the agent goes through the fake claude, not the shortcut
    # the panel as its own process, on a free port
    srv = subprocess.Popen([sys.executable, str(ROOT / "apps" / "panel" / "server.py"), "--port", "0", "--data", str(tmp / "data")],
                           env=env, stdout=subprocess.PIPE, text=True)  # its first printed line is the address
    base = srv.stdout.readline().strip()  # its address
    started = time.time()  # for the report's seconds
    try:  # the panel and the stand-in stop whatever happens
        with sync_playwright() as pw:  # the browser driver
            browser = pw.chromium.launch()  # headless: no window on the desktop
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR", accept_downloads=False,  # a Korean browser
                                      bypass_csp=True)  # the waits evaluate their conditions; the panel itself allows no eval
            page = ctx.new_page()  # one tab for the whole walk
            errors = []  # script errors fail the walk too
            page.on("pageerror", lambda e: errors.append(str(e)))  # uncaught exceptions
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)  # console.error lines
            page.on("dialog", lambda d: d.accept())  # the lock's question: yes
            planted = audit_selftest(page)  # the measure finds what it measures
            print("audit self-test on planted defects:", planted, flush=True)  # the counts, for the log
            if not all(planted.values()):  # a kind it failed to find
                raise SystemExit("the audit missed a planted defect: " + json.dumps(planted))  # a blind measure proves nothing
            page.goto(base + "?lang=ko")  # the panel, in Korean first
            w = Walk(page, a.out, base)  # the measuring helper
            w.wait("typeof S !== 'undefined' && S && S.agent && S.agent.state !== 'checking'")  # the first state, the agent known
            w.shoot("first_run")  # the guide band, every step not started, the agent off

            # 1. add material: the example profile, as a file picked
            page.set_input_files("#filepick", str(SAMPLE))  # the hidden file input the buttons click
            w.wait("S.tasks.ingest && S.tasks.ingest.state === 'done'")  # the page asks to read it at once
            page.evaluate("openStep(1)")  # the step card open for the shot
            w.shoot("1_material")  # the material listed and read

            # 2. confirm facts: keep one, edit one, drop one, then keep the rest
            page.evaluate("openStep(2)")  # the facts step
            w.shoot("2_facts_to_confirm")  # every fact still to confirm
            first = page.locator(".fact").first  # the first fact in the list
            first.locator("button.keep").click(); page.wait_for_timeout(400)  # keep it, then the redraw
            page.locator(".fact").nth(1).locator(".facts-acts button").nth(1).click(); page.wait_for_timeout(300)  # Edit
            title = page.locator(".fact.editing input").first  # the title field of the open edit
            title.fill(title.input_value() + " (팀 공용)")  # typed, not saved
            w.shoot("2_editing")  # an edit open, with typing in it
            page.locator(".fact.editing button:not(.pen)").click(); page.wait_for_timeout(400)  # cancel: the example stays whole for the build
            page.locator(".fact").nth(1).locator("button.dropbtn").click(); page.wait_for_timeout(500)  # drop one
            page.locator("#undo").click(); page.wait_for_timeout(500)  # the drop taken back
            page.evaluate("api('/api/facts/keep_all', {})"); page.wait_for_timeout(600)  # keep the rest, as the main button does
            page.evaluate("UI.filter = 'kept'; render()")  # the kept list in view
            w.shoot("2_facts_kept")  # every fact kept

            # 3. add a job: the fictional posting
            page.evaluate("openStep(3)")  # the job step
            page.fill("[data-key=j-company]", "감마클라우드")  # a fictional company
            page.fill("[data-key=j-role]", "백엔드 플랫폼 엔지니어")  # its role
            page.fill("[data-key=j-posting]", POSTING.read_text(encoding="utf-8"))  # the posting, pasted
            w.shoot("3_job_form")  # the form filled in
            page.locator("#step3 [data-main]").click()  # the step's main button adds it
            w.wait("S.jobs.length === 1 && S.tasks['analyze:' + S.job] && S.tasks['analyze:' + S.job].state !== 'running'")  # the analysis ended
            w.shoot("3_job_added_agent_off")  # the analysis needs the agent: said so, with one fix

            # 4. make documents (the heavy part: typesetting in the container)
            page.evaluate("openStep(4)")  # the documents step
            w.shoot("4_before")  # nothing made yet
            if not a.no_render:  # --no-render skips the typesetting
                page.locator("#step4 [data-main]").click()  # make the documents
                w.wait("S.tasks['build:' + S.job] && S.tasks['build:' + S.job].state !== 'running'", timeout=900)  # typesetting takes minutes
                st = w.state()  # the build's outcome
                print("build:", json.dumps(st["tasks"]["build:" + st["job"]], ensure_ascii=False), flush=True)  # its result, for the log
                page.wait_for_timeout(800)  # the page pictures load
                w.shoot("4_resume_pages")  # the resume in the notebook
                page.evaluate("UI.tab = 'deck'; render()"); page.wait_for_timeout(800)  # the deck's tab
                w.shoot("4_deck_slides")  # the deck in the notebook
                page.evaluate("UI.tab = 'resume'; render()")  # back to the resume tab
                page.locator("#step4 button", has_text="바탕화면").click(); page.wait_for_timeout(600)  # export to Desktop
                page.locator("#step4 button", has_text="잠그기").click(); page.wait_for_timeout(800)  # lock when submitted
                w.shoot("4_locked")  # the edition frozen

            # 5. prepare the interview
            page.evaluate("openStep(5)")  # the interview step
            w.shoot("5_interview")  # what step 5 offers for this job

            # 6. track applications: move the job on, write the next step
            page.evaluate("openStep(6)")  # the board
            page.locator(".bcard").first.click(); page.wait_for_timeout(300)  # pick the job's card
            page.fill("[data-key^='b-'][data-key$='-next']", "1차 면접 일정 회신")  # its next-step field
            page.wait_for_timeout(1200)  # autosave
            page.locator("#step6 [data-main]").click(); page.wait_for_timeout(600)  # one stage onward
            w.shoot("6_board")  # the card moved, with its next step

            # the agent's own states: switched on, the stand-in reads notes and matches the posting
            page.locator("#agentcard .switch").click()  # the agent switched on, as a person does
            w.wait("S.agent.state === 'ready' && S.agent.usage", timeout=30)  # signed in, with the plan's usage
            page.set_input_files("#filepick", str(NOTES))  # notes for the agent to read
            w.wait("S.tasks.ingest && S.tasks.ingest.state === 'done' && S.materials.length === 2", timeout=60)  # both materials read
            page.evaluate("UI.filter = 'todo'; openStep(2)")  # the new facts to confirm
            w.shoot("agent_on_notes_read")  # facts the agent found
            page.evaluate("api('/api/job/analyze', { job: S.job }).then(schedule)")  # again, with the agent; schedule keeps polling
            w.wait("S.tasks['analyze:' + S.job] && S.tasks['analyze:' + S.job].state === 'done'", timeout=60)  # the analysis done
            page.evaluate("openStep(3)")  # the job step shows the match
            w.shoot("agent_on_job_matched")  # the posting matched
            browser.close()  # the browser ends before the panel
    finally:  # always, even after a failure
        srv.terminate()  # the panel stops
        srv.wait(10)  # and is gone before its folder goes
        usage.shutdown()  # the usage stand-in stops
        if not a.keep:  # --keep leaves it for a look
            shutil.rmtree(tmp, ignore_errors=True)  # the temporary workspace goes
    totals = {k: sum(r[k] for r in w.report) for k in ("overflow", "truncated", "overlap", "markup", "paths")}  # over every view
    (a.out / "report.json").write_text(json.dumps({"totals": totals, "errors": errors, "seconds": round(time.time() - started),  # the full report
                                                    "views": w.report}, ensure_ascii=False, indent=1), encoding="utf-8")
    if errors:  # script errors on the page
        print("page errors:", errors[:5])  # the first few, for a look
    states = len({r["state"] for r in w.report})  # each state once
    # the verdict line the docstring promises
    print(f"walk: {states} states x {len(LANGS) * len(THEMES) * len(VIEWS)} views, " + ", ".join(f"{k} {v}" for k, v in totals.items()) +
          (f", page errors {len(errors)}" if errors else ""))  # named only when there were any
    return 0 if not any(totals.values()) and not errors else 1  # 0 only when every count is zero


if __name__ == "__main__":  # run as a script
    raise SystemExit(main())  # main's answer is the exit code
