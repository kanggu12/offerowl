"""Postings and applications beyond one engineer's: a posting's headings as other fields write them, a card named from a
nurse's, a designer's or an accountant's posting, the day applications close, a posting brought in as a file (HWPX, HWP),
the agent's lines of a posting the parser cannot read, an offer on the board with its terms, its letter and its check, and
the mails around an application. Every person, company and posting here is made up. No model is called: the agent is
off, or the stand-in of apps/api/services/agent/standin.py.

    python3 -m unittest tests/app/test_offer_mail.py -v
"""
import datetime  # days ahead of today
import io  # an HWPX file made in memory
import json  # requests and files
import os  # a stand-in LibreOffice on the PATH
import pathlib  # paths
import sys  # the import path
import tempfile  # a folder per check
import unittest  # the runner
import urllib.parse  # upload names
import urllib.request  # uploads
import zipfile  # an HWPX file
from unittest import mock  # no LibreOffice, or a stand-in one

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
sys.path.insert(0, str(ROOT))  # apps/ is found from here
sys.path.insert(0, str(ROOT / "src"))  # the engine's flat modules
sys.path.insert(0, str(ROOT / "tests" / "app"))  # the panel's test case
import cover  # noqa: E402  src/cover.py: the posting parser
from apps.api.services.applications import fit as F, jobs as J, mail as M, offer as O, postings as P, tracker as T  # noqa: E402
from core.schema import validate  # noqa: E402  the data model
from test_panel import PanelCase, SAMPLE, q  # noqa: E402  one server and workspace per class, on the fictional example

DAY = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()  # noqa: E731  a day n days from today

# A made-up hospital's posting for a nurse, its headings as Korean hospitals write them.
NURSE = f"""서울가나병원
간호사 (병동, 경력)

주요업무 및 역할
- 내과 병동 입원 환자 간호와 투약 관리
- 전자의무기록(EMR) 간호 기록 작성

자격요건
- 간호사 면허 소지자
- 병동 근무 경력 2년 이상

면허 및 자격증
- BLS 자격 소지자

■ 근무조건 안내
- 3교대 근무

접수기간: {DAY(1)[:4]}.{DAY(1)[5:7]}.{DAY(1)[8:]} 까지
"""


def hwpx(text: str) -> bytes:
    """An HWPX file of these lines, as Hangul saves one: a zip whose section holds each paragraph's runs."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("mimetype", "application/hwp+zip")
        paras = "".join(f'<hp:p><hp:run><hp:t>{line.replace("&", "&amp;").replace("<", "&lt;")}</hp:t></hp:run></hp:p>' for line in text.splitlines())
        z.writestr("Contents/section0.xml", f'<?xml version="1.0" encoding="UTF-8"?><hs:sec xmlns:hs="s" xmlns:hp="p">{paras}</hs:sec>')
    return buf.getvalue()


class Headings(unittest.TestCase):
    """A posting's headings as fields other than software write them."""

    def kinds(self, text):  # (kind, text) of each line the parser reads
        return [(x["kind"], x["text"]) for x in cover.parse_posting(text)["items"]]

    def test_headings_of_other_fields(self):
        for head, kind in (("Job Responsibilities", "duty"), ("Licenses and Certifications", "requirement"), ("주요업무및역할", "duty"),
                           ("면허 및 자격증", "requirement"), ("필요 역량", "requirement"), ("Key Duties:", "duty"), ("Nice to Have", "preferred"),
                           ("## What we look for", "requirement"), ("You'll be a good fit if", "requirement"), ("Even better if", "preferred"),
                           ("이런 분을 찾아요", "requirement"), ("이런 분이면 더 좋아요", "preferred"), ("Your impact", "duty")):
            self.assertEqual(kind, cover.heading_kind(head), head)
        for line in ("Requirements gathering with stakeholders", "- Requirements and docs"):  # a duty that starts with a heading's word
            self.assertIsNone(cover.heading_kind(line), line)

    def test_a_nurses_posting_reads_its_lines(self):
        got = self.kinds(NURSE)
        self.assertIn(("duty", "내과 병동 입원 환자 간호와 투약 관리"), got)
        self.assertIn(("requirement", "간호사 면허 소지자"), got)
        self.assertIn(("requirement", "BLS 자격 소지자"), got)  # a licence heading lists requirements
        self.assertFalse([t for _, t in got if "근무조건" in t or "3교대" in t])  # the terms' heading closes the list before it (its words and lines were read as requirements)
        self.assertEqual("other", cover.heading_kind("■ 근무조건 안내"))

    def test_a_line_after_the_list_joins_no_item(self):
        """The closing day under a list was read as the wrapped words of its last line ('A portfolio of shipped work Apply by ...')."""
        got = self.kinds("Acme Labs\nProduct Designer\n\nRequirements\n- 3+ years of product design\n- A portfolio of shipped work\n\nApply by 2027-01-05\n")
        self.assertEqual([("requirement", "3+ years of product design"), ("requirement", "A portfolio of shipped work")], got)
        got = self.kinds("Requirements\n- Experience with design systems and\n  component libraries\n- Figma\n")  # a wrapped line still joins
        self.assertEqual(("requirement", "Experience with design systems and component libraries"), got[0])

    def test_no_lines_is_said_as_no_lines(self):
        """A posting with no line to rate gives the reason the Fit tab offers a paste for (it was said as no evidence)."""
        prof = json.loads(SAMPLE.read_text(encoding="utf-8"))  # the fictional example
        self.assertEqual("no_lines", F.compute(prof, "회사 소개\n좋은 회사입니다.")["reason"])

    def test_the_agents_lines_are_rated(self):
        """Lines the agent read from a posting the parser cannot read are rated, and only for that posting."""
        prof = json.loads(SAMPLE.read_text(encoding="utf-8"))
        lines = [{"kind": "duty", "text": "Python 으로 데이터 파이프라인 운영"}, {"kind": "requirement", "text": "Kubernetes 운영 경험"}]
        got = F.compute(prof, "우리 팀을 소개합니다. 함께 일할 분을 찾습니다.", lines=lines)
        self.assertNotIn("reason", got)
        self.assertEqual(2, len(got["lines"]))


# A made-up new graduate nurse's profile: a licence and a certificate in her lists, a ward placement as her one project.
NURSE_PROFILE = {"person": {"name": "윤하늘", "name_en": "Haneul Yoon"},
                 "roles": [{"org": "가나대학교병원", "title": "간호학과 실습생", "start": "2025-03", "end": "2025-12",
                            "projects": [{"title": "내과 병동 실습", "bullets": ["내과 병동 입원 환자 활력징후 측정과 투약 보조",
                                                                               "전자의무기록(EMR) 간호 기록 작성 보조"]}]}],
                 "sections": [{"title": "면허·자격", "items": ["간호사 면허 (2026)", "BLS Provider (2025)"]}],
                 "education": [{"school": "가나대학교", "major": "간호학", "degree": "학사"}]}


class EveryField(unittest.TestCase):
    """The word lists are data, one pack per family of fields, all loaded: a nurse's, an accountant's, a designer's and a
    teacher's lines find their areas, and the engineer's stay where they were."""

    def setUp(self):
        from apps.api.services.insights import insights as I  # the Insights' areas
        self.I = I
        self.areas = I.Areas([])  # no line seen yet

    def test_lines_of_every_field_find_their_area(self):
        for line, area in (("내과 병동 입원 환자 간호와 투약 관리", "Patient care"), ("전자의무기록(EMR) 간호 기록 작성", "Medical records & systems"),
                           ("BLS 자격 소지자", "Licences & certifications"), ("법인 세무 신고와 결산", "Tax & compliance"),
                           ("Tax compliance filings for corporate clients", "Tax & compliance"), ("Security compliance (ISMS-P) audits", "Security"),
                           ("Run usability tests and build prototypes", "Product & UX design"), ("학생 상담과 진로 지도", "Students & counseling"),
                           ("Plan and run social media campaigns", "Marketing & campaigns"),
                           ("Kubernetes 운영 경험", "Cloud & containers"), ("Linux 서버 운영", "Linux & systems")):  # the engineer's last
            self.assertEqual(area, self.areas.of(line), line)

    def test_compliance_is_security_only_beside_security_words(self):
        self.assertNotEqual("Security", self.areas.of("Ensure compliance with tax law"))
        self.assertEqual("Security", self.areas.of("access control and privacy compliance"))

    def test_the_packs_are_merged_with_no_field_to_choose(self):
        import wordpacks  # src/wordpacks.py
        self.assertIn("병동", cover.BRIDGE["ward"])  # a healthcare pair beside the software ones
        self.assertIn("배포", cover.BRIDGE["deployment"])
        self.assertTrue({"figma", "emr", "douzone", "kubernetes"} <= cover.TOOLS)
        self.assertEqual(("피그마", "리눅스"), (cover.TRANSLIT["figma"], cover.TRANSLIT["linux"]))
        self.assertEqual(["Figma", "EMR", "Douzone"], cover.clean_terms(["Figma", "EMR", "Douzone", "Bachelor's Degree"]))  # other fields' tools stay gaps (only EMR did)
        self.assertIn("Licences & certifications", self.I.SOFT)  # an area of any trade
        names = [a for a, _ in wordpacks.areas()]
        self.assertEqual(len(names), len(set(names)))  # each area once
        ko = (ROOT / "apps" / "panel" / "static" / "i18n" / "ko.js").read_text(encoding="utf-8")
        for name in names:  # the page names every area in Korean
            self.assertIn(json.dumps(name) + ":", ko, name)

    def test_answered_offers_and_process_lines(self):
        for kind in ("accepted", "declined", "offer"):  # an answered offer was an offer reached
            self.assertEqual("offer", self.I.result_kind("result", kind), kind)
        self.assertEqual("offer", self.I.result_kind("result", "오퍼 거절"))
        self.assertEqual("rejected", self.I.result_kind("result", "서류 탈락"))
        self.assertIsNone(self.I.PROCESS.search("서류 관리와 보관"))  # a ward clerk's duty, not the hiring's steps
        self.assertTrue(self.I.PROCESS.search("서류 전형 합격자 발표"))

    def test_the_name_in_english_is_the_english_one(self):
        """The Insights' card of the person names them as the page's language does (the English page showed the Korean name)."""
        js = (ROOT / "apps" / "panel" / "static" / "insights.js").read_text(encoding="utf-8")
        self.assertIn('LANG === "en" && (S.details || {}).name_en ? S.details.name_en : p.name', js)


class Licences(unittest.TestCase):
    """A line that asks for a licence is matched, by the name it asks for, against the profile's own lists."""

    def test_names_of_a_licence_line(self):
        for line, names in (("BLS 자격 소지자", ["BLS"]), ("간호사 면허 소지자", ["간호사"]), ("간호사면허를 소지한 분", ["간호사"]),
                            ("Current RN license and ACLS certification", ["RN", "ACLS"]), ("정보처리기사 이상 자격증 우대", ["정보처리기사"])):
            self.assertEqual(names, cover.licence_terms(line), line)

    def test_a_nurses_licences_are_strong(self):
        got = {l["text"]: l for l in cover.plan(NURSE_PROFILE, NURSE, lang="ko", backend="none")["lines"]}
        for line in ("간호사 면허 소지자", "BLS 자격 소지자"):  # both named in her list
            self.assertEqual(("strong", ["sections#1"]), (got[line]["strength"], got[line]["ev"]), line)
        U = cover.units_of(NURSE_PROFILE, "ko")
        self.assertEqual(("sections#1", "weak"), cover.licence_match(U, "BLS, ACLS 자격 소지자"))  # one of the two
        self.assertIsNone(cover.licence_match(U, "ACLS 자격 우대"))  # none of hers
        self.assertIsNone(cover.licence_match(U, "병동 근무 경력 2년 이상"))  # no licence asked for


class Naming(unittest.TestCase):
    """A card's company and role from a posting of any field."""

    def test_cards_of_other_fields(self):
        self.assertEqual(("서울가나병원", "간호사"), J.card_name(NURSE))
        self.assertEqual(("Acme Labs", "Product Designer"), J.card_name("Acme Labs\nProduct Designer\n\nWhat you'll do\n- Design flows"))  # a company of two words
        self.assertEqual(("다라회계법인", "세무사"), J.card_name("다라회계법인\n세무사\n\n담당업무\n- 법인 세무 신고"))
        self.assertEqual("", J.card_name("Head of AI\n\nWhat you'll do\n- Lead the team")[0])  # a role is never taken for a company


class Closes(unittest.TestCase):
    """The day applications close, as postings say it."""

    def test_forms(self):
        start = "2026-12-01"
        for text, day in (("접수기간: 2026.12.01 ~ 2026.12.20", "2026-12-20"), ("■ 마감일: 12월 24일(목) 18시", "2026-12-24"),
                          ("Apply by December 20, 2026", "2026-12-20"), ("Applications close 5 January 2027", "2027-01-05"),
                          ("Deadline: 01/15/2027", "2027-01-15"), ("서류마감 2026/12/19", "2026-12-19"), ("상시채용 (채용시 마감)", ""),
                          ("근무시간: 09:00~18:00", "")):
            self.assertEqual(day, P.closes_of(text, start), text)

    def test_reminder_and_offer_stay_live(self):
        card = {"id": "a", "stage": "preparing"}
        T.day_reminder(card, "closes", DAY(3), "ko")
        r = card["reminders"][0]
        self.assertEqual(("closes", DAY(3), DAY(2)), (r["for"], r["day"], r["at"]))  # the day before
        later = datetime.datetime.now() + datetime.timedelta(days=5)
        self.assertEqual(1, len(T.due([card], later)))
        card["stage"] = "submitted"  # sent: the closing day asks nothing
        self.assertEqual([], T.due([card], later))
        offer = {"id": "b", "stage": "result", "result": "offer", "reminders": [{"id": "r1", "at": DAY(0), "text": "Call back"}]}
        self.assertEqual(1, len(T.due([offer], later)))  # an offer is no end yet
        offer["result"] = "accepted"
        self.assertEqual([], T.due([offer], later))


class Files(unittest.TestCase):
    """A posting or a letter that came as a file."""

    def test_hwpx(self):
        self.assertIn("내과 병동 입원 환자 간호와 투약 관리", P.file_text("공고.hwpx", hwpx(NURSE)))

    def test_hwp_without_libreoffice(self):
        with mock.patch("apps.api.services.applications.materials.soffice_path", return_value=None):
            with self.assertRaisesRegex(ValueError, "hwp_office"):
                P.file_text("공고.hwp", b"\xd0\xcf\x11\xe0 an HWP file")

    @unittest.skipIf(os.name == "nt", "the stand-in soffice is a shell script")
    def test_hwp_with_libreoffice(self):
        """LibreOffice's text is what an HWP file reads as (a stand-in soffice that writes it)."""
        with tempfile.TemporaryDirectory() as tmp:
            fake = pathlib.Path(tmp) / "soffice"
            fake.write_text('#!/bin/sh\nout=""\nwhile [ $# -gt 0 ]; do if [ "$1" = "--outdir" ]; then out="$2"; shift; fi; last="$1"; shift; done\n'
                            'mkdir -p "$out"; b=$(basename "$last" .hwp); printf "간호사\\n병동 근무 경력 2년 이상\\n" > "$out/$b.txt"\n', encoding="utf-8")
            fake.chmod(0o755)
            with mock.patch("apps.api.services.applications.materials.soffice_path", return_value=str(fake)):
                self.assertIn("병동 근무 경력 2년 이상", P.file_text("공고.hwp", b"\xd0\xcf\x11\xe0 an HWP file"))
            fake.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")  # one that reads nothing
            with mock.patch("apps.api.services.applications.materials.soffice_path", return_value=str(fake)):
                with self.assertRaisesRegex(ValueError, "hwp_unreadable"):
                    P.file_text("공고.hwp", b"\xd0\xcf\x11\xe0 an HWP file")

    def test_kinds(self):
        with self.assertRaisesRegex(ValueError, "file_kind"):
            P.file_text("posting.exe", b"MZ")
        with self.assertRaisesRegex(ValueError, "file_empty"):
            P.file_text("posting.txt", b"  \n")


class Letters(unittest.TestCase):
    """The offer's checklist and the agent's findings held to the letter's words."""

    LETTER = "근로계약서\n연봉: 금 42,000,000원\n입사일: 2027-01-04\n제7조 (겸업 금지) 회사의 승인 없이 다른 직무를 겸할 수 없다.\n성명: ________ (인)"

    def test_checklist_names_the_lines(self):
        rows = {r["key"]: r for r in O.checklist({"salary": "4,400만 원"}, {"salary": {"min": 4400, "currency": "만 원"}}, self.LETTER)}
        self.assertEqual(["연봉: 금 42,000,000원"], rows["salary"]["lines"])
        self.assertEqual(("4,400만 원", "4400 만 원"), (rows["salary"]["agreed"], rows["salary"]["wanted"]))
        self.assertIn("겸업", rows["side_jobs"]["lines"][0])
        self.assertTrue(rows["signing"]["lines"])

    def test_a_quote_the_letter_does_not_hold_is_dropped(self):
        got = {"terms": [{"key": "salary", "letter": "42,000,000원", "quote": "연봉: 금 42,000,000원", "same": False}],
               "clauses": [{"kind": "non_compete", "quote": "퇴사 후 2년간 경쟁사 취업 금지", "note": "invented"}],
               "defects": [{"kind": "blanks", "quote": "성명: ________ (인)", "note": "blank"}]}
        rec = O.checked(got, self.LETTER, {})
        self.assertEqual([], rec["clauses"])  # not in the letter
        self.assertIsNone(rec["terms"][0]["same"])  # nothing agreed: nothing to differ from
        self.assertEqual("blanks", rec["defects"][0]["kind"])


class Mails(unittest.TestCase):
    """A mail's checks: one name per place, no marks, no claim the facts do not hold."""

    PERSON = {"name": "윤하늘", "name_en": "Haneul Yoon", "email": "haneul@example.com"}  # a fictional new graduate

    def test_frame_claims_nothing(self):
        rec = M.frame("application", "en", self.PERSON, "Acme Labs", "Product Designer")
        self.assertIn("Haneul Yoon", rec["body"])
        self.assertNotIn("윤하늘", rec["body"] + rec["subject"])
        self.assertEqual([], M.problems(rec, "application", self.PERSON, {}, [], {}, ""))

    def test_problems(self):
        rec = {"subject": "Application", "body": "**Hello**\nI cut costs by 40% at Acme.\n윤하늘 (Haneul Yoon)", "lang": "en"}
        got = M.problems(rec, "application", self.PERSON, {"f1": "Designed the onboarding flow of a campus app."}, ["f1"], {}, "")
        self.assertIn("markup", got)
        self.assertIn("name_twice:윤하늘", got)
        self.assertTrue([x for x in got if x.startswith("unsupported:")])


class OfferBoard(PanelCase):
    """An offer on the board, its letter and its check, and the mails, with the agent off."""

    def upload(self, path, name, data):  # a picked file, sent as the page sends it
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, method="POST",
                                     headers={"Content-Type": "application/octet-stream", "X-File-Name": urllib.parse.quote(name)})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def test_1_posting_as_a_file(self):
        self.start_profile()  # the fictional example person
        code, out = self.upload("/api/v1/jobs/upload?lang=ko", "서울가나병원_간호사.hwpx", hwpx(NURSE))
        self.assertEqual(200, code, out)
        jid = out["job"]
        card = self.get(f"/api/v1/jobs/{q(jid)}")
        self.assertEqual(("서울가나병원", "간호사"), (card["company"], card["role"]))
        self.assertEqual(DAY(1), card["closes"])  # read from the posting
        self.assertEqual(["closes"], [r.get("for") for r in card["reminders"]])
        code, out = self.upload("/api/v1/jobs/upload", "posting.exe", b"MZ")
        self.assertEqual((400, "file_kind"), (code, out.get("what")))
        type(self).jid = jid

    def test_1b_a_fit_made_by_older_rules_is_made_again(self):
        """A fit kept before an upgrade that reads postings differently was shown as it was, its lines read the old way."""
        kept = self.tmp / "data" / "workspace" / "out" / "fits" / f"{self.jid}.json"
        with mock.patch.object(F, "RULES", "older00"):  # as an earlier release kept it
            self.get(f"/api/v1/jobs/{q(self.jid)}/fit")
        self.assertTrue(json.loads(kept.read_text(encoding="utf-8"))["profile"].endswith("~older00"))
        self.get(f"/api/v1/jobs/{q(self.jid)}/fit")  # this release
        self.assertTrue(json.loads(kept.read_text(encoding="utf-8"))["profile"].endswith("~" + F.RULES))

    def test_2_offer_terms_and_reminder(self):
        jid = self.jid
        self.post("/api/v1/jobs/offer", {"job": jid, "offer": {"received": DAY(0), "reply_by": DAY(2), "salary": "연 4,400만 원"}, "lang": "ko"})
        card = self.get(f"/api/v1/jobs/{q(jid)}")
        self.assertEqual(("result", "offer"), (card["stage"], card["result"]))
        self.assertEqual("연 4,400만 원", card["offer"]["salary"])
        self.assertIn("reply_by", [r.get("for") for r in card["reminders"]])
        self.assertEqual([], validate.check_file("job", self.tmp / "data" / "workspace" / "jobs" / jid / "status.json"))  # its card fits the job schema
        self.post("/api/v1/jobs/offer", {"job": jid, "offer": {"reply_by": "2026-02-30"}}, expect=400)
        self.post("/api/v1/jobs/offer", {"job": jid, "offer": {"salary": "x" * 301}}, expect=400)

    def test_3_letter_and_check_without_agent(self):
        jid = self.jid
        code, out = self.upload(f"/api/v1/jobs/offer/letter?job={q(jid)}", "근로계약서.txt", Letters.LETTER.encode("utf-8"))
        self.assertEqual(200, code, out)
        self.post("/api/v1/jobs/offer/check", {"job": jid, "lang": "ko"})
        st = self.wait_task(f"offer:{jid}")
        self.assertEqual("done", st["tasks"][f"offer:{jid}"]["state"])
        check = next(j for j in st["jobs"] if j["id"] == jid)["offer_file"]["check"]
        self.assertEqual("words", check["by"])  # the checklist alone
        rows = {r["key"]: r for r in check["checklist"]}
        self.assertEqual(["연봉: 금 42,000,000원"], rows["salary"]["lines"])
        self.assertEqual("연 4,400만 원", rows["salary"]["agreed"])

    def test_4_mails_without_agent(self):
        jid = self.jid
        self.post("/api/v1/jobs/mail", {"job": jid, "kind": "thank_you", "lang": "ko"})
        st = self.wait_task(f"mail:{jid}")
        mail = next(j for j in st["jobs"] if j["id"] == jid)["mails"]["thank_you"]
        self.assertEqual(("frame", []), (mail["by"], mail["issues"]))
        self.assertIn("서울가나병원", mail["body"])
        name = self.post("/api/v1/jobs/mail/export", {"job": jid, "kind": "thank_you"})["exported"][0]
        self.assertRegex(name, r"_서울가나병원_메일_\d{8}\.txt$")
        text = (self.tmp / "Desktop" / name).read_text(encoding="utf-8")
        self.assertTrue(text.startswith("제목: "))
        self.post("/api/v1/jobs/mail/edit", {"job": jid, "kind": "thank_you", "subject": "감사", "body": "**감사합니다**"})
        self.post("/api/v1/jobs/mail/export", {"job": jid, "kind": "thank_you"}, expect=400)  # a problem to fix first
        self.post("/api/v1/jobs/mail", {"job": jid, "kind": "answers"})
        st = self.wait_task(f"mail:{jid}")
        self.assertEqual("no_answers", st["tasks"][f"mail:{jid}"]["error"]["code"])  # nothing answered yet
        self.post("/api/v1/jobs/mail", {"job": jid, "kind": "poem"}, expect=400)

    def test_5_accepted_ends_it_and_delete_takes_every_file(self):
        jid = self.jid
        self.post("/api/v1/reminders", {"job": jid, "at": DAY(0), "text": "인사팀에 처우 문의"})  # due today
        self.assertIn(jid, [d["job"] for d in self.get("/api/v1/reminders/due")["due"]])  # an offer is no end yet
        opened = self.get("/api/v1/insights")["kpi"]["open"]  # the Insights count it among the open ones, as the board lists it
        self.post("/api/v1/tracker/edit", {"job": jid, "result": "accepted"})
        self.assertNotIn(jid, [d["job"] for d in self.get("/api/v1/reminders/due")["due"]])  # accepted: it asks nothing more
        self.assertEqual(opened - 1, self.get("/api/v1/insights")["kpi"]["open"])  # and no longer open there
        self.assertEqual(1, self.get("/api/v1/insights")["results"].get("offer"))  # an offer reached all the same
        folder = self.tmp / "data" / "workspace" / "jobs" / jid
        self.assertTrue((folder / "offer" / "check.json").is_file() and (folder / "mail.json").is_file())
        self.post("/api/v1/jobs/remove", {"job": jid})
        self.post("/api/v1/removed/delete", {"id": "job:" + jid})
        self.assertFalse(folder.exists())  # the offer's files and the mails went with it


class WithAgent(PanelCase):
    """The stand-in agent: a posting's lines kept once, a mail written from the facts, a letter checked with quotes."""

    agent = "standin"

    def test_1_lines_mail_and_check(self):
        self.start_profile()
        flat = "윤하늘 님과 함께할 분을 찾습니다. 우리 팀은 결제 백엔드를 만듭니다.\n결제 승인 서비스를 운영하고 Redis 캐시를 다룰 분이면 좋겠습니다."  # no heading the parser reads
        jid = self.post("/api/v1/jobs", {"posting": flat, "lang": "ko"})["job"]  # added, analyzed by words
        self.wait_task(f"analyze:{jid}")
        self.post("/api/v1/jobs/analyze", {"job": jid})  # by the agent
        self.wait_task(f"analyze:{jid}")
        kept = json.loads((self.tmp / "data" / "workspace" / "jobs" / jid / "posting_lines.json").read_text(encoding="utf-8"))
        self.assertEqual("agent", kept["by"])
        self.assertGreaterEqual(len(kept["items"]), 2)
        self.post("/api/v1/jobs/mail", {"job": jid, "kind": "application", "lang": "ko"})
        st = self.wait_task(f"mail:{jid}")
        mail = next(j for j in st["jobs"] if j["id"] == jid)["mails"]["application"]
        self.assertEqual(("agent", []), (mail["by"], mail["issues"]))
        self.post("/api/v1/jobs/offer", {"job": jid, "offer": {"salary": "4,400만 원"}})
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/v1/jobs/offer/letter?job={q(jid)}", data=Letters.LETTER.encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/octet-stream", "X-File-Name": urllib.parse.quote("letter.txt")})
        urllib.request.urlopen(req, timeout=30).read()
        self.post("/api/v1/jobs/offer/check", {"job": jid, "lang": "ko"})
        st = self.wait_task(f"offer:{jid}")
        check = next(j for j in st["jobs"] if j["id"] == jid)["offer_file"]["check"]
        self.assertEqual("agent", check["by"])
        self.assertEqual([False], [t["same"] for t in check["terms"] if t["key"] == "salary"])  # 4,400만 원 is not what the letter says
        self.assertEqual(["side_jobs"], [c["kind"] for c in check["clauses"]])
        self.assertEqual(["blanks"], [d["kind"] for d in check["defects"]])


if __name__ == "__main__":
    unittest.main()
