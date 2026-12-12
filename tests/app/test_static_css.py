"""The panel's own files as a browser reads them. The stylesheets hold together: every comment is closed and every brace has
its pair. An unclosed comment in skin.css once swallowed the rules after it, silently (2026-11-09); a browser says nothing
about it. And no script holds a pattern that the Safari of macOS 13 cannot read."""
import pathlib  # the files
import re  # comments
import unittest  # the runner

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
STATIC = ROOT / "apps" / "panel" / "static"  # the panel's own files


class StylesheetsTest(unittest.TestCase):
    def test_comments_close_and_braces_pair(self):
        files = sorted(STATIC.glob("*.css"))  # tokens, components, app, skin
        self.assertTrue(files)  # there are stylesheets to look at
        for f in files:
            text = f.read_text(encoding="utf-8")
            pos, line = 0, 1
            while True:  # each comment, in order
                a = text.find("/*", pos)
                if a < 0:
                    break
                b = text.find("*/", a + 2)  # where it ends
                nxt = text.find("/*", a + 2)  # where the next begins
                self.assertTrue(b >= 0 and (nxt < 0 or nxt > b), f"{f.name}: a comment opened on line {text[:a].count(chr(10)) + 1} is not closed before the next")
                pos = b + 2
            bare = re.sub(r"/\*.*?\*/", "", text, flags=re.S)  # the rules without their comments
            bare = re.sub(r'"[^"]*"|\'[^\']*\'', "", bare)  # and without strings (an svg in a data address)
            self.assertEqual(bare.count("{"), bare.count("}"), f"{f.name}: braces do not pair")


class ScriptsTest(unittest.TestCase):
    def test_no_pattern_looks_behind(self):
        # Safari before 16.4 (macOS 13.0 to 13.2, which Offerowl runs on) stops at a lookbehind as at a word it cannot read: the
        # whole file is dropped and the page stays empty
        files = sorted(STATIC.rglob("*.js")) + sorted((ROOT / "src" / "interview").glob("*.js")) + sorted((ROOT / "src" / "interview").glob("*.html"))
        self.assertGreater(len(files), 15)  # the panel's scripts and the kit's own page
        for f in files:
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                self.assertIsNone(re.search(r"\(\?<[=!]", line), f"{f.name}:{n}: a pattern that looks behind")


if __name__ == "__main__":
    unittest.main()
