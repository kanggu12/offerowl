"""The facts behind the practical questions of an interview: pay, the earliest start, notice, the right to work, where and how
the person wants to work, and the terms of an offer once one came.

They come from the profile's preferences ({salary: {min, max, currency, basis}, start, notice, work_authorization,
locations, remote}, which Your details edits) and from the application's offer (status.json "offer": {received, reply_by,
salary, start, place, probation, bonus, notes}). A value the person has not given is written as a placeholder in their own
language ("[희망 연봉: 직접 정하기]"), which a scene says as it is and the person fills in before the interview: a figure
is never the model's.
"""
import json  # the application's record

from interview.job import read_json  # the profile

# What each preference is called, and the placeholder a scene writes where the person gave none, in the person's language
FIELDS = (("salary", {"ko": ("희망 연봉", "[희망 연봉: 직접 정하기]"), "en": ("Salary range", "[Salary range: fill in]")}),
          ("start", {"ko": ("입사 가능일", "[입사 가능일: 직접 정하기]"), "en": ("Earliest start", "[Earliest start: fill in]")}),
          ("notice", {"ko": ("인수인계 기간", "[인수인계 기간: 직접 정하기]"), "en": ("Notice period", "[Notice period: fill in]")}),
          ("work_authorization", {"ko": ("취업 자격", "[취업 자격: 직접 적기]"), "en": ("Right to work", "[Right to work: fill in]")}),
          ("locations", {"ko": ("희망 근무지", "[희망 근무지: 직접 정하기]"), "en": ("Locations", "[Locations: fill in]")}),
          ("remote", {"ko": ("근무 형태", "[근무 형태: 직접 정하기]"), "en": ("Remote or on site", "[Remote or on site: fill in]")}))
OFFER = ("received", "reply_by", "salary", "start", "place", "probation", "bonus", "notes")  # the offer's terms, in the order they are read
BASIS = {"ko": {"year": "연", "month": "월", "hour": "시간당"}, "en": {"year": "a year", "month": "a month", "hour": "an hour"}}  # how a salary is counted


# How the person wants to work, as the profile keeps it (Your details offers these three), in the words an answer says
WAYS = {"onsite": {"ko": "사무실 근무", "en": "on site"}, "hybrid": {"ko": "하이브리드 근무", "en": "hybrid"},
        "remote": {"ko": "원격 근무", "en": "remote"}}


def preferences(job):
    """The profile's preferences as written, {} when there are none."""
    prof = read_json(job.profile_path, {}) if job.profile_path else {}  # the confirmed facts
    got = prof.get("preferences") if isinstance(prof, dict) else None
    return got if isinstance(got, dict) else {}


def salary_text(sal, own):
    """A salary preference in words: "95,000-110,000 CAD, a year", in Korean won "연 5,000만~6,000만 원" as a Korean says
    it, or "" when it holds no amount."""
    if not isinstance(sal, dict):  # a plain text the person wrote
        return str(sal or "").strip()
    lo, hi = sal.get("min"), sal.get("max")  # the range
    whole = [v for v in (lo, hi) if isinstance(v, int) and not isinstance(v, bool)]  # the amounts given as numbers
    if own == "ko" and str(sal.get("currency") or "").upper() == "KRW" and whole and all(v % 10000 == 0 for v in whole):  # won in round 만
        basis = BASIS["ko"].get(str(sal.get("basis") or ""), "")  # 연, 월
        return (f"{basis} " if basis else "") + "~".join(f"{v // 10000:,}만" for v in whole) + " 원"  # 연 3,400만~3,800만 원
    amount = lambda v: f"{v:,}" if isinstance(v, int) and not isinstance(v, bool) else str(v or "").strip()  # noqa: E731  12,000,000 as written with its commas
    span = "-".join(x for x in (amount(lo), amount(hi)) if x)  # one end alone is a range too
    if not span:
        return ""
    basis = BASIS.get(own, BASIS["en"]).get(str(sal.get("basis") or ""), str(sal.get("basis") or ""))  # a year, a month
    return " ".join(x for x in (span, str(sal.get("currency") or "").strip()) if x) + (f", {basis}" if basis else "")


def offer(job):
    """The application's offer as the board keeps it (status.json "offer"), {} when none came."""
    try:
        st = json.loads((job.dir / "status.json").read_text(encoding="utf-8"))  # the panel's record of the application
    except (OSError, ValueError):  # a kit outside the panel has none
        return {}
    got = st.get("offer") if isinstance(st, dict) else None
    return got if isinstance(got, dict) else {}


def has_offer(job):
    """True when the application reached an offer: its record says so, or it holds the offer's terms."""
    try:
        st = json.loads((job.dir / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(st, dict) and (st.get("result") == "offer" or st.get("stage") == "offer" or bool(offer(job)))


def block(job, own="ko", langs=None):
    """The [preferences] block a practical scene is written from, and the [offer] block when an offer came: each preference
    by name with its value, or its placeholder when the person gave none. langs (check.languages): only what this person
    is asked about, so notice only for someone in a job and the right to work only in an English-speaking market."""
    prefs = preferences(job)  # what the person wants
    skip = set()  # the preferences nobody asks this person about
    if langs and langs.get("stage") != "experienced":  # no employer to give notice to
        skip.add("notice")
    if langs and langs.get("speak") != "en":  # the question of a visa belongs to an English-speaking market's interview
        skip.add("work_authorization")
    out = ["[preferences] Every amount, date and place of a practical answer comes from here. Where a value is a bracketed "
           "placeholder, the answer says the placeholder word for word, and the caution says the candidate fills it in."]
    for key, words in FIELDS:  # in the order an interviewer asks
        if key in skip:  # not asked of this person
            continue
        name, hole = words.get(own, words["en"])  # its name and placeholder in the person's language
        v = prefs.get(key)
        if key == "salary":
            v = salary_text(v, own)
        elif isinstance(v, list):  # several places
            v = ", ".join(str(x).strip() for x in v if str(x).strip())
        elif key == "remote" and v in WAYS:  # the profile's choice (onsite, hybrid, remote) in the person's words
            v = WAYS[v]["ko" if own == "ko" else "en"]
        elif isinstance(v, bool):  # a switch the person set
            v = ("예" if v else "아니요") if own == "ko" else ("yes" if v else "no")
        out.append(f"- {name}: {str(v).strip() if v not in (None, '') else hole}")
    terms = offer(job)  # the offer, once one came
    if terms:
        out.append("[offer] The terms the employer offered, as the candidate kept them.")
        out += [f"- {k}: {terms[k]}" for k in OFFER if str(terms.get(k) or "").strip()]
    return "\n".join(out)
