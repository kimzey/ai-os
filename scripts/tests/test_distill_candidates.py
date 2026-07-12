import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import distill_session as ds


class FirstLineTests(unittest.TestCase):
    def test_word_boundary(self):
        self.assertEqual(ds._first_line("alpha beta gamma delta epsilon", 16), "alpha beta…")


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "kb" / "decisions").mkdir(parents=True)
        self._old_root = ds.ROOT
        ds.ROOT = root

    def tearDown(self):
        ds.ROOT = self._old_root
        self.tmp.cleanup()

    def cand(self):
        return Path(self.tmp.name) / "kb" / "decisions" / "_candidates.md"

    def test_captures_matching_line_not_first_line(self):
        prompt = "Jump to Content\nblah blah\nwe decided to use sqlite-vec for recall"
        ds._capture_decision_candidates([prompt], "ai-os", "2026-07-11")
        out = self.cand().read_text(encoding="utf-8")
        self.assertIn("decided to use sqlite-vec", out)
        self.assertNotIn("Jump to Content", out)

    def test_skips_pasted_articles(self):
        prompt = ("filler " * 250) + "we decided to use X"  # > 1200 chars
        ds._capture_decision_candidates([prompt], "ai-os", "2026-07-11")
        self.assertFalse(self.cand().exists())

    def test_caps_unchecked_entries_at_20_newest(self):
        for i in range(30):
            ds._capture_decision_candidates([f"decided to use tool {i}"], "p", "2026-07-11")
        out = self.cand().read_text(encoding="utf-8")
        boxes = [l for l in out.splitlines() if l.lstrip().startswith("- [ ]")]
        self.assertEqual(len(boxes), 20)
        self.assertIn("decided to use tool 29", out)
        self.assertNotIn("decided to use tool 0", out)


class QuestionGuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "kb" / "decisions").mkdir(parents=True)
        self._old_root = ds.ROOT
        ds.ROOT = root

    def tearDown(self):
        ds.ROOT = self._old_root
        self.tmp.cleanup()

    def cand(self):
        return Path(self.tmp.name) / "kb" / "decisions" / "_candidates.md"

    def test_thai_question_particle_skipped(self):
        ds._capture_decision_candidates(["เลือกใช้ sqlite-vec ดีมั้ย"], "ai-os", "2026-07-11")
        self.assertFalse(self.cand().exists())

    def test_question_mark_skipped(self):
        ds._capture_decision_candidates(["should we go with launchd?"], "ai-os", "2026-07-11")
        self.assertFalse(self.cand().exists())

    def test_statement_still_captured(self):
        ds._capture_decision_candidates(["ตัดสินใจใช้ launchd เพราะมีอยู่แล้ว"], "ai-os", "2026-07-11")
        self.assertIn("ตัดสินใจใช้ launchd", self.cand().read_text(encoding="utf-8"))

    def test_question_line_skipped_but_statement_line_in_same_prompt_captured(self):
        p = "เลือกใช้ X ดีมั้ย\nโอเค ตัดสินใจใช้ X แล้ว ไปต่อ"
        ds._capture_decision_candidates([p], "ai-os", "2026-07-11")
        out = self.cand().read_text(encoding="utf-8")
        self.assertIn("ตัดสินใจใช้ X แล้ว", out)
        self.assertNotIn("ดีมั้ย", out)


class CapCheckedLinesTests(unittest.TestCase):
    def test_checked_lines_survive_cap(self):
        head = "# Decision candidates\n"
        checked = [f"- [x] old kept {i}" for i in range(3)]
        unchecked = [f"- [ ] cand {i}" for i in range(25)]
        out = ds._cap_candidates("\n".join([head] + checked + unchecked), 20)
        for l in checked:
            self.assertIn(l, out)
        boxes = [l for l in out.splitlines() if l.lstrip().startswith("- [ ]")]
        self.assertEqual(len(boxes), 20)
        self.assertNotIn("- [ ] cand 0", out)
        self.assertIn("- [ ] cand 24", out)


if __name__ == "__main__":
    unittest.main()
