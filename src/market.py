# -*- coding: utf-8 -*-
"""What each edition prints by default, by the market its language writes for: a Korean edition follows the conventions of a
Korean resume (a photo once one is uploaded, the about-me and the motivation, military service, a table form for a person
with no full-time job yet), an English one those of a resume for an English-speaking employer (one column, no photo, no
about-me, no service record, one page for a person with no full-time job). Every place that decides one of these keys asks
edition_defaults(), so a resume, its canvas, the drafting and the checks never disagree.

Precedence: the person's own choice for that edition (settings "editions": {"ko": {...}, "en": {...}}) wins, then an
explicit setting kept from before editions had their own (settings "form", and "photo" turned off: a workspace prints as it
did; the photo setting is turned on by every upload, so on is no choice for an English edition), then the table below.

  edition_defaults(lang, profile, settings) -> {form, photo, about, motivation, service, highlight, max_pages, date_style,
                                                 heads_en, paper}
"""
from __future__ import annotations

import json  # the colour packs
import pathlib  # where they are

import record  # what kind of work the person has held

ROOT = pathlib.Path(__file__).resolve().parent.parent  # the repository
LANGS = ("ko", "en")  # the editions
FORMS = ("detailed", "compact", "table")  # src/resume_form.js FORMS
HIGHLIGHTS = ("none", "bold", "yellow")  # how a ==marked== core result prints: plain, bold, or on a pale yellow
DATE_STYLES = ("2022.03", "Mar 2022")  # how a year and month print
PAPERS = ("a4", "letter")  # the page size
KEYS = ("form", "photo", "about", "motivation", "service", "highlight", "max_pages", "date_style", "heads_en", "paper")  # what an edition decides
FLAGS = ("photo", "about", "motivation", "service", "heads_en")  # the keys that are on or off
LEGACY = ("photo", "form")  # settings kept from before: an explicit value applies to both editions
DOC_THEME = "mono"  # the documents' colour pack when the person picked none


def table(lang: str, profile) -> dict:
    """The market's own defaults for one edition (the person's choices not applied)."""
    full = record.has_full_time(profile)  # a new graduate or a person with no full-time job yet has a shorter, different resume
    if lang == "en":  # an employer reading English: one column, no photo, no about-me or service, the motivation in the letter
        return {"form": "compact", "photo": False, "about": False, "motivation": False, "service": False, "highlight": "none",
                "max_pages": 2 if full else 1, "date_style": "Mar 2022", "heads_en": False, "paper": "a4"}
    return {"form": "detailed" if full else "table", "photo": True, "about": True, "motivation": True, "service": True,  # a Korean reader: the standard form's parts
            "highlight": "bold", "max_pages": 3 if full else 2, "date_style": "2022.03", "heads_en": False, "paper": "a4"}


def valid(key: str, v) -> bool:
    """Is this a value the key takes?"""
    if key in FLAGS:  # on or off
        return isinstance(v, bool)
    if key == "form":
        return v in FORMS
    if key == "highlight":
        return v in HIGHLIGHTS
    if key == "max_pages":  # a page limit a resume can be held to
        return isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 7
    if key == "date_style":
        return v in DATE_STYLES
    if key == "paper":
        return v in PAPERS
    return False


def overrides(settings, lang: str) -> dict:
    """The person's own choices for one edition (settings "editions"), only the keys and values an edition takes."""
    eds = (settings or {}).get("editions") if isinstance(settings, dict) else None  # {"ko": {...}, "en": {...}}
    mine = eds.get(lang) if isinstance(eds, dict) else None  # this edition's
    return {k: v for k, v in (mine or {}).items() if k in KEYS and valid(k, v)} if isinstance(mine, dict) else {}


def edition_defaults(lang: str, profile=None, settings=None) -> dict:
    """What one edition prints: the person's choice for it, else an explicit older setting, else the market's table."""
    lang = lang if lang in LANGS else "ko"  # an unknown language reads as the Korean edition
    out = table(lang, profile)  # the market
    s = settings if isinstance(settings, dict) else {}  # the saved settings
    for k in LEGACY:  # a setting a workspace already had: it keeps printing as it did
        if k == "photo" and s.get(k) is not False:  # the photo setting is set on with every upload: only off is a choice for both editions
            continue
        if k in s and valid(k, s[k]):
            out[k] = s[k]
    out.update(overrides(s, lang))  # the person's choice for this edition wins
    return out


def job_cfg(d: dict) -> dict:
    """An edition's defaults as src/resume_form.js reads them in job.json: each part printed (true) or left out (false), the
    rest by name. Every key is said, so a command-line build's defaults (src/resume.py job_file) never fill one the panel
    decided. The motivation's switch is "motivationPart", since job.json's "motivation" holds an application's own text."""
    cfg = {"form": d["form"], "highlight": d["highlight"], "headsEn": bool(d["heads_en"]), "dateStyle": d["date_style"], "paper": d["paper"]}  # how it prints
    for k, name in (("about", "about"), ("motivation", "motivationPart"), ("service", "service")):  # parts an edition prints or leaves out
        cfg[name] = bool(d[k])
    return cfg


def themes() -> tuple:
    """The colour packs src/themes.json holds."""
    data = json.loads((ROOT / "src" / "themes.json").read_text(encoding="utf-8"))  # the packs
    return tuple(k for k in data if not k.startswith("_"))


def doc_theme(settings=None) -> str:
    """The documents' colour pack: the one the person picked (settings "doc_theme"), else mono."""
    v = (settings or {}).get("doc_theme") if isinstance(settings, dict) else None  # the pick
    return v if isinstance(v, str) and v in themes() else DOC_THEME


def edition_langs(settings=None) -> list:
    """The editions a run makes (settings "langs"): ["ko"], ["en"] or both; both when the person picked none."""
    v = (settings or {}).get("langs") if isinstance(settings, dict) else None  # the pick
    got = [x for x in LANGS if isinstance(v, list) and x in v]  # in a fixed order
    return got or list(LANGS)
