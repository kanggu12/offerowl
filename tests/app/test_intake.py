#!/usr/bin/env python3
"""What a Mac hands over, at every door it comes in by (src/intake.py): names and words with each Korean syllable as its
letters. Every person, company and file here is made up, no model is called, and macOS's own programs are stood in for.

    python3 -m unittest tests/app/test_intake.py -v
"""
import io  # zips and pictures made in memory
import json  # a profile file, the requests
import os  # names with no Unicode of this system's own
import pathlib  # paths
import shutil  # is node here?
import subprocess  # the recognition script, run by node with the Mac's parts stood in for
import sys  # the import path, the system the code thinks it is on
import tempfile  # a folder per check
import types  # the system as one module sees it
import unicodedata  # the spelling macOS uses
import unittest  # the runner
import urllib.error  # a refused upload
import urllib.parse  # an upload's name
import urllib.request  # uploads
import zipfile  # a folder the Finder compressed
from unittest import mock  # the system and its programs stood in for

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
sys.path.insert(0, str(ROOT))  # apps/ is found from here
sys.path.insert(0, str(ROOT / "src"))  # the engine's flat modules
sys.path.insert(0, str(ROOT / "tests" / "app"))  # the panel's test case
import ingest  # noqa: E402  the readers
import intake  # noqa: E402  the module under test
import pdftools  # noqa: E402  a PDF's words
import resume  # noqa: E402  an output's name
from apps.api.core.workspace import Workspace  # noqa: E402  the files
from apps.api.services.agent import autopilot  # noqa: E402  a run's folder walk
from apps.api.services.library import backup  # noqa: E402  the workspace as one file
from test_panel import PanelCase, q  # noqa: E402  one server and workspace per class

try:  # the pictures' turns, when it is installed
    from PIL import Image
except ImportError:  # no Pillow here
    Image = None

try:  # the browser driver, when it is installed
    from playwright.sync_api import sync_playwright
except ImportError:  # no Playwright here
    sync_playwright = None


def mac(text: str) -> str:
    """The text as macOS names a file: every syllable as its letters."""
    return unicodedata.normalize("NFD", text)


def composed(text: str) -> bool:
    """Is every syllable one character?"""
    return unicodedata.is_normalized("NFC", text)


def docx(text: str) -> bytes:
    """A Word file of these lines, as small as the reader takes."""
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("word/document.xml", "<w:document><w:body>" + "".join(f"<w:p><w:r><w:t>{x}</w:t></w:r></w:p>" for x in text.splitlines()) + "</w:body></w:document>")
    return b.getvalue()


class FinderInfo(zipfile.ZipInfo):
    """A member as the Finder's Compress writes it: its name in UTF-8, and no flag that says so."""

    def _encodeFilenameFlags(self):  # the two things zipfile writes of a name
        return self.filename.encode("utf-8"), self.flag_bits & ~0x800


def finder_zip(members: list) -> bytes:
    """The zip the Finder makes of these (name, bytes), each name decomposed, with a Mac's own files beside them."""
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for name, data in members:
            z.writestr(FinderInfo(mac(name)), data)
            folder, _, last = name.rpartition("/")
            z.writestr(FinderInfo(mac("__MACOSX/" + (folder + "/" if folder else "") + "._" + last)), b"\0\5\x16\7")  # the file's extra data
        z.writestr(FinderInfo(members[0][0].split("/")[0] + "/.DS_Store"), b"\0\0\0\1Bud1")  # the folder's view
    return b.getvalue()


CV = "한지우\njiwoo@example.com\n경력\n누리식품 마케팅 인턴 2025.07 ~ 2025.08\n브랜드 인스타그램 게시물 기획과 운영을 맡음\n"  # a made-up person's old resume
POSTING = "감마클라우드\n마케팅 담당\n\n주요업무\n- 브랜드 캠페인 기획\n\n자격요건\n- 경력 2년 이상\n\n접수기간: 2027.01.20 까지\n"  # a made-up posting


class Words(unittest.TestCase):
    """The two spellings, away from the panel."""

    def test_a_json_value_is_composed_whole(self):
        got = intake.nfc_all({mac("이름"): [mac("한지우"), 3, None, {"org": mac("누리식품")}]})
        self.assertEqual({"이름": ["한지우", 3, None, {"org": "누리식품"}]}, got)

    def test_a_files_words_are_read_in_one_spelling(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in (("cv.txt", mac(CV).encode()), ("cv.docx", docx(mac(CV)))):  # plain text, Word
                f = pathlib.Path(tmp) / name
                f.write_bytes(data)
                text = ingest.to_text(f)
                self.assertTrue(composed(text), name)
                self.assertIsNone(ingest.grounded({"kind": "internship", "org": "누리식품", "title": "마케팅 인턴", "quote": "누리식품 마케팅 인턴"}, text), name)  # its own words are found in it

    def test_a_pdfs_and_a_scans_words_too(self):
        out = mock.Mock(stdout=mac("누리식품 마케팅 인턴") + "\f", returncode=0)
        with mock.patch.object(pdftools, "have_poppler", return_value=True), mock.patch.object(pdftools.subprocess, "run", return_value=out):
            self.assertEqual("누리식품 마케팅 인턴\f", pdftools.text("cv.pdf"))
        with mock.patch.object(ingest, "_ocr", return_value=mac("면접 안내")):
            self.assertEqual("면접 안내", ingest.ocr(pathlib.Path("a.png")))

    def test_an_outputs_name_is_one_people_on_windows_can_read(self):
        self.assertEqual("이력서_한지우", resume.out_name(mac("/tmp/이력서 한지우.json"), {}))

    def test_a_zips_names_as_their_maker_wrote_them(self):
        with zipfile.ZipFile(io.BytesIO(finder_zip([("서류/이력서.txt", b"a")]))) as z:
            self.assertIn("서류/이력서.txt", [intake.zip_name(i) for i in z.infolist()])  # UTF-8 with no flag
        old = zipfile.ZipInfo("서류/이력서.txt".encode("cp949").decode("cp437"))  # an old Windows zip's Korean encoding, as Python reads it
        self.assertEqual("서류/이력서.txt", intake.zip_name(old))
        flagged = zipfile.ZipInfo("résumé.txt")
        flagged.flag_bits = 0x800  # a zip that says its names are UTF-8
        self.assertEqual("résumé.txt", intake.zip_name(flagged))

    def test_a_zip_the_finder_made_gives_files_with_their_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(pathlib.Path(tmp) / "workspace")
            got = ws.add_materials(mac("서류.zip"), finder_zip([("서류/이력서.txt", CV.encode()), ("서류/경력기술서.md", b"# a")]))
            self.assertEqual(["서류 - 이력서.txt", "서류 - 경력기술서.md"], [m["name"] for m in got])  # and no __MACOSX, no .DS_Store
            self.assertTrue(all(ws.material_path(m).is_file() for m in got))

    def test_a_workspace_brought_over_from_a_mac_finds_its_files(self):
        """A disk that keeps names decomposed (HFS+) gives its workspace's files such names in a backup, and the records say the
        other spelling: Linux and Windows found none of them."""
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(pathlib.Path(tmp) / "workspace")
            rec = ws.add_material("이력서.txt", CV.encode())
            here = ws.path("sources", rec["file"])
            os.rename(here, here.with_name(mac(here.name)))  # as that disk names it
            self.assertEqual(CV, ws.material_path(rec).read_text(encoding="utf-8"))
            self.assertEqual("gone.txt", intake.on_disk(pathlib.Path(tmp) / "gone.txt").name)  # none of that name: the path itself


class Folders(unittest.TestCase):
    """A folder as a Mac holds it, under the paths a run and `offerowl ingest` are given."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.top = pathlib.Path(tmp.name) / mac("내 서류")
        pages, rich, photos = self.top / mac("자기소개.pages"), self.top / mac("메모.rtfd"), self.top / "Photos Library.photoslibrary" / "originals"  # folders a Mac shows as one document each
        for d in (pages / "QuickLook", rich, photos):
            d.mkdir(parents=True)
        for f, data in ((self.top / mac("이력서.txt"), mac(CV).encode()), (self.top / ".DS_Store", b"Bud1"), (self.top / mac("._이력서.txt"), b"\0\5\x16\7"),
                        (pages / "preview.jpg", b"\xff\xd8\xff0"), (pages / "Index.zip", b"PK"), (pages / "QuickLook" / "Preview.pdf", b"%PDF-1"),
                        (rich / "pic.png", b"\x89PNG0"), (photos / "a.jpg", b"\xff\xd8\xff0")):
            f.write_bytes(data)

    def names(self, files) -> list:
        """These files by their place in the folder, in one spelling."""
        return [intake.nfc(f.relative_to(self.top).as_posix()) for f in files]

    def test_only_the_persons_own_files_are_read(self):
        files, skipped = autopilot.collect([str(self.top)])
        self.assertEqual((["이력서.txt"], []), (self.names(files), skipped))
        self.assertEqual(mac("이력서.txt"), files[0].name)  # the path as the disk gave it
        self.assertEqual(["이력서.txt"], self.names(ingest.files_in([str(self.top)])))  # offerowl ingest walks as a run does

    def test_such_a_document_named_itself_is_one_file_nobody_can_read(self):
        pages = self.top / mac("자기소개.pages")
        files, skipped = autopilot.collect([str(pages)])
        self.assertEqual(([], "no_files_at_paths"), (files, autopilot.nothing_there(skipped)))  # as when it is dropped: not its preview picture read as the person's words
        self.assertEqual([pages], ingest.files_in([str(pages)]))  # the command says it has no text
        self.assertEqual("", ingest.to_text(pages))

    def test_a_zip_with_a_document_that_is_a_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(pathlib.Path(tmp) / "workspace")
            got = ws.add_materials("a.zip", finder_zip([("서류/이력서.txt", CV.encode()), ("서류/자기소개.pages/preview.jpg", b"\xff\xd8\xff0")]))
            self.assertEqual(["a - 이력서.txt"], [m["name"] for m in got])

    def test_a_locked_word_file_in_a_zip_costs_no_other(self):
        locked = ("서류/잠긴 이력서.docx", b"\xd0\xcf\x11\xe0 an encrypted Word file")  # not the zip its name says
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(pathlib.Path(tmp) / "workspace")
            got = ws.add_materials("a.zip", finder_zip([("서류/가.txt", CV.encode()), locked, ("서류/나.txt", CV.encode())]))
            self.assertEqual(["a - 가.txt", "a - 나.txt"], [m["name"] for m in got])  # the zip was refused with its first file kept and the rest lost
            with self.assertRaisesRegex(ValueError, "not_that_kind"):  # nothing else in it: why is said
                ws.add_materials("b.zip", finder_zip([locked]))

    def test_a_path_as_a_mac_copies_it(self):
        want = [self.top / mac("이력서.txt")]
        self.assertEqual(want, autopilot.collect([self.top.as_uri()])[0])  # file:///.../%E1%84%82...
        if os.sep == "/":  # a terminal's way to write a space
            self.assertEqual(want, autopilot.collect([str(self.top).replace(" ", "\\ ")])[0])

    def test_a_folder_the_system_keeps_shut_is_said(self):
        """macOS asks once before a program opens Documents, Desktop or Downloads; after a No the folder lists nothing."""
        def shut(top, onerror=None):  # what os.walk does then
            onerror(PermissionError(1, "Operation not permitted", str(top)))
            return iter(())
        with mock.patch.object(autopilot.os, "walk", side_effect=shut):
            files, skipped = autopilot.collect([str(self.top)])
        self.assertEqual(([], [{"path": str(self.top), "why": "no_access"}]), (files, skipped))
        self.assertEqual("paths_no_access", autopilot.nothing_there(skipped))
        with mock.patch.object(pathlib.Path, "open", side_effect=PermissionError(1, "Operation not permitted")):  # its names are shown, its files stay shut
            self.assertEqual("no_access", autopilot.collect([str(self.top / mac("이력서.txt"))])[1][0]["why"])

    def test_a_file_that_is_in_icloud_alone_is_said(self):
        (self.top / mac("이력서.txt")).unlink()
        (self.top / mac(".경력기술서.pdf.icloud")).write_bytes(b"bplist00")  # what macOS up to 13 leaves in its place
        files, skipped = autopilot.collect([str(self.top)])
        self.assertEqual(([], "in_icloud"), (files, skipped[0]["why"]))
        self.assertEqual("paths_in_icloud", autopilot.nothing_there(skipped))


HEIC = b"\0\0\0\x24ftypheic\0\0\0\0mif1heic" + b"\0" * 40  # how an iPhone's picture starts


def half(turn: int = 1, size=(80, 40)) -> bytes:
    """A JPEG whose left half is red and right half blue as stored, with the camera's note that it is to be turned so."""
    im = Image.new("RGB", size, (220, 20, 20))
    im.paste((20, 20, 220), (size[0] // 2, 0, *size))
    note = Image.Exif()
    note[0x0112] = turn  # Orientation
    out = io.BytesIO()
    im.save(out, "JPEG", quality=95, exif=note)
    return out.getvalue()


def colours(data: bytes) -> tuple:
    """(width, height, the colour at the top left, the colour at the bottom right) of a picture as stored."""
    im = Image.open(io.BytesIO(data)).convert("RGB")
    name = lambda p: "red" if p[0] > 150 else "blue"
    return im.width, im.height, name(im.getpixel((3, 3))), name(im.getpixel((im.width - 4, im.height - 4)))


def a_mac(made):
    """src/intake.py as it runs on a Mac whose sips turns every HEIC into these bytes (None: it makes no file)."""
    def sips(cmd, **kw):  # sips -s format jpeg ... in.heic --out out.jpg
        assert cmd[0] == "sips" and cmd[-2] == "--out" and cmd[1:4] == ["-s", "format", "jpeg"] and str(cmd[-1]).isascii(), cmd
        assert intake.is_heic(pathlib.Path(cmd[-3]).read_bytes()), "not the picture itself"
        if made is not None:
            pathlib.Path(cmd[-1]).write_bytes(made)
        return types.SimpleNamespace(returncode=0)
    return mock.patch.multiple(intake, sys=types.SimpleNamespace(platform="darwin"), shutil=types.SimpleNamespace(which=lambda n: "/usr/bin/" + n),
                               subprocess=types.SimpleNamespace(run=sips, DEVNULL=subprocess.DEVNULL, TimeoutExpired=subprocess.TimeoutExpired))


def no_mac():
    """src/intake.py as it runs on Windows or Linux."""
    return mock.patch.object(intake, "sys", types.SimpleNamespace(platform="linux"))


# macOS's script runner and its Vision framework, as apps/api/macocr.js calls them, for node: FOUND holds what the recognition
# finds, HAS the languages this macOS reads, and what the script asked for is printed on stderr
VISION = """
const fs = require("fs"), vm = require("vm"), [script, found, has, ...args] = process.argv.slice(1);
const FOUND = JSON.parse(found), list = (a) => ({ count: a.length, objectAtIndex: (i) => a[i] }), asked = {};
const $ = Object.assign((v) => v, {
  NSURL: { URLWithString: (u) => u },
  VNRecognizeTextRequest: { alloc: { get init() { return { supportedRecognitionLanguagesAndReturnError: () => JSON.parse(has), results: list([]), asked }; } } },
  VNImageRequestHandler: { alloc: { initWithURLOptions: (url) => ({ performRequestsError: ([req]) => {
    if (!url.startsWith("file:///") || /[^\\x00-\\x7f]/.test(url)) throw new Error("not a plain address: " + url);
    asked.langs = req.recognitionLanguages; asked.level = req.recognitionLevel;
    if (url.endsWith("broken.png")) return false;
    req.results = list(FOUND.map(([string, x, y, width, height]) => ({ boundingBox: x === undefined ? undefined : { origin: { x, y }, size: { width, height } }, topCandidates: () => list([{ string }]) })));
    return true; } }) } },
});
const box = { $, ObjC: { import: () => {}, unwrap: (v) => v, deepUnwrap: (v) => v } };
vm.createContext(box); vm.runInContext(fs.readFileSync(script, "utf8"), box);
process.stdout.write(box.run(args)); process.stderr.write(JSON.stringify(asked));
"""


class MacOcr(unittest.TestCase):
    """A picture on a Mac is read by the recognition macOS ships (src/ingest.py, apps/api/macocr.js), with nothing installed."""

    def read(self, name: str, answer, block: bool = False, which=None) -> tuple:
        """(the text, the commands started) for a file of this name on a Mac whose osascript answers so."""
        calls = []

        def run(cmd, **kw):  # osascript prints JSON in plain ASCII, and one harmless line on stderr in a virtual Mac
            calls.append(cmd)
            if cmd[0] != "osascript":  # a tesseract someone installed
                return mock.Mock(returncode=0, stdout="from tesseract")
            if isinstance(answer, Exception):
                raise answer
            return mock.Mock(returncode=0 if answer is not None else 1, stdout=json.dumps(answer).encode(), stderr=b"IOServiceMatchingfailed for: X\n")
        pages = lambda path, prefix, dpi: [prefix.parent / "pg-1.png", prefix.parent / "pg-2.png"]  # a scan's two pages
        with mock.patch.object(ingest.sys, "platform", "darwin"), mock.patch("shutil.which", side_effect=which or (lambda n: None)), \
                mock.patch.object(ingest.subprocess, "run", side_effect=run), mock.patch.object(ingest.pdftools, "render_png", side_effect=pages), \
                mock.patch.object(ingest.pdftools, "reader", return_value="pdfium"):
            return ingest.ocr(pathlib.Path("/tmp") / name, block), calls

    def test_a_screenshot_is_read_with_nothing_installed(self):
        text, calls = self.read("스크린샷.png", [mac("지원 동기 (700자 이내)")], block=True)
        self.assertEqual("지원 동기 (700자 이내)", text)  # composed
        self.assertEqual(["osascript", "-l", "JavaScript", str(ROOT / "apps" / "api" / "macocr.js"), "rows"], calls[0][:5])
        self.assertTrue(calls[0][5].startswith("file:///") and calls[0][5].isascii(), calls[0][5])
        self.assertTrue((ROOT / "apps" / "api" / "macocr.js").is_file())  # the script the app carries with apps/api

    def test_a_scan_is_one_start_for_all_its_pages(self):
        text, calls = self.read("scan.pdf", ["첫 쪽", "둘째 쪽"])
        self.assertEqual(("첫 쪽\n\n둘째 쪽", 1), (text, len(calls)))
        self.assertEqual((["text"], 2), (calls[0][4:5], len(calls[0][5:])))

    def test_what_it_cannot_read_goes_on_to_tesseract_or_is_no_text(self):
        for answer in ([""], None, OSError("no osascript"), subprocess.TimeoutExpired("osascript", 80), {"not": "a list"}):
            self.assertEqual("", self.read("a.png", answer)[0], answer)  # the caller says the file could not be read
            self.assertEqual("from tesseract", self.read("a.png", answer, which=lambda n: "/opt/" + n if n == "tesseract" else None)[0], answer)

    @unittest.skipUnless(shutil.which("node"), "node is not on this PC")
    def test_the_script_itself(self):
        found = [["2. 협업 경험", .1, .5, .3, .04], ["(700자 이내)", .7, .801, .2, .04], ["1. 지원 동기 😀", .1, .8, .3, .04]]  # text, x, y from the bottom, width, height

        def run(*args, has=("en-US", "ja-JP", "ko-KR"), found=found):
            r = subprocess.run(["node", "-e", VISION, str(ROOT / "apps" / "api" / "macocr.js"), json.dumps(found), json.dumps(has), *args], capture_output=True, timeout=30)
            self.assertEqual(0, r.returncode, r.stderr.decode())
            self.assertTrue(r.stdout.isascii())  # no terminal's language can spoil it
            return json.loads(r.stdout), json.loads(r.stderr)
        self.assertEqual((["1. 지원 동기 😀 (700자 이내)\n2. 협업 경험"], {"langs": ["ko-KR", "en-US"], "level": 0}), run("rows", "file:///a.png"))  # a form: row by row
        self.assertEqual(["2. 협업 경험\n(700자 이내)\n1. 지원 동기 😀", ""], run("text", "file:///a.png", "file:///broken.png")[0])  # a page: Vision's own order; one bad picture costs no other
        self.assertEqual(["가\n나"], run("rows", "file:///a.png", found=[["가"], ["나"]])[0])  # a line with no place: the words in Vision's order, never nothing
        self.assertEqual(["en-US"], run("text", "file:///a.png", has=("en-US",))[1]["langs"])  # macOS 12 reads no Korean, and asking for it fails the whole reading


@unittest.skipIf(Image is None, "Pillow is not installed")
class Pictures(unittest.TestCase):
    """An iPhone's HEIC, and a picture stored on its side."""

    def test_a_heic_is_a_jpeg_by_its_bytes_not_its_name(self):
        with a_mac(half()):
            for name in ("IMG_0001.HEIC", "증명사진.heif", "IMG_0001.jpg"):  # the last renamed by someone
                got, data = intake.picture(name, HEIC)
                self.assertEqual((name.rpartition(".")[0] + ".jpg", half()), (got, data))
        for name, data in (("a.heic", half()), ("a.HEIF", half())):  # a JPEG some program named so needs no Mac
            with no_mac():
                self.assertEqual(("a.jpg", data), intake.picture(name, data))
        self.assertEqual(("이력서.pdf", b"%PDF-1"), intake.picture("이력서.pdf", b"%PDF-1"))  # anything else as it came

    def test_where_it_cannot_be_turned_the_reason_is_named(self):
        with no_mac(), self.assertRaisesRegex(ValueError, "^heic$"):
            intake.picture("IMG_0001.HEIC", HEIC)
        with a_mac(None), self.assertRaisesRegex(ValueError, "^heic_unreadable$"):  # a file cut short
            intake.picture("IMG_0001.HEIC", HEIC)

    def test_a_portrait_comes_out_upright(self):
        want = {1: (80, 40, "red", "blue"), 3: (80, 40, "blue", "red"), 6: (40, 80, "red", "blue"), 8: (40, 80, "blue", "red")}  # as a browser shows each note
        for turn, seen in want.items():
            with a_mac(half(turn)):
                self.assertEqual(seen, colours(intake.picture("a.heic", HEIC)[1]), turn)
            self.assertEqual(None if turn == 1 else seen, (lambda d: d and colours(d))(intake.upright(half(turn))), turn)
        for turn in range(2, 9):  # all eight against Pillow's own reading of the note
            self.assertEqual(colours(self.seen(half(turn))), colours(intake.upright(half(turn))), turn)

    @staticmethod
    def seen(data: bytes) -> bytes:
        """The picture as Pillow's exif_transpose turns it."""
        from PIL import ImageOps
        out = io.BytesIO()
        ImageOps.exif_transpose(Image.open(io.BytesIO(data))).save(out, "JPEG", quality=95)
        return out.getvalue()

    def test_a_photo_stored_on_its_side_is_staged_upright(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = pathlib.Path(tmp) / "photo.jpg"
            f.write_bytes(half(6))  # a phone's portrait, as the panel keeps it: the pixels on their side and the note
            staged = ROOT / resume.rel(str(f))
            self.addCleanup(staged.unlink, True)
            self.assertEqual((40, 80, "red", "blue"), colours(staged.read_bytes()))  # what Word and LibreOffice print: the pixels, never the note
            self.assertEqual(half(6), f.read_bytes())  # the person's file as it was
            plain = pathlib.Path(tmp) / "logo.jpg"
            plain.write_bytes(half())
            copy = ROOT / resume.rel(str(plain))
            self.addCleanup(copy.unlink, True)
            self.assertEqual(half(), copy.read_bytes())  # one that stands is never encoded again
            with mock.patch.object(ingest, "_ocr", side_effect=lambda p, block, scratch: str(colours(p.read_bytes()))):  # the recognition reads the pixels too
                self.assertEqual(str((40, 80, "red", "blue")), ingest.ocr(f))

    def test_the_command_reads_one_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = pathlib.Path(tmp) / "IMG_0001.HEIC"
            f.write_bytes(HEIC)
            with a_mac(half()), mock.patch.object(ingest, "_ocr", side_effect=lambda p, block, scratch: f"{p.name} {p.read_bytes()[:2].hex()}"):
                self.assertEqual("picture.jpg ffd8", ingest.to_text(f))
            with no_mac():
                self.assertEqual("", ingest.to_text(f))  # reported as a file without text, as any it cannot read

    def test_a_folder_gives_them_where_they_can_be_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = pathlib.Path(tmp) / "IMG_0001.HEIC"
            f.write_bytes(HEIC)
            with a_mac(half()):
                self.assertEqual(([f], []), autopilot.collect([tmp]))
            with no_mac():
                self.assertEqual(([], []), autopilot.collect([tmp]))  # in a folder: left out as any kind without a reader
                files, skipped = autopilot.collect([str(f)])  # pointed at itself: what to do is said
                self.assertEqual(([], "heic"), (files, autopilot.nothing_there(skipped)))


class Doors(PanelCase):
    """Every door of the panel, given what a Mac gives."""

    def up(self, path: str, name: str, data: bytes) -> tuple:
        """(status, answer) of a file sent as the page sends it."""
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, method="POST",
                                     headers={"Content-Type": "application/octet-stream", "X-File-Name": urllib.parse.quote(name), "Origin": f"http://127.0.0.1:{self.port}"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    @property
    def ws(self) -> Workspace:
        """The panel's workspace."""
        return self.srv.RequestHandlerClass.panel.ws

    def test_a_source_and_a_job_and_what_hangs_on_it(self):
        code, out = self.up("/api/v1/materials", mac("이력서_한지우.txt"), mac(CV).encode())
        self.assertEqual((200, "이력서_한지우.txt"), (code, out["material"]["name"]))
        self.assertEqual(mac(CV).encode(), self.ws.material_path(out["material"]).read_bytes())  # the file itself as it came
        jid = self.post("/api/v1/jobs", {"posting": mac(POSTING), "company": mac("감마클라우드")})["job"]  # pasted
        self.assertEqual("gammakeulraudeu", jid)  # named by its company, not "job"
        card = self.ws.job(jid)
        self.assertEqual(("감마클라우드", "2027-01-20"), (card["company"], card.get("closes")))  # and its closing day is read
        for name, data in (("공고.txt", mac(POSTING)), ("공고.html", "<p>" + mac(POSTING).replace("\n", "<br>") + "</p>")):  # brought in as files
            code, out = self.up("/api/v1/jobs/upload", mac(name), data.encode())
            self.assertEqual((200, "2027-01-20"), (code, self.ws.job(out["job"]).get("closes")), name)
        code, out = self.up(f"/api/v1/jobs/offer/letter?job={q(jid)}", mac("처우 안내.txt"), mac("연봉 5,000만원\n입사일 2027.02.01\n").encode())
        self.assertEqual((200, "처우 안내.txt"), (code, out["letter"]["name"] if "letter" in out else out.get("name")))
        code, out = self.up(f"/api/v1/jobs/questions/file?job={q(jid)}", mac("문항.html"), ("<p>" + mac("1. 지원 동기를 써 주세요. (500자)") + "</p><p>" + mac("2. 성장 과정을 써 주세요. (700자)") + "</p>").encode())
        self.assertEqual(200, code, out)
        code, out = self.up(f"/api/v1/interview/scenes?job={q(jid)}", mac("1. 자기소개.md"), mac("### S1. 자기소개\n\n**나** 안녕하세요. 한지우입니다.\n").encode())
        self.assertEqual((200, "1_자기소개.md"), (code, out.get("file")))
        for f in self.ws.job_dir(jid).rglob("*"):  # everything the job keeps as words, by its own name
            self.assertTrue(composed(f.name), f.name)
            if f.is_file() and f.suffix in (".md", ".txt", ".json"):
                self.assertTrue(composed(f.read_text(encoding="utf-8")), f.name)

    def test_a_profile_file_in_korean_is_a_korean_profile(self):
        doc = {"schema": "resume-profile/0.1", "person": {"name": mac("한지우"), "email": "jiwoo@example.com"}, "roles": [
            {"org": mac("누리식품"), "title": mac("마케팅 인턴"), "start": "2025.07", "end": "2025.08", "projects": [
                {"title": mac("브랜드 게시물 운영"), "summary": mac("브랜드 인스타그램 게시물을 기획하고 운영함. 협력사와 일정을 맞추고 성과를 정리함")}]}]}
        code, out = self.up("/api/v1/materials", mac("프로필.json"), json.dumps(doc, ensure_ascii=False).encode())
        self.assertEqual((200, "profile"), (code, out["material"]["kind"]))
        self.post("/api/v1/materials/read", {"ids": [out["material"]["id"]]})
        self.wait_task("ingest")
        self.post("/api/v1/facts/keep-all", {})
        self.assertEqual("ko", self.srv.RequestHandlerClass.panel.tasks.profile_lang())  # its letters were counted as no Korean: the Korean edition was an English one's copy
        self.assertTrue(composed(json.dumps(self.get("/api/v1/profile"), ensure_ascii=False)))

    @unittest.skipIf(Image is None, "Pillow is not installed")
    def test_an_iphones_picture_at_every_door(self):
        jid = self.post("/api/v1/jobs", {"posting": POSTING, "company": "감마클라우드"})["job"]
        doors = ["/api/v1/photo", "/api/v1/materials", "/api/v1/jobs/upload", f"/api/v1/jobs/questions/file?job={q(jid)}", f"/api/v1/jobs/offer/letter?job={q(jid)}", f"/api/v1/jobs/materials?job={q(jid)}"]
        with no_mac():  # Windows, Linux: refused by a name the page has words for
            for door in doors:
                code, out = self.up(door, "IMG_0001.HEIC", HEIC)
                self.assertEqual((400, "heic"), (code, out.get("what")), door)
        read = []  # what the recognition was given

        def ocr(path, block=False):
            read.append((path.suffix, path.read_bytes()[:3]))
            return POSTING + "\n1. 지원 동기를 써 주세요. (500자)\n"
        with a_mac(half(6)), mock.patch.object(ingest, "ocr", side_effect=ocr):
            answers = {door.split("?")[0]: self.up(door, mac("사진 1.HEIC"), HEIC) for door in doors}
        self.assertEqual({200}, {code for code, _ in answers.values()}, answers)
        self.assertEqual([(".jpg", b"\xff\xd8\xff")] * 3, read)  # the posting, the form and the letter
        self.assertEqual((40, 80, "red", "blue"), colours(self.ws.path("profile", "photo.jpg").read_bytes()))  # upright
        src = answers["/api/v1/materials"][1]["material"]
        self.assertEqual(("사진 1.jpg", "image"), (src["name"], src["kind"]))
        self.assertTrue(self.ws.material_path(src).read_bytes().startswith(b"\xff\xd8\xff"))
        self.assertEqual("jpg", answers["/api/v1/jobs/materials"][1]["material"]["kind"])
        with a_mac(half()):  # in a zip, and found by a run
            self.assertEqual(["앨범 - IMG_0002.jpg"], [m["name"] for m in self.ws.add_materials("앨범.zip", finder_zip([("앨범/IMG_0002.HEIC", HEIC)]))])

    def test_a_word_file_with_a_password_stops_no_run(self):
        f = self.tmp / "잠긴 이력서.docx"
        f.write_bytes(b"\xd0\xcf\x11\xe0 an encrypted Word file")  # not the zip its name says
        run = autopilot.Run(self.srv.RequestHandlerClass.panel)
        run.plan(False)
        end = run.read_files([], [str(f)])  # it was the run's end, with a traceback in the log
        self.assertEqual(("no_files", [{"path": str(f), "why": "not_that_kind"}]), (end["error"]["code"], end["skipped"]))

    def test_the_finders_own_file_in_the_workspace_says_nothing(self):
        (self.ws.path("jobs") / ".DS_Store").write_bytes(b"Bud1")  # the Finder showed the folder
        with self.assertNoLogs("offerowl.workspace") if hasattr(self, "assertNoLogs") else mock.patch("logging.Logger.warning") as log:  # 3.10 has the first
            self.ws.jobs()
        if log is not None:  # an older Python
            log.assert_not_called()

    def test_a_backup_safari_unpacked_and_the_finder_zipped_again(self):
        ws = self.ws
        src = ws.add_material("이력서.txt", CV.encode())
        (ws.path("jobs") / ".DS_Store").write_bytes(b"Bud1")  # the Finder showed the folder
        (ws.path("profile") / "._notes.md").write_bytes(b"\0\5\x16\7")  # from a disk of another system
        made = backup.write(ws)
        with zipfile.ZipFile(io.BytesIO(made)) as z:
            self.assertEqual([], [n for n in z.namelist() if ".DS_Store" in n or "._" in n])  # none of it is the person's
            inside = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
        again = finder_zip([("offerowl-backup/" + n, data) for n, data in inside] + [("offerowl-backup/.DS_Store", b"Bud1"), ("__MACOSX/offerowl-backup/._profile", b"\0\5")])
        ws.update_material(src["id"], state="read")  # something changed since
        kept = backup.restore(ws, again)  # it said the file was no backup
        self.addCleanup(shutil.rmtree, ws.root.with_name(kept), True)
        back = ws.all_materials()[0]
        self.assertEqual(("new", CV.encode()), (back["state"], ws.material_path(back).read_bytes()))  # the files as they were, the Hangul names too
        self.assertFalse((ws.root / backup.MARK).exists() or (ws.root / "offerowl-backup").exists() or (ws.root / "__MACOSX").exists())
        for bad in ([("a/" + backup.MARK, b"{}"), ("b/x.txt", b"x")], [("a/" + backup.MARK, b"{}"), ("a/../../x.txt", b"x")], [("a/b/" + backup.MARK, b"{}")]):  # two folders, a way out, too deep
            with self.assertRaisesRegex(ValueError, "not_a_backup"):
                backup.restore(ws, finder_zip(bad))

    def test_a_path_is_opened_as_the_disk_gave_it(self):
        with mock.patch.object(autopilot, "collect", return_value=([], [])) as walk:
            self.post("/api/v1/paths", {"paths": [mac("/서류/이력서.pdf")]})
        self.assertEqual([mac("/서류/이력서.pdf")], walk.call_args.args[0])


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class Page(PanelCase):
    """The panel's own page, given a Mac's files: one headless browser for the class."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch()  # headless
        except Exception as exc:  # noqa: BLE001  Playwright without its browser
            cls.pw.stop()
            super().tearDownClass()  # a skipped class has no tearDownClass
            raise unittest.SkipTest(f"no Chromium for Playwright: {exc}")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        super().tearDownClass()

    def setUp(self):
        self.page = self.browser.new_page(bypass_csp=True, locale="en-US")  # waiting for a state asks the page in a way its own policy refuses
        self.page.goto(f"http://127.0.0.1:{self.port}/")
        self.page.wait_for_function("typeof S !== 'undefined' && S && !!S.settings")  # the state is drawn
        self.page.evaluate("closeSetup && closeSetup()")  # the guide of a first run is not what is looked at

    def tearDown(self):
        self.page.close()

    def drop(self, entries: str) -> str:
        """What the page says when these are dropped: entries is a JavaScript list of the browser's own file entries."""
        self.page.evaluate("""async (make) => {
          const file = (name) => ({ isFile: true, name, file: (ok) => ok(new File(["x"], name)) });
          const folder = (name, kids) => ({ isDirectory: true, name, createReader: () => { let left = kids; return { readEntries: (ok) => { const k = left; left = []; ok(k); } }; } });
          const entries = new Function("file", "folder", "return " + make)(file, folder);
          const files = await droppedFiles({ items: entries.map((e) => ({ webkitGetAsEntry: () => e })), files: [] });
          window._got = { names: files.map((f) => f.name), left: files.left };
          await makeFrom({ files });
        }""", entries)
        return self.page.evaluate("document.getElementById('toast') ? document.getElementById('toast').textContent : document.body.innerText")

    def test_a_pages_document_dropped_is_one_file_nobody_can_read(self):
        for dropped in ('[folder("me.pages", [file("preview.jpg")])]', '[file("me.pages")]'):  # an older Mac's folder, a newer one's file
            said = self.drop(dropped)
            self.assertEqual({"names": [], "left": 1}, self.page.evaluate("window._got"), dropped)  # never its preview picture
            self.assertIn("None of these files can be read", said, dropped)  # it said "Drop files or folders" of a file just dropped

    def test_an_iphones_picture_away_from_a_mac_says_what_to_do(self):
        self.page.evaluate("S.agent = { ...(S.agent || {}), state: 'ready' }")  # an agent, so the files are sent
        data = json.dumps(list(HEIC))
        with no_mac():
            self.page.evaluate(f"makeFrom({{ files: [new File([new Uint8Array({data})], 'IMG_0001.HEIC')] }})")
            self.page.wait_for_function("document.getElementById('toast').textContent.includes('IMG_0001.HEIC')", timeout=8000)
            self.assertIn("Save it as JPEG or PNG", self.page.evaluate("document.getElementById('toast').textContent"))  # it said the file could not be added, and not why
            self.page.set_input_files("#photopick", {"name": "IMG_0001.HEIC", "mimeType": "image/heic", "buffer": HEIC})
            self.page.wait_for_function("document.getElementById('toast').textContent.startsWith('Only a Mac')", timeout=8000)

    def test_rules_of_a_name_in_another_case_are_the_same_rules(self):
        pack = json.loads((ROOT / "src" / "style" / "default.json").read_text(encoding="utf-8"))
        self.assertEqual("House-Rules", self.post("/api/v1/style", {"name": "House Rules", "pack": pack})["style"])
        self.page.reload()
        self.page.wait_for_function("typeof S !== 'undefined' && S && (S.styles || []).includes('House-Rules')")
        self.page.set_input_files("#stylepick", {"name": "house rules.json", "mimeType": "application/json", "buffer": json.dumps(pack).encode()})
        self.page.wait_for_function("!document.getElementById('confirm').hidden && document.getElementById('confirm').textContent.includes('House-Rules')", timeout=8000)  # it replaced them without a word on a Mac's disk
        self.assertEqual("House-Rules", self.post("/api/v1/style", {"name": "house rules", "pack": pack})["style"])  # one pack, whatever disk it is on
        self.assertEqual(1, sum(s.lower() == "house-rules" for s in self.get("/api/v1/state")["styles"]))

    def test_rules_of_a_name_kept_already_ask_before_they_replace(self):
        pack = json.loads((ROOT / "src" / "style" / "default.json").read_text(encoding="utf-8"))
        self.post("/api/v1/style", {"name": "내 규칙", "pack": pack})  # kept as 내-규칙
        self.page.reload()
        self.page.wait_for_function("typeof S !== 'undefined' && S && (S.styles || []).length > 0")
        self.page.set_input_files("#stylepick", {"name": mac("내 규칙.json"), "mimeType": "application/json", "buffer": json.dumps(pack).encode()})  # picked in the Finder
        self.page.wait_for_function("!document.getElementById('confirm').hidden && document.getElementById('confirm').textContent.includes('내-규칙')", timeout=8000)  # it asks, by the name kept


if __name__ == "__main__":
    unittest.main()
