# -*- coding: utf-8 -*-
"""What comes in, made one kind at the door: words, file names and folders as each system hands them over.

Words. A Korean syllable has two spellings: one character (composed, NFC) or its letters one after the other (decomposed,
NFD). macOS names files with the second one, and some PDFs and copied text carry it too. Both look the same on a screen,
but no pattern here finds [가-힣] in the second: a posting kept that way had no closing day, its application was named
"job", a Korean profile counted as an English one, and a quote was not found in its own file. So every door composes what
it keeps (the gateway for a request and an upload's name, the readers for the text inside a file), and everything behind
the doors has one spelling. A path that is opened is never composed: it stays as the disk gave it.

Folders. A Mac shows some folders as one document (a Pages file, a photo library). What is inside is the document's own
parts, never the person's files.

    nfc(text), nfc_all(value)          a text, or every text in a JSON value, composed
    on_disk(path)                      the file a composed name means, when the disk holds it in the other spelling
    zip_name(info)                     a zip member's name as its maker wrote it, composed
    packaged(name), litter(name)       a folder that is one document; a file macOS writes for itself
"""
import os  # the folder a file is in
import pathlib  # paths
import unicodedata  # the two spellings

# ---------------------------------------------------------------- words


def nfc(text: str) -> str:
    """The text with every syllable as one character. A text that is so already comes back as it is."""
    return text if unicodedata.is_normalized("NFC", text) else unicodedata.normalize("NFC", text)  # the check is quick, and most text passes it


def nfc_all(value):
    """A JSON value with every text in it composed, the names of its fields too. Numbers, true, false and null stay."""
    if isinstance(value, str):  # a text
        return nfc(value)
    if isinstance(value, list):  # each item
        return [nfc_all(v) for v in value]
    if isinstance(value, dict):  # each field
        return {nfc(k) if isinstance(k, str) else k: nfc_all(v) for k, v in value.items()}
    return value


def on_disk(path: pathlib.Path) -> pathlib.Path:
    """The file this path means. macOS finds a file by either spelling of its name; Linux and Windows only by the one it was
    made with, so a workspace copied over from a Mac may hold a file its record names in the other. The path itself when it
    is there, or when nothing of that name is."""
    path = pathlib.Path(path)
    if path.exists() or not path.parent.is_dir():  # there, or nowhere to look
        return path
    want = nfc(path.name)  # the name in one spelling
    try:
        return next((path.parent / n for n in os.listdir(path.parent) if n != path.name and nfc(n) == want), path)  # the same name, spelled the other way
    except OSError:  # a folder that cannot be listed
        return path


def zip_name(info) -> str:
    """A zip member's name (a zipfile.ZipInfo) as its maker wrote it, composed. A zip says with a flag that its names are
    UTF-8; the one the Finder's Compress makes does not say so though they are, and an old Windows zip holds them in the
    Korean encoding. Python reads both as cp437, which made 이력서.docx a row of box-drawing characters."""
    name = info.filename  # as Python read it
    if not info.flag_bits & 0x800 and not name.isascii():  # no flag, and more than plain letters
        try:
            raw = name.encode("cp437")  # the bytes in the zip
        except UnicodeEncodeError:  # not read as cp437 after all
            return nfc(name)
        for enc in ("utf-8", "cp949"):  # a Mac's, then a Korean Windows's
            try:
                return nfc(raw.decode(enc))  # strict: the wrong one fails here
            except UnicodeDecodeError:
                continue
    return nfc(name)


# ---------------------------------------------------------------- folders

# Folders a Mac shows as one document or one program (the Finder's "Show Package Contents"). A Pages document holds a
# preview.jpg and an Index.zip, and a photo library thousands of pictures: none of them is a file the person put there.
PACKAGES = {".pages", ".numbers", ".key", ".rtfd", ".app", ".bundle", ".framework", ".photoslibrary", ".photolibrary", ".musiclibrary",
            ".tvlibrary", ".imovielibrary", ".fcpbundle", ".band", ".logicx", ".xcodeproj", ".xcworkspace", ".playground", ".sparsebundle", ".download"}


def packaged(name: str) -> bool:
    """Is a folder of this name one document to a Mac?"""
    return pathlib.PurePath(name).suffix.lower() in PACKAGES


def litter(name: str) -> bool:
    """Is a file or folder of this name one macOS writes for itself: a folder's view (.DS_Store), a file's extra data on a
    disk of another system (._name), the same inside a zip (__MACOSX)?"""
    return name in (".DS_Store", "__MACOSX") or name.startswith("._")
