# STEP 2 — Feature and cohort guide

## Reproduction
Run from the workspace root with the existing project interpreter. Keep hotel_bookings.csv at the root. For a fresh Windows Python 3.13 environment install requirements.txt first.

```powershell
.\.venv\Scripts\python.exe src/audit.py
.\.venv\Scripts\python.exe src/prepare.py
.\.venv\Scripts\python.exe src/notebooks.py
.\.venv\Scripts\python.exe tests/check_phase2.py
```

The first command refreshes the source audit. Compare its SHA-256 with the approved baseline in version history before using a different file. The second rebuilds notebooks from src/notebooks.py in order and replaces generated outputs. Edit the source template for persistent changes. Run individual notebooks in VS Code with the project kernel after their inputs exist. No stochastic sampling is used. Windows may emit local Jupyter transport warnings. Use only a trusted local environment. The offline report embeds Plotly. Open outputs/figures/pricing.html in a browser if a notebook viewer lacks Plotly support.

## Row lineage
row_id is the original zero-based data row offset, unique only within this file. Join to outputs/private/flags.csv on zero_based_row. bookings_flagged.parquet keeps all rows, raw meal labels, duplicate markers and derived fields. explanatory_all contains the positive eligible checkout cohort. Use explanatory_all for Steps 3–5. Preserve explanatory_train as a historical audit snapshot. The full review follows the frozen prediction experiment. The prediction files cover all eligible positive rates, including canceled bookings. They estimate recorded rates conditional on positivity. A positive recorded rate is not guaranteed at inference and canceled bookings do not establish realized revenue.

## Calculation and interpretation

| Fields | Business meaning and construction | Analytical use |
|---|---|---|
| arrival, arrival_month, arrival_dow | Parse scheduled year, named month and day. Month 1–12 and weekday Monday 0 through Sunday 6. | Calendar controls. Arrival sorts the files and is metadata. |
| entry_estimate, lead_time, lead_band | Arrival minus lead days approximates entry. Same day, 1–7, 8–30, 31–90, 91–180, 181+ days separate planning horizons. | Use lead days in prediction. Prefer continuous terms for adjustment. |
| season | Northern meteorological quarters starting December, March, June and September. | Summary only. Month already encodes season. |
| nights, stay_band | Add weekend and weekday nights. Group 1, 2–3, 4–7, 8–14, 15+ nights. Zero nights lack a band. | Duration may change after entry. |
| weekend_share, weekend_band | Saturday and Sunday nights divided by positive nights. Zero share means weekdays, one means weekend only, otherwise mixed. | Avoid simultaneously entering both counts and total nights. |
| guests, family, party | Add adults, children and babies. Family flags any child or baby, regardless of relationship. Other parties split into one, two or other adult counts. Unknown children propagate. | Describe occupancy without assuming kinship. Check sensitivity to parties without adults. |
| meal_group | Preserve meal and combine Undefined with SC per the source no-package convention. | Compare package mix. |
| hotel, reserved_room_type | Retain property and anonymous reserved codes. | Consider within-property contrasts. Only property is a prediction input. |
| is_repeated_guest, market_segment, distribution_channel, customer_type | Retain the original flag and commercial categories. Undefined remains visible. | Distinct descriptive cuts. Do not assume history was known at the decision time. |
| extra_copy, status_date, split | Exact raw match after first occurrence, parsed final status date and arrival window. | Audit only. Final status date is a possible label availability proxy, requiring validation. |

## Temporal limits
Prediction allowlist is hotel, arrival_month, arrival_dow and lead_time. No realized status, assignment, changes, requests, identifiers, total revenue or ADR derivatives enter the predictors. No encoders, imputers or learned trimming rules were fitted. Later arrivals may have different season and property mixes. Only one complete year is available. Report this limitation with future error estimates. Prior to any validation fold, join training IDs to the status ledger to check label availability and exclude outcomes unavailable by its start. The Phase 1 audit included whole-file descriptive statistics. Full-period comparisons never inform the prediction workflow.

## Data review
The primary screen requires known positive guests and nights. No negative party or night components were found. It retains positive child-only records, uncertain departure dates, repeated patterns and extreme positive values. Consider source verification for atypical party sizes and the canceled 5,400 record before modeling. Sensitivity checks vary one rule at a time. Notebook 02 calculates the descriptive 99th percentile on all eligible completed bookings. The original training audit stays in sensitivity.csv. Room tests and regression require at least 30 bookings per property and reserved code. Timing curves require ten observations per point. Country is excluded from prediction. Raw data, private frequency tables and Parquet exports remain local.
