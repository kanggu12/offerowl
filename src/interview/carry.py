"""Carry one application's interview kit into another's, so a new interview starts from everything prepared before.

What goes: every file the earlier kit names in its kit.json (scenes, deep dives, terms, notes; never the workspace's stories,
which every kit reads already), the other ways each question is asked (alts.json) and the names file. What stays behind:
  - a scene that names the earlier application's company in any spelling it holds (its kit's company, its record's company,
    the companies its own kit was carried from, any name the caller adds, the lines of its names file that pair with these,
    and the Korean its files write beside the Latin name: company_names), a section whose heading names it, a bullet that
    names it, and every scene that points by its id at a scene of that section (built on it): that scene is about that
    interview; the lines outside scenes that name it (a file's title, its opening notes), its names file's lines, phrasings
    and tab names go too;
  - nothing of the target is replaced: a file name already there gets "-carried", and an id the target already uses moves to
    the hundreds of its letter (K3 -> K103, then K203), with the ids its alts name;
  - a category written as a list of bold-labelled bullets, whose items would be numbered from its letter (C1, C2 ...), becomes
    headed items with ids of their own, so they never take an id of the target's.
korean: the interview is held in Korean. An English-spoken scene is turned round: its 해석, the Korean that was checked against
the facts, becomes the spoken line, and its English goes under it as plain text (no breath, stress or key-phrase marks). A scene
spoken in Korean already stays as it is.
The target's kit.json names every carried file with its role and label (after its own files, so its own ids come first) and
records where they came from. Returns a report: the files written with their scene counts, the scenes left behind, the ids moved.
"""
import datetime  # the day a kit was carried
import json  # kit.json and alts.json
import re  # scenes, ids and names
from collections import Counter  # the lines each Korean spelling of a name stands on
from pathlib import Path  # paths

import intake  # src/intake.py: a kit's notes without macOS's own files
from interview import corpus  # the reader that turns a file into items, as the kit reads it
from interview.job import write_whole  # each file of the target kit written whole or not at all
from interview.text import stem_ko  # a Korean word without its particle, as the search reads it

DLG = re.compile(r"^(\s*(?:-\s+)?)\*\*(면접관|나|Interviewer|Me)\*\*\s*[:：]?\s*(.*)$")  # a spoken line, its label in Korean or in English
TR = re.compile(r"^\s*(?:-\s+)?\*\*(?:해석|Translation)\*\*\s*[:：]?\s*(.*)$")  # the line under it
HEAD = re.compile(r"^### ([A-Z])(\d+)(b?)\.(.*)$")  # a scene's heading: its letter, number and title
CAT = re.compile(r"^## ([A-Z])\.\s+(.*)$")  # a category's heading
BULLET = re.compile(r"^-\s+\*\*(.+?)\*\*\s*[:：]?\s*(.*)$")  # a bold-labelled bullet
HANGUL = re.compile(r"[가-힣]")  # a Korean letter
CITES = re.compile(r"(?<![\w-])(?:company(?:_facts)?|research[\w-]*)\.md\b")  # a scene that cites the earlier kit's research on its company
STAGE = re.compile(r"\([^()]*[가-힣][^()]*\)")  # a Korean stage note, "(웃으며)": how a line is said, never words of it
FIELD = re.compile(r"^\s*(?:[-*]\s*)?\*\*([^*]{1,16})\*\*")  # a scene's field: "**나** ...", "**주의** ..."
NOTE_FIELDS = {"핵심", "주의", "꼬리 대비", "꼬리대비", "근거", "메모", "출처", "참고", "물으면", "읽는 법", "note", "notes", "tip", "source", "key"}  # the person's own notes, never said aloud
SCENE_ROLES = (("deep", "deep"), ("terms", "terms"), ("english", "reference"), ("notes", "reference"), ("research", "reference"))  # a file's role by its name, as the panel's upload reads it
REFS = re.compile(r"\(\s*([A-Z]\d{1,3}b?(?:\s*,\s*[A-Z]\d{1,3}b?)*)\s*\)|(?:대본 근거|Script basis|Sources)\s*:\s*([A-Z]\d{1,3}b?(?:\s*,\s*[A-Z]\d{1,3}b?)*)")  # a scene's pointer to others by id, as the view strips them: "(P2)", "(A4, B1)", "대본 근거: P2"
GENERIC = {  # words a company's name shares with everyday text: alone they never stand for it ("Gamma Cloud" is "Gamma", never any cloud)
    "solutions", "solution", "labs", "lab", "cloud", "systems", "system", "technologies", "technology", "tech", "group", "corp",
    "corporation", "company", "holdings", "global", "international", "korea", "software", "networks", "network", "partners",
    "ventures", "studio", "studios", "services", "service", "consulting", "digital", "data", "security", "securities", "insurance",
    "bank", "card", "capital", "electronics", "semiconductor", "robotics", "mobility", "games", "entertainment", "media", "payments",
    "platform", "platforms", "health", "energy", "motors", "logistics", "commerce", "research", "analytics", "intelligence",
    "computing", "devices", "industries", "communications", "telecom", "financial", "finance", "investment", "next", "first",
    "open", "smart",
    "솔루션즈", "솔루션", "랩스", "클라우드", "시스템즈", "시스템", "테크놀로지", "테크", "그룹", "코리아", "주식회사", "소프트웨어",
    "네트웍스", "파트너스", "캐피탈", "인터내셔널", "글로벌", "컴퍼니", "증권", "보험", "카드", "은행", "에이아이", "페이"}


def plain_en(s):
    """An English line as the note under a Korean one: without breath, stress or key-phrase marks, and without Korean stage
    notes, which the spoken Korean line carries."""
    s = STAGE.sub(" ", s)  # "(웃으며)": said, not read
    s = s.replace("**", "").replace("==", "")  # stress and key-phrase marks
    s = re.sub(r"\s+//\s+|\s+/\s+", " ", s)  # breath marks
    return re.sub(r"\s{2,}", " ", s).strip()


def turn_round(lines):
    """Each English line with the Korean 해석 under it, the other way round; every other line as it is. A line whose 해석 holds
    no Korean (a scene spoken in Korean already) is not touched."""
    out, k = [], 0
    while k < len(lines):
        m = DLG.match(lines[k])  # a spoken line
        t = TR.match(lines[k + 1]) if m and k + 1 < len(lines) else None  # and the line under it
        if m and t and HANGUL.search(t.group(1)) and not HANGUL.search(STAGE.sub(" ", m.group(3))):  # English above (its stage notes aside), Korean under
            said = t.group(1).strip()  # the Korean, spoken
            notes = [n for n in STAGE.findall(m.group(3)) if n not in said]  # a stage note the Korean does not have yet goes with it
            out.append(f"{m.group(1)}**{m.group(2)}** {' '.join(notes + [said])}")
            under = "Translation" if m.group(2) in ("Interviewer", "Me") else "해석"  # the line under it labelled as the file labels its lines
            out.append(f"{m.group(1)}**{under}** {plain_en(m.group(3))}")  # the English, under it
            k += 2
            continue
        out.append(lines[k])
        k += 1
    return out


def name_pattern(names):
    """One pattern for the names a carried scene may not hold: each name as written, and each word of it that stands for the
    company alone, a Latin word of four letters or more or a Korean one of two syllables or more ("Gamma Cloud" also catches
    "Gamma", "감마 클라우드" catches "감마"), never a word the name shares with everyday text (GENERIC: a scene on cloud costs
    is the person's own), and never inside a longer word."""
    words = set()
    for n in names:
        n = (n or "").strip()
        if not n:
            continue
        words.add(n)
        words.update(w for w in re.findall(r"[A-Za-z][A-Za-z0-9]{3,}|[가-힣]{2,}", n) if w.lower() not in GENERIC)  # its own words
    if not words:
        return None
    alts = "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))  # the longest first
    return re.compile(rf"(?<![A-Za-z0-9가-힣])(?:{alts})(?![A-Za-z0-9])", re.I)


# ---------------------------------------------------------------- the earlier company's name as Korean writes it
# A kit names its company in Korean too ("델타는", "델타페이먼츠") where its record holds the Latin name alone. The Korean
# spelling is taken from the kit's own lines that hold both languages (a heading "ko / en", a spoken line beside its Korean):
# a Korean word there that sounds like the Latin name, consonant by consonant with the vowels between them, as Korean writes a
# foreign name. Consonants alone took "다르다" for "Delta"; the vowels, and the line both languages share, keep such words out.

KO_FIRST = "KKNTTLMPPSS SSSKTP "  # a syllable's 19 first consonants (ㄱ ㄲ ㄴ ㄷ ㄸ ㄹ ㅁ ㅂ ㅃ ㅅ ㅆ ㅇ ㅈ ㅉ ㅊ ㅋ ㅌ ㅍ ㅎ) by the sound a foreign name has there; a space: none
KO_LAST = " KKKNNNTLLLLLLLLMPPTTNTTKTP "  # its 28 last ones (none, ㄱ ... ㅎ): ㅅ ends "넷" as the t of "net", ㅇ is the n of "ng"
KO_VOWEL = ("A", "E", "yA", "yE", "R", "E", "yR", "yE", "O", "wA", "wE", "wE", "yO", "U", "wR", "wE", "wI", "yU", "", "I", "I")  # its 21 vowels by sound (R: ㅓ), with the glide before; ㅡ: none, Korean puts it between consonants a name has together
LATIN_VOWEL = {"a": "AERO", "e": "EIR", "i": "IAR", "o": "OARU", "u": "UR", "y": "IA"}  # the Korean vowels a Latin one is written with (cat, father, about, all; bed, me, her; ...)
LATIN_CONSONANT = {"b": "P", "p": "P", "f": "P", "v": "P", "d": "T", "t": "T", "k": "K", "q": "K", "s": "S", "z": "S", "j": "S",
                   "l": "L", "r": "L", "m": "M", "n": "N", "x": "KS"}  # by the Korean letter each is written with (f as ㅍ, z and j as ㅈ, r as ㄹ); h and w are not
DIGITS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")  # a digit in a name is said as its word
SAID = re.compile(r"^\s*(?:[-*]\s+)?\*\*(면접관|나|EN|해석|KO|국문|Interviewer|Me|Translation)\*\*\s*[:：]?\s*(.*)$")  # a line of a scene in one language: spoken (면접관, 나, EN) or its Korean (해석, KO, 국문), the labels in either language
KOREAN_FIELDS = ("해석", "KO", "국문", "Translation")  # the fields that hold the Korean of a spoken line


def sound(out, c):
    """A consonant onto a word's sounds: none for a space, and the same one twice once (the ㄹㄹ of "솔루션" is one l)."""
    if c != " " and not (out and out[-1] == c):
        out.append(c)


def ko_sounds(word):
    """A Korean word as the sounds a foreign name is written with: its consonants by kind ("K"), the vowels between them in
    groups (["E", "I"] for "에이"). None for a word that is not all Korean syllables."""
    out = []  # consonants and vowel groups, in order
    for ch in word:
        k = ord(ch) - 0xAC00  # the syllable's place in the Hangul block
        if not 0 <= k < 11172:  # not a Korean syllable
            return None
        sound(out, KO_FIRST[k // 588])  # its first consonant (588 = 21 vowels x 28 last consonants)
        vowel = KO_VOWEL[k % 588 // 28]  # its vowel
        if vowel and out and isinstance(out[-1], list):  # next to the vowel before it ("에이"): one group
            out[-1].append(vowel)
        elif vowel:  # after a consonant: a group of its own
            out.append([vowel])
        sound(out, KO_LAST[k % 28])  # its last consonant
    if len(out) > 1 and out[-1] == ["I"] and out[-2] == "S":  # the vowel Korean adds after a closing sh, ge or tch ("해시", "지"): not the name's
        out.pop()
    return out


def en_sounds(word):
    """A Latin word as the sounds Korean writes it with: its consonants by the Korean letter each takes (an r before no vowel and
    a silent final e unsaid), the vowel letters between them in groups, each with whether a w glides into it."""
    w = re.sub(r"[^a-z]", "", "".join(DIGITS[int(c)] if c.isdigit() else c for c in word.lower()))  # letters only, a digit as its word
    w = re.sub(r"ce$", "s", re.sub(r"ge$", "j", w))  # a soft c or g before a silent e
    w = re.sub(r"(?<=[^aeiouy])e$", "", w) if len(w) > 3 else w  # a silent final e
    out, i = [], 0  # consonants and vowel groups; the letter read
    while i < len(w):
        c, nx = w[i], w[i + 1:i + 2]  # this letter and the next ("" at the end)
        if c in "aeiouy":  # a vowel joins the group before it
            if out and isinstance(out[-1], list):
                out[-1][0] += c
            else:
                out.append([c, i > 0 and w[i - 1] == "w"])  # a group, and whether a w glides into it ("we": ㅞ)
            i += 1
            continue
        two = w[i:i + 2]  # two letters that are one sound
        if two in ("ph", "th", "sh", "ch", "ck"):
            sound(out, {"ph": "P", "th": "T", "sh": "S", "ch": "S", "ck": "K"}[two])
            i += 2
            continue
        if two == "ng":  # the n of "ng" ends its syllable as ㅇ; its g is said only before a vowel (빙고 for bingo, 롱 for long)
            sound(out, "N")
            if w[i + 2:i + 3] and w[i + 2] in "aeiouy":
                sound(out, "K")
            i += 2
            continue
        if c == "t" and nx == "i" and w[i + 2:i + 3] in ("a", "o", "u"):  # the sh of "-tion" (션)
            sound(out, "S")
        elif c in "cg":  # soft before e and i (and y for a c), hard before the rest
            sound(out, "S" if nx and nx in ("eiy" if c == "c" else "ei") else "K")
        elif c == "r" and not (nx and nx in "aeiouy"):  # an r before no vowel is not said in Korean (네이버)
            pass
        elif c in LATIN_CONSONANT:  # every other consonant by its letter
            for x in LATIN_CONSONANT[c]:
                sound(out, x)
        i += 1  # h and w: no consonant of their own
    return out


def glided(v, letters, glide):
    """Whether Latin vowel letters give a Korean vowel with a glide: a y glide from an i or y before the letter its vowel is
    written with ("io" of "-tion": 션), or a u said "you" (퓨); a w glide from a u or an o before it ("ui": 귄), or a w."""
    after = lambda marks: any(x in marks and any(v[1] in LATIN_VOWEL[z] for z in letters[k + 1:]) for k, x in enumerate(letters))  # noqa: E731
    if v[0] == "y":
        return (v[1] == "U" and "u" in letters) or after("iy") or (letters[0] in "iy" and v[1] in LATIN_VOWEL[letters[0]])
    return glide or after("uo")


def same_sound(lat, ko):
    """Whether a Korean word writes a Latin one: the same consonants in the same places, and every vowel of each Korean group
    one its Latin letters are written with, its glide too (glided: "별" is no "Pell", the e has no y for its ㅕ); the
    second half of a diphthong is free ("에이" for an a, "아이" for an i)."""
    if ko is None or len(lat) != len(ko):  # not a Korean word, or another shape
        return False
    for a, b in zip(lat, ko):
        if isinstance(a, str) or isinstance(b, str):  # a consonant: the same kind
            if a != b:
                return False
            continue
        letters, glide = a  # the Latin vowel letters, and whether a w glides into them
        for n, v in enumerate(b):
            if 0 < n == len(b) - 1 and v in ("I", "U"):  # a diphthong's second half
                continue
            if len(v) == 2 and not glided(v, letters, glide):  # a glide the letters do not give
                return False
            if not any(v[-1] in LATIN_VOWEL[x] for x in letters):  # a vowel none of the letters is written with
                return False
    return True


def both_languages(text):
    """The lines of a kit's file that hold both languages, as (Korean, Latin): a heading ("### A4. 왜 델타 / Why Delta"), and a
    spoken line with its Korean right before or after it."""
    lines = text.splitlines()
    for k, ln in enumerate(lines):
        if ln.startswith(("## ", "### ")):  # a heading names its question in both
            yield ln, ln
            continue
        a = SAID.match(ln)  # a line of a scene
        b = SAID.match(lines[k + 1]) if a and k + 1 < len(lines) else None  # and the one after it
        if a and b and (a.group(1) in KOREAN_FIELDS) != (b.group(1) in KOREAN_FIELDS):  # one spoken, one its Korean
            yield (a.group(2), b.group(2)) if a.group(1) in KOREAN_FIELDS else (b.group(2), a.group(2))


def korean_spellings(names, texts):
    """The Korean spellings of names written in Latin letters, as the texts write them beside the Latin (both_languages): for a
    word of a name that stands for the company (three consonants or more: fewer match too many words) and for each name of
    several words whole, the shortest start of a Korean word there that sounds like it; a name found whole also gives the start
    that sounds like its first word, short as it may be ("감마" of "감마클라우드"). A word that sounds like the name by chance
    stands on a line or two, the name's own spelling on most of them: only the spellings on at least half as many lines as the
    most found one are kept."""
    keys = []  # (the Latin as a line holds it, its sounds, the first word's sounds for a name of several words)
    for n in names:
        parts = re.findall(r"[A-Za-z][A-Za-z0-9]*", str(n or ""))  # its Latin words; a Korean name needs no spelling
        keys += [(re.escape(w), en_sounds(w), None) for w in parts if len(w) >= 4 and w.lower() not in GENERIC]
        if len(parts) > 1:  # the name whole, written with its spaces or without
            keys.append((r"\s*".join(map(re.escape, parts)), en_sounds("".join(parts)), en_sounds(parts[0])))
    keys = [(re.compile(rf"(?<![A-Za-z0-9]){rx}(?![A-Za-z0-9])", re.I), s, first) for rx, s, first in keys if sum(isinstance(x, str) for x in s) >= 3]
    lines = [Counter() for _ in keys]  # per name, the lines each spelling was found on
    for text in texts if keys else ():
        for ko, en in both_languages(text):
            here = [n for n, (rx, _, _) in enumerate(keys) if rx.search(en)]  # the names this line holds in Latin
            found = set()  # (name, spelling) on this line
            for run in re.findall(r"[가-힣]{2,}", ko) if here else ():
                stem = stem_ko(run)  # without its particle: the 를 of "패스를" was the l of a Latin name
                for n in here:
                    _, s, first = keys[n]
                    got = next((stem[:k] for k in range(2, len(stem) + 1) if same_sound(s, ko_sounds(stem[:k]))), None)  # the shortest start that writes it
                    piece = next((got[:k] for k in range(2, len(got)) if first and same_sound(first, ko_sounds(got[:k]))), None) if got else None
                    found.update((n, x) for x in (got, piece) if x)  # "감마" of "감마클라우드" too
            for n, x in found:
                lines[n][x] += 1
    return {x for c in lines for x, k in c.items() if 2 * k >= max(c.values())}


def names_lines(iv: Path) -> list:
    """The lines of a kit's names list (names.txt: "- 한국어 = English", one name a line)."""
    f = iv / "names.txt"
    return f.read_text(encoding="utf-8").splitlines() if f.is_file() else []


def company_names(src_iv: Path, names=()) -> list:
    """Every name the earlier application holds for its company: its kit's in both languages, its record's, the ones its own kit
    was carried with and the caller's; the Korean spellings its files write beside the Latin (korean_spellings); and both
    sides of each line of its names list that names one of them ("- 델타페이 = Delta Pay")."""
    kit = read_json(src_iv / "kit.json")
    company = kit.get("company")
    out = list(names) + ([company.get("ko", ""), company.get("en", "")] if isinstance(company, dict) else [str(company or "")])
    out += [read_json(src_iv.parent / "status.json").get("company", "")]  # the application's record
    out += [n for c in kit.get("carried") or [] if isinstance(c, dict) for n in c.get("names") or []]  # and what it was carried from
    out = list(dict.fromkeys(n.strip() for n in out if isinstance(n, str) and n.strip()))  # each once, in order
    texts = [(src_iv / s["file"]).read_text(encoding="utf-8") for s in kit_sources(src_iv) if not s["file"].startswith("@") and (src_iv / s["file"]).is_file()]
    out += sorted(korean_spellings(out, texts) - set(out))  # as its files write them in Korean
    pat = name_pattern(out)  # every spelling so far
    for ln in names_lines(src_iv) if pat else ():
        ko, eq, en = ln.strip().lstrip("-").partition("=")  # one pair
        if eq and pat.search(ln):  # a pair that names the company: both its sides are its names
            out += [x.strip() for x in (ko, en) if x.strip() and x.strip() not in out]
    return out


def kit_sources(iv: Path) -> list:
    """A kit's files with their roles and labels: as its kit.json names them, else every markdown file by its name's role."""
    kit = read_json(iv / "kit.json")
    if kit.get("sources") is not None:
        return [dict(s) for s in kit["sources"] if isinstance(s, dict) and s.get("file")]
    return [{"file": f.name, "role": next((r for start, r in SCENE_ROLES if f.stem.lower().startswith(start)), "scenes")} for f in intake.notes(iv)]


def read_json(path: Path, default=None):
    """A JSON file's data, or the default ({}) when it is missing or broken. One the system refuses to read stops the carry:
    read as empty, the kit's own settings were written over with the carried ones."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, NotADirectoryError, ValueError):
        return {} if default is None else default


def ids_of(iv: Path) -> set:
    """Every item id the kit in this folder reads now (headed scenes, numbered bullets, whole categories)."""
    out = set()
    for s in kit_sources(iv):
        f = iv / s["file"]
        if s["file"].startswith("@") or not f.is_file():
            continue
        text = f.read_text(encoding="utf-8")
        out.update(it["id"] for it in corpus.parse_text(text, f.stem, f.stem[:1].upper(), s.get("role", "scenes"), f.name))
    return out


def free_id(letter, num, suffix, taken):
    """The scene's own id when the target does not use it, else the same number in the next free hundred of its letter."""
    k = 0
    while True:
        cand = f"{letter}{int(num) + 100 * k}{suffix}"
        if cand not in taken:
            return cand
        k += 1


def headed(cat_letter, cat_title, body_lines, taken, deny=None, left=None):
    """A category written as bold-labelled bullets, as headed items with ids the target does not use. A bullet that names the
    earlier company stays behind (its label goes to left), as a scene that names it does, and so does a line before the first
    bullet that names it."""
    intro, chunks = [], []  # the text before the first bullet; each bullet with the lines that run on under it
    for ln in body_lines:
        if BULLET.match(ln):  # a bullet starts
            chunks.append([ln])
        elif chunks and (ln.startswith("  ") or not ln.strip()):  # the bullet's own continuation
            chunks[-1].append(ln)
        elif ln.strip() and not chunks:  # text before the first bullet stays with the category
            intro.append(ln)
    out = [ln for ln in intro if not (deny is not None and deny.search(ln))]  # unless it names the earlier company
    n = 0  # the bullets kept
    for chunk in chunks:
        m = BULLET.match(chunk[0])  # its label and text
        if deny is not None and deny.search("\n".join(chunk)):  # about the earlier company
            if left is not None:
                left.append(m.group(1).strip()[:60])
            continue
        n += 1
        new = free_id(cat_letter, n, "", taken)
        taken.add(new)
        out += [f"### {new}. {m.group(1)}", "", m.group(2)] + [x.strip() for x in chunk[1:]]  # the label as its title, the text as its body
    return out


def title_key(title):
    """A scene's title as two kits can share it: letters and digits only, lower case."""
    return re.sub(r"[\W_]+", "", str(title or "").lower())


def note_lines(block):
    """The indices of a scene's note lines (its fields of notes, with the lines that run on under them)."""
    out, note = set(), False
    for i, ln in enumerate(block[1:], 1):
        f = FIELD.match(ln)
        if f:  # a field starts: a note, or something said
            note = f.group(1).strip().lower() in NOTE_FIELDS
        if note:
            out.add(i)
    return out


def about(block, deny):
    """Whether a scene (its lines, the heading first) is about the earlier interview: its title or what is said names the
    company (a note that names it is the person's own, and goes alone), or a note cites that company's research (the answer
    was built on it)."""
    notes = note_lines(block)  # the person's notes under it
    said = "\n".join(b for i, b in enumerate(block) if i not in notes)  # its title and what is said
    return bool((deny is not None and deny.search(said)) or CITES.search("\n".join(block)))


def scenes_left(texts, deny):
    """For each file's text, the ids of its scenes that stay behind: the ones about the earlier interview (in a section whose
    heading names the company, or about() it), and every scene of the kit that points by id at a scene of such a section
    ("… and your experience (P2)", "대본 근거: P3"): built on the company's own section, it is about that company, as a
    scene citing its research is. Only pointers into such a section, one step: a deep dive's "대본 근거: U3, A2" lists the
    scripts beside it, and followed to every scene that named the company in passing and on, the pointers took 320 of a
    kit's 573 scenes."""
    found, points, inside = [], [], set()  # per file, its scenes about the company; every scene's (file, id, the ids it points at); the ids in a section about it
    for n, text in enumerate(texts):
        mine, section, lines, k = set(), False, text.splitlines(), 0  # this file's; whether the section being read names the company
        while k < len(lines):
            c = CAT.match(lines[k])  # a section starts
            if c:
                section = bool(deny is not None and deny.search(c.group(2)))
            m = HEAD.match(lines[k])  # a scene starts
            if not m:
                k += 1
                continue
            j = k + 1  # up to the next scene or section
            while j < len(lines) and not lines[j].startswith(("### ", "## ")):
                j += 1
            sid = m.group(1) + m.group(2) + m.group(3)  # its id as written
            if section or about(lines[k:j], deny):
                mine.add(sid)
            if section:
                inside.add(sid)
            points.append((n, sid, {x for g in REFS.findall("\n".join(lines[k:j])) for x in re.split(r"\s*,\s*", "".join(g)) if x}))  # the ids it points at
            k = j
        found.append(mine)
    for n, sid, refs in points:  # a pointer names an id, not its file
        if refs & inside:  # built on the company's own section
            found[n].add(sid)
    return found


def carry_file(text, deny, taken, korean, moved, have=None, before=None, gone=(), ids=None):
    """One file carried: scenes about the earlier company left out (about(), or in gone: ids scenes_left found, the scenes
    built on its own section), and the lines outside scenes that name it (the file's title, its opening notes, a section's
    lines before its first scene); scenes the target already holds under the same title skipped, ids the target uses moved,
    bullet categories headed, and, for a Korean interview, English scenes turned round. have: the target's titles (title_key),
    grown as scenes come in. before: the titles the target held before the carry and not yet counted, the only ones said to
    be there already, each once (a title the carried kit holds twice comes once, and is no scene the target had); it
    shrinks as they are counted. ids: a set the carried scenes' ids in the target are added to. Returns (text, scenes kept,
    titles left out, scenes the target had)."""
    lines = text.splitlines()
    out, kept, left, same = [], 0, [], 0
    have = have if have is not None else set()
    before = set(have) if before is None else before  # called alone: what the target holds as it starts
    names = lambda s: deny is not None and bool(deny.search(s))  # noqa: E731  a line that names the earlier company
    k = 0
    while k < len(lines):
        ln = lines[k]
        c = CAT.match(ln)
        if c and names(c.group(2)):  # a section about the earlier company ("C. 감마시스 이해와 지원 동기"): left behind whole
            j = k + 1
            while j < len(lines) and not lines[j].startswith("## "):
                h = HEAD.match(lines[j])
                if h:
                    left.append(h.group(4).strip()[:60])
                j += 1
            k = j
            continue
        if c:  # a category: its bullets may need ids of their own
            j = k + 1
            while j < len(lines) and not lines[j].startswith("## ") and not lines[j].startswith("### "):
                j += 1
            body = lines[k + 1:j]
            groups = [b for b in body if BULLET.match(b)]
            if len(groups) >= 3 and (j >= len(lines) or not lines[j].startswith("### ")):  # a list the reader would number from the letter
                out.append(ln)
                out.extend(headed(c.group(1), c.group(2), body, taken, deny, left))
            elif (j >= len(lines) or not lines[j].startswith("### ")) and names("\n".join(body)):  # a section that is one scene of its own, about the earlier company
                left.append(c.group(2).strip()[:60])
            else:  # its heading, and its lines before its first scene unless they name the earlier company
                out.extend([ln] + [b for b in body if not names(b)])
            k = j
            continue
        m = HEAD.match(ln)
        if m:  # a scene: up to the next scene or category
            j = k + 1
            while j < len(lines) and not lines[j].startswith("### ") and not lines[j].startswith("## "):
                j += 1
            block = lines[k:j]
            notes = note_lines(block)  # the person's notes under it
            if m.group(1) + m.group(2) + m.group(3) in gone or about(block, deny):  # about the earlier interview, or built on its company's section
                left.append(m.group(4).strip()[:60])
                k = j
                continue
            block = [b for i, b in enumerate(block) if not (i in notes and names(b))]   # a note that only names that company goes, the answer stays
            key = title_key(m.group(4))
            if key and key in have:  # the target holds this scene already (its own, or carried a moment ago from another file of this kit)
                same += key in before  # said as "here already" only when the target had it before the carry,
                before.discard(key)  # and once: the same title again is a double of the carried kit's own
                k = j
                continue
            have.add(key)
            old = f"{m.group(1)}{m.group(2)}{m.group(3)}"
            new = free_id(m.group(1), m.group(2), m.group(3), taken)
            taken.add(new)
            if new != old:
                moved[old] = new
                block[0] = f"### {new}.{m.group(4)}"
            if ids is not None:  # its id in the target: its phrasings come under it
                ids.add(new)
            out.extend(turn_round(block) if korean else block)
            kept += 1
            k = j
            continue
        if not names(ln):  # the file's title and opening notes, unless they name the earlier company ("# 감마시스 면접 문답")
            out.append(ln)
        k += 1
    return "\n".join(out).rstrip("\n") + "\n", kept, left, same


def carry(src_iv: Path, dst_iv: Path, korean: bool = False, names=(), job_from: str = "") -> dict:
    """Carry the kit in src_iv (an application's interview folder) into dst_iv. names: more names a carried scene may not hold.
    Returns {"files": [{file, role, label, scenes, left_out}], "moved": {old id: new id}, "alts": n, "left": [titles]}."""
    src_iv, dst_iv = Path(src_iv), Path(dst_iv)
    dst_iv.mkdir(parents=True, exist_ok=True)
    src_kit, dst_kit = read_json(src_iv / "kit.json"), read_json(dst_iv / "kit.json")
    deny_names = company_names(src_iv, names)  # every spelling of the earlier company: its record's, its kit's, the Korean its files write
    deny = name_pattern(deny_names)
    source = job_from or src_iv.parent.name
    if any(c.get("from") == source for c in dst_kit.get("carried") or []):  # carried from there already: a second run would only double it
        raise ValueError("already_carried")
    taken = ids_of(dst_iv)  # the target's own ids are never taken
    own_letters = {m.group(1) for f in intake.notes(dst_iv) for m in re.finditer(r"^## ([A-Z])\.", f.read_text(encoding="utf-8"), re.M)}   # the sections the target names itself
    have = {title_key(x) for f in intake.notes(dst_iv) for x in re.findall(r"^### [A-Z]\d+b?\.(.*)$", f.read_text(encoding="utf-8"), re.M)}   # the target's scene titles: one it holds is never carried again
    before = set(have)  # the titles it held before this carry: the report's "here already" counts each of these once
    if dst_kit.get("sources") is None:  # a kit that reads every file as scenes: its files named once, with their roles
        dst_kit["sources"] = [{"file": f.name, "role": next((r for s, r in SCENE_ROLES if f.stem.lower().startswith(s)), "scenes")}
                              for f in intake.notes(dst_iv)] + [{"file": "@stories", "role": "reference"}]
    report = {"files": [], "moved": {}, "alts": 0, "left": [], "same": 0, "kept_aside": []}
    files = []  # the files to carry: their kit.json entry, their path, their text
    for s in kit_sources(src_iv):
        if s["file"].startswith("@"):  # the workspace's stories: every kit reads them already
            continue
        f = src_iv / s["file"]
        if not f.is_file():
            continue
        if re.match(r"(?:research|company)", f.stem, re.I) or source.lower() in f.stem.lower():  # that company's research, or a file named after it: about that interview whole
            report["kept_aside"].append(f.name)
            continue
        files.append((s, f, f.read_text(encoding="utf-8")))
    gone = scenes_left([t for _, _, t in files], deny)  # per file, the scenes about the earlier interview and those that point at one
    carried = set()  # the carried scenes' ids in the target
    for (s, f, source_text), out_of in zip(files, gone):
        text, kept, left, same = carry_file(source_text, deny, taken, korean, report["moved"], have, before, out_of, carried)
        report["left"].extend(left)
        report["same"] += same
        if not kept and not left:  # a file with no scene of its own (a note page): carried as it is
            kept = len(corpus.parse_text(text, f.stem, f.stem[:1].upper(), s.get("role", "scenes"), f.name))
        if not kept:
            continue
        name = f.name if not (dst_iv / f.name).exists() else f"{f.stem}-carried.md"  # never over the target's own file
        n = 2
        while (dst_iv / name).exists():
            name, n = f"{f.stem}-carried-{n}.md", n + 1
        write_whole(dst_iv / name, text)  # whole, or not there at all
        entry = {"file": name, "role": s.get("role", "scenes")}
        if s.get("label") and not (deny is not None and deny.search(s["label"])):  # its label, unless it names the earlier company ("감마시스 문답")
            entry["label"] = s["label"]
        dst_kit["sources"].append(entry)  # after the target's own files: its own ids come first
        report["files"].append({**entry, "scenes": kept, "left_out": len(left)})
    alts_src, alts_dst = read_json(src_iv / "alts.json"), read_json(dst_iv / "alts.json")
    for key, vals in (alts_src.items() if isinstance(alts_src, dict) else []):
        key = report["moved"].get(key, key)  # the scene's id in the target
        said = [v for v in vals if isinstance(v, str) and not (deny is not None and deny.search(v))] if isinstance(vals, list) else []  # never a phrasing that names the earlier company
        if key in carried and key not in alts_dst and said:  # a carried scene's, never the target's own nor one left behind under an id the target has
            alts_dst[key] = said
            report["alts"] += 1
    if report["alts"]:
        write_whole(dst_iv / "alts.json", json.dumps(alts_dst, ensure_ascii=False, indent=1) + "\n")
    names_dst = names_lines(dst_iv)
    more = [ln for ln in names_lines(src_iv) if ln.strip() and ln not in names_dst and not (deny is not None and deny.search(ln))]  # never a line that names the earlier company
    if more:  # the Korean and English names of the person's own companies, for the search
        write_whole(dst_iv / "names.txt", "\n".join(names_dst + more) + "\n")
    src_sections = src_kit.get("sections") if isinstance(src_kit.get("sections"), dict) else {}
    letters = {m.group(1) for f in report["files"] for m in re.finditer(r"^## ([A-Z])\.", (dst_iv / f["file"]).read_text(encoding="utf-8"), re.M)} if src_sections else set()
    more_sections = {k: v for k, v in src_sections.items() if k in letters and k not in (dst_kit.get("sections") or {}) and k not in own_letters
                     and not (deny is not None and deny.search(str(v)))}   # never over a section the target names itself, never a tab that names the earlier company
    if more_sections:  # a carried section's tab name, unless the target names that letter itself
        dst_kit["sections"] = {**(dst_kit.get("sections") or {}), **more_sections}
    dst_kit.setdefault("carried", []).append({"from": source, "names": [n for n in deny_names if n],
                                              "korean": bool(korean), "at": datetime.date.today().isoformat()})
    write_whole(dst_iv / "kit.json", json.dumps(dst_kit, ensure_ascii=False, indent=1) + "\n")
    return report
