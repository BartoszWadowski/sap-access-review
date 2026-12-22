"""Check the optional population separately from the small dashboard sample."""
import csv
from datetime import date
from pathlib import Path
import tempfile
import unittest

from review import ROOT, analyse, evaluate, load_data
from scale import EXTRA_PAIRS, MONTHS, generate, monthly, write_summary


class ScaleTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)

    def test_full_fixture_matches_published_monthly_results(self):
        generate(self.folder)
        records = list(monthly(self.folder))
        self.assertEqual([r["findings"] for r in records],
                         [91, 158, 223, 266, 311, 327, 344, 376, 398, 399, 400, 421])
        self.assertEqual((records[-1]["multi_account"], records[-1]["people_flagged"]), (55, 407))
        # Counterfactual review with a separate identity for every login.
        base = load_data(self.folder)
        isolated = base._replace(
            owners={account: account for account in base.owners},
            departures={account: base.departures[person] for account, person in base.owners.items()},
        )
        alerts, _ = evaluate(isolated, MONTHS[-1], pairs=EXTRA_PAIRS)
        self.assertEqual(sum(a["rule"] != "LEAVER" for a in alerts), 194)
        self.assertEqual(records[-1]["findings"] - len(alerts), records[-1]["multi_account"])
        output = self.folder / "result.csv"
        write_summary(records, output)
        self.assertEqual(output.read_text(encoding="utf-8"),
                         (ROOT / "reports" / "monthly.csv").read_text(encoding="utf-8"))

    def test_population_is_repeatable_and_isolated(self):
        one, two = self.folder / "one", self.folder / "two"
        for path in (one, two):
            generate(path, people=120, second_accounts=15)
        for file in ("konta.csv", "pracownicy.csv", "role.csv"):
            self.assertEqual((one / file).read_bytes(), (two / file).read_bytes())
        records = list(monthly(one))
        self.assertEqual([r["as_of"] for r in records], [d.isoformat() for d in MONTHS])
        self.assertEqual((records[0]["people"], records[0]["accounts"], records[0]["roles"]),
                         (120, 135, 675))
        with self.assertRaises(FileExistsError):
            generate(one, people=5, second_accounts=1)

    def test_base_rules_match_the_original_entry_point(self):
        generate(self.folder, people=180, second_accounts=30)
        alerts, _ = analyse(self.folder, MONTHS[-1])
        last = list(monthly(self.folder))[-1]
        for rule in ("SOD", "LEAVER"):
            self.assertEqual(sum(a["rule"] == rule for a in alerts), last[rule])

    def test_all_extra_rules_across_logins(self):
        # The second role is valid for just one day on a different login.
        (self.folder / "pracownicy.csv").write_text(
            "id_osoby;dzial;data_odejscia\nP1;Finance;\n", encoding="utf-8")
        (self.folder / "konta.csv").write_text(
            "id_konta;id_osoby;status\nU1;P1;AKTYWNE\nU2;P1;AKTYWNE\nU3;P1;ZABLOKOWANE\n",
            encoding="utf-8")
        rows = ["id_konta;kod_spolki;rola;wazna_od;wazna_do"]
        for left, right in EXTRA_PAIRS.values():
            rows.extend([f"U1;PL01;{left};2026-01-01;2026-12-31",
                         f"U2;PL01;{right};2026-03-31;2026-03-31",
                         f"U2;PL02;{right};2026-01-01;2026-12-31",
                         f"U3;PL01;{right};2026-01-01;2026-12-31"])
        (self.folder / "role.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
        records = list(monthly(self.folder))
        self.assertEqual([r["findings"] for r in records], [0, 0, 8] + [0] * 9)
        self.assertEqual(records[2]["people_flagged"], 1)
        self.assertEqual(records[2]["multi_account"], 8)
        self.assertTrue(all(records[2][rule] == 1 for rule in EXTRA_PAIRS))
        self.assertFalse(analyse(self.folder, date(2026, 3, 31))[0])

    def test_inconsistent_population_rejected(self):
        with self.assertRaises(ValueError):
            generate(self.folder, people=4, second_accounts=5)

    def test_csv_totals_match_recomputed_summary(self):
        generate(self.folder, people=200, second_accounts=10)
        output = self.folder / "monthly.csv"
        write_summary(list(monthly(self.folder)), output)
        with output.open(encoding="utf-8", newline="") as stream:
            records = list(csv.DictReader(stream))
        self.assertEqual(len(records), 12)
        for row in records:
            total = sum(int(row[key]) for key in ("LEAVER", "SOD", *EXTRA_PAIRS))
            self.assertEqual(int(row["findings"]), total)
            self.assertLessEqual(int(row["people_flagged"]), total)
            self.assertLessEqual(int(row["multi_account"]), total - int(row["LEAVER"]))
