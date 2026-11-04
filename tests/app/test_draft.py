#!/usr/bin/env python3
"""The resume drafted in the panel: written from the evidence, shown with what each sentence cites, edited, locked, written
again, used for one job or for all, and typeset. The agent is the stand-in of apps/api/standin.py."""
import json  # the stored files
import os  # the stand-in's switch
import pathlib  # paths
import shutil  # temporary folders
import sys  # the import path
import tempfile  # a data folder per class
import unittest  # the runner

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
sys.path.insert(0, str(ROOT))  # apps/ is found from here
from apps.api.client import Client  # noqa: E402  the API in this process

POSTING = (ROOT / "examples" / "cover" / "posting_ko.md").read_text(encoding="utf-8")  # a fictional posting
GENERAL = "-general"  # the edition with no job


class Draft(unittest.TestCase):
    """One workspace per test, with the fictional person's facts kept and the stand-in on."""

    def setUp(self):
        self.env = {k: os.environ.get(k) for k in ("OFFEROWL_PANEL_AGENT", "OFFEROWL_PANEL_BACKEND", "OFFEROWL_USAGE", "OFFEROWL_LLM", "OFFEROWL_LLM_URL", "OFFEROWL_LLM_MODEL")}  # put back afterwards
        os.environ["OFFEROWL_PANEL_AGENT"] = "standin"  # no real model
        os.environ["OFFEROWL_USAGE"] = "0"  # no network for the card
        os.environ.pop("OFFEROWL_PANEL_BACKEND", None)  # a class run earlier must not count
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-draft-"))  # the data folder
        self.c = Client(self.tmp)  # the API
        self.c.post("/api/v1/example", {"lang": "ko"})  # the fictional person
        self.c.wait("ingest")  # read
        self.c.post("/api/v1/facts/keep-all", {})  # every fact kept

    def tearDown(self):
        for k, v in self.env.items():  # the environment as it was
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(self.tmp, ignore_errors=True)  # nothing left

    def resume(self, job=None, lang="ko"):
        """The canvas's model."""
        return self.c.get("/api/v1/documents/resume", lang=lang, **({"job": job} if job else {}))

    def write(self, job=GENERAL):
        """Write the resume, and return the task's record."""
        started = self.c.post("/api/v1/jobs/write", {"job": job, "lang": "ko"})  # the task starts
        self.assertTrue(started["started"])  # it was not running
        return self.c.wait(started["task"])  # done or refused

    def stored(self, job=GENERAL):
        return json.loads((self.tmp / "workspace" / "jobs" / job / "draft.json").read_text(encoding="utf-8"))  # as saved

    def first(self, m):
        """A drafted sentence of a project, in print order, with its id."""
        for b in m["blocks"]:  # in print order
            for p in b.get("projects") or []:  # a role's projects
                for sid in p["sids"]:  # its sentences
                    if m["sentences"][sid].get("drafted"):  # one the draft wrote
                        return sid, m["sentences"][sid]
        self.fail("no drafted sentence")

    def test_written_with_what_each_sentence_cites(self):
        before = self.resume()  # the facts' own sentences
        self.assertIsNone(before["draft"])  # no draft yet
        self.assertEqual("done", self.write()["state"])  # written
        m = self.resume()  # the draft on the canvas
        self.assertEqual(0, m["counts"]["unsupported"])  # every sentence stands on its evidence
        self.assertTrue(m["draft"]["own"] and m["draft"]["general"] and not m["draft"]["stale"])  # the general edition's own, and current
        self.assertGreater(m["draft"]["counts"]["written"], 0)  # the counts the inspector shows
        sid, rec = self.first(m)  # a sentence it wrote
        self.assertEqual("ok", rec["state"])  # as the checks passed it
        self.assertTrue(rec["evidence"], rec)  # its evidence
        self.assertTrue(rec["evidence"][0]["quote"])  # the source's own words
        self.assertEqual("sample_ko.json", rec["evidence"][0]["file"])  # and the file they came from

    def test_a_job_without_its_own_uses_the_general_one(self):
        self.write()  # the general edition
        jid = self.c.post("/api/v1/jobs", {"company": "감마", "posting": POSTING})["job"]  # a job
        self.c.wait(f"analyze:{jid}")  # ordered by words
        m = self.resume(jid)  # its canvas
        self.assertTrue(m["draft"]["general"] and not m["draft"]["own"])  # the general draft
        self.assertEqual("done", self.write(jid)["state"])  # written for the job
        m = self.resume(jid)  # now its own
        self.assertTrue(m["draft"]["own"] and not m["draft"]["general"])  # kept with the job
        self.assertTrue((self.tmp / "workspace" / "jobs" / jid / "draft.json").is_file())  # in its folder
        self.assertTrue(self.stored(jid)["_draft"]["posting"]["sha"])  # written for that posting

    def test_an_edit_goes_into_the_draft_and_is_checked_again(self):
        self.write()  # written
        sid, rec = self.first(self.resume())  # a sentence it wrote
        same = rec["text"].replace("==", "").rstrip(".") + " 그대로"  # its own words and nothing the evidence must back
        got = self.c.post("/api/v1/sentences/edit", {"sid": sid, "text": same, "lang": "ko", "job": GENERAL})["sentence"]  # saved
        self.assertEqual("edited", got["state"], got)  # still inside the evidence
        self.assertIn(same, json.dumps(self.stored(), ensure_ascii=False))  # in the stored draft
        worse = rec["text"].replace("==", "").rstrip(".") + " 처리량을 97% 높였다"  # a number the evidence does not have
        got = self.c.post("/api/v1/sentences/edit", {"sid": sid, "text": worse, "lang": "ko", "job": GENERAL})["sentence"]  # saved
        self.assertEqual("unsupported", got["state"], got)  # marked
        self.assertIn("number", [i["code"] for i in got["issues"]])  # with the reason
        self.c.post("/api/v1/undo", {})  # back
        self.assertEqual("edited", self.resume()["sentences"][sid]["state"])  # one undo step

    def test_a_locked_sentence_stays_through_a_new_draft(self):
        self.write()  # written
        sid, rec = self.first(self.resume())  # a sentence it wrote
        self.c.post("/api/v1/sentences/lock", {"sid": sid, "locked": True, "lang": "ko", "job": GENERAL})  # locked
        m = self.resume()  # the canvas
        self.assertTrue(m["sentences"][sid]["locked"])  # marked
        with self.assertRaises(RuntimeError):  # edits are refused
            self.c.post("/api/v1/sentences/edit", {"sid": sid, "text": "다른 말", "lang": "ko", "job": GENERAL})
        self.assertEqual("done", self.write()["state"])  # written again
        m = self.resume()  # the new draft
        kept = [s for s in m["sentences"].values() if s["locked"]]  # what stayed locked
        self.assertEqual([rec["text"]], [s["text"] for s in kept])  # the same words
        self.assertTrue(kept[0]["evidence"])  # with the evidence it had

    def test_a_changed_fact_marks_what_rested_on_it(self):
        self.write()  # written
        m = self.resume()  # the canvas
        self.assertFalse(m["draft"]["stale"])  # current
        rows = self.c.get("/api/v1/state")["facts"]["rows"]  # the facts
        cid = next(c["cid"] for c in rows if c.get("kind") == "project")  # one project's fact
        self.c.post("/api/v1/facts/decide", {"cid": cid, "action": "edit", "fields": {"title": "다르게 고친 제목"}})  # changed
        m = self.resume()  # the canvas now
        self.assertTrue(m["draft"]["stale"])  # the page offers to write it again
        self.c.post("/api/v1/facts/decide", {"cid": cid, "action": "drop"})  # the fact is gone
        m = self.resume()  # the canvas now
        self.assertGreater(m["counts"]["unsupported"], 0)  # what rested on it is marked, and stops the export

    def test_the_edition_is_typeset_from_the_draft(self):
        self.write()  # written
        api = self.c.api  # the object behind the client
        out = api.tasks.edition_inputs(GENERAL, "ko")  # what the typesetting reads
        prof = json.loads((out / "profile.json").read_text(encoding="utf-8"))  # the edition's profile
        self.assertEqual(self.stored()["summary"]["headline"], prof["summary"]["headline"])  # the draft's sentences
        self.assertEqual("서윤", prof["person"]["name"][-2:])  # the facts' name

    def test_no_agent_writes_nothing(self):
        os.environ.pop("OFFEROWL_PANEL_AGENT", None)  # the stand-in off
        self.c.post("/api/v1/settings", {"backend": "none"})  # no agent
        got = self.write()  # asked anyway
        self.assertEqual("error", got["state"])  # refused
        self.assertEqual("agent_unavailable", got["error"]["code"])  # the band offers to turn it on
        self.assertFalse((self.tmp / "workspace" / "jobs" / GENERAL / "draft.json").exists())  # nothing written


if __name__ == "__main__":  # run as a script
    unittest.main()
