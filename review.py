"""Review a fictional SAP access snapshot using only the Python standard library."""

import argparse
import csv
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import NamedTuple

from reporting import write_reports

ROOT = Path(__file__).resolve().parent
REFERENCE_DAY = date(2026, 12, 21)
BANK = "Z_DOSTAWCA_BANK"
PAYMENT = "Z_PLATNOSC_AKC"


def rows(folder, name, columns):
    """Stop on incomplete input rather than produce a misleading clean report."""
    with (folder / name).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter=";", strict=True)
        if sorted(reader.fieldnames or []) != sorted(columns.split()):
            raise ValueError(f"{name}: sprawdź nazwy kolumn w README.pl.md")
        for record in reader:
            if None in record or None in record.values():
                raise ValueError(f"{name}, wiersz {reader.line_num}: błędna liczba pól")
            row = {key: value.strip() for key, value in record.items()}
            for key, value in row.items():
                if key != "data_odejscia" and not value:
                    raise ValueError(f"{name}, wiersz {reader.line_num}: brak pola {key}")
                if key.startswith("id_") or key in ("kod_spolki", "rola"):
                    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", value):
                        raise ValueError(f"{name}, wiersz {reader.line_num}: błędne pole {key}")
            yield row


def day(value):
    parsed = date.fromisoformat(value)
    if value != parsed.isoformat():
        raise ValueError(f"Oczekiwano daty RRRR-MM-DD, otrzymano {value!r}")
    return parsed


class AccessData(NamedTuple):
    departures: dict[str, date | None]
    owners: dict[str, str]
    active: set[str]
    assignments: list[tuple[str, str, str, date, date]]


def load_data(data_dir: Path) -> AccessData:
    """Validate all source rows once so monthly evaluations share the same inputs."""
    departures = {}
    for p in rows(data_dir, "pracownicy.csv", "id_osoby dzial data_odejscia"):
        person = p["id_osoby"]
        if person in departures:
            raise ValueError(f"Powtórzony pracownik {person}")
        departures[person] = day(p["data_odejscia"]) if p["data_odejscia"] else None

    owners = {}
    active = set()
    for a in rows(data_dir, "konta.csv", "id_konta id_osoby status"):
        account, person = a["id_konta"], a["id_osoby"]
        if person not in departures or account in owners:
            raise ValueError(f"{account}: nieznana osoba lub powtórzone konto")
        owners[account] = person
        if a["status"] == "AKTYWNE":
            active.add(account)
        elif a["status"] != "ZABLOKOWANE":
            raise ValueError(f"{account}: nieznany status konta")

    assignments = []
    for r in rows(data_dir, "role.csv", "id_konta kod_spolki rola wazna_od wazna_do"):
        account = r["id_konta"]
        if account not in owners:
            raise ValueError(f"Przypisanie roli do nieznanego konta {account}")
        start, end = day(r["wazna_od"]), day(r["wazna_do"])
        if start > end:
            raise ValueError(f"{account}: odwrócony zakres dat ważności roli")
        assignments.append((account, r["kod_spolki"], r["rola"], start, end))
    if not departures or not owners or not assignments:
        raise ValueError("Brak danych w co najmniej jednym pliku wejściowym")
    return AccessData(departures, owners, active, assignments)


def evaluate(data: AccessData, as_of: date, pairs: dict[str, tuple[str, str]] | None = None):
    """Check LEAVER, SOD and any additional named incompatible role pairs."""
    departures, owners, active, assignments = data
    rules = {"SOD": (BANK, PAYMENT)}
    for code, pair in (pairs or {}).items():
        if not code or code in {"LEAVER", "SOD"}:
            raise ValueError(f"Zastrzeżony lub pusty kod reguły {code!r}")
        if (not isinstance(pair, (list, tuple)) or len(pair) != 2 or pair[0] == pair[1]
                or not all(isinstance(role, str) and role.strip() for role in pair)):
            raise ValueError(f"Reguła {code} wymaga dwóch różnych ról")
        rules[code] = pair
    relevant = {role for pair in rules.values() for role in pair}
    # Keep the originating accounts for each role within a person/company pair.
    rights = defaultdict(lambda: defaultdict(set))
    payment_scope = defaultdict(set)
    for account, company, role, start, end in assignments:
        if account in active and start <= as_of <= end and role in relevant:
            rights[owners[account], company][role].add(account)
            if role == PAYMENT:
                payment_scope[account].add(company)

    alerts = []
    # LEAVER checks accounts, even if they have no roles.
    for account in sorted(active):
        person = owners[account]
        last_day = departures[person]
        if last_day and last_day < as_of:
            scope = ", ".join(sorted(payment_scope[account]))
            evidence = f"Ostatni dzień pracy {last_day.isoformat()}. Konto aktywne."
            if scope:
                evidence += f" Rola zatwierdzania płatności ({scope})."
            alerts.append(dict(rule="LEAVER", account=account, person=person, company="",
                               last_day=last_day.isoformat(), payment_scope=scope, evidence=evidence))

    # One conflict per rule, person and company, even when roles span many accounts.
    for (person, company), roles in sorted(rights.items()):
        for code, (first, second) in rules.items():
            if first not in roles or second not in roles:
                continue
            accounts = " + ".join(sorted(roles[first] | roles[second]))
            labels = ("Zmiana rachunku", "Zatwierdzanie płatności") if code == "SOD" else ("Rola", "Rola")
            evidence = (f"{labels[0]} ({first}) na {', '.join(sorted(roles[first]))}. "
                        f"{labels[1]} ({second}) na {', '.join(sorted(roles[second]))}.")
            alerts.append(dict(rule=code, account=accounts, person=person,
                               company=company, evidence=evidence))

    summary = dict(people=len(departures), accounts=len(owners), active=len(active),
                   roles=len(assignments), as_of=as_of.isoformat())
    return alerts, summary


def analyse(data_dir: Path, as_of: date):
    """Both the reports and the test API use the same validated snapshot."""
    return evaluate(load_data(data_dir), as_of)


def review_access(data_dir: Path, as_of: date) -> list[dict[str, str]]:
    """Return LEAVER per active account and SOD per person/company pair."""
    return analyse(data_dir, as_of)[0]


def main():
    parser = argparse.ArgumentParser(description="Przegląd dostępów w symulacji SAP")
    parser.add_argument("--data", type=Path, default=ROOT / "data", help="katalog wejściowy")
    parser.add_argument("--out", type=Path, default=ROOT / "reports", help="katalog wyników")
    parser.add_argument("--as-of", type=day, default=REFERENCE_DAY, help="dzień analizy RRRR-MM-DD")
    args = parser.parse_args()
    try:
        alerts, summary = analyse(args.data, args.as_of)
        write_reports(args.out, alerts, summary)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(f"{args.as_of} | liczba alertów: {len(alerts)} | raporty: {args.out}")


if __name__ == "__main__":
    main()
