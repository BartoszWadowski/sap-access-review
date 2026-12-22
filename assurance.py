"""Reconcile initial findings with same-day, independently recorded evidence."""
import csv
from datetime import datetime, timedelta
from pathlib import Path

from review import ROOT, evaluate, load_data

START = datetime(2026, 12, 21, 8)
RETEST = START.replace(hour=14)
FIELDS = "account person rule company status before after owner ticket evidence decision".split()


def read(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, strict=True))


def one(rows, **key):
    matches = [r for r in rows if all(r.get(k) == v for k, v in key.items())]
    return matches[0] if len(matches) == 1 else None


def stamp(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M")


def valid_export(records, owners):
    """Missing or duplicated rows cannot be treated as evidence of account removal."""
    return (len(records) == len(owners)
            and {r.get("account"): r.get("person") for r in records} == owners
            and len({r.get("export") for r in records}) == 1
            and all(r.get("export") and r.get("captured_at") == RETEST.isoformat(timespec="minutes")
                    and r.get("status") in {"AKTYWNE", "ZABLOKOWANE"} for r in records))


def confirmed(finding, account, ticket, activity):
    """Require identity, reference and time alignment across three evidence sources."""
    try:
        last_day = finding["last_day"]
        lock = stamp(ticket["locked_at"])
        reviewed = one(activity, review_id=ticket["review_id"])
        return (account["status"] == "ZABLOKOWANE"
                and ticket["hr_last_day"] == last_day
                and ticket["lock_ref"] and ticket["lock_ref"] == account["lock_ref"]
                and ticket["review_id"] and reviewed
                and all(reviewed[k] == ticket[k] for k in ("account", "person", "ticket"))
                and ticket["operator"] and reviewed["reviewer"]
                and ticket["operator"] != reviewed["reviewer"]
                and reviewed["sign_ins"] == reviewed["payment_approvals"] == "0"
                and stamp(reviewed["covered_from"]) == datetime.fromisoformat(last_day) + timedelta(days=1)
                and START < stamp(ticket["opened_at"]) <= lock <= stamp(reviewed["covered_to"])
                <= stamp(reviewed["reviewed_at"]) <= RETEST)
    except (TypeError, ValueError, KeyError):
        return False


def assess(folder: Path):
    original = load_data(folder)
    findings, _ = evaluate(original, START.date())
    path = folder / "retest"
    accounts = read(path / "accounts.csv")
    tickets = read(path / "tickets.csv")
    activity = read(path / "activity.csv")
    complete = valid_export(accounts, original.owners)
    results = []
    for finding in findings:
        identity = {k: finding[k] for k in FIELDS[:4]}
        ticket = one(tickets, **identity)
        if ticket and (not ticket.get("ticket") or not ticket.get("owner")
                       or not one(tickets, ticket=ticket["ticket"])):
            ticket = None
        account = one(accounts, account=finding["account"]) if complete else None
        leaver = finding["rule"] == "LEAVER"
        closed = bool(leaver and account and ticket and confirmed(finding, account, ticket, activity))
        likelihood = 4 if leaver else 3
        impact = 5 if not leaver or finding["payment_scope"] else 3
        evidence = f"{START:%Y-%m-%d %H:%M} / "
        if closed:
            log = one(activity, review_id=ticket["review_id"])
            evidence += (f"{ticket['lock_ref']} at {ticket['locked_at'][11:]}. "
                         f"{log['review_id']} at {log['reviewed_at'][11:]} shows no sign-ins or "
                         f"payment approvals since {log['covered_from'][:10]} through {log['covered_to'][11:]}. "
                         f"{account['export']} confirms lock at {RETEST:%H:%M}.")
            decision = "Close this account finding. Reassess T06 across all leavers."
        elif leaver:
            if account and account["status"] == "AKTYWNE":
                evidence += f"Last day {finding['last_day']}. {account['export']} still active at {RETEST:%H:%M}."
            else:
                evidence += "The 14:00 retest lacks a complete matching lock and activity evidence trail."
            decision = "Keep T06 open. Escalate to IAM for a verified lock and independent activity review."
        else:
            evidence += f"Conflicting roles in {finding['company']}. No replacement role export by 14:00."
            decision = "Keep T11 open. Obtain revised roles and review transactions during the overlap."
        results.append(dict(**identity, status="Closed" if closed else "Open",
                            before=likelihood * impact, after=(1 if closed else likelihood) * impact,
                            owner=ticket["owner"] if ticket else "Unassigned",
                            ticket=ticket["ticket"] if ticket else "Missing",
                            evidence=evidence, decision=decision))
    return results


if __name__ == "__main__":
    results = assess(ROOT / "data")
    target = ROOT / "reports" / "retest.csv"
    target.parent.mkdir(exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    print(f"{len(results)} findings | {sum(r['status'] == 'Open' for r in results)} still open")
