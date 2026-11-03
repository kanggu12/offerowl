"""The panel's server without a browser: the six steps' API on the fictional example, undo, the board, the lock, the
safety rules, and the Korean table. No model is called: the agent is off, or the stand-in of apps/panel/standin.py.

    python3 -m unittest tests/app/test_panel.py -v
"""
import http.client  # requests with a made-up Host header
import json  # requests and answers
import os  # environment for the stand-in
import pathlib  # paths
import re  # the i18n scan
import shutil  # clean temporary folders
import sys  # the import path
import tempfile  # a workspace per test class
import threading  # the server in the background
import time  # waiting for tasks
import unittest  # the runner
import urllib.error  # refused requests
import urllib.parse  # upload names
import urllib.request  # requests

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
sys.path.insert(0, str(ROOT))  # apps/ is found from here
from apps.panel import server  # noqa: E402  the panel
from apps.panel.standin import facts as standin_facts  # noqa: E402  the stand-in's rules

SAMPLE = ROOT / "examples" / "sample_ko.json"  # the fictional example
POSTING = ROOT / "tests" / "app" / "fixtures" / "posting_ko.md"  # a fictional posting
NOTES = ROOT / "tests" / "app" / "fixtures" / "notes_ko.txt"  # fictional notes for the stand-in


class PanelCase(unittest.TestCase):
    """One server and one workspace per test class."""

    agent = "none"  # the backend the class runs with

    @classmethod  # once per class, so the tests share one workspace
    def setUpClass(cls):  # a fresh data folder and server for the class
        cls.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-test-"))  # data folder
        os.environ["OFFEROWL_USAGE"] = "0"  # no network for the card
        os.environ["OFFEROWL_DESKTOP"] = str(cls.tmp / "Desktop")  # exports land here
        if cls.agent == "standin":  # the class wants the stand-in agent
            os.environ["OFFEROWL_PANEL_AGENT"] = "standin"  # the card and the tasks use the stand-in
        else:  # the agent stays off
            os.environ.pop("OFFEROWL_PANEL_AGENT", None)  # a stand-in class run earlier must not leak in
            os.environ["OFFEROWL_PANEL_BACKEND"] = "none"  # no real CLI on this PC is called
        cls.srv = server.serve(0, data=cls.tmp / "data")  # a free port
        cls.port = cls.srv.server_address[1]  # the port it got
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()  # it answers while the tests run

    @classmethod  # once per class, after its last test
    def tearDownClass(cls):  # the server stopped and every trace removed
        cls.srv.shutdown()  # serve_forever returns
        cls.srv.server_close()  # the port is free again
        for k in ("OFFEROWL_PANEL_AGENT", "OFFEROWL_PANEL_BACKEND", "OFFEROWL_DESKTOP"):  # the class's own settings
            os.environ.pop(k, None)  # the next class starts clean
        shutil.rmtree(cls.tmp, ignore_errors=True)  # the temporary workspace goes

    def get(self, path):  # a read as the page makes it, answer parsed
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=10) as r:  # a hung server fails the test
            return json.loads(r.read())  # every API answer is JSON

    def post(self, path, body, expect=200):  # a write as the page makes it, its status checked
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=json.dumps(body).encode(), method="POST",  # as the page writes
                                     headers={"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{self.port}"})
        try:  # a refused write raises HTTPError
            with urllib.request.urlopen(req, timeout=20) as r:  # a write also builds the new state
                out = json.loads(r.read())  # the answer with the new state
                self.assertEqual(expect, r.status)  # a 200 where a refusal was expected fails
                return out  # the caller reads its state
        except urllib.error.HTTPError as e:  # 4xx and 5xx answers land here
            body = e.read()  # read once: a second read is empty
            self.assertEqual(expect, e.code, body[:300])  # the answer is shown when the code is wrong
            return json.loads(body or b"{}")  # the error's own JSON

    def upload(self, path: pathlib.Path):  # a picked file, sent as the page sends it
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/material", data=path.read_bytes(), method="POST",  # the raw file is the body
                                     headers={"Content-Type": "application/octet-stream", "X-File-Name": urllib.parse.quote(path.name)})
        with urllib.request.urlopen(req, timeout=20) as r:  # a hung server fails the test
            return json.loads(r.read())["material"]  # its record: id, kind, name

    def wait_task(self, key, timeout=60):  # tasks run in threads: poll until one ends
        end = time.time() + timeout  # give up after this
        while time.time() < end:  # until the deadline
            st = self.get("/api/state")  # as the page polls it
            if (st["tasks"].get(key) or {}).get("state") in ("done", "error"):  # ended, either way
                return st  # the state at its end, for the asserts
            time.sleep(0.2)  # not a busy loop
        self.fail(f"task {key} did not end")  # a hung task fails instead of hanging the run


class TestSixSteps(PanelCase):
    """The walk of the brief with the agent off."""

    def test_1_material_profile(self):  # numbered: unittest runs them in name order
        m = self.upload(SAMPLE)  # step 1: the example profile
        self.assertEqual("profile", m["kind"])  # an Offerowl profile is recognized as one
        self.post("/api/ingest", {"ids": [m["id"]]})  # read it, as the page does after an upload
        st = self.wait_task("ingest")  # the reading ends
        c = st["facts"]["counts"]  # found, kept, dropped, to confirm
        self.assertEqual(31, c["found"])  # every item of the example
        self.assertEqual(31, c["to_confirm"])  # nothing is kept before the person says so
        self.assertEqual("seoyun@example.com", st["details"]["email"])  # "Your details" filled from it
        self.assertNotIn(str(self.tmp), json.dumps(st, ensure_ascii=False))  # no path of this PC in what the page gets

    def test_2_confirm(self):  # works on the facts test_1 read
        st = self.post("/api/facts/keep_all", {})["state"]  # step 2: keep everything
        self.assertEqual(0, st["facts"]["counts"]["to_confirm"])  # every fact decided
        prof = json.loads((self.tmp / "data" / "workspace" / "profile" / "profile.json").read_text(encoding="utf-8"))  # what a build reads
        want = json.loads(SAMPLE.read_text(encoding="utf-8"))  # the example as written
        for k in ("roles", "education", "skills", "sections", "summary", "competencies", "about", "motivation", "person"):  # every part a document draws
            self.assertEqual(want[k], prof[k], k)  # kept whole: the build gets exactly the example
        proj = next(r for r in st["facts"]["rows"] if r["kind"] == "project" and "캐시" in r["title"])  # one project to change
        st = self.post("/api/fact", {"cid": proj["cid"], "action": "drop"})["state"]  # drop one
        self.assertNotIn("주문 조회 캐시 도입", json.dumps(st["draft"], ensure_ascii=False))  # gone from the draft page
        st = self.post("/api/undo", {})["state"]  # and take it back
        self.assertIn("주문 조회 캐시 도입", json.dumps(st["draft"], ensure_ascii=False))  # back on the draft page
        st = self.post("/api/fact", {"cid": proj["cid"], "action": "edit", "fields": {"title": "주문 조회 캐시 도입(고침)"}})["state"]  # an edit
        self.assertIn("주문 조회 캐시 도입(고침)", json.dumps(st["draft"], ensure_ascii=False))  # the new title is drawn
        self.post("/api/undo", {})  # the example stays whole for the later tests
        self.post("/api/details", {"fields": {"headline": "가"}})  # typing: one undo step per field and pause
        self.post("/api/details", {"fields": {"headline": "가나"}})  # the same field again, within the pause
        st = self.post("/api/undo", {})["state"]  # one undo takes back both saves
        self.assertEqual("결제 백엔드와 사내 배포 플랫폼을 설계하고 운영", st["details"]["headline"])  # the example's own headline is back

    def test_3_job(self):  # a job added with the agent off
        st = self.post("/api/job", {"company": "감마클라우드", "role": "백엔드 플랫폼 엔지니어",  # the form's fields
                                     "posting": POSTING.read_text(encoding="utf-8")})["state"]  # step 3
        jid = st["job"]  # the new job is in view
        folder = self.tmp / "data" / "workspace" / "jobs" / jid  # its folder
        self.assertTrue((folder / "posting.md").is_file())  # the posting is kept as pasted
        self.assertEqual("preparing", json.loads((folder / "status.json").read_text(encoding="utf-8"))["stage"])  # the first column
        st = self.wait_task(f"analyze:{jid}")  # the agent is off: said so, with a fix
        self.assertEqual("agent_unavailable", st["tasks"][f"analyze:{jid}"]["error"]["code"])  # the code the page explains

    def test_4_build_guards(self):  # no rendering here, only the refusals
        st = self.get("/api/state")  # the job test_3 added
        jid = st["job"]  # still in view
        r = self.post("/api/lock", {"job": jid, "lang": "ko"}, expect=400)  # nothing made yet: nothing to lock
        self.assertEqual("bad_request", r["error"])  # a refusal, not a crash
        self.assertEqual([], self.post("/api/export", {"job": jid, "lang": "ko"})["exported"])  # nothing to copy

    def test_6_board(self):  # the board's move, its text and two undos
        jid = self.get("/api/state")["job"]  # the job test_3 added
        st = self.post("/api/board/next", {"job": jid})["state"]  # preparing -> submitted
        self.assertEqual("submitted", next(j for j in st["jobs"] if j["id"] == jid)["stage"])  # one column right
        st = self.post("/api/board", {"job": jid, "next": "서류 결과 확인"})["state"]  # the next step typed
        self.assertEqual("서류 결과 확인", next(j for j in st["jobs"] if j["id"] == jid)["next"])  # saved on the card
        st = self.post("/api/undo", {})["state"]  # the next step taken back
        st = self.post("/api/undo", {})["state"]  # the move taken back
        self.assertEqual("preparing", next(j for j in st["jobs"] if j["id"] == jid)["stage"])  # in the first column again


class TestStandin(PanelCase):
    """The agent's steps through the stand-in, on the real code path of src/ingest.py, src/draft.py and src/llm.py."""

    agent = "standin"  # the agent's steps run, answered by the stand-in

    def test_ingest_and_analysis(self):  # notes read, then a posting matched
        m = self.upload(NOTES)  # plain notes: read by the (stand-in) agent
        self.post("/api/ingest", {"ids": [m["id"]]})  # the stand-in reads them
        st = self.wait_task("ingest")  # the reading ends
        kinds = sorted({r["kind"] for r in st["facts"]["rows"]})  # every kind found
        self.assertEqual(["certificate", "education", "other", "project", "role"], kinds)  # each kind the notes hold, none missed
        self.assertTrue(all(r["source"]["name"] == "notes_ko.txt" for r in st["facts"]["rows"]))  # a name, not a path
        self.post("/api/facts/keep_all", {})  # all kept
        self.post("/api/details", {"fields": {"name": "한서윤", "email": "seoyun@example.com"}})  # the notes give no name or email
        self.assertEqual([], self.get("/api/state")["problems"])  # nothing stops a resume now
        m2 = self.upload(SAMPLE)  # a profile beside the notes: its skills give the analysis groups to pick
        self.post("/api/ingest", {"ids": [m2["id"]]})  # the profile is read as it is
        self.wait_task("ingest")  # the second reading ends
        self.post("/api/facts/keep_all", {})  # its facts kept too
        jid = self.post("/api/job", {"company": "감마클라우드", "posting": POSTING.read_text(encoding="utf-8")})["job"]  # its analysis starts at once
        st = self.wait_task(f"analyze:{jid}")  # the stand-in matched it
        plan = next(j for j in st["jobs"] if j["id"] == jid)["plan"]  # the analysis the page shows
        self.assertEqual(["Platform", "Data", "Observability"], plan["skillsFocus"])  # the groups the posting names

    def test_standin_rules(self):  # the stand-in's own reader, without the server
        out = standin_facts("<<<\n과제: 알파페이 | 2023.01 ~ 2023.09 | 결제 승인 | 승인을 분리했다\n>>>")["facts"]  # one line in the notes' format
        self.assertEqual("project", out[0]["kind"])  # 과제 reads as a project
        self.assertIn(out[0]["quote"], "과제: 알파페이 | 2023.01 ~ 2023.09 | 결제 승인 | 승인을 분리했다")  # the quote is taken from the text


class TestSafety(PanelCase):
    """What the old review screen guarded, the panel guards too."""

    def raw(self, method, path, headers, body=b""):  # a request with exactly these headers
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)  # urllib would set Host itself
        c.request(method, path, body=body, headers=headers)  # a Host given here replaces the default one
        r = c.getresponse()  # the answer
        return r.status, r.read()  # the status is what the tests check

    def test_host_header(self):  # a foreign name pointed at this PC
        status, _ = self.raw("GET", "/api/state", {"Host": "evil.example:80"})  # DNS rebinding
        self.assertEqual(403, status)  # refused before any route

    def test_foreign_origin(self):  # a write from another site's page
        status, _ = self.raw("POST", "/api/undo", {"Host": f"127.0.0.1:{self.port}", "Origin": "http://evil.example",  # right host, foreign page
                                                   "Content-Type": "application/json"}, b"{}")
        self.assertEqual(403, status)  # refused, nothing undone

    def test_form_post(self):  # a type a plain HTML form can send
        status, _ = self.raw("POST", "/api/undo", {"Host": f"127.0.0.1:{self.port}", "Content-Type": "text/plain"}, b"{}")  # needs no preflight
        self.assertEqual(403, status)  # a plain form post from another page cannot write

    def test_upload_needs_its_type(self):  # an upload sent with a form's type
        status, _ = self.raw("POST", "/api/material", {"Host": f"127.0.0.1:{self.port}", "Content-Type": "text/plain",  # not raw bytes
                                                       "X-File-Name": "a.txt"}, b"hello")
        self.assertEqual(403, status)  # nothing is kept

    def test_empty_upload(self):
        status, body = self.raw("POST", "/api/material", {"Host": f"127.0.0.1:{self.port}", "Content-Type": "application/octet-stream",
                                                          "X-File-Name": "empty.txt", "Content-Length": "0"})  # nothing in it
        self.assertEqual((400, "empty"), (status, json.loads(body)["error"]))  # said as empty, not as too large

    def test_unknown_write(self):
        status, body = self.raw("POST", "/api/nothing", {"Host": f"127.0.0.1:{self.port}", "Content-Type": "application/json"}, b"{}")
        self.assertEqual((404, "not_found"), (status, json.loads(body)["error"]))  # an unknown path, not a server error

    def test_doc_path_cannot_leave(self):  # an encoded ../ in the job id
        status, _ = self.raw("GET", "/doc/..%2F..%2Fsettings/ko/resume.pdf", {"Host": f"127.0.0.1:{self.port}"})  # aims above jobs/
        self.assertEqual(404, status)  # the id check refuses it


class TestKoreanTable(unittest.TestCase):
    """Every English text the page can show has its Korean (i18n/ko.js), and every placeholder survives."""

    def test_every_key(self):  # reads the page's code, no server needed
        js = (ROOT / "apps" / "panel" / "static" / "panel.js").read_text(encoding="utf-8")  # the page's code
        ko = (ROOT / "apps" / "panel" / "static" / "i18n" / "ko.js").read_text(encoding="utf-8")  # the Korean table
        table = dict(re.findall(r'^\s*"((?:[^"\\]|\\.)*)":\s*"((?:[^"\\]|\\.)*)",?$', ko, re.M))  # "en": "ko"
        used = set(re.findall(r'\bt\(\s*"((?:[^"\\]|\\.)*)"', js))  # t("...") calls
        for name in ("KIND", "STAGE", "KINDFILE"):  # tables whose values go through t()
            block = re.search(r"const %s = \{(.*?)\};" % name, js, re.S).group(1)  # the table's body
            used |= set(re.findall(r':\s*"([^"]+)"', block))  # its values
        used |= set(re.findall(r'"([^"]+)"', re.search(r"const STEP_TITLES = \[(.*?)\];", js, re.S).group(1)))  # the step titles
        used |= set(re.findall(r'\b(?:msg|fix|text|btn):\s*"((?:[^"\\]|\\.)*)"', js))  # error and guide entries
        used |= {m.group(1) for m in re.finditer(r'(?:pill|sentLine)\(\s*"[a-z]+",\s*"((?:[^"\\]|\\.)*)"', js)}  # pill and sent-line texts
        used |= {m.group(1) for m in re.finditer(r'mainBtn\(\s*"((?:[^"\\]|\\.)*)"', js)}  # each step's main button
        used |= {m.group(1) for m in re.finditer(r'undo_\w+:\s*"([^"]+)"', js)}  # the undo button's words
        used -= {"한국어", "English", "PDF", "Word", "Claude Code", "Codex"}  # names that stay as they are
        used.discard("")  # an empty text needs no Korean
        missing = sorted(k for k in used if k not in table and not re.fullmatch(r"[\s·,→+]*", k))  # punctuation alone needs none
        self.assertEqual([], missing)  # every text has its Korean
        for en, kr in table.items():  # placeholders kept
            self.assertEqual(sorted(set(re.findall(r"\{(\w+)", en))), sorted(set(re.findall(r"\{(\w+)", kr))), en)  # names the faulty entry


if __name__ == "__main__":  # run as a script
    unittest.main(verbosity=2)  # each test's name as it runs
