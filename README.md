# SAP Access Review

[Wersja polska](README.pl.md) · [Access findings](reports/alerty.csv) · [IT control register](data/controls.csv) · [Power BI](powerbi/README.md)

**Two former employees still have active accounts with payment approval roles.** Two other accounts can both change a supplier’s bank details and approve payments in the same company. Which cases should the control owner investigate first, and what would justify closing them?

This portfolio case study uses fictional SAP-style exports, Python and Power BI. It links four account findings to two controls in a wider IT review. All records, role names and evidence references are synthetic.

## What changes when one person has two accounts?

A check that treats each login separately misses **55 of 249 conflicts** in the [December simulation](docs/scale.md). The same data yields 194 conflicts when each account is treated as a different person. The test suite reproduces both calculations. This scenario deliberately includes split roles. Its percentages only describe the example.

| Review | How to explore it |
| --- | --- |
| **Controls** | Start with the original 12-control register. Select **Extended** to include [18 additional controls](data/extra_controls.csv). In this 30-control view, 14 are verified, eight actions are overdue and nine controls have missing or expired evidence. The Power BI project retains the core 12. |
| **Risk & retest** | Compare the 08:00 review with [14:00 evidence](reports/retest.csv). The verified lock and activity review lower the U018 risk score from 20 to 5. U007 remains active, so the overall leaver control stays open. [Evidence timeline and scoring](docs/retest.md). |
| **12-month study** | Explore [12 simulated month ends](reports/monthly.csv) covering 9,500 people, 10,000 accounts, 50,000 role assignments and 10 tests of access. This population is separate from the 24-account case. |

[Control mapping in Polish](docs/control-map.md) covers selected ISO/IEC 27001 and 27002 controls, NIS2, SOX and COBIT. The mapping is illustrative and does not constitute an assessment of regulatory compliance.

## Try the dashboard

Download the repository via **Code → Download ZIP**, extract it and open `index.html` in a browser. It works offline. GitHub displays the HTML source.

1. In the core scope search for `U018` and open **Leaver access removal**. Check the last working day, the remaining role and the evidence needed for closure.
2. Clear the search and select **SAP findings**. Open **SAP payment roles** to see how a current document can still support a failed test.
3. Select **Overdue**, choose **Identity** and export the selection. The CSV contains a single control with two linked accounts. The summary cards continue to describe the full review.

![Dashboard showing the verification rate, overdue work, evidence gaps and priority actions for the sample review](reports/overview.png)

## Morning review · 21 December 2026

The access review covers **24 accounts**, including **21 active accounts**, and **40 role assignments**. At 08:00 the first priority is to confirm the leavers’ status with HR and assign the overdue action to an identity and access management owner.

| Control | What the records show | Next action and evidence |
| --- | --- | --- |
| T06 · Leaver access | U007 in PL01 and U018 in PL02 retain payment approval roles after their last working day. The action has no owner and is six days late. | Confirm termination, lock the accounts under the approved procedure and review sign-ins and payment activity after departure. Retain the lock timestamps and review results. |
| T11 · Segregation of duties | U005 in PL01 and U020 in PL02 each hold both payment roles. The current role export documents the conflict. | Ask Finance to validate effective permissions. Separate the duties and retest, or obtain a time-limited exception with evidence of independent review. |
| T02 · Restore testing | A high-priority backup test is five days overdue. The register has no restore log. | Ask the backup lead for the test record or schedule a repeat test. A missing log leaves the outcome unknown. |

**4 of 12 core controls are verified.** A verified control requires a passing test and current evidence. Four open actions are overdue and four controls have missing or expired evidence. Three controls appear in both groups, so five distinct controls need attention for at least one of these reasons. A task due on the review date still has time to be completed.

## Reproduce the analysis

Python 3.10+ and the standard library are sufficient. From the repository root run

```bash
python review.py
python assurance.py
python scale.py
python portfolio.py
python -m unittest discover -v
```

| Component | Input and output |
| --- | --- |
| [Access review](review.py) | Reads the semicolon-delimited employee, account and role exports in [data](data). Generates the Polish [HTML report](reports/raport.html) and [CSV findings](reports/alerty.csv). |
| [Control review](portfolio.py) | Uses the date in the comma-delimited [control register](data/controls.csv) to rerun both rules. Checks that each flagged control has a failed test, then builds [index.html](index.html). |
| [Power BI project](powerbi/Controls.pbip) | Reads the control register directly. Set `CsvPath` in [expressions.tmdl](powerbi/Controls.SemanticModel/definition/expressions.tmdl) to the absolute path of `controls.csv`, open the PBIP file in Power BI Desktop and refresh. [Setup and expected measures](powerbi/README.md). |

### Check a boundary case

```bash
python review.py --as-of 2026-12-22 --out reports/day_22
```

The count drops from four to three. U020’s bank maintenance role is valid through 21 December, including that day. This experiment holds account statuses fixed and changes only the evaluation date. It leaves the main dashboard unchanged.

## Scope and limitations

- An active account triggers the leaver rule on the day **after** the last working day, even if it has no roles.
- The segregation of duties rule combines valid roles on all active accounts of a person in the same company on the same day. A role pair produces one finding per person and company even if several logins hold the roles. Real reviews would also require effective authorisations and approved exceptions.
- Role assignments show potential access. Transaction logs would be needed to establish use. The scripts have no live SAP connection and make no access changes.
- The register contains simulated test outcomes. The verification rate describes this sample only. Screenshots are static. The Power BI files were checked structurally, with a Desktop refresh still to be confirmed.
