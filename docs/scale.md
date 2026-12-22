# A year of access reviews at scale

**Question.** How many incompatible duties would escape a check that looks only at individual logins?

At the end of December, the synthetic population has 249 segregation-of-duties conflicts. **55 of the 249 (22.1%) require combining two active accounts belonging to one person.** A separate leaver check finds 172 active accounts after their owners' final working days. The combined 421 findings relate to 407 people.

## Reproduce the result

Run from the project root using Python 3.10 or later and its standard library.

```bash
python scale.py
python -m unittest -v tests.test_scale
```

[scale.py](../scale.py) generates three CSV extracts in a temporary directory, validates them once and evaluates 12 calendar month ends. Only [the monthly summary](../reports/monthly.csv) is written to the project. Timings appear on the console and vary by machine. The tests regenerate the large population and compare it with the saved summary. They also repeat the December analysis treating every login as a separate person. This counts only 194 segregation-of-duties conflicts, confirming the 55-case difference.

The small dashboard remains a separate, inspectable case. Both scenarios call the same loading and evaluation functions in [review.py](../review.py). The scale run supplies eight extra pairs to the evaluator. The small case uses only LEAVER and SOD.

## What changes during the year

The generator uses seed `202612`. It creates **9,500 people** with one primary login each. The first 500 also have a second login. Of 10,000 accounts, 9,611 are active. Each account gets five assignment rows, giving 50,000 rows across eight fictional company codes.

The first role in a pair goes to the primary account. For selected people a second role is assigned to their last account, sometimes in a different company. The second role is time-limited. Each account receives additional read-only roles to reach five assignments. These choices deliberately create both conflicts and clean comparison cases. In a dual-login conflict the two rights are always split, so every such conflict would be missed by an account-only review.

Role start and end dates are inclusive. Departures take effect after the last working day. Account statuses remain fixed. The growing number of leaver alerts illustrates a scenario without routine account closure. These dates are evaluation points on a single synthetic population. Repeated monthly findings can concern the same people.

## Ten local checks

All identifiers and pairings are illustrative. No live system, vendor catalogue of roles or statutory threshold is implied.

| Code | Flag when | December findings |
| --- | --- | ---: |
| LEAVER | An account remains active after the last working day | 172 |
| SOD | A person can maintain a supplier bank account and approve payments | 32 |
| PO | A person can create and release purchase orders | 31 |
| JOURNAL | A person can post and approve journals | 27 |
| REFUND | A person can request and release refunds | 25 |
| INVOICE | A person can enter and approve invoices | 23 |
| CREDIT | A person can change and approve credit limits | 28 |
| INVENTORY | A person can adjust stock and sign off adjustments | 30 |
| PAYROLL | A person can maintain payee details and release payroll | 23 |
| ACCESS | A person can assign roles and certify access | 30 |

## Reading the CSV

- `people`, `accounts`, `active` and `roles` describe the input population. The assignment count includes rows outside their effective period.
- Each leaver finding counts one active account. Each incompatible pair counts once per person, company and rule on the evaluation date. Blocked accounts, mismatched companies and dates outside role validity are excluded.
- `findings` sums the ten rule columns. `multi_account` is a subset of the conflicts. `people_flagged` counts distinct people with at least one finding. Neither descriptive column is added to the total.

A conflict identifies access requiring review. Confirm effective permissions, process scope and any documented exception before drawing conclusions about actual transactions. The rates above reflect the sample design and should not be extrapolated to employers.
