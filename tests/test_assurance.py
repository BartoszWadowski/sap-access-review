"""Reconcile evidence against the unmodified morning export."""
import csv
import shutil
import tempfile
import unittest
from pathlib import Path

from assurance import FIELDS, ROOT, assess


class AssuranceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = shutil.copytree(ROOT / "data", Path(temp.name) / "data")

    def reviewed(self):
        return {r["account"]: r for r in assess(self.folder)}

    def test_scored_retest_keeps_t06_open(self):
        rows = self.reviewed()
        self.assertEqual(len(rows), 4)
        self.assertEqual(set(rows["U018"]), set(FIELDS))
        scores = {k: (r["before"], r["after"], r["status"]) for k, r in rows.items()}
        self.assertEqual(scores, {"U007": (20, 20, "Open"), "U018": (20, 5, "Closed"),
                                  "U005": (15, 15, "Open"), "U020": (15, 15, "Open")})
        self.assertIn("T06 open", rows["U007"]["decision"])
        for ref in ("LOCK-018", "LOG-018", "EXP-1400"):
            self.assertIn(ref, rows["U018"]["evidence"])

    def test_missing_source_cannot_imply_closure(self):
        for name in ("tickets", "activity", "accounts"):
            with self.subTest(name=name):
                path = self.folder / "retest" / f"{name}.csv"
                path.unlink()
                self.assertEqual(self.reviewed()["U018"]["status"], "Open")
                shutil.copy(ROOT / "data" / "retest" / path.name, path)

    def test_mismatch_prevents_score_reduction(self):
        for name, changes in [
            ("accounts", {"account": "U999"}), ("accounts", {"status": "AKTYWNE"}),
            ("accounts", {"person": "P007"}), ("accounts", {"lock_ref": "LOCK-007"}),
            ("accounts", {"captured_at": "2026-12-20T14:00"}),
            ("tickets", {"hr_last_day": "2026-12-03"}), ("tickets", {"locked_at": "2026-12-21T07:50"}),
            ("tickets", {"ticket": "IAM-007"}), ("activity", {"ticket": "IAM-007"}),
            ("activity", {"covered_from": "2026-12-02T00:00"}),
            ("activity", {"covered_to": "2026-12-21T10:14"}),
            ("activity", {"reviewer": "IAM01"}), ("activity", {"sign_ins": "1"}),
            ("activity", {"payment_approvals": "1"}), ("activity", {"reviewed_at": "2026-12-21T14:01"}),
        ]:
            with self.subTest(name=name, changes=changes):
                path = self.folder / "retest" / f"{name}.csv"
                source = ROOT / "data" / "retest" / path.name
                with source.open(encoding="utf-8", newline="") as src:
                    records = list(csv.DictReader(src))
                next(r for r in records if r["account"] == "U018").update(changes)
                with path.open("w", encoding="utf-8", newline="") as dst:
                    writer = csv.DictWriter(dst, fieldnames=records[0].keys())
                    writer.writeheader()
                    writer.writerows(records)
                result = self.reviewed()["U018"]
                self.assertEqual((result["status"], result["after"]), ("Open", 20))
                shutil.copy(source, path)


if __name__ == "__main__":
    unittest.main()
