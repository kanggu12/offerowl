"""The word lists a posting is matched and sorted by, kept as data: one pack per family of fields in src/words/*.json
(software, design, marketing, healthcare, finance, education, and the general words of any trade). Every pack is loaded
and merged, so a posting of any field finds its words with no choice of field to make.

A pack holds:
    bridge    an English word and the Korean stems that mean the same ("ward": "병동"), so an English posting finds Korean
              evidence and the reverse; two packs' stems for one word are joined
    tools     tool and product names a posting line may name (lowercase, one word each): one the profile lacks is a gap
    translit  how a tool is written in Hangul ("figma": "피그마"), so a Korean profile that writes it counts
    areas     the areas a requirement line is sorted into for the Insights, each {name, words, soft}: soft marks an area of
              any trade; a word starting with ~ is a pattern of its own. The packs' order settles a tie between areas
"""
from __future__ import annotations

import functools  # read once per process
import json  # the packs
import pathlib  # where they are

WORDS = pathlib.Path(__file__).resolve().parent / "words"  # src/words
ORDER = ("software", "design", "marketing", "healthcare", "finance", "education", "general")  # the packs in the order their areas settle a tie: the trades' own first, the general words last


@functools.lru_cache(maxsize=1)  # the files do not change while the program runs
def packs() -> tuple[dict, ...]:
    """Every pack, in ORDER, then any other pack in the folder by name (one added later joins without a code change)."""
    names = [n for n in ORDER if (WORDS / f"{n}.json").is_file()]  # the shipped packs, in their order
    names += sorted(f.stem for f in WORDS.glob("*.json") if f.stem not in ORDER)  # one added beside them
    return tuple(json.loads((WORDS / f"{n}.json").read_text(encoding="utf-8")) for n in names)  # read whole: a broken pack stops the program, never a silent half list


@functools.lru_cache(maxsize=1)  # merged once
def bridge() -> dict[str, str]:
    """English word -> its Korean stems, space-separated, every pack's stems for it joined (first pack's first)."""
    out: dict[str, str] = {}  # the merged pairs
    for p in packs():  # in order
        for en, ko in (p.get("bridge") or {}).items():  # each pair of the pack
            have = out.get(en, "").split()  # what an earlier pack gave the word
            out[en] = " ".join(have + [k for k in str(ko).split() if k not in have])  # its stems added, none twice
    return out


@functools.lru_cache(maxsize=1)  # merged once
def tools() -> frozenset:
    """Every pack's tool names, lowercase."""
    return frozenset(str(t).lower() for p in packs() for t in p.get("tools") or [])  # the posting's tokens are matched lowercased


@functools.lru_cache(maxsize=1)  # merged once
def translit() -> dict[str, str]:
    """A tool's usual Hangul spelling: the first pack that names one wins."""
    out: dict[str, str] = {}  # tool -> Hangul
    for p in packs():  # in order
        for en, ko in (p.get("translit") or {}).items():  # each spelling of the pack
            out.setdefault(en.lower(), ko)  # an earlier pack's spelling stays
    return out


@functools.lru_cache(maxsize=1)  # merged once
def areas() -> tuple[tuple[str, tuple[str, ...]], ...]:
    """(area, its words) in the packs' order; an area two packs name keeps its first place and both packs' words."""
    names: list[str] = []  # the order
    words: dict[str, list[str]] = {}  # each area's words
    for p in packs():  # in order
        for a in p.get("areas") or []:  # each area of the pack
            if a["name"] not in words:  # first seen: its place
                names.append(a["name"])
                words[a["name"]] = []
            words[a["name"]] += [w for w in a.get("words") or [] if w not in words[a["name"]]]  # its words, none twice
    return tuple((n, tuple(words[n])) for n in names)  # fixed: an area keeps its place and its colour


@functools.lru_cache(maxsize=1)  # merged once
def soft() -> frozenset:
    """The areas of any trade, drawn apart from a craft's own."""
    return frozenset(a["name"] for p in packs() for a in p.get("areas") or [] if a.get("soft"))  # marked in the packs
