"""End-to-end tests for the CLI and the two portable reports."""

import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = shutil.copytree(ROOT / 'data', self.root / 'data')
        self.out = self.root / 'results'

    def command(self):
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "review.py"), "--data", "data",
             "--out", "results", "--as-of", "2026-12-21"],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8"
        )

    def test_both_reports_contain_evidence(self):
        run = self.command()
        self.assertEqual(run.returncode, 0, run.stderr)
        html = (self.out / 'raport.html').read_text(encoding="utf-8")
        with (self.out / 'alerty.csv').open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream, delimiter=";"))
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertIn(row['konto'], html)
            self.assertIn(row['dowod'], html)
            self.assertTrue(row['dowod_zamkniecia'])

    def test_no_alerts(self):
        path = self.data / 'konta.csv'
        path.write_text(path.read_text(encoding='utf-8-sig').replace('AKTYWNE', 'ZABLOKOWANE'),
                        encoding='utf-8-sig')
        run = self.command()
        self.assertEqual(run.returncode, 0, run.stderr)
        html = (self.out / 'raport.html').read_text(encoding="utf-8")
        self.assertIn('<section hidden>', html)
        self.assertNotIn('<tr data-rule', html)
        self.assertEqual(len((self.out / 'alerty.csv').read_text(encoding='utf-8-sig').splitlines()), 1)

    def test_broken_input_does_not_create_reports(self):
        (self.data / 'role.csv').write_text('inna_kolumna\n', encoding='utf-8')
        self.assertNotEqual(self.command().returncode, 0)
        self.assertFalse(self.out.exists())
