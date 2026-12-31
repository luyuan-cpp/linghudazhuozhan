from pathlib import Path
import gzip
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "deploy"))
from state_backup import restore, snapshot


class Restore(unittest.TestCase):
    def test_round_trip_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            state = Path(d) / "state.json"
            backups = Path(d) / "backups"
            original = b'{"users":[{"user_id":"u1"}],"processed_receipts":["r1"],"settled_rooms":["s1"]}'
            state.write_bytes(original)
            archive = snapshot(state, backups)
            state.write_bytes(b"broken")
            restore(archive, state, backups)
            self.assertEqual(state.read_bytes(), original)
            self.assertEqual(next(backups.glob("*.saved")).read_bytes(), b"broken")
            archive.write_bytes(gzip.compress(original.replace(b"u1", b"u2")))
            with self.assertRaises(ValueError):
                restore(archive, state, backups)
            self.assertEqual(state.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
