"""Run from the repository root with python -m unittest -v."""

import csv
from datetime import date
from pathlib import Path
import shutil
import tempfile
import unittest

from review import review_access


SEED = Path(__file__).resolve().parents[1] / "data"
AS_OF = date(2026, 12, 21)


class AccessReviewTests(unittest.TestCase):
    def setUp(self):
        # Each test works on its own copy of the fictional exports.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = shutil.copytree(SEED, Path(folder.name) / "data")

    def read_rows(self, name):
        with (self.data / name).open(encoding="utf-8-sig", newline="") as file:
            return list(csv.DictReader(file, delimiter=";"))

    def write_rows(self, name, rows):
        with (self.data / name).open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0].keys(), delimiter=";")
            writer.writeheader()
            writer.writerows(rows)

    def accounts(self, rule, day=AS_OF):
        findings = review_access(self.data, day)
        return [f["account"] for f in findings if f["rule"] == rule]

    def test_exact_findings_and_evidence(self):
        findings = review_access(self.data, AS_OF)
        keys = [(f["rule"], f["person"], f["account"], f["company"]) for f in findings]
        self.assertCountEqual(keys, [
            ("LEAVER", "P007", "U007", ""),
            ("LEAVER", "P018", "U018", ""),
            ("SOD", "P005", "U005", "PL01"),
            ("SOD", "P020", "U020", "PL02"),
        ])
        for finding in findings:
            self.assertTrue(finding["evidence"].strip())

    def test_departure_is_the_last_working_day(self):
        self.assertNotIn("U007", self.accounts("LEAVER", date(2026, 12, 11)))
        self.assertIn("U007", self.accounts("LEAVER", date(2026, 12, 12)))

    def test_blocked_account_is_excluded_from_both_rules(self):
        # U003 belongs to a former employee and has both roles.
        for rule in ("LEAVER", "SOD"):
            self.assertNotIn("U003", self.accounts(rule))

    def test_roles_in_different_companies_do_not_conflict(self):
        conflicts = self.accounts("SOD")
        self.assertNotIn("U009", conflicts)
        self.assertNotIn("U022", conflicts)

    def test_two_conflicts_on_same_account_are_reported_by_company(self):
        rows = self.read_rows("role.csv")
        for role in ("Z_DOSTAWCA_BANK", "Z_PLATNOSC_AKC"):
            rows.append(dict(id_konta="U005", kod_spolki="PL02", rola=role,
                             wazna_od="2026-01-01", wazna_do="2026-12-31"))
        self.write_rows("role.csv", rows)
        findings = review_access(self.data, AS_OF)
        companies = [f["company"] for f in findings if f["account"] == "U005"]
        self.assertCountEqual(companies, ["PL01", "PL02"])

    def test_role_end_is_inclusive(self):
        self.assertIn("U020", self.accounts("SOD", AS_OF))
        self.assertNotIn("U020", self.accounts("SOD", date(2026, 12, 22)))
        self.assertNotIn("U011", self.accounts("SOD", AS_OF))

    def test_future_role_only_counts_from_its_start_date(self):
        self.assertNotIn("U015", self.accounts("SOD", AS_OF))
        self.assertIn("U015", self.accounts("SOD", date(2026, 12, 23)))

    def test_leaver_without_roles_still_has_an_active_account(self):
        rows = self.read_rows("role.csv")
        self.write_rows("role.csv", [r for r in rows if r["id_konta"] != "U007"])
        self.assertIn("U007", self.accounts("LEAVER"))
        leavers = {f["account"]: f["payment_scope"] for f in review_access(self.data, AS_OF)
                   if f["rule"] == "LEAVER"}
        self.assertEqual(leavers, {"U007": "", "U018": "PL02"})

    def test_leaver_payment_scope_excludes_expired_role(self):
        rows = self.read_rows("role.csv")
        for r in rows:
            if r["id_konta"] == "U018" and r["rola"] == "Z_PLATNOSC_AKC":
                r["wazna_do"] = "2026-12-20"
        self.write_rows("role.csv", rows)
        leavers = {f["account"]: f["payment_scope"] for f in review_access(self.data, AS_OF)
                   if f["rule"] == "LEAVER"}
        self.assertEqual(leavers, {"U007": "PL01", "U018": ""})

    def test_role_for_unknown_account_is_invalid(self):
        rows = self.read_rows("role.csv")
        rows[0]["id_konta"] = "U999"
        self.write_rows("role.csv", rows)
        with self.assertRaises(ValueError):
            review_access(self.data, AS_OF)

    def test_reversed_role_dates_are_invalid(self):
        rows = self.read_rows("role.csv")
        rows[0]["wazna_od"] = "2026-12-22"
        rows[0]["wazna_do"] = "2026-12-21"
        self.write_rows("role.csv", rows)
        with self.assertRaises(ValueError):
            review_access(self.data, AS_OF)

    def test_duplicate_account_is_invalid(self):
        rows = self.read_rows("konta.csv")
        self.write_rows("konta.csv", rows + [rows[0]])
        with self.assertRaises(ValueError):
            review_access(self.data, AS_OF)

    def test_duplicate_roles_do_not_duplicate_findings(self):
        rows = self.read_rows("role.csv")
        self.write_rows("role.csv", rows + rows)
        self.assertCountEqual(self.accounts("SOD"), ["U005", "U020"])


if __name__ == "__main__":
    unittest.main()
