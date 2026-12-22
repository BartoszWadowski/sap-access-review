"""Portable, offline reports. Neither format needs a server or external assets."""

import csv
from html import escape
from pathlib import Path
from string import Template

RULES = {
    "LEAVER": {
        "title": "Konto po odejściu",
        "risk": "Były pracownik może nadal mieć dostęp do systemu.",
        "owner": "Zespół zarządzania dostępem",
        "action": "Potwierdzić odejście z kadrami, zablokować konto zgodnie z procedurą i sprawdzić użycie po odejściu.",
        "proof": "Raport ze statusem blokady, datą i wynikiem przeglądu logowań.",
    },
    "SOD": {
        "title": "Konflikt ról",
        "risk": "Jedna osoba może zmienić rachunek dostawcy i zatwierdzić płatność w tej samej spółce.",
        "owner": "Właściciel procesu płatności",
        "action": "Zweryfikować obowiązki i rzeczywiste uprawnienia. Rozdzielić role lub udokumentować niezależną kontrolę zastępczą.",
        "proof": "Aktualny wykaz ról bez konfliktu lub formalna zgoda na wyjątek i dowód działania kontroli.",
    },
}


def write_reports(folder, alerts, summary):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "alerty.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter=";")
        writer.writerow(["stan_na", "regula", "konto", "osoba", "spolka", "dowod",
                         "ryzyko", "proponowany_wlasciciel", "zalecenie", "dowod_zamkniecia"])
        for a in alerts:
            rule = RULES[a["rule"]]
            writer.writerow([summary["as_of"], a["rule"], a["account"], a["person"],
                             a["company"], a["evidence"], rule["risk"], rule["owner"],
                             rule["action"], rule["proof"]])

    table, actions = [], []
    for alert in alerts:
        a = {key: escape(value) for key, value in alert.items()}
        code = a["rule"]
        table.append(f"""<tr data-rule="{code}">
        <td data-field="Konto"><strong>{a['account']}</strong></td>
        <td data-field="Osoba">{a['person']}</td>
        <td data-field="Reguła"><span class="pill {code}">{RULES[code]['title']}</span></td>
        <td data-field="Spółka">{a['company'] or '—'}</td>
        <td data-field="Dowód">{a['evidence']}</td></tr>""")
    counts = {}
    for code, rule in RULES.items():
        counts[code] = sum(a["rule"] == code for a in alerts)
        if counts[code]:
            actions.append(f"""<article data-rule="{code}">
            <h3>{rule['title']}</h3><span class="owner">{rule['owner']}</span>
            <p>{rule['risk']} {rule['action']}</p><p><strong>Dowód zamknięcia</strong> · {rule['proof']}</p>
            </article>""")
    template = Template(Path(__file__).with_name("report.html").read_text(encoding="utf-8"))
    html = template.substitute(**summary, **counts, total=len(alerts),
                               table="".join(table), actions="".join(actions),
                               empty="hidden" if alerts else "",
                               results="" if alerts else "hidden")
    (folder / "raport.html").write_text(html, encoding="utf-8")
