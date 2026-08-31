"""
Basic smoke tests for the database layer.
Run from project root:
    cd desktop && python -m pytest ../tests/ -q
or simply:
    python -m unittest discover -s tests
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

# Make desktop package importable
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "desktop"))

from app.database import Database


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db = Database(self.tmp.name)

    def tearDown(self):
        os.unlink(self.tmp.name)

    def test_authenticate_demo_user(self):
        role = self.db.authenticate("professor", "prof123")
        self.assertEqual(role, "professor")

    def test_authenticate_fail(self):
        role = self.db.authenticate("professor", "wrong")
        self.assertIsNone(role)

    def test_mark_and_list(self):
        rid = self.db.mark_attendance("Ali", "2024-05-01", "Present", "professor")
        self.assertIsInstance(rid, int)
        records = self.db.get_all_attendance()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0][1], "Ali")

    def test_settings_roundtrip(self):
        self.db.save_settings({"language": "فارسی", "theme": "dark"})
        s = self.db.load_settings()
        self.assertEqual(s["language"], "فارسی")


if __name__ == "__main__":
    unittest.main()
