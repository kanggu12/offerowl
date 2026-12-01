# -*- coding: utf-8 -*-
"""The overview timeline's bar labels: a label that does not fit inside its bar stands beside it, and keeps its sub line there
as it does inside, in every language (the English example's degree, too long for its bar, lost its major beside it while the
Korean one kept it inside). Fictional people only; the figures are drawn into a temporary folder.

Run: python3 -m unittest tests/render/test_timeline_labels.py -v
"""
import importlib.util  # is Pillow here
import os  # the figures' environment
import pathlib  # paths
import shutil  # is node here
import sys  # the import path
import tempfile  # where the figures are drawn
import unittest  # the runner
from unittest import mock  # a spy on the label drawing

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
for p in (ROOT, ROOT / "src"):  # the engine
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

HAVE_PIL = importlib.util.find_spec("PIL") is not None  # the figures are drawn with Pillow


@unittest.skipUnless(HAVE_PIL and shutil.which("node"), "Pillow and Node.js draw and read the figures")
class LabelTests(unittest.TestCase):
    """Every label the timeline draws, read through a spy on put_label."""

    def labels(self, lang: str) -> list:
        """(label, sub line) of every bar label of the example's timeline in one language"""
        import overview_figures as OF  # src/overview_figures.py
        prof = OF.load_profile(ROOT / "examples" / f"sample_full_{lang}.json", lang)  # the profile as the documents read it
        calls, real = [], OF.put_label  # what was drawn, and the drawing itself
        def spy(d, x, y, t, sub, *a, **k):  # records each label, then draws it
            calls.append((t, sub))
            return real(d, x, y, t, sub, *a, **k)
        env = {k: v for k, v in os.environ.items() if not k.startswith("OFFEROWL_THEME") and k not in ("OFFEROWL_FIG_THEME", "OFFEROWL_CORNERS")}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, env, clear=True), mock.patch.object(OF, "put_label", spy):
            OF.timeline(prof, lang, pathlib.Path(tmp) / "timeline.png", OF.theme_navy())  # the resume's timeline, in the default set
        return calls

    def test_a_degree_inside_its_bar_keeps_its_major(self):
        self.assertIn(("학사  가나대학교", "컴퓨터공학"), self.labels("ko"))  # fits inside, two lines

    def test_a_degree_beside_its_bar_keeps_its_major_too(self):
        self.assertIn(("B.S.  Ganada University", "Computer Science"), self.labels("en"))  # too long for the bar: beside it, still two lines


if __name__ == "__main__":
    unittest.main()
