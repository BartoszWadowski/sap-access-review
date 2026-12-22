"""Generate an offline control tracker and connect two checks to SAP findings."""
import csv
from collections import Counter
import json
from pathlib import Path
from review import ROOT, analyse, day

FIELDS = ("ControlID Area Control Owner Priority Evidence TestResult "
          "DueDate Action Reference AsOf").split()
LINK = {"LEAVER": "T06", "SOD": "T11"}


def read_controls(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("Invalid controls.csv header")
        controls = list(reader)
    ids = set()
    for c in controls:
        if None in c or any(not c[k] or not c[k].strip() for k in FIELDS if k != "Reference"):
            raise ValueError("Incomplete control record")
        if c["ControlID"] != c["ControlID"].strip():
            raise ValueError("Unexpected whitespace in control ID")
        key = c["ControlID"].casefold()
        if key in ids:
            raise ValueError(f"Duplicate control ID: {key}")
        ids.add(key)
        for field, permitted in (
            ("Priority", {"High", "Medium", "Low"}),
            ("TestResult", {"Pass", "Fail", "Pending"}),
            ("Evidence", {"Current", "Missing", "Expired"}),
        ):
            if c[field] not in permitted:
                raise ValueError(f"{key}: invalid {field}")
        if (c["Evidence"] == "Missing") == bool(c["Reference"].strip()):
            raise ValueError(f"{key}: evidence status and reference disagree")
        verified = c["Evidence"] == "Current" and c["TestResult"] == "Pass"
        c["Status"] = "Verified" if verified else "Open"
        days = (day(c["AsOf"]) - day(c["DueDate"])).days
        c["Late"] = 0 if verified else max(0, days)
    if len({c["AsOf"] for c in controls}) != 1:
        raise ValueError("Exactly one snapshot date required")
    return controls


def snapshot(folder: Path):
    controls = read_controls(folder / "controls.csv")
    alerts, summary = analyse(folder, day(controls[0]["AsOf"]))
    by_id = {c["ControlID"]: c for c in controls}
    for a in alerts:
        key = LINK[a["rule"]]
        if key not in by_id or by_id[key]["TestResult"] != "Fail":
            raise ValueError(f"Reconcile control {key} with the access review before reporting.")
        a["control"] = key
    return dict(controls=controls, alerts=alerts, summary=summary)


def case_study(folder=ROOT / "data", monthly=ROOT / "reports" / "monthly.csv"):
    """Keep simulated scale and retest cases separate from the base assessment."""
    from assurance import START, assess
    from scale import MONTHS, EXTRA_PAIRS

    result = snapshot(folder)
    if day(result["summary"]["as_of"]) != START.date():
        raise ValueError("The fixed retest belongs to a different snapshot date")
    extra = read_controls(folder / "extra_controls.csv")
    base_ids = {row["ControlID"].casefold() for row in result["controls"]}
    if any(row["ControlID"].casefold() in base_ids or row["AsOf"] != result["summary"]["as_of"]
           for row in extra):
        raise ValueError("Check the extended register for duplicate IDs or a different date")
    with monthly.open(encoding="utf-8-sig", newline="") as stream:
        months = list(csv.DictReader(stream, strict=True))
    if [day(m["as_of"]) for m in months] != list(MONTHS):
        raise ValueError("Expected 12 month ends. Run python scale.py.")
    for row in months:
        for key in row.keys() - {"as_of"}:
            row[key] = int(row[key])
            if row[key] < 0:
                raise ValueError("Negative count")
        total = sum(row[code] for code in ("LEAVER", "SOD", *EXTRA_PAIRS))
        if (row["findings"] != total or row["multi_account"] > total - row["LEAVER"]
                or row["people_flagged"] > min(total, row["people"])):
            raise ValueError("Monthly totals do not reconcile")
    result.update(retest=assess(folder), months=months, extra=extra)
    return result


def render(result):
    template = (ROOT / "dashboard.html.in").read_text(encoding="utf-8")
    payload = json.dumps(result, ensure_ascii=False).replace("<", r"\u003c")
    return template.replace("__SNAPSHOT__", payload)


if __name__ == "__main__":
    data = case_study()
    (ROOT / "index.html").write_text(render(data), encoding="utf-8")
    print("index.html", dict(Counter(c["Status"] for c in data["controls"])))
