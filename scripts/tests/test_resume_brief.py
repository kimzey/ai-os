import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import resume_brief as rb


class LineAfterTests(unittest.TestCase):
    def test_word_boundary_truncation(self):
        text = "**📍 Focus:** alpha beta gamma delta epsilon"
        self.assertEqual(rb.line_after(text, "**📍 Focus:**", 16), "alpha beta…")

    def test_short_line_unchanged(self):
        text = "**📍 Focus:** short focus"
        self.assertEqual(rb.line_after(text, "**📍 Focus:**"), "short focus")


class SectionFirstLineTests(unittest.TestCase):
    def test_word_boundary_truncation(self):
        text = "## Where I left off\nalpha beta gamma delta epsilon\n\n## Next\n"
        self.assertEqual(rb.section_first_line(text, "Where I left off", 16), "alpha beta…")


class RenderAndPausedLineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "kb" / "state" / "projects").mkdir(parents=True)
        self._old = (rb.ROOT, rb.STATE, rb.PROJECTS)
        rb.ROOT = root
        rb.STATE = root / "kb" / "state"
        rb.PROJECTS = rb.STATE / "projects"

    def tearDown(self):
        rb.ROOT, rb.STATE, rb.PROJECTS = self._old
        self.tmp.cleanup()

    def test_render_returns_string(self):
        self.assertIsInstance(rb.render(), str)
        self.assertIn("claude-kb-os", rb.render())

    def test_paused_line_shown_even_with_zero_active(self):
        (rb.PROJECTS / "x.md").write_text(
            "---\nproject: x\nstatus: paused\nupdated: 2026-06-01\n---\n# x\n",
            encoding="utf-8")
        out = rb.render()
        self.assertIn("(+1 paused", out)
        self.assertNotIn("Active projects", out)


if __name__ == "__main__":
    unittest.main()
