# SAP Access Review

[Wersja polska](README.pl.md) · [Access findings](reports/alerty.csv) · [IT control register](data/controls.csv) · [Power BI](powerbi/README.md)

**Two former employees still have active accounts with payment approval roles.** Two other accounts can both change a supplier’s bank details and approve payments in the same company. Which cases should the control owner investigate first, and what would justify closing them?

This portfolio case study uses fictional SAP-style exports, Python and Power BI. It links four account findings to two controls in a wider IT review. All records, role names and evidence references are synthetic.

## Try the dashboard

Download the repository via **Code → Download ZIP**, extract it and open `index.html` in a browser. It works offline. GitHub displays the HTML source.

1. Search for `U018` and open **Leaver access removal**. Check the last working day, the remaining role and the evidence needed for closure.
2. Clear the search and select **SAP findings**. Open **SAP payment roles** to see how a current document can still support a failed test.
3. Select **Overdue**, choose **Identity** and export the selection. The CSV contains a single control with two linked accounts. The summary cards continue to describe the full review.

![Dashboard showing the verification rate, overdue work, evidence gaps and priority actions for the sample review](reports/overview.png)

## Review decisions · 21 December 2026

The access review covers **24 accounts**, including **21 active accounts**, and **40 role assignments**. The first priority is to confirm the leavers’ status with HR and assign the overdue action to an identity and access management owner.

| Control | What the records show | Next action and evidence |
| --- | --- | --- |
| T06 · Leaver access | U007 in PL01 and U018 in PL02 retain payment approval roles after their last working day. The action has no owner and is six days late. | Confirm termination, lock the accounts under the approved procedure and review sign-ins and payment activity after departure. Retain the lock timestamps and review results. |
| T11 · Segregation of duties | U005 in PL01 and U020 in PL02 each hold both payment roles. The current role export documents the conflict. | Ask Finance to validate effective permissions. Separate the duties and retest, or obtain a time-limited exception with evidence of independent review. |
| T02 · Restore testing | A high-priority backup test is five days overdue. The register has no restore log. | Ask the backup lead for the test record or schedule a repeat test. A missing log leaves the outcome unknown. |

**4 of 12 controls are verified.** A verified control requires a passing test and current evidence. Four open actions are overdue and four controls have missing or expired evidence. Three controls appear in both groups, so five distinct controls need attention for at least one of these reasons. A task due on the review date still has time to be completed.

## Reproduce the analysis

Python 3.10+ and the standard library are sufficient. From the repository root run

```bash
python review.py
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
- The segregation of duties rule checks role pairs on a single active account in the same company on the same day. It does not combine several accounts belonging to one person. Real reviews would also require effective authorisations and approved exceptions.
- Role assignments show potential access. Transaction logs would be needed to establish use. The scripts have no live SAP connection and make no access changes.
- The register contains simulated test outcomes. The verification rate describes this sample only. Screenshots are static. The Power BI files were checked structurally, with a Desktop refresh still to be confirmed.
