#!/usr/bin/env python3
"""The record built from a person's facts (src/review.py accept and reject, apps/api/services/profile/facts.py): an internship
and its description, a capstone, a club project and a personal one kept apart from the jobs, activities, licences, language
tests, training, service and links in their own places, and a resume made with no job held. Also the person's location,
links and what they want from an offer, typed in "Your details". Every person is fictional.

Run: python3 -m unittest discover -s tests/app -p test_record_intake.py -v
"""
import pathlib  # paths
import sys  # the engine on the import path
import unittest  # the runner

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
sys.path.insert(0, str(ROOT))  # apps/ is found from here
sys.path.insert(0, str(ROOT / "src"))  # and the engine's modules
import review  # noqa: E402  the module under test
from apps.api.services.profile import facts as F  # noqa: E402  the profile's problems and the details' shapes
from test_choices import Base  # noqa: E402  one data folder per test, nothing real called
from apps.api.services import profile  # noqa: E402  the person's actions

INTERN = {"kind": "internship", "org": "누리식품", "period": "2025.07 ~ 2025.08", "title": "마케팅 인턴",
          "statement": "브랜드 인스타그램 게시물 기획과 운영을 맡음", "quote": "누리식품 마케팅 인턴"}  # a new graduate's internship
CAPSTONE = {"kind": "project", "org": "한빛대학교", "period": "2025.09 ~ 2025.12", "title": "지역 카페 SNS 캠페인 캡스톤",
            "statement": "네 명이 한 팀으로 지역 카페의 인스타그램 캠페인을 기획함", "quote": "캡스톤"}  # a course's project
CLUB_PROJECT = {"kind": "project", "org": "마케팅 동아리 브랜더스", "title": "교내 축제 홍보 영상", "statement": "축제 홍보 영상을 기획함", "quote": "홍보 영상"}
OWN_PROJECT = {"kind": "project", "org": "", "title": "가계부 앱", "statement": "혼자 만든 가계부 앱", "quote": "가계부 앱"}  # the person's own work
CLUB = {"kind": "activity", "org": "마케팅 동아리 브랜더스", "period": "2023.03 ~ 2024.02", "title": "마케팅 동아리 회장", "statement": "", "quote": "동아리 회장"}
TOEIC = {"kind": "language", "org": "ETS", "period": "2025.05", "title": "TOEIC 900", "statement": "", "quote": "TOEIC 900"}
SERVICE = {"kind": "service", "org": "", "period": "2020.03 ~ 2021.09", "title": "육군 병장 만기전역", "statement": "", "quote": "육군 병장 만기전역"}
LINK = {"kind": "link", "org": "", "period": "", "title": "포트폴리오", "statement": "https://jiwoo.design", "quote": "https://jiwoo.design"}
RN = {"kind": "licence", "org": "보건복지부", "period": "2019.02", "title": "간호사 면허", "statement": "", "quote": "간호사 면허"}  # a nurse's licence
BLS = {"kind": "certificate", "org": "대한심폐소생협회", "period": "2024.04", "title": "BLS Provider", "statement": "BLS Provider", "quote": "BLS Provider"}


def draft_with(*cands) -> dict:
    """An empty draft with these facts kept, in order."""
    d = review.empty()  # nothing yet
    for c in cands:
        review.accept(d, c)
    return d


class NewGraduateTests(unittest.TestCase):
    """A marketing graduate with an internship, a capstone, a club and a language test: no job is invented."""

    def test_an_internship_is_a_role_of_its_own_type_with_its_description_first(self):
        d = draft_with(INTERN)
        r = d["roles"][0]
        self.assertEqual(("누리식품", "intern", "마케팅 인턴", "2025.07", "2025.08"), (r["org"], r["type"], r["title"], r["start"], r["end"]))
        self.assertEqual("브랜드 인스타그램 게시물 기획과 운영을 맡음", r["projects"][0]["summary"])  # the role's first item

    def test_a_schools_project_never_makes_the_school_an_employer(self):
        d = draft_with(CAPSTONE, CLUB_PROJECT, OWN_PROJECT)
        self.assertEqual([], d["roles"])  # no employer was made
        self.assertEqual([("study", "한빛대학교"), ("activity", "마케팅 동아리 브랜더스"), ("personal", "")],
                         [(p["kind"], p["context"]) for p in d["projects"]])
        self.assertEqual("네 명이 한 팀으로 지역 카페의 인스타그램 캠페인을 기획함", d["projects"][0]["summary"])

    def test_activities_languages_service_and_links_go_to_their_own_places(self):
        d = draft_with(CLUB, TOEIC, SERVICE, LINK)
        by = {s["kind"]: s for s in d["sections"]}
        self.assertEqual(("대외활동", "Activities", ["마케팅 동아리 회장 (마케팅 동아리 브랜더스, 2023.03 ~ 2024.02)"]),
                         (by["activity"]["title"], by["activity"]["title_en"], by["activity"]["items"]))
        self.assertEqual(("어학", ["TOEIC 900 (ETS, 2025.05)"]), (by["language"]["title"], by["language"]["items"]))
        self.assertEqual(("육군 병장 만기전역", "2020.03", "2021.09"), (d["service"]["label"], d["service"]["start"], d["service"]["end"]))
        self.assertEqual([["Web", "jiwoo.design", "https://jiwoo.design"]] if review.t("web") == "Web" else [["웹", "jiwoo.design", "https://jiwoo.design"]],
                         d["person"]["links"])

    def test_each_fact_taken_back_leaves_nothing_behind(self):
        d = draft_with(INTERN, CAPSTONE, CLUB, SERVICE, LINK)
        for c in (INTERN, CAPSTONE, CLUB, SERVICE, LINK):  # every one undone
            review.reject(d, review.cid(c))
        self.assertEqual(([], [], [], None, []), (d["roles"], d["projects"], d["sections"], d.get("service"), d["person"].get("links")))

    def test_school_alone_makes_a_record(self):
        d = review.empty()
        d["person"].update(name="한지우", email="jiwoo@example.com")
        self.assertEqual(["no_record"], F.problems(d))  # a name and an email are not a record
        self.assertEqual([review.t("need_record")], review.problems(d))
        d["education"].append({"school": "한빛대학교", "major": "경영학"})
        self.assertEqual([], F.problems(d))  # no job held is no reason
        self.assertEqual([], review.problems(d))


class LicenceTests(unittest.TestCase):
    """A nurse's licence and certificates in one list, matched by their own words."""

    def test_a_licence_and_a_certificate_share_one_list(self):
        for order in ((RN, BLS), (BLS, RN)):  # in either order
            d = draft_with(*order)
            self.assertEqual(1, len(d["sections"]), order)
            s = d["sections"][0]
            self.assertEqual(("자격·면허", "Licenses & Certifications", "licence"), (s["title"], s["title_en"], s["kind"]))
            self.assertIn("간호사 면허 (보건복지부, 2019.02)", s["items"])
            self.assertIn("BLS Provider", s["items"])


class EngineerTests(unittest.TestCase):
    """The engineer's facts read as before: a project at a company is that company's work."""

    def test_a_project_at_a_listed_company_stays_under_it(self):
        role = {"kind": "role", "org": "알파페이", "period": "2022.03 ~ 현재", "title": "백엔드 엔지니어", "statement": "", "quote": "알파페이"}
        proj = {"kind": "project", "org": "알파페이", "title": "결제 서버 이전", "statement": "결제 서버를 새 클러스터로 옮김", "quote": "결제 서버"}
        d = draft_with(role, proj)
        self.assertEqual(["결제 서버 이전"], [p["title"] for p in d["roles"][0]["projects"]])
        self.assertNotIn("projects", d)  # nothing outside employment
        self.assertNotIn("type", d["roles"][0])  # a job held: full-time, as a profile with no type means

    def test_a_project_at_an_unlisted_company_makes_its_role_as_before(self):
        d = draft_with({"kind": "project", "org": "베타커머스", "title": "검색 개편", "statement": "검색 색인을 다시 만듦", "quote": "검색"})
        self.assertEqual(["베타커머스"], [r["org"] for r in d["roles"]])


class DetailsTests(Base):
    """Your details: where the person is, their links and what they want from an offer reach the profile."""

    def test_location_links_and_preferences(self):
        a = self.make()
        profile.details(a, {"fields": {"name": "Sam Rivera", "email": "sam@example.com", "location": "Denver, CO",
                                       "links": "https://github.com/sam-rivera\nPortfolio https://samrivera.design",
                                       "pref_salary_min": "85,000", "pref_currency": "USD", "pref_basis": "year", "pref_locations": "Denver, Remote",
                                       "pref_remote": "hybrid", "pref_start": "2027.02", "pref_notice": "2 weeks"}})
        p = a.facts.profile()
        self.assertEqual("Denver, CO", p["person"]["location"])
        self.assertEqual([["GitHub", "github.com/sam-rivera", "https://github.com/sam-rivera"], ["Portfolio", "samrivera.design", "https://samrivera.design"]],
                         p["person"]["links"])
        self.assertEqual({"salary": {"min": 85000.0, "currency": "USD", "basis": "year"}, "start": "2027.02", "notice": "2 weeks",
                          "locations": ["Denver", "Remote"], "remote": "hybrid"}, p["preferences"])
        self.assertEqual(["no_record"], F.problems(p))  # a name and an email, nothing to tell yet


if __name__ == "__main__":
    unittest.main()
