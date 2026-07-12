import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import distill_session as ds


class ExtractNextActionTests(unittest.TestCase):
    def test_returns_first_real_bullet(self):
        pt = "# p\n\n## Next action\n- (none yet)\n- ship the MR for PAT-2038\n\n## Key decisions\n"
        self.assertEqual(ds._extract_next_action(pt), "ship the MR for PAT-2038")

    def test_skips_auto_onboard_placeholder(self):
        pt = "# p\n\n## Next action\n- define the goal / next step\n\n## Key decisions\n"
        self.assertEqual(ds._extract_next_action(pt), "")

    def test_missing_section(self):
        self.assertEqual(ds._extract_next_action("# p\n\n## Where I left off\nx\n"), "")

    def test_collapses_whitespace_and_caps_length(self):
        pt = "## Next action\n- fix   the\tthing " + "x" * 200 + "\n"
        out = ds._extract_next_action(pt)
        self.assertTrue(out.startswith("fix the thing"))
        self.assertLessEqual(len(out), 121)  # 120 + ellipsis


if __name__ == "__main__":
    unittest.main()
