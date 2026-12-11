#!/usr/bin/env python3
"""What each edition prints by default (src/market.py) and how a record is read (src/record.py): a new graduate with two
internships and a capstone, a nurse, a teacher moving into data work and the fictional engineer of the examples. Every
person is fictional.

Run: python3 -m unittest discover -s tests/app -p test_market.py -v
"""
import datetime  # a fixed today for ongoing roles
import json  # the example profile
import pathlib  # paths
import sys  # the engine on the import path
import unittest  # the runner

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
sys.path.insert(0, str(ROOT / "src"))  # the engine's flat modules
import market  # noqa: E402  the module under test
import record  # noqa: E402  and the record's rules

NEW_GRAD = {"schema": "resume-profile/0.1", "person": {"name": "한지우", "email": "jiwoo@example.com"},  # a marketing graduate
            "roles": [{"org": "누리식품", "type": "intern", "title": "마케팅 인턴", "start": "2025.07", "end": "2025.08"},
                      {"org": "하늘광고", "type": "intern", "title": "콘텐츠 인턴", "start": "2025.01", "end": "2025.02"}],
            "education": [{"school": "한빛대학교", "major": "경영학", "start": "2020.03", "end": "2026.02"}],
            "projects": [{"title": "지역 카페 SNS 캠페인 캡스톤", "context": "한빛대학교", "kind": "study", "summary": "캡스톤 팀에서 인스타그램 캠페인을 기획함"}]}
NURSE = {"schema": "resume-profile/0.1", "person": {"name": "윤서연", "email": "seoyeon@example.com"},  # a ward nurse moving hospitals
         "roles": [{"org": "새봄병원", "title": "간호사", "start": "2019.03", "end": None}]}
CHANGER = {"schema": "resume-profile/0.1", "person": {"name": "Sam Rivera", "email": "sam@example.com"},  # a teacher into data work
           "roles": [{"org": "Lakeside High School", "title": "Math Teacher", "start": "2016.09", "end": "2024.06"},
                     {"org": "Evening Tutors", "type": "part-time", "title": "Tutor", "start": "2018.01", "end": "2019.12"},
                     {"org": "City Food Bank", "type": "volunteer", "title": "Volunteer", "start": "2015.01", "end": "2024.12"}],
           "projects": [{"title": "School attendance dashboard", "context": "Data bootcamp", "kind": "study"}]}
ENGINEER = json.loads((ROOT / "examples" / "sample_full_ko.json").read_text(encoding="utf-8"))  # the fictional engineer


class RecordTests(unittest.TestCase):
    """Role types, the months a career counts and what makes a record."""

    def test_a_role_with_no_type_is_full_time(self):
        self.assertEqual("full-time", record.role_type({"org": "x"}))
        self.assertEqual("intern", record.role_type({"org": "x", "type": "intern"}))
        self.assertEqual("full-time", record.role_type({"org": "x", "type": "astronaut"}))  # unknown reads as the default

    def test_internships_never_count_toward_a_career(self):
        self.assertFalse(record.has_full_time(NEW_GRAD))  # interns only
        self.assertEqual(0, record.employed_months(NEW_GRAD))  # no career length

    def test_jobs_held_at_once_count_once_and_volunteering_never(self):
        # 2016.09 to 2024.06 is 94 months; the tutoring inside it adds none; the food bank is volunteering
        self.assertEqual(94, record.employed_months(CHANGER))

    def test_an_ongoing_job_runs_to_this_month(self):
        self.assertEqual(12, record.employed_months(NURSE, today=datetime.date(2020, 2, 1)))  # 2019.03 to 2020.02

    def test_the_engineers_total_is_as_before(self):
        self.assertEqual(114, record.employed_months(ENGINEER, today=datetime.date(2026, 12, 1)))  # three jobs, no overlap

    def test_projects_list_as_one_more_entry_that_is_the_same_list(self):
        roles = record.work_roles(NEW_GRAD)  # the two internships, then the projects
        self.assertEqual(3, len(roles))
        self.assertTrue(record.is_projects_role(roles[-1]))
        self.assertIs(NEW_GRAD["projects"], roles[-1]["projects"])  # a draft written into it lands in projects[]
        self.assertEqual(1, len(record.work_roles(NURSE)))  # no projects: the roles alone

    def test_a_school_a_project_or_an_activity_make_a_record(self):
        base = {"schema": "resume-profile/0.1", "person": {"name": "a", "email": "a@example.com"}}
        self.assertFalse(record.has_record(base))  # a name and an email alone
        self.assertTrue(record.has_record({**base, "education": [{"school": "한빛대학교"}]}))
        self.assertTrue(record.has_record({**base, "projects": [{"title": "Personal budget app"}]}))
        self.assertTrue(record.has_record({**base, "sections": [{"title": "대외활동", "kind": "activity", "items": ["마케팅 동아리 회장"]}]}))
        self.assertFalse(record.has_record({**base, "sections": [{"title": "자격증", "items": []}]}))  # an empty list says nothing


class MarketTests(unittest.TestCase):
    """The table, by market and by whether the person has held a full-time job, and the person's choices over it."""

    def test_a_new_graduates_korean_edition_is_the_table_form_on_two_pages(self):
        d = market.edition_defaults("ko", NEW_GRAD, {})
        self.assertEqual(("table", 2, True, True, "bold", "2022.03", False, "a4"),
                         (d["form"], d["max_pages"], d["photo"], d["service"], d["highlight"], d["date_style"], d["heads_en"], d["paper"]))

    def test_a_new_graduates_english_edition_is_one_column_on_one_page(self):
        d = market.edition_defaults("en", NEW_GRAD, {})
        self.assertEqual(("compact", 1, False, False, False, False, "none", "Mar 2022"),
                         (d["form"], d["max_pages"], d["photo"], d["about"], d["motivation"], d["service"], d["highlight"], d["date_style"]))

    def test_a_nurses_editions(self):
        self.assertEqual(("detailed", 3), tuple(market.edition_defaults("ko", NURSE, {})[k] for k in ("form", "max_pages")))
        self.assertEqual(("compact", 2), tuple(market.edition_defaults("en", NURSE, {})[k] for k in ("form", "max_pages")))

    def test_an_older_setting_prints_as_before_in_both_editions(self):
        s = {"photo": False, "form": "detailed"}  # a workspace from before: the photo off, the detailed form
        for lang in ("ko", "en"):
            d = market.edition_defaults(lang, ENGINEER, s)
            self.assertEqual((False, "detailed"), (d["photo"], d["form"]), lang)

    def test_an_uploaded_photo_goes_where_the_edition_prints_one(self):
        s = {"photo": True}  # set by every upload
        self.assertEqual((True, False), (market.edition_defaults("ko", ENGINEER, s)["photo"], market.edition_defaults("en", ENGINEER, s)["photo"]))

    def test_the_persons_choice_for_an_edition_wins(self):
        s = {"photo": True, "editions": {"en": {"photo": False, "highlight": "yellow", "max_pages": 3, "paper": "letter", "date_style": "2022.03"}}}
        d = market.edition_defaults("en", ENGINEER, s)
        self.assertEqual((False, "yellow", 3, "letter", "2022.03"), (d["photo"], d["highlight"], d["max_pages"], d["paper"], d["date_style"]))
        self.assertTrue(market.edition_defaults("ko", ENGINEER, s)["photo"])  # the other edition keeps the older setting

    def test_values_an_edition_does_not_take_are_ignored(self):
        s = {"editions": {"ko": {"highlight": "pink", "max_pages": 40, "photo": "yes", "form": "poster", "unknown": 1}}}
        self.assertEqual(market.table("ko", NURSE), market.edition_defaults("ko", NURSE, s))

    def test_job_cfg_says_every_part(self):
        cfg = market.job_cfg(market.edition_defaults("en", NEW_GRAD, {}))
        self.assertEqual({"form": "compact", "highlight": "none", "headsEn": False, "dateStyle": "Mar 2022", "paper": "a4",
                          "about": False, "motivationPart": False, "service": False}, cfg)
        ko = market.job_cfg(market.edition_defaults("ko", NEW_GRAD, {}))  # printed parts are said too
        self.assertEqual((True, True, True), (ko["about"], ko["motivationPart"], ko["service"]))

    def test_the_documents_colour_is_mono_until_one_is_picked(self):
        self.assertEqual("mono", market.doc_theme({}))
        self.assertEqual("navy", market.doc_theme({"doc_theme": "navy"}))
        self.assertEqual("mono", market.doc_theme({"doc_theme": "rainbow"}))

    def test_the_editions_a_run_makes(self):
        self.assertEqual(["ko", "en"], market.edition_langs({}))
        self.assertEqual(["en"], market.edition_langs({"langs": ["en"]}))
        self.assertEqual(["ko", "en"], market.edition_langs({"langs": ["en", "ko"]}))  # one order
        self.assertEqual(["ko", "en"], market.edition_langs({"langs": "ko"}))  # not a list: the default


if __name__ == "__main__":
    unittest.main()
