"""The languages of an interview kit, and the market and the stage of the person it is made for.

kit.json may say each of them outright; without a key, it follows from the job's own files:
  - speak: the language the interview is held in (ko or en): a kit's scenes as most of them are spoken (check.speaks);
    with no scene yet, English when the posting is (Hangul syllables counted three to a Latin letter, at most
    POSTING_SHARE of them) or the kit was made in English, Korean when either is Korean, else the person's own;
  - own: the person's own language (ko or en): the profile's (as the panel reads it), else the kit's "ui";
  - note: the language of the line under each spoken line (ko, en or none): the person's own when the interview is held
    in another, else none;
  - plain: plain words for a speaker of another language (short sentences, breath marks, a lower word cap): on when the
    interview is held in another language than the person's own;
  - stage: new_grad (no job held that counts as career), changer (study after the last job, into another field) or
    experienced, which decides the standard questions about the person's path.
Nothing here asks a model; every value is read from the files.
"""
import re  # letters and dates

from interview.job import read_json, read_text  # the profile and the posting

NAMES = {"ko": "Korean", "en": "English"}  # a language as the prompts name it
# The labels a scene's lines carry, in the person's own language; the files of a Korean speaker keep the Korean ones
LABELS = {"ko": {"iv": "면접관", "me": "나", "tr": "해석", "key": "핵심", "caution": "주의", "follow": "꼬리 대비"},
          "en": {"iv": "Interviewer", "me": "Me", "tr": "Translation", "key": "Key", "caution": "Caution", "follow": "Follow-up"}}
# Every English label read as the Korean one the readers know: a file may be written in either
ALIASES = {LABELS["en"][k]: LABELS["ko"][k] for k in LABELS["en"]}
POSTING_SHARE = 0.3  # the weighted share of Hangul past which a posting is Korean
CAREER_TYPES = ("full-time", "part-time", "contract")  # the role types that count as a career (the others are internships, volunteering ...)
STAGES = ("new_grad", "changer", "experienced")  # the person's path, as the standard questions read it


def label(code, own):
    """A label in the person's own language: label("iv", "en") is "Interviewer"."""
    return LABELS.get(own, LABELS["ko"])[code]  # an unknown language reads as Korean, the files' first form


def canonical(name):
    """A label as the readers know it: "Interviewer" is "면접관", a Korean label stays as it is."""
    return ALIASES.get(name, name)  # only the English spellings change


def hangul_share(text):
    """The share of a text's letters that are Hangul, a syllable counted as three letters (it carries about as much)."""
    han = len(re.findall(r"[가-힣]", text or ""))  # Hangul syllables
    latin = len(re.findall(r"[A-Za-z]", text or ""))  # Latin letters
    return 3 * han / (3 * han + latin) if han or latin else 0.0  # nothing to read: no share


def text_lang(text):
    """ko or en for a text with letters in it, None for one without."""
    if not re.search(r"[A-Za-z가-힣]", text or ""):  # no letters at all
        return None
    return "ko" if hangul_share(text) > POSTING_SHARE else "en"  # a Korean posting quotes English tools; an English one rarely Korean words


def posting_lang(job):
    """The posting's language, or None when the job has no posting text."""
    p = job.in_job(job.kit.get("posting"))  # posting.md unless the kit names another file
    return text_lang(read_text(p)) if p and p.is_file() else None  # read as the plan reads it


def empty_kit_speak(job):
    """The interview's language for a kit with no scene yet: English when the posting is in English or the kit was made in
    English (its "ui", the language the person applied in: a Korean posting answered with an English resume keeps an
    English interview), Korean when the posting or the kit is Korean, else the person's own."""
    posted = posting_lang(job)  # where the job is advertised
    made = job.kit.get("ui") if job.kit.get("ui") in NAMES else None  # the language the kit was asked for in
    if "en" in (posted, made):  # either says English
        return "en"
    return posted or made or own_lang(job)  # both Korean, one of them Korean, or neither said


def own_lang(job):
    """The person's own language: kit.json "own", else the profile's (the panel's rule: Hangul syllables weigh six Latin
    letters, and a few Korean words in an English profile do not make it Korean), else the kit's "ui"."""
    said = job.kit.get("own")  # the kit says it
    if said in NAMES:
        return said
    p = job.profile_path  # the confirmed facts
    text = read_text(p) if p and p.is_file() else ""  # its words, one value a line
    han = len(re.findall(r"[가-힣]", text))  # Hangul syllables
    latin = len(re.findall(r"[A-Za-z]", text))  # Latin letters
    if han or latin:  # a profile with words in it
        return "ko" if han * 3 >= latin * 0.5 and han > 20 else "en"  # the same rule as the panel's profile_lang
    return job.kit.get("ui") if job.kit.get("ui") in NAMES else "ko"  # no profile: the page's language


def settings(job, speak):
    """{speak, own, note, plain, stage} for a kit whose interview is held in speak (check.speaks decides it)."""
    own = own_lang(job)  # the person's own language
    note = job.kit.get("note")  # the line under each spoken line
    if note not in ("ko", "en", "none"):  # not said: the person's own language when the interview is in another
        note = own if own != speak else "none"
    plain = job.kit.get("plain")  # plain words for a speaker of another language
    if not isinstance(plain, bool):  # not said: on when the interview is not in the person's own language
        plain = speak != own
    return {"speak": speak, "own": own, "note": note, "plain": plain, "stage": stage(job)}


def _month(v):
    """A date of the profile as YYYYMM (2023-05, 2023.05, 2023), 0 when it names none."""
    m = re.search(r"(\d{4})(?:[-./](\d{1,2}))?", str(v or ""))  # the year and maybe the month
    return int(m.group(1)) * 100 + int(m.group(2) or 1) if m else 0


def stage(job):
    """The person's path: kit.json "stage", else from the profile. No role of a career type (full-time, part-time, contract;
    a role without a type is full-time) is a new graduate; a study, bootcamp or training project that started after the last
    such role ended is a career changer; anyone else is experienced."""
    said = job.kit.get("stage")  # the kit says it
    if said in STAGES:
        return said
    prof = read_json(job.profile_path, {}) if job.profile_path else {}  # the confirmed facts
    prof = prof if isinstance(prof, dict) else {}
    roles = [r for r in prof.get("roles") or [] if isinstance(r, dict) and (r.get("type") or "full-time") in CAREER_TYPES]  # a career's roles
    if not roles:  # no job held yet (internships and volunteering are not a career)
        return "new_grad"
    if any(not r.get("end") for r in roles):  # still in a job: a study beside it does not make a change of field
        return "experienced"
    ended = max(_month(r.get("end")) for r in roles)  # the last job's end
    study = [p for p in prof.get("projects") or [] if isinstance(p, dict) and p.get("kind") == "study"]  # a bootcamp, a course's projects
    return "changer" if any(_month(p.get("start")) >= ended > 0 for p in study) else "experienced"
