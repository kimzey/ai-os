import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import distill_session as ds


class PruneMarkersTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._old = ds.DISTILLED
        ds.DISTILLED = Path(self.tmp.name)

    def tearDown(self):
        ds.DISTILLED = self._old
        self.tmp.cleanup()

    def touch(self, name, age_days):
        f = Path(self.tmp.name) / name
        f.write_text("x", encoding="utf-8")
        old = time.time() - age_days * 86400
        os.utime(f, (old, old))
        return f

    def test_prunes_only_old_markers(self):
        old = self.touch("session-old", 90)
        fresh = self.touch("session-fresh", 5)
        pending = self.touch("onboard-pending.json", 90)
        ds._prune_markers(days=60)
        self.assertFalse(old.exists())
        self.assertTrue(fresh.exists())
        self.assertTrue(pending.exists())


if __name__ == "__main__":
    unittest.main()
