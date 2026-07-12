import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cron"))
import nightly_lint as nl


FAKE = {
    "files_scanned": 42,
    "findings": [
        {"kind": "error", "category": "broken-wikilink", "path": "kb/a.md", "detail": "[[gone]]", "line": 3},
        {"kind": "warn", "category": "stale", "path": "kb/inbox/old.md", "detail": "38 days old", "line": None},
    ],
}


class RenderTests(unittest.TestCase):
    def test_render_contains_counts_and_findings(self):
        out = nl.render(FAKE, "2026-07-11")
        self.assertIn("**Errors:** 1", out)
        self.assertIn("**Warnings:** 1", out)
        self.assertIn("kb/a.md:3", out)
        self.assertIn("broken-wikilink", out)

    def test_render_caps_per_kind(self):
        data = {"files_scanned": 1, "findings": [
            {"kind": "warn", "category": "c", "path": f"kb/{i}.md", "detail": "d", "line": None}
            for i in range(30)]}
        out = nl.render(data, "2026-07-11")
        self.assertIn("+15 more", out)


class MainTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "kb" / "inbox").mkdir(parents=True)
        self._old = (nl.ROOT, nl.REPORT)
        nl.ROOT = root
        nl.REPORT = root / "kb" / "inbox" / "health-report.md"
        self._old_run = nl.run_health

    def tearDown(self):
        nl.ROOT, nl.REPORT = self._old
        nl.run_health = self._old_run
        self.tmp.cleanup()

    def test_findings_write_report(self):
        nl.run_health = lambda: FAKE
        nl.main()
        self.assertIn("KB health", nl.REPORT.read_text(encoding="utf-8"))

    def test_clean_kb_removes_stale_report(self):
        nl.REPORT.write_text("old", encoding="utf-8")
        nl.run_health = lambda: {"files_scanned": 42, "findings": []}
        nl.main()
        self.assertFalse(nl.REPORT.exists())


if __name__ == "__main__":
    unittest.main()
