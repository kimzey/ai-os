import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cron"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import morning_brief as mb


class MorningBriefTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "kb" / "inbox").mkdir(parents=True)
        self._old = (mb.ROOT, mb.OUT, mb.HEALTH, mb.notify, mb.brief_body)
        mb.ROOT = root
        mb.OUT = root / "kb" / "inbox" / "briefing.md"
        mb.HEALTH = root / "kb" / "inbox" / "health-report.md"
        mb.notify = lambda msg: None
        mb.brief_body = lambda: "=== claude-kb-os ===\nfake brief"

    def tearDown(self):
        mb.ROOT, mb.OUT, mb.HEALTH, mb.notify, mb.brief_body = self._old
        self.tmp.cleanup()

    def test_writes_briefing_with_brief_body(self):
        mb.main()
        out = mb.OUT.read_text(encoding="utf-8")
        self.assertIn("Morning brief", out)
        self.assertIn("fake brief", out)

    def test_includes_health_summary_when_report_exists(self):
        mb.HEALTH.write_text("# 🩺 KB health\n\n**Scanned:** 42 files · **Errors:** 1\n",
                             encoding="utf-8")
        mb.main()
        self.assertIn("**Scanned:** 42 files", mb.OUT.read_text(encoding="utf-8"))

    def test_overwrites_previous_briefing(self):
        mb.OUT.write_text("yesterday", encoding="utf-8")
        mb.main()
        self.assertNotIn("yesterday", mb.OUT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
