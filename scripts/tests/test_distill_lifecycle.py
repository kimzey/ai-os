import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import distill_session as ds


def proj(status, updated):
    return (f"---\nproject: x\npath: /tmp/x\nstatus: {status}\n"
            f"updated: {updated}\ntags: []\n---\n# x\n")


class SetStatusTests(unittest.TestCase):
    def test_rewrites_status_line(self):
        out = ds._set_status(proj("active", "2026-06-01"), "paused")
        self.assertIn("status: paused", out)
        self.assertNotIn("status: active", out)


class AutoPauseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._old = ds.PROJECTS
        ds.PROJECTS = Path(self.tmp.name)

    def tearDown(self):
        ds.PROJECTS = self._old
        self.tmp.cleanup()

    def write(self, name, status, updated):
        f = Path(self.tmp.name) / f"{name}.md"
        f.write_text(proj(status, updated), encoding="utf-8")
        return f

    def test_pauses_stale_active_only(self):
        stale = self.write("stale", "active", "2026-06-01")
        fresh = self.write("fresh", "active", "2026-07-10")
        arch = self.write("arch", "archived", "2026-05-01")
        ds._auto_pause_stale("2026-07-11")
        self.assertIn("status: paused", stale.read_text(encoding="utf-8"))
        self.assertIn("status: active", fresh.read_text(encoding="utf-8"))
        self.assertIn("status: archived", arch.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
