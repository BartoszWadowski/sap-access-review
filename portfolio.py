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


def render(result):
    template = (ROOT / "dashboard.html.in").read_text(encoding="utf-8")
    payload = json.dumps(result, ensure_ascii=False).replace("<", r"\u003c")
    return template.replace("__SNAPSHOT__", payload)


if __name__ == "__main__":
    data = snapshot(ROOT / "data")
    (ROOT / "index.html").write_text(render(data), encoding="utf-8")
    print("index.html", dict(Counter(c["Status"] for c in data["controls"])))
