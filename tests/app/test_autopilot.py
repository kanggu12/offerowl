"""One run from files or folders to finished documents (apps/api/autopilot.py), with the stand-in as the agent and the
typesetting replaced by a quick stand-in, so the order of the steps and what each one leaves are what is tested."""
import json  # the stand-in's PDFs
import os  # the stand-in's switch
import pathlib  # paths
import shutil  # temporary folders
import sys  # the import path
import tempfile  # a data folder per test
import unittest  # the runner
from unittest import mock  # the typesetting stand-in

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
sys.path.insert(0, str(ROOT))  # apps/ is found from here
from apps.api import autopilot as AP  # noqa: E402  the run
from apps.api.client import Client  # noqa: E402  the API in this process

POSTING = (ROOT / "examples" / "cover" / "posting_ko.md").read_text(encoding="utf-8")  # a fictional posting
NOTES = ROOT / "tests" / "app" / "fixtures" / "notes_ko.txt"  # the fictional person's career notes, one fact a line


def career_folder(root: pathlib.Path) -> pathlib.Path:
    """A folder as a person keeps one: notes in subfolders, and folders that hold no career (code, version control)."""
    f = root / "my career"  # a space in the name, as people name folders
    (f / "2023 alpha").mkdir(parents=True)  # a subfolder per job
    (f / ".git").mkdir()  # version control: skipped
    (f / "node_modules" / "x").mkdir(parents=True)  # code dependencies: skipped
    text = NOTES.read_text(encoding="utf-8")  # the fictional facts: a job, projects, a school
    (f / "2023 alpha" / "notes.md").write_text(text, encoding="utf-8")  # read
    (f / "summary.txt").write_text("한서윤\nseoyun.han@example.com | 010-1234-5678\n결제 플랫폼 백엔드 엔지니어. 알파페이에서 결제 승인 서비스를 재설계했다.\n", encoding="utf-8")  # read: the name and contact as a resume's top writes them
    (f / ".git" / "config.txt").write_text("not a career", encoding="utf-8")  # skipped with its folder
    (f / "node_modules" / "x" / "readme.md").write_text("a package", encoding="utf-8")  # skipped with its folder
    (f / "~$draft.docx").write_bytes(b"lock")  # an Office lock file: skipped
    (f / "photo.heic").write_bytes(b"x")  # not a kind the readers know: skipped
    return f


class Collect(unittest.TestCase):
    """What a pasted path brings in."""

    def setUp(self):  # a folder per test
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-ap-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_a_folder_brings_its_documents_and_nothing_else(self):
        f = career_folder(self.tmp)  # the folder
        files, skipped = AP.collect([str(f), str(self.tmp / "nowhere")])  # it and a path that is not there
        self.assertEqual(["notes.md", "summary.txt"], sorted(p.name for p in files))  # the documents
        self.assertEqual([{"path": str(self.tmp / "nowhere"), "why": "not_found"}], skipped)  # the missing path is said

    def test_one_file_once_under_two_paths(self):
        f = career_folder(self.tmp)  # the folder
        files, _ = AP.collect([str(f / "summary.txt"), str(f)])  # the file and its folder
        self.assertEqual(2, len(files))  # summary.txt once

    def test_a_whole_drive_is_capped_and_said(self):
        d = self.tmp / "many"  # many files
        d.mkdir()
        for n in range(AP.MAX_FILES + 5):  # past the cap
            (d / f"n{n:03d}.txt").write_text("x", encoding="utf-8")
        files, skipped = AP.collect([str(d)])  # all of it
        self.assertEqual(AP.MAX_FILES, len(files))  # the cap
        self.assertEqual("too_many", skipped[-1]["why"])  # and the rest said

    def test_paths_written_the_windows_way(self):
        self.assertEqual(pathlib.Path("/root/x/y"), AP.local_path(r"\\wsl.localhost\Ubuntu-22.04\root\x\y"))  # into the Linux side
        if pathlib.Path("/mnt/c").is_dir() and sys.platform != "win32":  # under WSL
            self.assertEqual(pathlib.Path("/mnt/c/Users/a"), AP.local_path(r'"C:\Users\a"'))  # a Windows drive, quotes and all

    def test_the_estimate_grows_with_the_files_and_the_posting(self):
        a, b = AP.estimate(3, False), AP.estimate(3, True)  # without and with a posting
        self.assertLess(a["calls"], b["calls"])  # the posting adds the letter and the scripts
        self.assertGreaterEqual(a["minutes"], 5)  # never promises less than a few minutes


class Run(unittest.TestCase):
    """The whole run, through the panel's API."""

    def setUp(self):
        self.env = {k: os.environ.get(k) for k in ("OFFEROWL_PANEL_AGENT", "OFFEROWL_PANEL_BACKEND", "OFFEROWL_DESKTOP")}  # put back afterwards
        os.environ["OFFEROWL_PANEL_AGENT"] = "standin"  # no real model
        os.environ.pop("OFFEROWL_PANEL_BACKEND", None)  # a class run earlier must not count
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-ap-"))  # the data folder
        os.environ["OFFEROWL_DESKTOP"] = str(self.tmp / "Desktop")  # the exports land here
        self.c = Client(self.tmp / "data")  # the API
        self.built = []  # (job, language) of each typesetting

        def build(job_id, lang, theme, max_pages, with_cover=True, write_cover=False):  # the typesetting stand-in: one PDF per document
            self.built.append((job_id, lang))  # in order
            d = self.c.api.tasks.build_dir(job_id, lang)  # the edition's folder
            d.mkdir(parents=True, exist_ok=True)
            for f in ("resume.pdf", "deck.pdf") + (("cover.pdf",) if with_cover else ()):  # what the run would make
                (d / f).write_bytes(b"%PDF-1.4 stand-in")
            (d / "build.json").write_text(json.dumps({"pages": 2}), encoding="utf-8")
            self.c.api.tasks._set(f"build:{job_id}", state="done")  # as the real one ends
        self.patch = mock.patch.object(self.c.api.tasks, "_build", side_effect=build)  # no browser, no container
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        for k, v in self.env.items():  # the environment as it was
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(self.tmp, ignore_errors=True)  # nothing left

    def steps(self, rec):
        """{step: state} of a finished run."""
        return {s["id"]: s["state"] for s in rec.get("steps") or []}

    def test_a_folder_and_a_posting_give_every_document(self):
        """Read, keep, the posting, write, English, figures, typeset, the interview kit and the Desktop, with nothing clicked."""
        f = career_folder(self.tmp)  # the person's folder
        got = self.c.post("/api/v1/autopilot", {"paths": [str(f)], "posting": POSTING})  # one action
        self.assertTrue(got["started"])  # it runs
        self.assertEqual(2, got["files"])  # the two documents, before the run reads them
        self.assertGreater(got["estimate"]["calls"], 2)  # and what it will cost
        rec = self.c.wait("autopilot", 600)  # finished
        self.assertEqual("done", rec["state"], rec)
        st = self.steps(rec)  # each step
        self.assertEqual(["collect", "read", "keep", "contact", "analyze", "write", "english", "figures", "typeset", "interview", "export"], [s["id"] for s in rec["steps"]])  # in order
        for sid in ("collect", "read", "keep", "contact", "analyze", "write", "typeset", "export"):  # the ones the stand-in can do
            self.assertEqual("done", st[sid], (sid, rec))
        jid = rec["result"]["job"]  # the job the posting became
        self.assertNotEqual("-general", jid)  # a job of its own
        self.assertIn((jid, "ko"), self.built)  # Korean
        self.assertIn((jid, "en"), self.built)  # and English
        self.assertTrue(rec["result"]["files"])  # files on the Desktop
        self.assertTrue(all((self.tmp / "Desktop" / n).is_file() for n in rec["result"]["files"]))  # really there
        names = {m["name"] for m in self.c.get("/api/v1/state")["materials"]}  # what the workspace kept
        self.assertEqual({"notes.md", "summary.txt"}, names)  # the documents and nothing from .git or node_modules

    def test_the_name_and_contact_come_from_the_files(self):
        """The top of an old resume fills "Your details": the email and phone by their shape, the name as the files write it."""
        self.c.post("/api/v1/autopilot", {"paths": [str(career_folder(self.tmp))]})  # one action
        self.assertEqual("done", self.c.wait("autopilot", 600)["state"])
        det = self.c.api.facts.details()  # "Your details"
        self.assertEqual(("한서윤", "seoyun.han@example.com", "010-1234-5678"), (det.get("name"), det.get("email"), det.get("phone")))

    def test_a_name_the_person_typed_stays(self):
        """The person's own words are never replaced by what a file says."""
        self.c.post("/api/v1/details", {"fields": {"name": "서윤 한", "email": "me@example.org"}})  # typed before the run
        self.c.post("/api/v1/autopilot", {"paths": [str(career_folder(self.tmp))]})
        self.assertEqual("done", self.c.wait("autopilot", 600)["state"])
        det = self.c.api.facts.details()  # after the run
        self.assertEqual(("서윤 한", "me@example.org", "010-1234-5678"), (det.get("name"), det.get("email"), det.get("phone")))  # only the empty one was filled

    def test_again_makes_one_editions_pdfs_once_more(self):
        """After the person fills in what was missing: the PDFs and the Desktop again, nothing else."""
        self.c.post("/api/v1/autopilot", {"paths": [str(career_folder(self.tmp))]})  # the general edition
        self.assertEqual("done", self.c.wait("autopilot", 600)["state"])
        self.built.clear()  # count this run's typesetting alone
        self.c.post("/api/v1/autopilot", {"again": "-general", "theme": "forest"})  # once more, in another colour
        rec = self.c.wait("autopilot", 600)
        self.assertEqual(["typeset", "export"], [s["id"] for s in rec["steps"]])  # only those
        self.assertEqual([("-general", "ko"), ("-general", "en")], self.built)  # both languages

    def test_without_a_posting_the_general_edition(self):
        """No posting: the general resume and deck, in both languages, and no job."""
        f = career_folder(self.tmp)  # the person's folder
        self.c.post("/api/v1/autopilot", {"paths": [str(f)]})  # one action
        rec = self.c.wait("autopilot", 600)  # finished
        self.assertEqual("done", rec["state"], rec)
        self.assertNotIn("analyze", self.steps(rec))  # no posting step
        self.assertNotIn("interview", self.steps(rec))  # and no kit
        self.assertEqual("-general", rec["result"]["job"])  # the general edition
        self.assertEqual([("-general", "ko"), ("-general", "en")], self.built)  # both languages

    def test_a_posting_alone_tailors_what_is_kept(self):
        """Once a career is kept, a posting alone makes its documents and kit without reading the files again."""
        f = career_folder(self.tmp)  # the person's folder
        self.c.post("/api/v1/autopilot", {"paths": [str(f)]})  # the general edition first
        self.assertEqual("done", self.c.wait("autopilot", 600)["state"])
        self.built.clear()  # count this run's typesetting alone
        got = self.c.post("/api/v1/autopilot", {"posting": POSTING})  # then a posting, and nothing else
        self.assertTrue(got["started"])  # it runs
        rec = self.c.wait("autopilot", 600)  # finished
        self.assertEqual("done", rec["state"], rec)
        ids = [s["id"] for s in rec["steps"]]  # the steps it took
        self.assertNotIn("read", ids)  # nothing read again
        self.assertEqual(["analyze", "write", "english", "figures", "typeset", "interview", "export"], ids)  # the posting's steps
        jid = rec["result"]["job"]  # the job the posting became
        self.assertNotEqual("-general", jid)
        self.assertEqual([(jid, "ko"), (jid, "en")], self.built)  # both languages, for the posting

    def test_a_posting_pasted_during_a_run_follows_it(self):
        """The person drops a folder, then pastes a posting while it is read: the posting's run starts when the first ends."""
        import threading  # the pause inside the first run
        f = career_folder(self.tmp)  # the person's folder
        real, go_on, inside = self.c.api.tasks._write, threading.Event(), threading.Event()  # the writing step, and two signals

        def slow_write(*a, **kw):  # the first run waits here until the posting has been sent
            inside.set()  # the run is in progress
            go_on.wait(60)  # until the test lets it go
            return real(*a, **kw)
        with mock.patch.object(self.c.api.tasks, "_write", side_effect=slow_write):
            self.assertTrue(self.c.post("/api/v1/autopilot", {"paths": [str(f)]})["started"])  # the folder
            self.assertTrue(inside.wait(60))  # it is writing
            got = self.c.post("/api/v1/autopilot", {"posting": POSTING})  # the posting, meanwhile
            self.assertEqual((False, True), (got["started"], got["queued"]))  # it waits for the first
            go_on.set()  # the first run goes on
            rec = self.c.wait("autopilot", 600)  # both finished
        self.assertEqual("done", rec["state"], rec)
        self.assertIn("analyze", [s["id"] for s in rec["steps"]])  # the card shows the posting's run last
        runs = self.c.get("/api/v1/state")["runs"]  # the list on the page, newest first
        self.assertEqual(2, len(runs))  # one line per run
        self.assertNotEqual("-general", runs[0]["job"])  # the posting's
        self.assertEqual("-general", runs[1]["job"])  # then the general edition
        self.assertTrue(runs[0]["files"] and runs[1]["files"])  # each put files on the Desktop

    def test_a_posting_alone_with_no_career_is_refused(self):
        with self.assertRaises(Exception):  # nothing kept yet: there is nothing to tailor
            self.c.post("/api/v1/autopilot", {"posting": POSTING})

    def test_nothing_to_read_is_said_before_anything_runs(self):
        with self.assertRaises(Exception):  # refused as a bad request
            self.c.post("/api/v1/autopilot", {"paths": []})

    def test_a_folder_with_no_documents_says_so(self):
        empty = self.tmp / "empty"  # a folder with nothing readable
        (empty / "node_modules").mkdir(parents=True)
        self.c.post("/api/v1/autopilot", {"paths": [str(empty)]})  # one action
        rec = self.c.wait("autopilot", 120)  # it ends at once
        self.assertEqual("error", rec["state"])
        self.assertEqual("no_files", rec["error"]["code"])  # the page names the problem

    def test_without_an_agent_it_stops_after_reading(self):
        """No agent: the run says so, and writes nothing."""
        os.environ.pop("OFFEROWL_PANEL_AGENT", None)  # the stand-in off
        self.c.post("/api/v1/settings", {"backend": "none"})  # no agent
        self.c.post("/api/v1/autopilot", {"paths": [str(career_folder(self.tmp))]})  # one action
        rec = self.c.wait("autopilot", 120)  # it ends
        self.assertEqual("error", rec["state"])
        self.assertEqual("agent_unavailable", rec["error"]["code"])  # the page offers to turn the agent on
        self.assertEqual([], self.built)  # nothing typeset

    def test_a_stop_ends_the_run_after_the_step_in_progress(self):
        """The stop button: the next steps are skipped."""
        f = career_folder(self.tmp)  # the person's folder
        real = self.c.api.tasks._write  # the writing step

        def write_then_stop(*a, **kw):  # the person presses stop while the resume is written
            out = real(*a, **kw)
            self.c.post("/api/v1/autopilot/stop", {})
            return out
        with mock.patch.object(self.c.api.tasks, "_write", side_effect=write_then_stop):
            self.c.post("/api/v1/autopilot", {"paths": [str(f)]})  # one action
            rec = self.c.wait("autopilot", 600)  # it ends
        st = self.steps(rec)
        self.assertEqual("done", st["write"])  # the step in progress finished
        self.assertEqual("skipped", st["figures"])  # the rest did not run
        self.assertTrue(rec["result"]["stopped"])  # and the page says it was stopped
        self.assertEqual([], self.built)  # nothing typeset


class WslDesktop(unittest.TestCase):
    """Under WSL the PDFs go to the Windows Desktop the person sees, and "Open" asks Windows' Explorer (apps/api/tasks.py)."""

    def setUp(self):
        from apps.api import tasks  # the functions under test
        self.T = tasks
        self.T.WSL_DESKTOP.clear()  # no answer kept from another test
        self.addCleanup(self.T.WSL_DESKTOP.clear)
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-wsl-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def fake_run(self, ps_out: bytes, wsl_out: str):
        """subprocess.run as WSL's interop answers: PowerShell's bytes, then wslpath's line."""
        def run(cmd, **kw):
            if cmd[0] == "powershell.exe":  # the Desktop, as Windows names it
                return mock.Mock(returncode=0, stdout=ps_out)
            return mock.Mock(returncode=0, stdout=wsl_out)  # wslpath -u
        return run

    def test_the_windows_desktop_is_used(self):
        win = self.tmp / "바탕 화면"  # a Korean OneDrive Desktop
        win.mkdir()
        with mock.patch.object(self.T.subprocess, "run", side_effect=self.fake_run("C:\\Users\\a\\OneDrive\\바탕 화면\r\n".encode("utf-8"), str(win) + "\n")):
            self.assertEqual(win, self.T.windows_desktop())  # read as UTF-8, mapped by wslpath
        self.assertEqual([win], self.T.WSL_DESKTOP)  # asked once

    def test_no_answer_means_the_linux_desktop(self):
        with mock.patch.object(self.T.subprocess, "run", side_effect=OSError("no interop")):
            self.assertIsNone(self.T.windows_desktop())  # the Linux Desktop is used then

    def test_a_greeting_is_not_a_folder(self):
        with mock.patch.object(self.T.subprocess, "run", side_effect=self.fake_run(b"Welcome to PowerShell\r\n", "")):
            self.assertIsNone(self.T.windows_desktop())  # only a drive path counts

    def test_open_asks_explorer_with_the_windows_path(self):
        popen = mock.Mock()
        with mock.patch.object(self.T, "in_wsl", return_value=True), mock.patch.object(self.T.shutil, "which", side_effect=lambda n: "/x/" + n if n == "explorer.exe" else None), \
                mock.patch.object(self.T.subprocess, "run", return_value=mock.Mock(returncode=0, stdout="C:\\Users\\a\\Desktop\n")), \
                mock.patch.object(self.T.subprocess, "Popen", popen), mock.patch.object(self.T.sys, "platform", "linux"):
            self.assertTrue(self.T.open_in_files(pathlib.Path("/mnt/c/Users/a/Desktop")))
        self.assertEqual(["explorer.exe", "C:\\Users\\a\\Desktop"], popen.call_args[0][0])  # Explorer, on the Windows path
        self.assertTrue(popen.call_args[1]["start_new_session"])  # never waited on


if __name__ == "__main__":  # run directly
    unittest.main()
