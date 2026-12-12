# -*- coding: utf-8 -*-
"""What comes in, made one kind at the door: words, file names, folders and pictures as each system hands them over.

Words. A Korean syllable has two spellings: one character (composed, NFC) or its letters one after the other (decomposed,
NFD). macOS names files with the second one, and some PDFs and copied text carry it too. Both look the same on a screen,
but no pattern here finds [가-힣] in the second: a posting kept that way had no closing day, its application was named
"job", a Korean profile counted as an English one, and a quote was not found in its own file. So every door composes what
it keeps (the gateway for a request and an upload's name, the readers for the text inside a file), and everything behind
the doors has one spelling. A path that is opened is never composed: it stays as the disk gave it.

Folders. A Mac shows some folders as one document (a Pages file, a photo library). What is inside is the document's own
parts, never the person's files.

Pictures. An iPhone takes its pictures as HEIC, which no browser but Safari shows and no reader here opens. macOS turns one
into a JPEG itself (sips). A phone also stores a portrait picture on its side with a note saying how to turn it, which a
browser follows and Word, LibreOffice and the OCR engines do not.

    nfc(text), nfc_all(value)          a text, or every text in a JSON value, composed
    on_disk(path)                      the file a composed name means, when the disk holds it in the other spelling
    zip_name(info)                     a zip member's name as its maker wrote it, composed
    packaged(name), litter(name)       a folder that is one document; a file macOS writes for itself
    notes(folder)                      its markdown files, without macOS's own
    picture(name, data)                an iPhone's picture as a JPEG; any other file as it came
    upright(data)                      a picture turned as its camera's note says
"""
import io  # a picture's bytes
import os  # the folder a file is in
import pathlib  # paths
import shutil  # is sips here
import subprocess  # sips
import sys  # the system
import tempfile  # the picture, for a moment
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


def notes(folder: pathlib.Path) -> list[pathlib.Path]:
    """A folder's markdown files in name order, without the ._name.md a Mac keeps beside each on a USB disk or a network share:
    it ends in .md too and holds no text, and reading one stopped a whole interview kit."""
    return sorted(f for f in folder.glob("*.md") if not litter(f.name))


# ---------------------------------------------------------------- pictures

HEIC = (".heic", ".heif")  # the names an iPhone's pictures have
HEIC_BRANDS = {b"heic", b"heix", b"heim", b"heis", b"hevc", b"hevx", b"mif1", b"msf1"}  # what such a file says it is, in its first bytes
SIPS_S = 60  # seconds macOS may take to turn one picture into a JPEG


def is_heic(data: bytes) -> bool:
    """Do the bytes start as an iPhone's picture does, whatever the file is named?"""
    return data[4:8] == b"ftyp" and data[8:12] in HEIC_BRANDS


def heic_here() -> bool:
    """Can this computer turn a HEIC picture into a JPEG? Every Mac can (sips, /usr/bin); Windows, Linux and a container cannot."""
    return sys.platform == "darwin" and shutil.which("sips") is not None


def heic_to_jpeg(data: bytes) -> bytes:
    """The picture as a JPEG, upright, made by macOS's own converter. ValueError "heic" where the system has none (the panel
    says to save it as JPEG), "heic_unreadable" when the converter could not read the file."""
    if not heic_here():  # Windows, Linux, a container
        raise ValueError("heic")
    with tempfile.TemporaryDirectory(prefix="offerowl-heic-") as tmp:  # the person's picture leaves with the folder
        src, out = pathlib.Path(tmp) / "in.heic", pathlib.Path(tmp) / "out.jpg"  # plain names: the person's never reaches a command line
        src.write_bytes(data)
        try:
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "90", str(src), "--out", str(out)],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=SIPS_S, check=False)  # it may end with 0 and no file: the file is what counts
        except (OSError, subprocess.TimeoutExpired) as exc:  # it did not start, or hung
            raise ValueError("heic_unreadable") from exc
        made = out.read_bytes() if out.is_file() else b""
    if not made.startswith(b"\xff\xd8\xff"):  # nothing, or no JPEG
        raise ValueError("heic_unreadable")
    return upright(made) or made  # sips keeps a portrait picture on its side, with the note


def picture(name: str, data: bytes) -> tuple[str, bytes]:
    """(name, bytes) of a file handed in: a HEIC picture as the JPEG every reader, browser and document takes, its name ending
    in .jpg; any other file as it came. ValueError as heic_to_jpeg."""
    ext = pathlib.PurePath(name).suffix  # as the file is named
    stem = name[:len(name) - len(ext)] if ext else name  # its name without it
    if is_heic(data):  # by its bytes: a HEIC renamed .jpg is one too
        return stem + ".jpg", heic_to_jpeg(data)
    if ext.lower() in HEIC and data.startswith(b"\xff\xd8\xff"):  # a JPEG some program named .heic
        return stem + ".jpg", data
    return name, data


def turned(data: bytes) -> int:
    """How a JPEG's or a PNG's pixels are stored: 1 upright, 2 to 8 the EXIF orientations; 1 too when Pillow is not here."""
    try:
        from PIL import Image  # optional, as for the photo's small copy
        with Image.open(io.BytesIO(data), formats=("JPEG", "PNG")) as im:  # the header only
            value = im.getexif().get(0x0112, 1)  # the Orientation tag
    except Exception:  # noqa: BLE001  no Pillow, or a picture it cannot open: taken as it is
        return 1
    return value if isinstance(value, int) and 2 <= value <= 8 else 1


def upright(data: bytes) -> bytes | None:
    """The picture with its pixels turned as the camera's note says, and without the note; None when it is upright already
    or cannot be turned here."""
    value = turned(data)
    if value == 1:  # nothing to turn
        return None
    try:
        from PIL import Image  # turned() opened the picture with it
        how = {2: Image.FLIP_LEFT_RIGHT, 3: Image.ROTATE_180, 4: Image.FLIP_TOP_BOTTOM, 5: Image.TRANSPOSE,
               6: Image.ROTATE_270, 7: Image.TRANSVERSE, 8: Image.ROTATE_90}[value]  # the EXIF standard's eight, as Pillow names the turns
        im = Image.open(io.BytesIO(data), formats=("JPEG", "PNG"))
        kind, profile = im.format, im.info.get("icc_profile")  # read before the turn, which keeps neither
        out = io.BytesIO()
        keep = {"icc_profile": profile} if profile else {}  # an iPhone's colours are Display P3: without this they print dull
        if kind == "JPEG":
            im.transpose(how).save(out, "JPEG", quality=95, subsampling=0, **keep)  # the one re-encoding, close to loss-free
        else:
            im.transpose(how).save(out, "PNG", **keep)
        return out.getvalue()
    except Exception:  # noqa: BLE001  a picture Pillow opens but cannot decode: the file as it is
        return None
