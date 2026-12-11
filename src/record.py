# -*- coding: utf-8 -*-
"""The shape of a person's record, read the same way everywhere: what kind of work a role was, whether the person has held
a full-time job, how long they have been employed, and every piece of work a draft or a check can cite.

A role (roles[]) carries a type: full-time (when the profile says nothing), part-time, contract, intern, freelance or
volunteer. Only employment (full-time, part-time, contract) counts toward the length of a career and its total; an
internship, freelance work and volunteering are printed under their own names and never add to it. Work done outside
employment (a study, club, bootcamp or personal project, or a client's job as a freelancer) is kept in the top-level
projects[] list: printed as Projects, drafted and reviewed like any item, and never part of the career table or its total.
src/profile_loader.js reads the same rules for the documents.
"""
from __future__ import annotations

import datetime  # an ongoing role counts up to this month
import re  # dates as people write them

ROLE_TYPES = ("full-time", "part-time", "contract", "intern", "freelance", "volunteer")  # roles[].type; missing means full-time
EMPLOYED = ("full-time", "part-time", "contract")  # the types a career's length and its total count
PROJECT_KINDS = ("study", "activity", "personal", "freelance")  # projects[].kind: where work outside employment was done
SECTION_KINDS = ("certificate", "licence", "language", "activity", "training", "award", "volunteer", "paper", "patent", "other")  # sections[].kind
PROJECTS_KEY = "projects"  # the key the top-level projects take where the engine lists work by role (their ids start with it)


def role_type(r) -> str:
    """A role's type as the profile writes it; full-time when it says nothing or something unknown."""
    t = str((r or {}).get("type") or "").strip().lower() if isinstance(r, dict) else ""  # as written
    return t if t in ROLE_TYPES else "full-time"  # the default an older profile means


def roles_of(profile) -> list:
    """The roles of a profile that are printed: a company's name, or a ledger's career block."""
    out = []  # the roles kept
    for r in (profile or {}).get("roles") or [] if isinstance(profile, dict) else []:  # each entry
        if isinstance(r, dict) and (r.get("org") or isinstance(r.get("career"), dict)):  # a name, or the ledger form
            out.append(r)
    return out


def has_full_time(profile) -> bool:
    """Has the person held a full-time job? Decides a new graduate's layout and the market's defaults."""
    return any(role_type(r) == "full-time" for r in roles_of(profile))  # one is enough


def has_employment(profile) -> bool:
    """Has the person held a job that counts toward a career's length (full-time, part-time or contract)?"""
    return any(role_type(r) in EMPLOYED for r in roles_of(profile))


def _month(v) -> int | None:
    """A year and month as a month number (year * 12 + month - 1), January when the month is missing; None when unreadable."""
    m = re.search(r"((?:19|20)\d{2})(?:\s*[.\-/년]\s*(\d{1,2}))?", str(v or ""))  # the first year, and its month
    if not m:  # no date
        return None
    mon = int(m.group(2)) if m.group(2) and 1 <= int(m.group(2)) <= 12 else 1  # January when missing or odd
    return int(m.group(1)) * 12 + mon - 1


def span(r: dict, today: datetime.date | None = None) -> tuple | None:
    """A role's months as (first, last), both counted; an ongoing role (end None) runs to this month. None when unknown."""
    c = r.get("career") if isinstance(r.get("career"), dict) else {}  # a ledger's career block
    start = r.get("start") or c.get("start")  # the plain field first, as src/profile_loader.js reads it
    end = None if r.get("end") is None and "end" in r else (r.get("end") or (c.get("end") if "end" in c else ""))  # None is still there; "" is unknown
    a = _month(start)  # its first month
    if a is None:  # no start: no length
        return None
    if end is None:  # still there
        d = today or datetime.date.today()
        b = d.year * 12 + d.month - 1
    else:
        b = _month(end)  # its last month
    if b is None or b < a:  # unknown or reversed
        return None
    return a, b


def employed_months(profile, today: datetime.date | None = None) -> int:
    """The months of employment, two jobs held at once counted once: full-time, part-time and contract roles only."""
    spans = sorted(s for s in (span(r, today) for r in roles_of(profile) if role_type(r) in EMPLOYED) if s)  # each job's months
    total, end = 0, None  # months counted; the last month counted so far
    for a, b in spans:  # in order of their start
        if end is not None and a <= end:  # overlaps what is counted
            if b > end:  # only the months after it
                total += b - end
                end = b
            continue
        total += b - a + 1  # both ends counted
        end = b
    return total


def projects_role(profile) -> dict | None:
    """The top-level projects as the engine's listing of work needs them: one entry shaped like a role (key "projects", no
    company, no dates) whose projects list is the profile's own list, so a draft written into it lands in projects[].
    None when the profile has none."""
    ps = (profile or {}).get("projects") if isinstance(profile, dict) else None  # the work outside employment
    if not isinstance(ps, list) or not any(isinstance(p, dict) for p in ps):  # none
        return None
    return {"key": PROJECTS_KEY, "org": "", "type": PROJECTS_KEY, "start": "", "end": "", "projects": ps}  # the same list object


def work_roles(profile) -> list:
    """Every place work is listed: the roles as written, then the top-level projects as one more entry (projects_role).
    The roles keep their positions, so the ids made from them stay what they were."""
    roles = [r for r in ((profile or {}).get("roles") or []) if isinstance(r, dict)] if isinstance(profile, dict) else []  # as written
    extra = projects_role(profile)  # the projects outside employment
    return roles + ([extra] if extra else [])


def is_projects_role(r) -> bool:
    """Is this entry the top-level projects (projects_role), not a job held?"""
    return isinstance(r, dict) and r.get("type") == PROJECTS_KEY and r.get("key") == PROJECTS_KEY


def has_record(profile) -> bool:
    """Is there enough to make a resume from, beside a name and an email: a role, a school, a project or an activity."""
    if not isinstance(profile, dict):  # no profile
        return False
    if roles_of(profile) or any(isinstance(e, dict) and (e.get("school") or e.get("degree") or e.get("ko") or e.get("en")) for e in profile.get("education") or []):
        return True  # a role, or a school
    if any(isinstance(p, dict) for p in profile.get("projects") or []):  # a project outside employment
        return True
    for s in profile.get("sections") or []:  # an activity: a list of that kind, or one named so
        if not isinstance(s, dict) or not (s.get("items") or s.get("lines") or s.get("rows") or s.get("groups") or s.get("body_md")):
            continue  # an empty list says nothing
        title = " ".join(str(v) for v in (s.get("title"), s.get("title_en")) if isinstance(v, str))  # its names
        if s.get("kind") in ("activity", "volunteer") or re.search(r"활동|activit|volunteer", title, re.I):  # club, society, volunteering
            return True
    return False
