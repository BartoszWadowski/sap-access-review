"""Check the control register, its links to SAP and the offline dashboard."""

import csv
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from portfolio import read_controls, render, snapshot, case_study


ROOT = Path(__file__).resolve().parents[1]


class PortfolioTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = shutil.copytree(ROOT / "data", Path(folder.name) / "data")
        self.path = self.data / "controls.csv"
        with self.path.open(encoding="utf-8-sig", newline="") as stream:
            self.rows = {r["ControlID"]: r for r in csv.DictReader(stream)}

    def save(self):
        with self.path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=self.rows["T01"].keys())
            writer.writeheader()
            writer.writerows(self.rows.values())

    def test_control_populations_and_overlap(self):
        rows = read_controls(self.path)
        self.assertEqual(len(rows), 12)
        verified = {c["ControlID"] for c in rows if c["Status"] == "Verified"}
        overdue = {c["ControlID"] for c in rows if c["Late"] > 0}
        gaps = {c["ControlID"] for c in rows if c["Evidence"] != "Current"}
        high = {c["ControlID"] for c in rows if c["Priority"] == "High"}
        self.assertEqual(verified, {"T01", "T07", "T10", "T12"})
        self.assertEqual(overdue, {"T02", "T03", "T06", "T09"})
        self.assertEqual(gaps, {"T02", "T03", "T04", "T06"})
        self.assertEqual(len(gaps | overdue), 5)
        self.assertEqual(high & overdue, {"T02", "T06"})

    def test_findings_link_to_two_controls(self):
        result = snapshot(self.data)
        self.assertCountEqual(
            [(a["control"], a["account"]) for a in result["alerts"]],
            [("T06", "U007"), ("T06", "U018"), ("T11", "U005"), ("T11", "U020")],
        )

    def test_snapshot_date_drives_deadlines_and_role_validity(self):
        current = {c["ControlID"]: c for c in read_controls(self.path)}
        self.assertEqual(current["T04"]["Late"], 0)  # Due on the review date.
        self.assertEqual(current["T01"]["Late"], 0)  # Already verified.
        for row in self.rows.values():
            row["AsOf"] = "2026-12-22"
        self.save()
        result = snapshot(self.data)
        later = {c["ControlID"]: c for c in result["controls"]}
        self.assertEqual(later["T04"]["Late"], 1)
        self.assertEqual(later["T05"]["Late"], 0)
        self.assertEqual(result["summary"]["as_of"], "2026-12-22")
        self.assertCountEqual([a["account"] for a in result["alerts"]], ["U005", "U007", "U018"])

    def test_only_a_pass_with_current_evidence_closes_a_control(self):
        self.rows["T02"]["TestResult"] = "Pass"  # Missing evidence.
        self.rows["T04"]["TestResult"] = "Pass"  # Expired evidence.
        self.save()
        rows = {c["ControlID"]: c for c in read_controls(self.path)}
        for key in ("T02", "T04", "T05", "T11"):
            self.assertEqual(rows[key]["Status"], "Open")
        self.assertEqual(rows["T02"]["Late"], 5)

    def test_inconsistent_register_rejected(self):
        for change in (
            {"AsOf": "2026-12-20"},
            {"ControlID": "t02"},
            {"ControlID": " T02 "},
            {"Reference": ""},
            {"Evidence": "Missing"},
            {"DueDate": "2026-02-29"},
            {"TestResult": "Approved"},
            {"Owner": " "},
        ):
            with self.subTest(change=change):
                original = self.rows["T01"]
                self.rows["T01"] = original | change
                self.save()
                self.rows["T01"] = original
                with self.assertRaises(ValueError):
                    read_controls(self.path)

    def test_access_findings_prevent_premature_closure(self):
        self.rows["T11"]["TestResult"] = "Pass"
        self.save()
        with self.assertRaisesRegex(ValueError, "T11"):
            snapshot(self.data)

    def test_access_findings_require_a_matching_control(self):
        del self.rows["T06"]
        self.save()
        with self.assertRaisesRegex(ValueError, "T06"):
            snapshot(self.data)

    def test_embedded_json_round_trip(self):
        result = snapshot(self.data)
        result["controls"][0]["Action"] = 'Zażółć "</script><p>example</p>"'
        page = render(result)
        payload = page.split('id="snapshot">', 1)[1].split("</script>", 1)[0]
        self.assertNotIn("<", payload)
        self.assertEqual(json.loads(payload), result)

    def test_dashboard_matches_current_inputs(self):
        self.assertEqual((ROOT / "index.html").read_text(encoding="utf-8"),
                         render(case_study(self.data)))
