# Local review · Hotel Room Pricing

Open [the overview](http://127.0.0.1:8501/) on the host computer. Use the left sidebar or the next chapter link. On mobile-width screens, open the sidebar using the top-left control.

To restart after shutdown, run in PowerShell from the workspace root.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1 --server.port=8501 --server.headless=true --server.enableAgentApi=false
```

Stop a foreground instance with Ctrl+C. The initial review instance runs in the background. Find its PID with Get-NetTCPConnection -State Listen -LocalPort 8501 and confirm the command line belongs to this project before stopping that process.

## Suggested walkthrough

1. Review the crossover in July and August on the overview. Explore missingness and check the dictionary for lead time.
2. [Filter completed bookings](http://127.0.0.1:8501/patterns) by hotel and month. Try January and summer together to check empty results. Reset the controls. Later chapters retain their own fixed samples.
3. Compare mean differences with the adjusted results. Investigate the interaction and why guest mix changes the comparison.
4. Review the May–August 2017 prediction errors. Earlier training data contain seasonal patterns but underestimate later high prices.
5. [Compare two stays](http://127.0.0.1:8501/simulator). The example uses Monday arrivals in January and August 2016 at the resort with 30 days of notice. Change only the number of nights to verify that the accommodation total changes while the nightly estimate stays fixed. The total uses full precision. Currency remains unverified.
6. [Review six decisions](http://127.0.0.1:8501/recommendations) and their validation requirements. Treat them as proposals rather than proven revenue increases.

## Reproduction and verification

The current workspace already has local model and analysis outputs. Steps 1–6 must exist before rebuilding the two new notebooks. From the workspace root use the project interpreter.

```powershell
.\.venv\Scripts\python.exe -m src.scenarios
.\.venv\Scripts\python.exe src/phase5_books.py
.\.venv\Scripts\python.exe tests/check_phase5.py
```

The repository includes aggregate results and a verified pipeline. Private processed rows enable combined filters. The Cloud entry uses the same pages.

The separate QA runner tests/check_live.py expects a temporary headless Streamlit instance on 127.0.0.1 port 8765 with the agent API enabled for local testing only. The review app does not enable it. Browser QA scripts use headless Edge and playwright-core installed in the temporary hotel-phase5-qa directory. Screenshots are local to outputs/private. The desktop and mobile checks used 1440×960 and 390×844 viewports. These are browser simulations, not physical device or assistive technology certification.
## Application architecture

Read the arrows as calls unless marked as imports, file reads or publication. The research path runs offline. No page launches a notebook, fits a model or rescores the holdout.

```text
VS Code → git commit → push origin main → GitHub → Community Cloud
deployment/streamlit_app.py → runpy.run_path → app.py ← local streamlit run
app.py → st.Page × 8 → st.navigation → active.run() → one pages/*.py
pages/*.py ── import → src/streamlit_helpers.py → read CSV / JSON / Parquet

hotel_bookings.csv → src/audit.py → audit.json + dictionary
src/prepare.py → explanatory_all.parquet → notebooks 02–05 → full-period tables
notebook 06 → learning (train and freeze) → adr_pipeline.joblib
            → holdout (locked evaluation) → test.json + private predictions
notebook 07 → scenarios.build → display.json ← read by pages 06–07
page 07 → model → load_model → verify and load joblib
        → scenario → estimate → pipeline.predict → ADR × nights
notebook 08 → advice.actions → action_register.csv
page 08 → advice.actions → read contrasts and errors → expanders
```

### Follow a request

In `deployment/streamlit_app.py`, pathlib resolves the script location and adds its parent project to the Python import path. In `src/rate_estimate.py`, `ROOT=Path(__file__).resolve().parents[1]` climbs from that module through src to the repository. Importing ROOT gives each caller the same directory. Joining with / works even when the Cloud script lives one folder deeper.

In `app.py` lines 6–18 each tuple holds the title, sidebar label, URL slug and relative script. The first page owns /. The sidebar and footer use the same objects. Hidden navigation leaves the custom links visible. Only the selected script executes on a widget rerun.

```python
pages=[st.Page(ROOT / fn,title=f'{i}. {title}',url_path=slug,default=i==1)
       for i,(title,label,slug,fn) in enumerate(routes,1)]
active=st.navigation(pages,position='hidden')
# Inside the error handler's try block
active.run()
```

### Shared readers and rendering

In `src/streamlit_helpers.py` lines 20–58, file(path) passes the path and current modification time and size to _read. JSON becomes a dictionary and CSV becomes a DataFrame. observations selects just the explorer columns from Parquet. Streamlit caches data copies. model caches a shared resource keyed by both artifact and selection versions. Only a cache miss calls load_model in `src/rate_estimate.py`, which verifies SHA-256 before joblib deserialization. Load only trusted files.

Lines 61–120 turn named output rows into reusable metrics. fit reads Flexible timing and performs no fitting. evaluation checks the winner and model hash. display_data checks counts. Replace a whole verified run together because equal counts alone cannot establish provenance. A refresh picks up changed timestamps or sizes. Clear caches after restoring files with unchanged metadata. A missing file or field produces a page error.

Lines 122 onward build bordered metrics with kpis, DataFrames with table and Plotly figures with chart. lines draws monthly means. forest adds uncertainty bars and a zero reference. probs formats small p-values. NAVY, SEA and BRASS are colors. M maps month numbers to abbreviations. Method thresholds, confidence levels, scenario limits, profile inputs and histogram widths are study settings. Narrative results come from saved outputs.

### Output key

Paths below are relative to the project. Each reader uses these producers.

- **Scope** comes from `arrival_month_all.csv`, built from all eligible completed bookings. The audit and cleaning ledger reconcile the totals. Split counts, prediction windows and the selection manifest supply the public prediction rows.
- **P3** means `outputs/tables/phase3/`. `src/inference.py` run_tests saves statistical comparisons. `src/regression.py` regress produces model comparisons, diagnostics, coefficients, profiles and HAC contrasts.
- **P4** means `outputs/metrics/phase4/`. `src/learning.py` provides windows.csv, leaderboard.csv, importance.csv and selection.json through notebook 06. `src/holdout.py` provides test.json. Evaluation always uses the test file with selection.json. Validation ranks candidates before test results are opened.
- **Display** means `outputs/metrics/phase5/display.json` from `src/scenarios.py` build. It contains scatter bins, error counts and training support. Display checks also use P4 evaluation.

### Page-by-page walkthrough

Each heading follows the route order in app.py. Import notes give the defining module and first use in the page, counting from line 1. Imports bind names. Calls with parentheses execute functions. The numbered notebooks explain or run the offline stage and can be studied independently.

#### 01 · Business Problem

`pages/01_business_problem.py` · app.py line 7 · `notebooks/01_business_problem.ipynb`

Total bookings comes from the row count in `outputs/metrics/audit.json`. Completed bookings uses the final Checked out count in `outputs/tables/cleaning.csv`. Model MAE uses the saved held-out result in `outputs/metrics/phase4/test.json`, checked against `selection.json`.

Run `python src/overview.py` to build only `outputs/tables/arrival_month_all.csv` from `data/processed/explanatory_all.parquet`. Median ADR of completed bookings is the median across individual eligible bookings. The chart pools years by arrival month and hotel, giving each completed booking equal weight. The CSV includes group counts and means plus the overall median and arrival bounds for deployment.

The adjusted executive summary uses `outputs/tables/phase3/hac14.csv` for supported rooms across the same period. The full-period results do not feed model selection or training.

- `src/rate_estimate.py` → ROOT (L9)
- `src/advice.py` → bias_text (L26)
- `src/streamlit_helpers.py` → P3 (L24), cohort (L12), completed_summary (L15), evaluation (L13), file (L17), kpis (L14), leaders (L21), lines (L21), scope (L21), seasonal (L23)

```python
test = evaluation()['overall'][0]
```

#### 02 · Data Preparation

`pages/02_data_preparation.py` · app.py line 8 · `notebooks/02_data_preparation.ipynb`

Notebook 02 verifies saved preparation outputs and writes completed_sensitivity.csv. The page reads the audit, cleaning ledger, dictionary and split information through src/completed_bookings.py, src/preparation_tables.py and src/streamlit_helpers.py.

- `src/streamlit_helpers.py` → P4 (L18), cohort (L6), file (L9), kpis (L7), scope (L19), table (L10)

```python
subset=dictionary[dictionary[['field','label','definition']].apply(lambda c:c.str.contains(query.strip(),case=False,regex=False)).any(axis=1)]
```

#### 03 · Exploratory Data Analysis

`pages/03_exploratory_data_analysis.py` · app.py line 9 · `notebooks/03_exploratory_data_analysis.ipynb`

Notebook 03 uses src/explore.py for summaries and exhibits. src/completed_bookings.py supplies the full-period scope, split summaries and cached explorer data. patterns reads data/processed/explanatory_all.parquet from prepare when present. Filters recompute cards, monthly lines, bars and a histogram. Reset clears the mask. Otherwise outputs/metrics/phase6/explorer.json from src/public_summary.py supplies grouped bars and a table for the chosen property and field.

- `src/rate_estimate.py` → ROOT (L22)
- `src/streamlit_helpers.py` → M (L30), SEA (L31), chart (L34), file (L23), kpis (L55), lines (L60), observations (L39), scope (L21), table (L36)

```python
mask=pd.Series(True,index=d.index)
```

#### 04 · Statistical Testing

`pages/04_statistical_testing.py` · app.py line 10 · `notebooks/04_statistical_testing.ipynb`

Notebook 04 runs the tests. Scope and P3 months.csv, primary.csv, cluster.csv, posthoc.csv and correlations.csv supply the forest plot and tables. The question selects a Welch, interaction or pairwise view. Holm p determines the decision at 5%. Filters from page 03 have no effect.

- `src/streamlit_helpers.py` → M (L11), P3 (L7), file (L7), forest (L12), kpis (L22), probs (L27), scope (L6), table (L27)

```python
decision = 'reject' if joint.holm < .05 else 'do not reject'
```

#### 05 · Multiple Linear Regression

`pages/05_multiple_linear_regression.py` · app.py line 11 · `notebooks/05_multiple_linear_regression.ipynb`

Notebook 05 runs regress. P3 model_comparison.csv, diagnostics.csv, cluster.csv, hac14.csv, profile.csv, coefficients.csv and residual_bins.csv supply fit cards, adjusted lines, intervals and residual spread. Completed booking count minus regression n gives exclusions. The radio button filters coefficient prefixes without changing the fit.

- `src/streamlit_helpers.py` → P3 (L8), chart (L27), completed_summary (L9), file (L8), fit (L7), forest (L16), kpis (L13), lines (L14), probs (L23), seasonal (L14), table (L23)

```python
reg = fit()
```

#### 06 · Machine Learning

`pages/06_machine_learning.py` · app.py line 12 · `notebooks/06_machine_learning.ipynb`

Notebook 06 trains or reuses the frozen experiment and reads cached evaluation. All P4 files in the key, audit.json and Display supply the score table, held-out cards, binned scatter, error histogram and validation importance bars. Expand the leaderboard to inspect the winner. The relative MAE change compares the frozen model to the property-month median on test rows.

- `src/advice.py` → bias_text (L17)
- `src/streamlit_helpers.py` → BRASS (L21), NAVY (L20), P4 (L9), SEA (L20), chart (L22), display_data (L18), evaluation (L11), file (L9), importance (L37), kpis (L14), reliance (L38), table (L34)

```python
change = r['mae']/benchmark['mae'] - 1
```

#### 07 · Interactive Price Simulator

`pages/07_price_simulator.py` · app.py line 13 · `notebooks/07_price_simulator_validation.ipynb`

Notebook 07 builds Display and checks scenarios. P4 importance.csv, evaluation, Display and models/adr_pipeline.joblib support two input panels. simulator loads the resource once per version. Property, month, weekday and lead time enter src/rate_estimate.py estimate. Nights affect total only. difference computes B minus A and the percentage relative to A.

- `src/scenarios.py` → HIGH (L21), LOW (L21), difference (L39), scenario (L25)
- `src/advice.py` → bias_text (L12)
- `src/streamlit_helpers.py` → display_data (L13), evaluation (L11), kpis (L41), model (L14), reliance (L47)

```python
r=scenario(fitted,support,hotel,day,lead,nights)
```

#### 08 · Business Recommendations

`pages/08_business_recommendations.py` · app.py line 14 · `notebooks/08_business_recommendations.ipynb`

Notebook 08 calls actions and exports outputs/tables/action_register.csv. The page calls the same function directly using P3 hac14.csv, cluster.csv and P4 test.json. P3 model_comparison.csv and P4 evaluation supply sample sizes. Expand each area for intervals, risks and proposed checks. Editorial wording uses twice the absolute city swing, a positive gain below 5% and a shortfall over half MAE as descriptive thresholds only. These rules never determine statistical significance or model selection.

- `src/advice.py` → actions (L9), bias_text (L7)
- `src/streamlit_helpers.py` → evaluation (L7), fit (L8), seasonal (L7)

```python
for j,r in actions().iterrows():
```
