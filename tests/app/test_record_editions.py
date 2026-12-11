#!/usr/bin/env python3
"""How each edition prints the record (src/market.py through the documents service): a new graduate's Korean edition in the
table form, the English one in one column with no photo, about-me or service, the person's own choices per edition through
POST /api/v1/settings, the canvas's model with the education first, internships under their own heading and projects outside
employment, a role whose dates are only its projects' dates, the drafting asked only for the editions picked, the space
of a resume shared by what the work says to the job, and a run's editions and deck. Every person is fictional.

Run: python3 -m unittest discover -s tests/app -p test_record_editions.py -v
"""
import json  # the fixture
import pathlib  # paths
import sys  # the engine on the import path
import time  # the example's reading
import unittest  # the runner
from unittest import mock  # the agent stood in for

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
sys.path.insert(0, str(ROOT))  # apps/ is found from here
sys.path.insert(0, str(ROOT / "src"))  # and the engine's modules
import write_resume as W  # noqa: E402  the drafting's shares
from test_choices import Base  # noqa: E402  one data folder per test, nothing real called
from apps.api.services import profile  # noqa: E402  the fictional example
from apps.api.services.documents import documents as canvas  # noqa: E402  the canvas's model
from apps.api.routes import Router  # noqa: E402  the table the panel calls

GRAD = ROOT / "tests" / "parts" / "fixtures" / "new_grad_ko.json"  # a marketing graduate with two internships and a capstone
SKIN = ROOT / "apps" / "panel" / "static" / "skin.css"  # the canvas's last layer


class Editions(Base):
    """A workspace whose profile is the new graduate's, or the engineer's example."""

    def graduate(self, edit=None):
        a = self.make()  # the PC, nothing real called
        prof = a.ws.path("profile", "profile.json")  # where the profile is kept
        prof.parent.mkdir(parents=True, exist_ok=True)
        data = json.loads(GRAD.read_text(encoding="utf-8"))  # the graduate
        if edit:  # a variant of the person
            edit(data)
        prof.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return a

    def engineer(self):
        a = self.make()
        profile.add_example(a, "ko")  # the fictional engineer
        for _ in range(200):  # its reading runs in a thread of its own
            if a.tasks.state().get("ingest", {}).get("state") != "running":
                break
            time.sleep(0.05)
        status, body, _ = Router(a).handle("POST", "/api/v1/facts/keep-all", None, {})  # every fact kept
        self.assertEqual(200, status, body)
        return a

    @staticmethod
    def keys(model):
        """The canvas's sections, by their keys (a list's heading by its title)."""
        return [b.get("key") or b.get("title") for b in model["blocks"] if b.get("type") == "section"]


class MarketTests(Editions):
    def test_a_new_graduates_korean_edition_is_the_table_form_and_the_english_one_a_page_in_one_column(self):
        a = self.graduate()
        ko, en = a.tasks.edition_cfg(None, "ko", None), a.tasks.edition_cfg(None, "en", None)  # what each edition's build is told
        self.assertEqual(("table", "mono", "bold", "2022.03", False), (ko["form"], ko["theme"], ko["highlight"], ko["dateStyle"], ko["headsEn"]))
        self.assertNotIn(False, (ko.get("service"), ko.get("motivationPart"), ko.get("about")))  # the Korean parts printed
        self.assertEqual(("compact", "none", "Mar 2022", False, False, False), (en["form"], en["highlight"], en["dateStyle"], en["service"], en["motivationPart"], en["about"]))
        self.assertEqual((2, 1), (a.tasks.edition_look(None, "ko")["max_pages"], a.tasks.edition_look(None, "en")["max_pages"]))
        self.assertFalse(a.tasks.photo_for_build(a.tasks.edition_look(None, "en")))  # an English edition prints no photo

    def test_the_documents_colour_is_mono_when_none_was_picked(self):
        a = self.graduate()
        self.assertEqual("mono", a.tasks.doc_theme())
        a.set_settings({"doc_theme": "teal"})  # picked
        self.assertEqual(("teal", "teal"), (a.tasks.doc_theme(), a.tasks.edition_cfg(None, "ko", None)["theme"]))

    def test_each_editions_own_choice_is_kept_checked_and_cleared(self):
        a = self.graduate()
        r = Router(a)  # as the panel asks
        status, body, _ = r.handle("POST", "/api/v1/settings", None, {"editions": {"ko": {"highlight": "yellow", "max_pages": 3}, "en": {"photo": True, "paper": "letter"}}})
        self.assertEqual(200, status, body)
        self.assertEqual(("yellow", 3), (a.tasks.edition_cfg(None, "ko", None)["highlight"], a.tasks.edition_look(None, "ko")["max_pages"]))
        self.assertEqual((True, "letter"), (a.tasks.edition_look(None, "en")["photo"], a.tasks.edition_cfg(None, "en", None)["paper"]))
        self.assertEqual("yellow", a.state()["looks"]["ko"]["highlight"])  # the state says what each edition prints now
        r.handle("POST", "/api/v1/settings", None, {"editions": {"ko": {"highlight": None}}})  # back to the edition's default
        self.assertEqual(("bold", 3), (a.tasks.edition_look(None, "ko")["highlight"], a.tasks.edition_look(None, "ko")["max_pages"]))  # the other choice stays
        for bad in ({"editions": {"fr": {}}}, {"editions": {"ko": {"highlight": "pink"}}}, {"editions": {"ko": {"colour": "red"}}}, {"editions": []},
                    {"langs": []}, {"langs": ["ko", "fr"]}, {"deck": "no"}, {"doc_theme": 3}):
            status, body, _ = r.handle("POST", "/api/v1/settings", None, bad)
            self.assertEqual(400, status, (bad, body))
        self.assertEqual(3, a.tasks.edition_look(None, "ko")["max_pages"])  # a refused request kept nothing
        r.handle("POST", "/api/v1/settings", None, {"langs": ["en", "ko"], "deck": False})
        self.assertEqual((["ko", "en"], False), (a.settings()["langs"], a.settings()["deck"]))  # in the editions' order

    def test_an_uploaded_photo_does_not_reach_the_english_edition(self):
        a = self.graduate()
        a.set_settings({"photo": True})  # as every upload sets it
        self.assertEqual((True, False), (a.tasks.edition_look(None, "ko")["photo"], a.tasks.edition_look(None, "en")["photo"]))


class CanvasTests(Editions):
    def test_a_new_graduates_canvas_opens_with_the_education_and_has_no_career_summary(self):
        a = self.graduate()
        m = canvas.resume(a.tasks, "ko", None, None)  # the Korean edition
        self.assertEqual(("table", "bold", False), (m["form"], m["highlight"], m["heads_en"]))
        keys = self.keys(m)
        self.assertEqual(["edu", "intern", "projects"], keys[:3], keys)  # the education first, then the internships and the projects
        self.assertNotIn("career", [b.get("type") for b in m["blocks"]])  # no career summary, no total
        projects = next(b for b in m["blocks"] if b.get("type") == "projects")["projects"]
        self.assertEqual([("지역 카페 SNS 캠페인 캡스톤", "한빛대학교", "2025.09 ~ 2025.12")], [(p["title"], p["context"], p["period"]) for p in projects])
        edu = next(b for b in m["blocks"] if b.get("type") == "education")["rows"][0]
        self.assertEqual("학점 3.8/4.5, 우등 졸업", edu["more"])
        self.assertTrue(all(b.get("en") == "" for b in m["blocks"] if b.get("type") == "section"))  # no faint English heading on a Korean edition by default

    def test_a_role_with_no_dates_of_its_own_shows_its_projects_dates_in_the_career_summary(self):
        def hired(d):  # the second internship became a full-time job whose own dates were never given
            d["roles"][1]["type"] = "full-time"
        a = self.graduate(hired)
        m = canvas.resume(a.tasks, "ko", None, None)
        rows = next(b for b in m["blocks"] if b.get("type") == "career")["rows"]  # with a full-time job there is a summary
        self.assertEqual(["2025.07 ~ 2025.08", "2024.12 ~ 2025.01"], [r["period"] for r in rows])  # the job's period from its projects, never an empty cell
        self.assertEqual(["", ""], [r.get("tenure") or "" for r in rows])  # no time is made up from the projects' dates

    def test_the_english_edition_leaves_out_the_service_and_the_about_me(self):
        a = self.graduate()
        with mock.patch.object(a.tasks, "english_for", return_value=a.ws.path("profile", "profile.json")):  # its translation stood in for by the profile itself
            keys = self.keys(canvas.resume(a.tasks, "en", None, None))
        self.assertNotIn("service", keys)
        self.assertNotIn("about", keys)
        self.assertNotIn("motivation", keys)
        self.assertEqual("edu", keys[0], keys)

    def test_the_engineers_canvas_keeps_its_order(self):
        a = self.engineer()
        keys = self.keys(canvas.resume(a.tasks, "ko", None, None))
        self.assertEqual(["overview", "career", "edu"], keys[:3], keys)  # as before

    def test_a_company_band_with_no_place_keeps_its_dates_at_the_right(self):
        css = SKIN.read_text(encoding="utf-8")  # the band's name and dates ran together with no place between them
        self.assertIn(".r-band .when { margin-left: auto; }", css)
        self.assertIn(".r-band .place + .when { margin-left: 0; }", css)


class DraftingTests(Editions):
    def asked(self, a):
        """The editions and parts the drafting was asked for (the agent stood in for: no model is called)."""
        seen = {}

        def stop(*args, **kw):  # the drafting's call, kept, then stopped as a model that never answered
            seen.update(kw)
            raise W.Stopped("stand-in")
        with mock.patch.object(a.tasks, "backend", return_value="claude"), mock.patch("write_resume.draft", side_effect=stop):
            self.assertEqual("failed", a.tasks._write("-general", "ko")["state"])
        return seen

    def test_only_the_editions_picked_are_drafted(self):
        a = self.graduate()
        self.assertEqual((("ko", "en"), ()), (self.asked(a)["langs"], self.asked(a)["skip"]))  # both by default, the Korean one prints the about-me
        a.set_settings({"langs": ["ko"]})
        self.assertEqual(("ko",), self.asked(a)["langs"])
        a.set_settings({"langs": ["en"]})  # an English edition alone prints no about-me
        self.assertEqual((("en",), ("about",)), (self.asked(a)["langs"], self.asked(a)["skip"]))

    def test_the_space_goes_to_the_work_that_speaks_to_the_job_when_there_is_no_full_time_job(self):
        roles = [{"key": "long", "months": 24, "projects": [(None, "p1", None), (None, "p2", None), (None, "p3", None)]},
                 {"key": "short", "months": 3, "projects": [(None, "p4", None), (None, "p5", None), (None, "p6", None)]}]
        tenure = W.shares(roles, 6)  # by time: the long one takes nearly all
        relevance = W.shares(roles, 6, space="relevance", fit={"short": 9, "long": 0})  # the short internship answers the posting
        self.assertGreater(tenure["long"][1], tenure["short"][1])
        self.assertGreater(relevance["short"][1], relevance["long"][1])

        class Ctx:  # the drafting's context, as space_of reads it
            profile = {"roles": [{"org": "A", "type": "intern"}]}
            posting = None
            lex = None
        self.assertEqual("relevance", W.space_of(Ctx, [])[0])  # no full-time job: what speaks to the job comes first
        Ctx.profile = {"roles": [{"org": "A"}]}  # a full-time job
        self.assertEqual("tenure", W.space_of(Ctx, [])[0])


class RunTests(Editions):
    def test_a_run_makes_the_editions_picked_and_the_deck_when_asked(self):
        from apps.api.services.agent.autopilot import Run  # noqa: E402  a run's steps
        a = self.graduate()
        run = Run.__new__(Run)  # its helpers only, no thread started
        run.api, run.t = a, a.tasks
        self.assertEqual((["ko", "en"], True), (run.langs(), run.deck()))
        a.set_settings({"langs": ["ko"], "deck": False})
        self.assertEqual((["ko"], False), (run.langs(), run.deck()))


if __name__ == "__main__":
    unittest.main()
