import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import distill_session as ds


class OnboardGuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.repo = base / "work" / "myrepo"
        (self.repo / ".git").mkdir(parents=True)
        self._old = (ds.ROOT, ds.PROJECTS, ds.DISTILLED)
        ds.ROOT = base / "kb-root"
        ds.PROJECTS = base / "projects"
        ds.DISTILLED = base / "distilled"
        ds.PROJECTS.mkdir()
        ds.DISTILLED.mkdir()

    def tearDown(self):
        ds.ROOT, ds.PROJECTS, ds.DISTILLED = self._old
        self.tmp.cleanup()

    def test_first_sighting_records_pending_no_file(self):
        out = ds._auto_onboard([str(self.repo)], [], "2026-07-11")
        self.assertIsNone(out)
        self.assertFalse((ds.PROJECTS / "myrepo.md").exists())
        pending = json.loads((ds.DISTILLED / "onboard-pending.json").read_text())
        self.assertEqual(pending[str(self.repo)], 1)

    def test_second_sighting_creates_stub_and_clears_pending(self):
        ds._auto_onboard([str(self.repo)], [], "2026-07-10")
        out = ds._auto_onboard([str(self.repo)], [], "2026-07-11")
        self.assertEqual(out, "myrepo")
        self.assertTrue((ds.PROJECTS / "myrepo.md").exists())
        pending = json.loads((ds.DISTILLED / "onboard-pending.json").read_text())
        self.assertNotIn(str(self.repo), pending)


if __name__ == "__main__":
    unittest.main()
