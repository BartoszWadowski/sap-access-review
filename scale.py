"""Generate and review a separate, reproducible synthetic access population."""
import calendar
import csv
from collections import Counter
from datetime import date
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import perf_counter

from review import BANK, PAYMENT, ROOT, evaluate, load_data

# These role names and incompatibilities are specific to this fictional organisation.
EXTRA_PAIRS = {
    "PO": ("Z_PO_CREATE", "Z_PO_RELEASE"),
    "JOURNAL": ("Z_JOURNAL_POST", "Z_JOURNAL_APPROVE"),
    "REFUND": ("Z_REFUND_REQUEST", "Z_REFUND_RELEASE"),
    "INVOICE": ("Z_INVOICE_ENTER", "Z_INVOICE_APPROVE"),
    "CREDIT": ("Z_CREDIT_CHANGE", "Z_CREDIT_APPROVE"),
    "INVENTORY": ("Z_STOCK_ADJUST", "Z_STOCK_SIGNOFF"),
    "PAYROLL": ("Z_PAYEE_MAINTAIN", "Z_PAYROLL_RELEASE"),
    "ACCESS": ("Z_ROLE_ASSIGN", "Z_ACCESS_CERTIFY"),
}
READ_ONLY = ("Z_VIEW_COST", "Z_VIEW_ORDERS", "Z_REPORT_GL", "Z_VIEW_TAX", "Z_VIEW_MASTER")
MONTHS = tuple(date(2026, m, calendar.monthrange(2026, m)[1]) for m in range(1, 13))


def generate(folder: Path, people=9500, second_accounts=500):
    """Write three disposable extracts. Fail if they already exist."""
    if not 0 <= second_accounts <= people or people < 1:
        raise ValueError("Invalid population")
    rng = Random(202612)
    pairs = [(BANK, PAYMENT), *EXTRA_PAIRS.values()]
    folder.mkdir(exist_ok=True, parents=True)
    with (
        (folder / "pracownicy.csv").open("x", encoding="utf-8", newline="") as people_file,
        (folder / "konta.csv").open("x", encoding="utf-8", newline="") as login_file,
        (folder / "role.csv").open("x", encoding="utf-8", newline="") as role_file,
    ):
        staff, accounts, roles = [csv.writer(f, delimiter=";") for f in (people_file, login_file, role_file)]
        staff.writerow(["id_osoby", "dzial", "data_odejscia"])
        accounts.writerow(["id_konta", "id_osoby", "status"])
        roles.writerow(["id_konta", "kod_spolki", "rola", "wazna_od", "wazna_do"])
        for n in range(1, people + 1):
            person = f"P{n:05}"
            month = rng.randint(1, 12)
            departure = date(2026, month, 15) if rng.random() < 0.02 else ""
            staff.writerow([person, f"Dept{n % 14:02}", departure])
            company = rng.randint(1, 8)
            left, right = pairs[(n - 1) % len(pairs)]
            dual = n <= second_accounts
            # Same-login and multi-login cases. Some pairs deliberately span two companies.
            candidate = rng.random() < (0.50 if dual else 0.10)
            other_company = company % 8 + 1 if rng.random() < 0.20 else company
            start = rng.randint(1, 12)
            end = min(12, start + rng.randint(0, 5))
            logins = [n, people + n] if dual else [n]
            for login in logins:
                account = f"U{login:05}"
                state = "ZABLOKOWANE" if rng.random() < 0.04 else "AKTYWNE"
                accounts.writerow([account, person, state])
                assigned = 0
                if login == logins[0]:
                    roles.writerow([account, f"PL{company:02}", left, "2026-01-01", "2026-12-31"])
                    assigned += 1
                if candidate and login == logins[-1]:
                    roles.writerow([account, f"PL{other_company:02}", right,
                                    date(2026, start, 1), MONTHS[end - 1]])
                    assigned += 1
                for role in READ_ONLY[:5 - assigned]:
                    roles.writerow([account, f"PL{company:02}", role, "2026-01-01", "2026-12-31"])


def monthly(folder: Path):
    """Reuse the validated exports for all 12 month ends."""
    data = load_data(folder)
    for as_of in MONTHS:
        alerts, summary = evaluate(data, as_of, pairs=EXTRA_PAIRS)
        totals = Counter(a["rule"] for a in alerts)
        yield {
            "as_of": as_of.isoformat(),
            **{key: summary[key] for key in ("people", "accounts", "active", "roles")},
            **{rule: totals[rule] for rule in ("LEAVER", "SOD", *EXTRA_PAIRS)},
            "multi_account": sum(" + " in a["account"] for a in alerts),
            "people_flagged": len({a["person"] for a in alerts}),
            "findings": len(alerts),
        }


def write_summary(records, output: Path):
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def main():
    before = perf_counter()
    with TemporaryDirectory() as work:
        folder = Path(work)
        generate(folder)
        generated = perf_counter()
        records = list(monthly(folder))
    write_summary(records, ROOT / "reports" / "monthly.csv")
    print(f"Generated extracts in {generated - before:.2f}s. "
          f"Reviewed and exported {len(records)} month ends in {perf_counter() - generated:.2f}s.")
    print("Final month", records[-1])


if __name__ == "__main__":
    main()
