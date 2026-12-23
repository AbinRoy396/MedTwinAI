import tempfile
import unittest
from pathlib import Path

from scripts.v32_lock import reserve


class Confirmation(unittest.TestCase):
    def test_fail_closed(self):
        fields = "cohort weights preprocessing thresholds endpoint metrics subgroups authorization code"
        p = dict.fromkeys(fields.split(), "a"*64)
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            for observed, keys in [(dict(p, weights="b"*64), {"new"}), (p, set()), (p, {"old"})]:
                with self.assertRaises(ValueError):
                    reserve(path, p, observed, {"old"}, keys)
            reserve(path, p, p, {"old"}, {"new"})
            updated = dict(p, weights="b"*64)
            with self.assertRaises(FileExistsError):
                reserve(path, updated, updated, {"old"}, {"new"})
            self.assertNotIn("new", next(path.iterdir()).read_text())
