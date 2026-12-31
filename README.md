# SAP Access Review · Identity and access governance

[Po polsku](README.pl.md) · [Monthly results](reports/monthly.csv) · [Retest evidence](reports/retest.csv) · [Power BI](powerbi/README.md)

**One person, two accounts. Can they change a supplier’s bank details and approve a payment?** A review of each login in isolation can miss that combination. I built this Python case study to test how the unit of analysis changes the result.

## December simulation · 9,500 people, 10,000 accounts, 50,000 role assignments

| Segregation of duties (SoD) review | Conflicts detected |
| --- | ---: |
| Check each account separately | 194 |
| Combine active accounts by person | 249 |
| Additional conflicts found | **55 (22.1% of all conflicts)** |

The simulation deliberately splits roles across accounts. The percentage describes this synthetic dataset only. [Reproduce the comparison](docs/scale.md) or inspect the [12 monthly snapshots](reports/monthly.csv).

## From a finding to a decision

A separate **24-account case** shows how to follow up on a risk. All records and evidence are fictional SAP-style exports.

- **Payment roles.** Two accounts combine supplier bank maintenance and payment approval in one company. Ask Finance to verify effective access before recommending a role change. [Inspect the four access findings](reports/alerty.csv).
- **Offboarding.** Evidence of locking U018 and reviewing activity reduced its risk score from 20 to 5. U007 remained active, so the overall control stayed open. [Trace the decision](docs/retest.md).

## Try the dashboard

On GitHub, choose **Code → Download ZIP**, extract the folder and open `index.html` locally. No SAP connection is required.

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

## Related case

[Mainframe Compliance](https://github.com/BartoszWadowski/mainframe-compliance) examines restart approvals, escalation deadlines and output reconciliation.
