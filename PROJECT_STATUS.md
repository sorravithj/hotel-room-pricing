# Phase 6 complete · awaiting publication approval

Review the [portfolio README](README.md), [Word report](documentation/Hotel_Room_Pricing_Full_Project_Documentation.docx), [CV and LinkedIn text](documentation/PORTFOLIO_COPY.md), [reproduction guide](documentation/REPRODUCTION.md) and [deployment guide](documentation/DEPLOYMENT.md). The Word report opened in Microsoft Word and rendered as 29 A4 pages with 22 native tables and 12 figures. Report scripts, screenshots and supporting graphics are under documentation and assets/portfolio.

All eight notebooks executed in new kernels in an isolated Python 3.13 installation. The replay used the saved private predictions for the locked evaluation. Existing checks independently verified the statistics and error metrics. The final app-only setup passed pip check and local deployment tests across eight pages and 11 aggregate grouping choices. See tests/replay.py, tests/cloud_check.py and tests/check_release.py. Cleaned local-path warnings from notebook outputs. Browser testing in Phase 5 used simulated mobile widths.

The public candidate uses the saved model and grouped results. Only the original local app supports combined row filters. Raw and processed booking records, private predictions, credentials and environments are excluded. The distribution history of the supplied combined file remains unresolved. The project-only author identity was approved and set. No remote has been added. No public URL exists yet.

The original model, chronological splits and prediction metrics are frozen. The retrospective analysis includes all eligible completed bookings. See the README for current estimates.
## Phase 5 history · approved

The [local review app](http://127.0.0.1:8501/) covers eight chapters. See [review and restart instructions](documentation/LOCAL_REVIEW.md), [Step 7](notebooks/07_price_simulator_validation.ipynb), [Step 8](notebooks/08_business_recommendations.ipynb) and the [decision register](outputs/tables/action_register.csv).

Created app.py, .streamlit/config.toml, assets/horizon.svg, src/chapters.py, src/scenarios.py, src/advice.py, src/phase5_books.py, outputs/metrics/phase5/display.json, the two notebooks, the register, review instructions, tests/check_live.py, tests/check_phase5.py, tests/layout.cjs and tests/review.cjs. Browser screenshots remain private. The frozen pipeline and earlier analysis outputs were reused unchanged.

The default resort scenarios return 55.58 and 192.93 per night. The observed test error of 36.84 and average underestimation of 27.99 remain visible. No validated prediction interval exists. The six recommendations prioritize seasonal reviews, room mappings, customer mix, net channel contribution, booking terms and offline monitoring.

Both notebooks ran in separate fresh kernels. Completed 57 local QA requests, eight desktop and eight mobile-width route checks, navigation checks on the review instance and artifact guard tests. Corrected a Windows UTF-8 BOM in the theme file before final checks. Abrupt automated browser reloads generated Windows connection-reset messages on the isolated QA server. The review server ran separately without the testing API. No app failures in the final checks. Jupyter emitted the same local loop and transport warnings as earlier phases.

Next milestone requires approval for documentation, repository preparation and full QA. Git identity, redistribution and external publication remain unresolved. No external deployment or push.
## Phase 4 history · approved

See the [Step 6 notebook](notebooks/06_machine_learning.ipynb), [interactive report](outputs/figures/step6.html) and [model card](documentation/MODEL_CARD.md). Created src/learning.py, src/holdout.py, src/rate_estimate.py, src/ml_report.py, src/ml_book.py, tests/check_phase4.py, models/adr_pipeline.joblib, nine files in outputs/metrics/phase4 and a private prediction cache.

Fifteen configurations completed four time windows. The selected nine-leaf histogram boosting pipeline was frozen before a single test evaluation. Test MAE 36.84 versus property-month median 38.13. The 27.99 average shortfall and 0.049 test R² limit its use to historical comparisons. No further tuning against this period.

Eleven executed notebook cells, nine figures, ten offline scripts parsed, cohort boundaries, model ranking, pipeline reload, input validation and independent error checks passed. Browser interaction remains untested. Local Jupyter emitted Windows event-loop and kernel transport warnings. No publication or deployment.

Next proposed work is the historical simulator, scenario comparison and recommendations. Obtain approval first. Display weak test performance and the historical scope near every estimate. Initial-quote availability, dataset rights and Git identity remain unresolved.
## Phase 3 history · approved

Review [Step 4](notebooks/04_statistical_testing.ipynb), [Step 5](notebooks/05_multiple_linear_regression.ipynb) and the offline [tests](outputs/figures/step4.html) and [regression](outputs/figures/step5.html) reports. Added src/inference.py, src/regression.py, src/phase3_books.py, src/phase3_text.py, src/phase3_plots.py, tests/check_phase3.py, 21 tables in outputs/tables/phase3 and models/explanatory_ols.json. The model and generated CSVs are local under existing ignore rules.

**Findings.** See the [current regression](outputs/tables/phase3/model_comparison.csv) and [adjusted differences](outputs/tables/phase3/hac14.csv).

**Reproduce** after Step 2 with the project Python from the root.

```powershell
.\.venv\Scripts\python.exe src/phase3_books.py
.\.venv\Scripts\python.exe tests/check_phase3.py
```

The first command rebuilds the two notebooks from source templates and replaces generated Phase 3 outputs. Each ran in a fresh kernel. Twelve cells and ten charts passed structural checks. The second command independently verified multiple testing, contrasts, model reload, fit and uncertainty. Offline scripts passed syntax checks only. Local kernel transport and Windows event-loop warnings did not prevent completion.

**Open issues.** Daily errors remain correlated. Check diagnostics.csv for negative fitted values, variance and curvature. Use the regression for explanation only.
## Phase 2 history · approved

Executed [Step 1](notebooks/01_business_problem.ipynb), [Step 2](notebooks/02_data_preparation.ipynb) and [Step 3](notebooks/03_exploratory_data_analysis.ipynb) in separate kernels. See the [interactive report](outputs/figures/pricing.html), [feature guide](documentation/FEATURES.md), [ledger](outputs/tables/cleaning.csv) and [sensitivity table](outputs/tables/sensitivity.csv).

Created src/prepare.py, src/explore.py, src/stories.py, src/notebooks.py, tests/check_phase2.py, six local Parquet exports and 22 aggregate CSV tables. Tables remain locally reproducible under the current Git ignore rules.

Across **73,388 eligible completed bookings**, mean ADR was 102.38 and median ADR was 94.50.

Automated checks passed for 18 executed cells, 12 saved plots, 10 offline exhibits, date separation, cohort identity, aggregate reconstruction and correlation matrices. Browser interactions were not manually tested. Local Jupyter emitted Windows event-loop and transport warnings without cell failures.

Apply the existing room support screen only to room comparisons and regression.
## Phase 1 history · approved
Local main branch initialized. No commit, remote publication or deployment. Git identity remains unset pending confirmation. GitHub CLI verified sorravithj over HTTPS. Python 3.13.1, pandas 3.1.2 and Streamlit 1.69.0 available. Installed notebook and modeling packages in .venv. Imports and pip check passed. No notebook execution claimed.

Created PROJECT_PLAN.md, DECISION_LOG.md, PROJECT_STATUS.md, documentation/DATA_AUDIT.md, data/data_dictionary.csv, src/audit.py, outputs/metrics/audit.json, local frequency and flag tables, requirements.txt, .gitignore and directory placeholders. Original data unchanged. Verified Git ignores the CSV, private flags and environment.

119,390 records, 75,166 checkouts. Exact repeats, rate anomalies and late snapshots limit interpretation. See [audit](documentation/DATA_AUDIT.md) and [proposed protocol](PROJECT_PLAN.md).






