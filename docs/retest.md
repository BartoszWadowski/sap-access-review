# Same-day retest · 21 December 2026

A single account can be resolved while a control still fails. The fictional scenario below uses Warsaw local time. Rebuild the [retest register](../reports/retest.csv) with `python assurance.py`.

| Time | Recorded event | Decision |
| --- | --- | --- |
| 08:00 | The [original account export](../data/konta.csv) includes active U007 and U018. Both have payment approval roles. | Open two leaver findings. Two role conflicts also require Finance review. |
| 08:20–08:50 | The [case register](../data/retest/tickets.csv) assigns IAM-007 and IAM-018 to the IAM lead and FIN-005 and FIN-020 to the Finance lead. | Preserve the morning control register as the baseline. Case ownership starts after that snapshot. |
| 10:15 | IAM01 records LOCK-018 against IAM-018. The case confirms 30 November as the last working day for P018. | Request a fresh account export and independent activity review. |
| 13:15 | GRC02 records [LOG-018](../data/retest/activity.csv). The review covers 1 December at midnight through 21 December at 13:00, including the lock time. It records zero sign-ins and zero payment approvals. | Match the ticket, subject, coverage and lock record. |
| 14:00 | [EXP-1400](../data/retest/accounts.csv) contains all 24 account and person pairs. U018 is blocked under LOCK-018. U007 remains active. | Close the U018 finding only. T06 stays open for U007. Finance still needs a fresh role export for both T11 cases. |

## Internal risk rubric

The demonstration prioritizes findings using **likelihood × impact**. Each factor ranges from 1 to 5. The ordinal scores support triage and do not estimate monetary loss or statistical probability.

| Score | Likelihood | Impact |
| --- | --- | --- |
| 1 | Lock and clean activity review independently evidenced | Minor inconvenience |
| 2 | Additional preventive restriction evidenced | Local interruption |
| 3 | Active role conflict that requires deliberate use | Ordinary access after departure |
| 4 | Active access after departure | Significant disruption |
| 5 | Confirmed misuse | Ability to approve payments or combine both financial roles |

The engine scores leavers at 4 × 5 when payment approval is present, otherwise 4 × 3. A verified lock reduces the likelihood to 1 and preserves the original impact. The residual score of 5 for U018 reflects a conservative floor. The two payment conflicts remain at 3 × 5. Only these paths are automated. Missing evidence, a positive activity count or contradictory records require investigation and leave the initial score in place.

## What counts as evidence

The follow-up export must contain the same complete account-to-person mapping with a single export reference and time. A leaver closure requires a blocked row, a matching ticket and lock reference, the correct HR departure date and a separate reviewer. The log review must cover the interval from midnight after departure through at least the lock time. Activity needs to be reviewed by 14:00. Missing evidence files, a disappearing account or an incomplete trail keep the case open.

All IDs, ticket events and activity summaries are synthetic. The exercise assumes the source records are genuine. It cannot verify raw logs or establish whether a historical exposure caused harm. A closed finding records corrective action and preserves the original failure for the audit trail.
