"""Tasks' part for what an application sends and receives in words (apps/api/tasks.py inherits it): the mails drafted for a
job (mail.py) and their text file on the Desktop, and the check of an offer letter (offer.py). Each is a task of its own
key, so the page shows it running and a second press starts no twin."""
from __future__ import annotations

import time  # when a mail was set

from .. import documents  # the Desktop and the names files take there (the documents')
from ...core.workspace import read_json, write_text  # the questions as kept, the file handed out


class LetterTasks:
    """A job's mails and its offer's check."""

    # ---------------------------------------------------------------- mail

    def mail(self, job_id: str, kind: str, lang: str | None = None) -> bool:
        """A mail of one kind drafted for a job (task "mail:<job>"): by the agent when one is on, else the kind's frame; the
        answers from the job's questions as kept. False when one is being drafted."""
        return self.start(f"mail:{job_id}", self._mail, job_id, kind, lang)  # one per job at a time

    def _mail(self, job_id: str, kind: str, lang: str | None = None) -> None:
        import draft  # src/draft.py: the system instruction and the style pack
        import llm  # src/llm.py: the one door to a model
        from . import mail as M  # the mails' words, checks and file
        key = f"mail:{job_id}"  # this task
        st = self.ws.job(job_id) or {}  # its card: the company and the role
        posting = self.posting_of(job_id)  # the posting, for what the company asks for
        lang = M.lang_of(posting, lang)  # the mail's language
        person = self.facts.profile().get("person") or {}  # whose mail: the name and the ways to reach them
        company, role = str(st.get("company") or ""), str(st.get("role") or "")  # one name each, as the card names them
        style = draft.style_pack(self.style_spec())  # the person's rules
        if kind == "answers":  # the answers as the Application questions tab holds them: no agent
            qs = read_json(self.ws.job_dir(job_id) / "questions.json", {}).get("questions") or []  # as kept
            body = M.answers_text(qs, lang)  # numbered, each under its question
            if not body:  # nothing answered yet
                self._set(key, state="error", error={"code": "no_answers"})  # the page says to answer them first
                return
            rec = {**M.frame("answers", lang, person, company, role, body), "cites": [], "by": "answers", "at": time.strftime("%Y-%m-%d %H:%M")}
            rec["issues"] = M.problems(rec, kind, person, {}, [], style, posting)  # its length, the style, a slot left
        else:
            with self.turn(key, self.model_lock):  # one model task at a time, said on the page while it waits
                backend = self.backend()  # which agent
                if backend == "none":  # no agent: the frame, which claims nothing
                    rec = {**M.frame(kind, lang, person, company, role), "cites": [], "by": "frame", "at": time.strftime("%Y-%m-%d %H:%M")}
                    rec["issues"] = M.problems(rec, kind, person, {}, [], style, posting)
                else:
                    facts = self.answer_facts()  # what a mail may say
                    self._set(key, step="writing_mail")  # the step the page shows
                    ask = lambda prompt: llm.run("panel-mail", prompt, system=draft.SYSTEM, want_json=True, required=("body",), backend=backend, timeout=300)  # noqa: E731  one mail, one call
                    try:
                        rec = M.write(kind, lang, person, company, role, posting, facts, style, ask)  # written and checked
                    except llm.LLMUnavailable:  # the agent stopped
                        self._set(key, state="error", error={"code": "agent_stopped"})
                        return
                    except ValueError:  # never the right form: the frame instead, said on it
                        rec = {**M.frame(kind, lang, person, company, role), "cites": [], "by": "frame", "at": time.strftime("%Y-%m-%d %H:%M"), "issues": ["agent_stopped"]}
        with self.ws.lock:  # written while the job is still there
            if self.ws.job(job_id) is None:  # deleted for good meanwhile
                self._set(key, state="done", step="", result={})
                return
            M.keep(self.ws, job_id, kind, rec)  # kept with the job
        self._set(key, state="done", step="", result={"kind": kind, "by": rec["by"]})  # the page shows the mail

    def export_mail(self, job_id: str, kind: str) -> list[str]:
        """One mail as a text file on the Desktop, named as every file handed out is: the person's name, the company and
        메일 (mail in English) joined by underscores, with the day it was drafted (홍길동_감마_메일_20261211.txt), never over
        another file. Refused while it has a problem the person must fix (mail_needs_attention)."""
        from . import mail as M  # the mails' words and file
        rec = M.mails_of(self.ws, job_id).get(kind)  # the mail as kept
        if not rec or not str(rec.get("body") or "").strip():  # none drafted
            raise ValueError("mail")
        if [i for i in rec.get("issues") or [] if not str(i).startswith("too_long")]:  # a claim, a slot, a second name: fixed first
            raise ValueError("mail_needs_attention")
        st = self.ws.job(job_id) or {}  # the job
        lang = rec.get("lang") if rec.get("lang") in ("ko", "en") else "en"  # the file's language
        word = "메일" if lang == "ko" else "mail"  # the file's name word
        day = documents.made_day({"at": rec.get("at")})  # the day it was drafted, else today
        base = documents.safe_name(self.person_name(lang), str(st.get("company") or st.get("role") or ""), word, day)  # no character Windows refuses
        dest = documents.desktop_dir()  # the Desktop
        dest.mkdir(parents=True, exist_ok=True)
        name = documents.free_name(dest, base, ".txt")  # never over another file
        write_text(dest / name, M.file_words(rec))  # plain text, ready to paste: whole or not at all
        return [name]

    # ---------------------------------------------------------------- the offer

    def check_offer(self, job_id: str, lang: str = "en") -> bool:
        """The offer letter checked against the agreed terms and the person's preferences (task "offer:<job>"): by the agent
        when one is on, else the checklist alone. False when one runs already."""
        return self.start(f"offer:{job_id}", self._check_offer, job_id, lang)  # one per job at a time

    def _check_offer(self, job_id: str, lang: str = "en") -> None:
        import llm  # src/llm.py: the one door to a model
        from . import offer as O  # the offer's terms, letter and check
        key = f"offer:{job_id}"  # this task
        st = self.ws.job(job_id) or {}  # its card
        terms = st.get("offer") or {}  # what was agreed
        letter = O.letter_of(self.ws, job_id)  # the letter in use, read
        text = (letter or {}).get("words") or ""  # its words
        prefs = O.preferences_of(self.facts.profile(), self.facts.details())  # what the person wants
        rec = {"at": O.today(), "lang": lang, "letter": (letter or {}).get("name") or "", "by": "words",
               "checklist": O.checklist(terms, prefs, text), "terms": [], "clauses": [], "defects": []}  # the checklist always
        if text:  # a letter to read
            with self.turn(key, self.model_lock):  # one model task at a time
                backend = self.backend()  # which agent
                if backend != "none":  # the agent reads it and quotes it
                    self._set(key, step="reading_offer")  # the step the page shows
                    try:
                        got = llm.run("panel-offer", O.prompt_for(terms, prefs, text, lang), want_json=True, required=("terms",), backend=backend, timeout=300,
                                      system="You check employment documents for the person who signs them. Quote the letter word for word. Return only JSON.")
                        rec.update(O.checked(got, text, terms), by="agent")  # each finding held to the letter's own words
                    except llm.LLMUnavailable:  # the agent stopped: the checklist stays
                        rec["stopped"] = True
                    except ValueError:  # never the right form: the checklist stays, said
                        rec["stopped"] = True
        with self.ws.lock:  # written while the job is still there
            if self.ws.job(job_id) is None:  # deleted for good meanwhile
                self._set(key, state="done", step="", result={})
                return
            O.keep_check(self.ws, job_id, rec)
        self._set(key, state="done", step="", result={"by": rec["by"], "differences": sum(1 for t in rec["terms"] if t.get("same") is False),
                                                     "clauses": len(rec["clauses"]), "defects": len(rec["defects"])})
