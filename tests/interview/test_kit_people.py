"""The kit for people on other paths (all fictional): a Korean new graduate interviewed in Korean, an English-speaking
designer, a career changer, a nurse, and the Korean engineer interviewed in English, whose kit stays as it was."""
import json  # profiles, rounds
import pathlib  # paths
import shutil  # clean up
import tempfile  # scratch folders
import unittest  # the test runner

import helpers  # the import path and the example
from interview import check, corpus, cue, deck, draft, logistics, plan, text  # the commands, the search's synonyms
from interview.job import Job  # a kit

THETA = helpers.EXAMPLE / "jobs" / "theta-brand-marketing"  # a Korean new graduate in marketing, interviewed in Korean
IOTA = helpers.EXAMPLE / "jobs" / "iota-product-design"  # an English-speaking product designer, interviewed in English
EXAMPLES = (helpers.JOB, THETA, IOTA)  # every example kit


def sections(rows, kind):
    """The section column of a map's rows of one kind, in order."""
    return [r["section"] for r in rows if r["kind"] == kind]


def a_job(profile, posting, kit=None, rounds=None):
    """A job of its own in a scratch workspace: the profile, the posting, an empty interview folder; returns (tmp, job)."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-iv-people-"))  # removed by the caller
    (tmp / "profile").mkdir()
    (tmp / "profile" / "profile.json").write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")  # the kit's default profile path
    d = tmp / "jobs" / "a-job"  # the job folder
    (d / "interview").mkdir(parents=True)
    (d / "posting.md").write_text(posting, encoding="utf-8")
    (d / "interview" / "kit.json").write_text(json.dumps(kit or {}), encoding="utf-8")
    if rounds:  # the board's record of the rounds
        (d / "status.json").write_text(json.dumps({"id": "a-job", "rounds": rounds}), encoding="utf-8")
    return tmp, Job(d)


CHANGER = {"person": {"name": "Sam Park"}, "roles": [{"org": "Harbor Freight Lines", "title": "Dispatcher", "start": "2018.03", "end": "2023.06"}],
           "projects": [{"title": "Data analysis bootcamp", "kind": "study", "start": "2023.09", "end": "2024.02"}]}  # left work, then studied
NURSE = {"person": {"name": "윤하늘"}, "summary": "병동에서 환자를 돌보며 보호자에게 퇴원 교육을 해 온 간호사",  # Korean, a career, two licences
         "roles": [{"org": "누리병원", "title": "간호사", "type": "full-time", "start": "2020.03", "end": ""}],
         "sections": [{"title": "면허와 자격", "items": ["간호사 면허 (2020)", "BLS Provider (2024)"]}]}
NURSE_POSTING = ("# 시온병원 병동 간호사\n\n## 자격 요건\n\n- 간호사 면허 소지자\n- BLS 자격 소지자 우대\n\n"
                 "## 주요 업무\n\n- 입원 환자 간호와 투약\n- 환자와 보호자 대상 퇴원 교육\n")


class LanguagesTest(unittest.TestCase):
    def test_each_example_reads_its_languages_and_path(self):
        """The Korean engineer interviewed in English keeps a Korean note under each line and plain English; the new graduate
        interviewed in Korean and the designer interviewed in English, each in their own language, have no note."""
        self.assertEqual({"speak": "en", "own": "ko", "note": "ko", "plain": True, "stage": "experienced"}, check.languages(Job(helpers.JOB)))
        self.assertEqual({"speak": "ko", "own": "ko", "note": "none", "plain": False, "stage": "new_grad"}, check.languages(Job(THETA)))
        self.assertEqual({"speak": "en", "own": "en", "note": "none", "plain": False, "stage": "experienced"}, check.languages(Job(IOTA)))

    def test_a_kit_says_its_languages_outright(self):
        tmp, job = a_job(CHANGER, "# Analyst\n\n- Build weekly reports\n", kit={"speak": "en", "own": "ko", "plain": False, "stage": "new_grad"})
        self.addCleanup(shutil.rmtree, tmp)
        self.assertEqual({"speak": "en", "own": "ko", "note": "ko", "plain": False, "stage": "new_grad"}, check.languages(job))

    def test_paths_from_the_profile(self):
        """No job of a career type is a new graduate; study after the last job is a career changer; a job held now is experience."""
        tmp, job = a_job(CHANGER, "# Data analyst\n\n- Build weekly reports\n")
        self.addCleanup(shutil.rmtree, tmp)
        self.assertEqual("changer", check.languages(job)["stage"])
        rows = plan.build(job)
        self.assertIn("changing careers", sections(rows, "behavioral"))  # why the change
        self.assertIn("carry over", sections(rows, "behavioral"))  # what the last job brings
        self.assertNotIn("leaving", sections(rows, "behavioral"))  # no job to leave
        self.assertNotIn("notice", sections(rows, "logistics"))  # no employer to give notice to
        intern = {"roles": [{"org": "Kappa", "title": "Intern", "type": "intern", "start": "2025.07", "end": "2025.08"}]}
        tmp2, job2 = a_job(intern, "# Analyst\n\n- Build weekly reports\n")
        self.addCleanup(shutil.rmtree, tmp2)
        self.assertEqual("new_grad", check.languages(job2)["stage"])  # an internship is no career yet


class ExamplesTest(unittest.TestCase):
    def test_every_example_passes_the_check_and_parses(self):
        for d in EXAMPLES:
            with self.subTest(job=d.name):
                items, scenes, probs = check.run(Job(d))
                self.assertTrue(scenes)  # it has scenes
                self.assertEqual([], [(it["id"], p) for it, p in probs])  # and none has a problem
                for it in items:  # the labels read the same in either language
                    if it.get("role") == "scenes":
                        self.assertTrue(it.get("key"), it["id"])  # Key or 핵심

    def test_the_example_people_fit_the_profile_schema(self):
        import sys  # the repository root, for the schema checker
        sys.path.insert(0, str(helpers.ROOT))
        from core.schema import validate  # noqa: E402  the profile's schema
        for f in sorted((helpers.EXAMPLE / "people").glob("*.json")):
            self.assertEqual([], validate.check_file("profile", f), f.name)

    def test_built_in_synonyms_hold_words_of_any_job(self):
        """A draft is no speculative decoding: a field's own words go in its kit, never in every person's search."""
        syn = text.synonyms()
        self.assertFalse(any("specul" in w for w in syn.get(text.stem_en("draft"), set())))  # "draft" used to find speculative decoding
        self.assertNotIn("slurm", {w for ws in syn.values() for w in ws})  # a cluster's scheduler is the engineer's kit's

    def test_english_labels_read_as_the_korean_ones(self):
        """The designer's file is labelled in English; every reader sees the same fields as in a Korean-labelled file."""
        items, _ = corpus.load(Job(IOTA))  # every item
        w1 = next(it for it in items if it["id"] == "W1")
        self.assertIn("How I went about it", w1["key"])  # the Key line
        self.assertIn("S2", w1["note"])  # the Caution line
        _, scenes = check.load_scenes(Job(IOTA))
        dialogue = next(d for it, d, _ in scenes if it["id"] == "W1")
        self.assertEqual(["면접관", "나", "면접관", "나"], [w for w, _, _ in dialogue])  # Interviewer and Me
        cards = cue.page(Job(IOTA))  # the printable cards
        self.assertIn("checkout", cards)

    def test_maps_follow_the_path_the_market_and_the_round(self):
        theta = plan.build(Job(THETA))
        self.assertEqual(["introduction", "why this field", "internship", "strength", "weakness", "failure", "conflict", "pressure",
                          "learning", "customer", "aspiration", "your questions", "last words"], sections(theta, "behavioral"))
        self.assertIn("입사 후 포부를 말씀해 주세요.", [r["text"] for r in theta])  # a Korean interview's map reads in Korean
        self.assertEqual(["salary", "start", "place", "other processes"], sections(theta, "logistics"))  # no notice, no visa
        self.assertEqual("strong", next(r for r in theta if r["section"] == "last words")["coverage"])  # its K2 answers it
        iota = plan.build(Job(IOTA))
        self.assertIn("Tell me about a time you worked with a difficult stakeholder.", [r["text"] for r in iota])  # the posting's people
        self.assertIn("screen share", sections(iota, "opening"))  # a portfolio on a video call
        self.assertNotIn("screen share", sections(theta, "opening"))  # no portfolio sent
        self.assertNotIn("last words", sections(iota, "behavioral"))  # a Korean interview's closing
        self.assertIn("right to work", sections(iota, "logistics"))  # an English-speaking market
        self.assertIn("personal life", sections(iota, "logistics"))  # a question one need not answer, in that market
        self.assertNotIn("personal life", sections(theta, "logistics"))

    def test_a_phone_round_has_no_camera(self):
        tmp, job = a_job(CHANGER, "# Data analyst\n\n- Build weekly reports\n",
                         rounds=[{"id": "i1", "kind": "call", "at": "2999-01-05T10:00", "format": "phone"}])
        self.addCleanup(shutil.rmtree, tmp)
        opening = sections(plan.build(job), "opening")
        self.assertIn("sound check", opening)
        self.assertNotIn("camera", opening)
        tmp2, job2 = a_job(CHANGER, "# Data analyst\n\n- Build weekly reports\n",
                           rounds=[{"id": "i1", "kind": "final", "at": "2999-01-05", "format": "in_person"}])
        self.addCleanup(shutil.rmtree, tmp2)
        opening = sections(plan.build(job2), "opening")
        self.assertIn("arrival", opening)  # did you find us all right
        self.assertNotIn("sound check", opening)

    def test_a_nurse_is_asked_about_patients_and_licences(self):
        tmp, job = a_job(NURSE, NURSE_POSTING)
        self.addCleanup(shutil.rmtree, tmp)
        self.assertEqual({"speak": "ko", "own": "ko", "note": "none", "plain": False, "stage": "experienced"}, check.languages(job))
        rows = plan.build(job)
        self.assertIn("까다로운 환자와 일한 경험을 말씀해 주세요.", [r["text"] for r in rows])  # the posting's people
        self.assertEqual(["간호사 면허", "BLS Provider"], [r["text"] for r in rows if r["id"].startswith("lic")])  # each licence held
        self.assertEqual(["licence", "licence"], [r["section"] for r in rows if r["id"].startswith("lic")])
        self.assertNotIn("BLS", [r["text"] for r in rows if r["kind"] == "term"])  # a licence is no term to define

    def test_a_licence_the_posting_does_not_ask_for_is_left_out(self):
        tmp, job = a_job(NURSE, "# 병동 근무\n\n## 자격 요건\n\n- 병동 근무 경험\n")  # the requirements' heading alone, no licence named
        self.addCleanup(shutil.rmtree, tmp)
        self.assertEqual([], [r for r in plan.build(job) if r["id"].startswith("lic")])


class DeckTest(unittest.TestCase):
    def test_buy_time_lines_follow_the_language_and_the_speaker(self):
        uses = {}  # the uses are not under test
        plain_en = [x for x, _ in deck.stall_lines("en", True, uses)]
        native_en = [x for x, _ in deck.stall_lines("en", False, uses)]
        korean = [x for x, _ in deck.stall_lines("ko", False, uses)]
        self.assertTrue(any("slowly" in x for x in plain_en))  # a learner asks for it slower
        self.assertFalse(any("slowly" in x or "simply" in x for x in native_en))  # a native speaker does not
        self.assertFalse(any("Good question" in x for x in plain_en + native_en))  # padding the checker bans
        self.assertTrue(any("Let me take a **second**" in x for x in plain_en))  # the line that buys a moment
        self.assertTrue(any("private" in x for x in native_en))  # a question one need not answer
        self.assertTrue(any("한 번 더" in x for x in korean) and any("수치" in x for x in korean))  # the Korean set

    def test_each_example_deck_speaks_its_language(self):
        for d, speak, sub in ((helpers.JOB, "en", True), (THETA, "ko", False), (IOTA, "en", False)):
            with self.subTest(job=d.name):
                data = deck.data(Job(d))
                self.assertEqual(speak == "en", data["english"])
                self.assertTrue(data["stall"])  # every deck ends with its buy-time lines
                self.assertEqual(sub, any(p.get("sub") for p in data["scenes"]))  # a question in the note's language only with a note
                if speak == "ko":
                    self.assertIn("한 번 더", data["stall"][0]["en"])  # in Korean

    def test_within_a_day_of_the_round_each_part_keeps_three(self):
        tmp, job = a_job(CHANGER, "# Data analyst\n\n- Build weekly reports\n", rounds=[{"id": "i1", "kind": "first", "at": "2999-01-05"}])
        self.addCleanup(shutil.rmtree, tmp)
        self.assertEqual(deck.PER_KIND["posting"], deck.per_kind(job)["posting"])  # far away: the usual sizes
        import datetime  # today
        soon = (datetime.datetime.now() + datetime.timedelta(hours=5)).isoformat(timespec="minutes")  # five hours from now
        (job.dir / "status.json").write_text(json.dumps({"id": "a-job", "rounds": [{"id": "i1", "kind": "first", "at": soon}]}), encoding="utf-8")
        self.assertEqual(deck.DIGEST, deck.per_kind(job)["posting"])  # what can be learned by then
        self.assertEqual(4, deck.per_kind(job, 4)["posting"])  # asked for: as asked


class DraftTest(unittest.TestCase):
    def setUp(self):
        self.out = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-iv-out-"))  # outputs never go into the repository
        self.addCleanup(shutil.rmtree, self.out)

    def prompt(self, job, ids):
        """The first prompt the draft step writes for these ids, caught by a stand-in that answers nothing."""
        got = []

        def ask(prompt, entry):  # records the prompt and stops
            got.append(prompt)
            raise ValueError("stop")
        plan.main(job, out=str(self.out))  # the map first
        draft.main(job, out=str(self.out), ids=ids, ask=ask, verify=lambda p: {"problems": []})
        return got[0]

    def test_the_engineer_s_prompt_keeps_its_language_rules(self):
        """A Korean speaker interviewed in English: Korean under each line, plain English, a Korean title, key and caution."""
        p = self.prompt(Job(helpers.JOB), "b1")
        self.assertIn("The interview is held in English; the candidate's own language is Korean.", p)
        self.assertIn("The candidate's spoken English is limited", p)  # plain words
        self.assertIn('["해석", "..."]', p)  # a note under each line
        self.assertIn('"title": "short Korean title"', p)
        self.assertIn('"title_note"', p)  # the English title beside it

    def test_a_korean_interview_has_no_note_and_natural_words(self):
        p = self.prompt(Job(THETA), "b2")
        self.assertIn("The interview is held in Korean; the candidate's own language is Korean.", p)
        self.assertNotIn("해석", p)  # no line under each line
        self.assertNotIn("limited", p)  # natural speech
        self.assertIn("혁신적", p)  # the Korean banned words
        self.assertIn("Planned question: 이 분야를 고른 이유가 무엇인가요?", p)  # asked in Korean

    def test_an_english_speaker_s_scene_is_labelled_in_english(self):
        job = Job(IOTA)
        p = self.prompt(job, "b3")
        self.assertIn('[["Interviewer", "..."], ["Me", "..."]]', p)
        self.assertNotIn("Korean", p)

        def ask(prompt, entry):  # a grounded scene in the person's own words
            return {"title": "Strength", "key": "small tests early", "caution": "",
                    "lines": [["Interviewer", "What is your greatest strength?"],
                              ["Me", "I run **small usability tests** early. // At **Kestrel Books** / tests with 8 readers / cut the checkout ==from 5 steps to 3==."]]}
        draft.main(job, out=str(self.out), ids="b3", ask=ask, verify=lambda p: {"problems": []})
        path = sorted((self.out / "drafts").glob("drafts-*[0-9].md"))[-1]  # the second run's file
        written = path.read_text(encoding="utf-8")
        self.assertIn("**Interviewer** What is your greatest strength?", written)
        self.assertIn("**Key** small tests early", written)
        self.assertNotIn("해석", written)
        scenes, bad = check.check_path(job, path)  # the draft read back as the kit reads it
        self.assertEqual(1, len(scenes))  # its English labels parsed
        self.assertEqual([], bad)  # and it passes

    def test_a_practical_answer_takes_its_figures_from_the_preferences(self):
        job = Job(THETA)
        langs = check.languages(job)
        block = logistics.block(job, "ko", langs)
        self.assertIn("연 3,400만~3,800만 원", block)  # as a Korean says it
        self.assertNotIn("인수인계", block)  # a new graduate gives no notice
        self.assertNotIn("취업 자격", block)  # nor is asked for a visa in Korea
        iota = logistics.block(Job(IOTA), "en", check.languages(Job(IOTA)))
        self.assertIn("[Earliest start: fill in]", iota)  # a value not given is a placeholder to fill in

        def ask(prompt, entry):  # a salary answer with a figure the person never gave
            return {"title": "희망 연봉", "key": "범위로 답한다", "caution": "",
                    "lines": [["면접관", "희망 연봉은 어느 정도인가요?"], ["나", "연 4,500만 원 정도를 생각하고 있습니다."]]}
        plan.main(job, out=str(self.out))
        draft.main(job, out=str(self.out), ids="g1", ask=ask, verify=lambda p: {"problems": []})
        rejected = (self.out / "drafts" / "drafts-1.rejected.md").read_text(encoding="utf-8")
        self.assertIn("4,500", rejected)  # not in the preferences


if __name__ == "__main__":
    unittest.main()
