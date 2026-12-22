"""Integration boundaries between the review, the larger register and the study."""
import csv
from pathlib import Path
import tempfile
import shutil
import unittest

from portfolio import ROOT, case_study


class StudyTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.data = shutil.copytree(ROOT / "data", Path(work.name) / "data")

    def test_scopes_and_retest(self):
        study = case_study(self.data)
        scope = study['controls'] + study['extra']
        self.assertEqual(len(scope), 30)
        self.assertEqual(len(set(c['ControlID'] for c in scope)), 30)
        self.assertEqual(sum(c['Status'] == 'Verified' for c in scope), 14)
        self.assertEqual(sum(bool(c['Late']) for c in scope), 8)
        self.assertEqual(sum(c['Evidence'] != 'Current' for c in scope), 9)
        self.assertEqual(len(study['alerts']), 4)
        self.assertEqual(sum(f['status'] == 'Closed' for f in study['retest']), 1)
        self.assertEqual(len(study['months']), 12)

    def test_registers_cannot_reuse_ids(self):
        p = self.data / 'extra_controls.csv'
        p.write_text(p.read_text(encoding="utf-8").replace("T13,", "t01,"), encoding="utf-8")
        with self.assertRaises(ValueError):
            case_study(self.data)

    def test_reject_incomplete_or_inconsistent_monthly_figures(self):
        monthly = self.data / "trial.csv"
        with (ROOT / 'reports/monthly.csv').open(encoding="utf-8", newline="") as src:
            rows = list(csv.reader(src))
        for trial in (rows[:-1], rows[:-1] + [rows[-1][:-1] + ["1000"]]):
            with monthly.open("w", newline="", encoding="utf-8") as dst:
                csv.writer(dst).writerows(trial)
            with self.assertRaises(ValueError):
                case_study(self.data, monthly)

    def test_two_snapshots_cannot_be_mixed(self):
        for name in ('controls.csv','extra_controls.csv'):
            path=self.data/name
            path.write_text(path.read_text(encoding="utf-8").replace(",2026-12-21\n",",2026-12-22\n"),encoding="utf-8")
        with self.assertRaises(ValueError):
            case_study(self.data)
