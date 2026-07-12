import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import distill_session as ds


def block(i):
    return f"## Notes (/wrap) — 2026-07-0{i} (proj)\n- stuff {i}\n\n"


class CapWrapNotesTests(unittest.TestCase):
    def test_three_or_fewer_blocks_untouched(self):
        notes = "".join(block(i) for i in (3, 2, 1))
        kept, overflow = ds._cap_wrap_notes(notes)
        self.assertEqual(kept, notes)
        self.assertEqual(overflow, "")

    def test_overflow_splits_oldest_out(self):
        notes = "".join(block(i) for i in (5, 4, 3, 2, 1))
        kept, overflow = ds._cap_wrap_notes(notes)
        for d in ("2026-07-05", "2026-07-04", "2026-07-03"):
            self.assertIn(d, kept)
        self.assertNotIn("2026-07-02", kept)
        self.assertIn("2026-07-02", overflow)
        self.assertIn("2026-07-01", overflow)

    def test_placeholder_only_untouched(self):
        notes = "## Notes (/wrap)\n_(run `/wrap` to add what worked / didn't / decided)_\n"
        kept, overflow = ds._cap_wrap_notes(notes)
        self.assertEqual(kept, notes)
        self.assertEqual(overflow, "")


if __name__ == "__main__":
    unittest.main()
