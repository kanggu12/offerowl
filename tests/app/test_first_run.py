#!/usr/bin/env python3
"""The first run for people other than an engineer: the editions and the deck a run makes (the settings `langs` and `deck`,
which the setup guide asks), and the fictional people "Try an example" offers, closest to those answers first. Fictional
people only; no model is called and nothing is typeset (the typesetting steps are stood in for).

  python3 -m unittest tests/app/test_first_run.py -v
"""
import json  # the people's files
import os  # the stand-in's switch
import pathlib  # paths
import shutil  # temporary folders
import sys  # the import path
import tempfile  # a data folder per test
import unittest  # the runner
from unittest import mock  # the typesetting stand-in

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
for p in (ROOT, ROOT / "src", ROOT / "tests" / "app", ROOT / "tests" / "render"):  # apps/, the engine, the helpers beside this file
    sys.path.insert(0, str(p))
from apps.api.client import Client  # noqa: E402  the API in this process
from apps.api.services import applications  # noqa: E402  adding a job
from apps.api.services.profile import sources  # noqa: E402  the people and their files
from core.schema import validate  # noqa: E402  the profile's schema
import cover  # noqa: E402  src/cover.py: the posting parser
from test_blind import Builds  # noqa: E402  the example kept whole, with the typesetting stood in for
from test_choices import Base  # noqa: E402  one data folder per test, nothing real called
from test_pdftools import write_pdf  # noqa: E402  a one-page PDF

POSTING = (ROOT / "examples" / "cover" / "posting_ko.md").read_text(encoding="utf-8")  # a fictional posting


class EditionSettings(Base):
    """`langs` and `deck`: what is kept, and what is refused with the setting's name."""

    def test_the_languages_are_kept_in_the_runs_order(self):
        a = self.make()
        self.assertNotIn("langs", a.settings())  # missing: both, as every workspace before had them
        a.set_settings({"langs": ["en", "ko"]})  # both, in any order
        self.assertEqual(["ko", "en"], a.settings()["langs"])  # kept in the order a run makes them
        a.set_settings({"langs": ["en", "en"]})  # one twice
        self.assertEqual(["en"], a.settings()["langs"])  # once
        for bad in ("ko", [], ["fr"], ["ko", 1], None):  # a word, nothing, a language no edition has, a number, null
            with self.assertRaises(ValueError) as e:
                a.set_settings({"langs": bad})
            self.assertEqual("langs", str(e.exception))  # the setting it names
        self.assertEqual(["en"], a.settings()["langs"])  # and nothing changed

    def test_the_deck_is_a_switch(self):
        a = self.make()
        self.assertTrue(a.tasks.deck_wanted())  # missing: a deck, as before
        a.set_settings({"deck": False})
        self.assertIs(False, a.settings()["deck"])
        self.assertFalse(a.tasks.deck_wanted())
        with self.assertRaises(ValueError) as e:
            a.set_settings({"deck": "no"})  # a word for a switch
        self.assertEqual("deck", str(e.exception))
        a.set_settings({"deck": True})
        self.assertTrue(a.tasks.deck_wanted())


class People(Base):
    """The people of examples/people.json: each one's files, the list in order, and one added by its id."""

    def test_every_person_has_a_profile_that_fits_the_schema(self):
        everyone = sources.people()  # those whose files are all there
        listed = json.loads(sources.PEOPLE.read_text(encoding="utf-8"))["people"]  # those the file names
        self.assertEqual([p["id"] for p in listed], [p["id"] for p in everyone])  # no one dropped for a missing file
        self.assertIn("engineer", [p["id"] for p in everyone])  # the engineer stays
        for p in everyone:
            self.assertEqual({"ko", "en"}, set(p["about"]), p["id"])  # who they are, in both of the page's languages
            for lang, f in p["profiles"].items():
                doc = json.loads(f.read_text(encoding="utf-8"))
                self.assertEqual([], validate.check("profile", doc), (p["id"], lang))  # the shape every reader expects
                self.assertTrue(doc["person"]["email"].endswith(("@example.com", "@example.org")), p["id"])  # no one's real address
            if p["id"] != "engineer":
                src = sources.ROOT / "examples" / p["sources"]  # the files such a person brings
                self.assertTrue(src.is_dir() and any(src.iterdir()), p["id"])
                kinds = {i["kind"] for i in cover.parse_posting((src.parent / "posting.md").read_text(encoding="utf-8"))["items"]}  # a posting to try
                self.assertEqual({"duty", "requirement", "preferred"}, kinds, p["id"])  # its sections read as the parser reads any posting

    def test_an_english_person_has_no_photo_and_a_local_phone(self):
        for p in sources.people():
            if p["lang"] != "en":
                continue
            doc = json.loads(p["profiles"]["en"].read_text(encoding="utf-8"))
            self.assertNotIn("photo", doc["person"], p["id"])  # a US or UK resume carries none
            self.assertFalse(doc["person"]["phone"].startswith("010"), p["id"])  # a number of the country they apply in
            self.assertTrue(doc["person"]["name"].isascii(), p["id"])  # a name in Latin letters

    def test_the_closest_person_comes_first(self):
        a = self.make()
        ids = lambda lang: [p["id"] for p in sources.examples(a, lang)["people"]]  # noqa: E731  the list as the page gets it
        self.assertEqual("ko", sources.examples(a, "ko")["people"][0]["lang"])  # no answer yet: the page's language
        self.assertEqual("en", sources.examples(a, "en")["people"][0]["lang"])
        a.set_settings({"langs": ["en"]})  # the setup's answer: English only
        self.assertEqual("en", sources.examples(a, "ko")["people"][0]["lang"])  # wins over the page's language
        self.assertEqual("Jordan Avery", sources.examples(a, "ko")["people"][0]["name"])  # an English profile's name, on a Korean page too
        a.set_settings({"langs": ["ko", "en"]})  # both
        self.assertEqual("engineer", sources.examples(a, "ko")["closest"])  # the one person with a profile in both
        self.assertEqual(sorted(ids("ko")), sorted(ids("en")))  # every person on either page
        about = {p["id"]: p["about"] for p in sources.examples(a, "ko")["people"]}  # the page's words
        self.assertFalse(any(x.isascii() for x in about.values()), about)  # in Korean on a Korean page

    def test_the_api_lists_them_and_refuses_a_name_it_does_not_have(self):
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-people-"))  # the data folder
        self.addCleanup(shutil.rmtree, tmp, True)
        c = Client(tmp / "data")
        self.addCleanup(c.settle, 120)  # a reading still running would write after the folder is gone
        got = c.get("/api/v1/examples", lang="en")
        self.assertEqual(got["closest"], got["people"][0]["id"])
        for bad in ("nobody", 3):  # a name the list does not have, a number
            with self.assertRaises(RuntimeError) as e:
                c.post("/api/v1/example", {"lang": "en", "person": bad})
            self.assertIn('"person"', str(e.exception))  # what it names
        self.assertEqual([], c.get("/api/v1/state")["materials"])  # nothing added

    def test_a_person_added_by_id_reads_as_their_profile(self):
        # the nurse and the new graduate: their names, a licence or an internship, and no engineer's facts
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-people-"))  # the data folder
        self.addCleanup(shutil.rmtree, tmp, True)
        c = Client(tmp / "data")
        self.addCleanup(c.settle, 120)
        for pid, name, word in (("nurse-ko", "최가람", "다라의료원"), ("newgrad-marketing-ko", "이하늘", "다라식품")):
            got = c.post("/api/v1/example", {"lang": "ko", "person": pid})
            self.assertTrue(got["material"]["example"])  # marked as a fictional person's file
            c.wait("ingest", 120)
            c.post("/api/v1/facts/keep-all", {})
            prof = c.get("/api/v1/profile")["profile"]
            self.assertEqual(name, prof["person"]["name"])  # the person named, not the engineer
            self.assertIn(word, json.dumps(prof, ensure_ascii=False))  # their own work
            self.assertNotIn("알파페이", json.dumps(prof, ensure_ascii=False))  # none of the engineer's
            c.post("/api/v1/materials/remove", {"id": got["material"]["id"]})  # taken out again
            self.assertNotEqual(name, c.get("/api/v1/state")["details"].get("name"))  # their name left with the file
        self.assertTrue(sources.example_person({"name": "Jordan Avery", "email": "jordan.avery@example.com"}))  # an edition of any of them reads as an example's
        self.assertFalse(sources.example_person({"name": "Jordan Avery", "email": "jordan@elsewhere.example"}))

    def test_a_request_with_no_person_gets_the_engineer_as_before(self):
        self.assertEqual(sources.EXAMPLE, sources.example_file("ko"))
        self.assertEqual(sources.EXAMPLE_EN, sources.example_file("en"))
        self.assertEqual("sample_full_ko.json", sources.example_file("ko", "engineer").name)  # the engineer in full on a Korean page
        self.assertEqual("sample_full_en.json", sources.example_file("en", "engineer").name)  # and on an English one
        self.assertEqual("profile.json", sources.example_file("ko", "designer-en").name)  # an English-only person on a Korean page: theirs

    def test_with_no_people_file_the_list_is_empty(self):
        a = self.make()
        with mock.patch.object(sources, "PEOPLE", pathlib.Path(self.tmp) / "none.json"):
            self.assertEqual({"people": [], "closest": None}, sources.examples(a, "ko"))
            self.assertEqual(sources.EXAMPLE, sources.example_file("ko"))  # the engineer still answers


class NoDeck(Builds):
    """With `deck` off a build typesets the resume alone, and a deck the person brought still goes."""

    PDF = b"%PDF-1.4\n% a fictional one-page file\n%%EOF\n"  # enough for the type check of an own file

    def test_a_build_draws_no_deck_when_it_is_off(self):
        a = self.person()
        self.stand_in(a)
        a.set_settings({"deck": False})
        a.tasks._build("-general", "ko", "mono", 3, False, False, False)  # the general edition, no letter
        steps = [c[0] for c in self.calls]
        self.assertIn("resume", steps)
        self.assertNotIn("deck", steps)  # no deck drawn
        rec = self.record(a, "-general")
        self.assertEqual(0, rec.get("slides") or 0)
        self.assertNotIn("deck.pdf", rec.get("hashes") or {})
        self.calls.clear()
        a.set_settings({"deck": True})  # on again
        a.tasks._build("-general", "ko", "mono", 3, False, False, False)
        self.assertIn("deck", [c[0] for c in self.calls])  # drawn as before

    def test_a_deck_the_person_brought_still_goes(self):
        a = self.person()
        self.stand_in(a)
        a.set_settings({"deck": False})
        jid = applications.add_job(a, {"company": "Deltasoft", "posting": POSTING})
        from apps.api.services import documents  # the job's own files
        documents.keep_own_file(a, jid, "ko", "deck", "mine.pdf", self.PDF)  # their own portfolio
        a.tasks._build(jid, "ko", "mono", 3, False, False, False)
        self.assertNotIn("deck", [c[0] for c in self.calls])  # none drawn
        self.assertIn("deck.pdf", self.record(a, jid).get("hashes") or {})  # theirs goes with the resume

    def test_the_draft_asks_for_no_deck_words_when_it_is_off(self):
        import write_resume as W  # src/write_resume.py: the call a draft makes
        a = self.person()
        seen = []  # the parts each draft was told to leave out

        def draft(prof, **kw):  # the drafting stand-in: no model, the profile as it was
            seen.append(tuple(kw.get("skip") or ()))
            raise W.Stopped("stand-in")  # the task reports it failed, and nothing is written
        with mock.patch.object(a.tasks, "backend", return_value="claude-code"), mock.patch.object(W, "draft", side_effect=draft):
            a.set_settings({"deck": False})  # the resume sent alone
            a.tasks._write("-general", "ko")
            a.set_settings({"deck": True})  # a deck made again
            a.tasks._write("-general", "ko")
        self.assertIn("deck", seen[0])  # the deck's opening words are never asked for
        self.assertNotIn("deck", seen[1])  # and asked for again with a deck


class RunWithoutDeck(unittest.TestCase):
    """The automatic run takes no figures step when no deck is made."""

    def test_the_run_skips_the_decks_figures(self):
        env = {k: os.environ.get(k) for k in ("OFFEROWL_PANEL_AGENT", "OFFEROWL_PANEL_BACKEND", "OFFEROWL_DESKTOP")}  # put back afterwards
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-nodeck-"))  # the data folder
        os.environ["OFFEROWL_PANEL_AGENT"] = "standin"  # no real model
        os.environ.pop("OFFEROWL_PANEL_BACKEND", None)
        os.environ["OFFEROWL_DESKTOP"] = str(tmp / "Desktop")  # the exports land here
        c = Client(tmp / "data")
        built = []

        def build(job_id, lang, theme, max_pages, with_cover=True, write_cover=False, deck=True):  # the typesetting stand-in: a resume alone (deck: what the run asks for)
            built.append((job_id, lang))
            d = c.api.tasks.build_dir(job_id, lang)
            d.mkdir(parents=True, exist_ok=True)
            write_pdf(d / "resume.pdf", [[(72, 72, 12, "Garam Choi")]])
            (d / "build.json").write_text(json.dumps({"pages": 1, "hashes": {}}), encoding="utf-8")
            c.api.tasks._set(f"build:{job_id}", state="done")

        patch = mock.patch.object(c.api.tasks, "_build", side_effect=build)
        patch.start()
        try:
            c.api.set_settings({"deck": False})  # the nurse sends the resume alone
            notes = tmp / "notes.txt"
            notes.write_text("경력: 다라의료원 | 2023.03 ~ | 간호사 | 내과계 중환자실에서 CRRT와 인공호흡기 환자를 간호한다\n", encoding="utf-8")  # a fictional note
            c.post("/api/v1/autopilot", {"paths": [str(notes)]})
            rec = c.wait("autopilot", 600)
            ids = [s["id"] for s in rec.get("steps") or []]
            self.assertNotIn("figures", ids, rec)  # no figures for a deck no one makes
            self.assertIn("typeset", ids)
            self.assertTrue(built)  # the resume still made
        finally:
            try:
                c.settle(120)
            finally:
                patch.stop()
                for k, v in env.items():
                    os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
                shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
