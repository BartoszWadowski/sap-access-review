"""Run from the repository root with python -m unittest -v."""

import csv
from datetime import date
from pathlib import Path
import shutil
import tempfile
import unittest

from review import analyse, evaluate, load_data, review_access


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

    def split_payment_role(self, status="AKTYWNE", person="P005", **overrides):
        accounts = self.read_rows("konta.csv")
        accounts.append(dict(id_konta="U025", id_osoby=person, status=status))
        self.write_rows("konta.csv", accounts)
        roles = self.read_rows("role.csv")
        for r in roles:
            if r["id_konta"] == "U005" and r["rola"] == "Z_PLATNOSC_AKC":
                r.update(id_konta="U025", **overrides)
        self.write_rows("role.csv", roles)

    def test_same_person_can_hold_incompatible_roles_on_different_accounts(self):
        self.split_payment_role()
        findings = [f for f in review_access(self.data, AS_OF) if f["person"] == "P005"]
        self.assertEqual(len(findings), 1)
        f = findings[0]
        self.assertEqual((f["rule"], f["account"], f["company"]), ("SOD", "U005 + U025", "PL01"))
        self.assertIn("(Z_DOSTAWCA_BANK) na U005", f["evidence"])
        self.assertIn("(Z_PLATNOSC_AKC) na U025", f["evidence"])

    def test_blocked_second_account_does_not_contribute(self):
        self.split_payment_role(status="ZABLOKOWANE")
        self.assertEqual(self.accounts("SOD"), ["U020"])

    def test_second_account_role_must_be_current(self):
        self.split_payment_role(wazna_do="2026-12-20")
        self.assertEqual(self.accounts("SOD"), ["U020"])

    def test_split_roles_cannot_cross_companies(self):
        self.split_payment_role(kod_spolki="PL02")
        self.assertEqual(self.accounts("SOD"), ["U020"])

    def test_split_roles_cannot_cross_people(self):
        self.split_payment_role(person="P008")
        self.assertEqual(self.accounts("SOD"), ["U020"])

    def test_many_accounts_and_duplicate_rows_yield_one_conflict(self):
        self.split_payment_role()
        roles = self.read_rows("role.csv")
        roles.append(dict(id_konta="U025", kod_spolki="PL01", rola="Z_DOSTAWCA_BANK",
                          wazna_od="2026-01-01", wazna_do="2026-12-31"))
        self.write_rows("role.csv", list(reversed(roles + roles)))
        self.assertCountEqual(self.accounts("SOD"), ["U005 + U025", "U020"])
        f = next(f for f in review_access(self.data, AS_OF) if f["person"] == "P005")
        self.assertIn("(Z_DOSTAWCA_BANK) na U005, U025.", f["evidence"])

    def test_leaver_findings_and_payment_scopes_remain_per_account(self):
        self.split_payment_role()
        people = self.read_rows("pracownicy.csv")
        for row in people:
            if row["id_osoby"] == "P005":
                row["data_odejscia"] = "2026-12-20"
        self.write_rows("pracownicy.csv", people)
        scopes = [(f["account"], f["payment_scope"]) for f in review_access(self.data, AS_OF)
                  if f["rule"] == "LEAVER" and f["person"] == "P005"]
        self.assertEqual(scopes, [("U005", ""), ("U025", "PL01")])

    def test_multiple_snapshots_reuse_original_data(self):
        data = load_data(self.data)
        for when in (AS_OF, date(2026, 12, 22), date(2026, 12, 20)):
            self.assertEqual(evaluate(data, when), analyse(self.data, when))

    def test_additional_pair_uses_split_accounts_without_affecting_default_rules(self):
        self.split_payment_role()
        data = load_data(self.data)
        default, summary = evaluate(data, AS_OF)
        pairs = {"CHECK02": ("Z_FAKTURA_PODGLAD", "Z_PLATNOSC_AKC")}
        findings, extended_summary = evaluate(data, AS_OF, pairs)
        self.assertEqual(extended_summary, summary)
        self.assertEqual([x for x in findings if x["rule"] != "CHECK02"], default)
        extra = [x["account"] for x in findings if x["rule"] == "CHECK02" and x["person"] == "P005"]
        self.assertEqual(extra, ["U005 + U025"])
        self.assertEqual(evaluate(data, AS_OF)[0], default)

    def test_invalid_pair_cannot_replace_default_rules(self):
        data = load_data(self.data)
        for pairs in ({"SOD": ("X", "Y")}, {"LEAVER": ("X", "Y")}, {"R": ("X", "X")}, {"R": "XY"}):
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                evaluate(data, AS_OF, pairs)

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
