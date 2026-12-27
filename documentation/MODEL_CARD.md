# Positive recorded ADR · historical benchmark

## Decision
Use the saved histogram gradient boosting pipeline as a historical scenario demonstration for these two properties. It substantially underestimated later rates. Do not use the output to set a live price, infer a discount, quote a guest or forecast total revenue.

## Target and inputs
The target is positive recorded average daily rate per booking in source units. The cohort requires positive nights and a known positive guest total. Canceled bookings and no-shows remain eligible. This conditions on historical data quality and the recorded outcome. Positivity is not known prospectively. Arrival-stage attributes cannot reconstruct the initial price quote. The four inputs are property, month (1–12), weekday (Monday 0 to Sunday 6) and lead days (0–709). The input wrapper enforces range and type. A valid combination need not have strong local support. Do not pass any outcome, date index or guest history.

## Split and selection
Three expanding windows cover July–August, September–October and November–December 2016. Validation covers January–April 2017. Each fit uses arrivals and final statuses strictly before its cutoff. The last status is an imperfect availability proxy. Of 18,223 validation arrivals, 397 lack an outcome before May. The validation fit uses 76,786 rows and scores 17,826. A restricted validation population near the cutoff can overrepresent early finalizations.

Compare 15 configurations. The criterion averages the three-fold mean absolute error and the recent validation mean absolute error with equal weights. The winning nine-leaf histogram gradient boosting configuration uses 100 iterations, learning rate 0.08, squared loss, at least 40 observations per leaf and seed 42. Its score of 25.71 beats the simpler depth-six tree at 26.35. The tree is more stable across historical folds. The selected fit uses fold-specific imputation, standardization and one-hot encoding, with no randomized validation split. The property-month median is an additional comparison outside selection.

## Final evaluation
The model was refit once using 95,000 eligible arrivals with status available before May 2017 and evaluated on 21,998 subsequent May–August records. The frozen model has MAE 36.84, RMSE 49.79 and R² 0.049. The historical property-month median has MAE 38.13. Error falls by 1.29 source units, or 3.37%. Estimates fall 27.99 below observations on average. The test mean of 137.84 exceeds the 2016 same-month mean of 118.87. No test-based calibration was applied.

The test MAE is 34.36 for City Hotel and 42.25 for Resort Hotel. For actual rates of 175 or more the MAE reaches 85.12. Groups reveal weaknesses only after outcomes are known. Test errors are historical summaries and cannot guarantee a prediction interval. Temporal drift, absent product details and unobserved demand remain plausible explanations. Acquire later periods and verified booking snapshots before revising the model. Never reuse this test for fresh model selection.

## Reproduction and handoff
Use the project Python 3.13 environment and pinned requirements, including scikit-learn 1.10.0. From the workspace root after Step 2 run

```powershell
.\.venv\Scripts\python.exe src/ml_book.py
.\.venv\Scripts\python.exe tests/check_phase4.py
```

The first command builds the [Step 6 notebook](../notebooks/06_machine_learning.ipynb) and [report](../outputs/figures/step6.html). On a fresh local copy with Step 2 data and no Phase 4 outputs, this executes model selection and locks the run before evaluation. The current workspace reuses the saved outputs for review. Keep the model, metrics folder, selection manifest and private cache together for replay. Runtime and file hashes can vary across machines. Do not delete or overwrite the evaluated run to refit.

The local artifact is models/adr_pipeline.joblib. Use load_model and estimate from src/rate_estimate.py for simulation. Only load a trusted local model. The checksum detects changes relative to selection.json and cannot authenticate an untrusted source. Individual predictions in outputs/private remain excluded from Git. The reviewed model and aggregate tables are included explicitly in the local release. The aggregate leaderboard, fold metrics and diagnostics live under outputs/metrics/phase4. See [reproduction modes](REPRODUCTION.md) for a checkout without the private cache. No deployment has taken place.
