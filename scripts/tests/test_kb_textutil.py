import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kb_textutil import trunc


class TruncTests(unittest.TestCase):
    def test_short_string_unchanged(self):
        self.assertEqual(trunc("hello world", 20), "hello world")

    def test_exact_length_unchanged(self):
        self.assertEqual(trunc("a" * 20, 20), "a" * 20)

    def test_cuts_at_word_boundary(self):
        self.assertEqual(trunc("alpha beta gamma delta", 16), "alpha beta…")

    def test_hard_cut_when_no_space_thai(self):
        s = "ทดสอบภาษาไทยติดกันยาวๆไม่มีเว้นวรรค"
        self.assertEqual(trunc(s, 10), s[:10] + "…")

    def test_hard_cut_when_space_too_early(self):
        s = "a " + "b" * 30
        self.assertEqual(trunc(s, 20), s[:20] + "…")

    def test_strips_outer_whitespace(self):
        self.assertEqual(trunc("  hi  ", 10), "hi")


if __name__ == "__main__":
    unittest.main()
