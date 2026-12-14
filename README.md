# Outpatient attendance warehouse

How can a monthly missed-appointment report stay accurate when clinics send the same booking twice or correct its status later?

This Python and SQLite example processes **6,452 synthetic messages** for three fictional outpatient services over six months. It keeps 6,000 appointment rows for 1,738 distinct patients. Each corrected appointment contributes exactly once.

## Run

With Python 3.12 from the repository root, run `python warehouse.py` twice and then `python -m unittest -v`. Both runs produce the same reports. The local SQLite database persists across runs. To try a separate stream use `connect("trial.db")` and pass each batch to `load`.

| Step | Messages | Behaviour |
|---|---:|---|
| First load | 6,000 | Insert each booking once |
| Corrections | 150 | Replace the current state using a higher version |
| Replays | 300 | Ignore older or identical revisions |
| Invalid records | 2 | Quarantine unknown status and impossible date |

[Monthly report](results/monthly.csv) · [Rejections](results/quality.csv) · [Totals](results/summary.csv) · [SQL schema](schema.sql)

## Model and reporting choices

The appointment fact table has one row per visit. Calendar and clinic dimensions provide month and service. Person IDs allow distinct counting across bookings. Monthly patient counts cannot be summed to obtain unique patients across the full period.

The simulated missed rate is **720 / 5,275 = 13.65%**. Cancelled bookings are excluded from the denominator. A clinic with cancellations only returns NULL. To aggregate across services, sum the counts first.

```sql
SELECT month, sum(missed) AS missed, sum(eligible) AS eligible,
       round(100.0*sum(missed)/nullif(sum(eligible),0),2) AS missed_pct
FROM monthly GROUP BY month ORDER BY month;
```

Each batch runs in one transaction. Invalid values go to a deduplicated rejection table. An unexpected message shape rolls back the batch. For equal-version conflicts the first accepted value stands pending reconciliation. Tests cover conflicting revisions, replay, cancellations, invalid dates and rollback.

This is a current-state demonstration. A production system needing historical reports as originally published would also need an immutable version history, access controls, monitoring and an agreed data retention policy. All example records are invented.
