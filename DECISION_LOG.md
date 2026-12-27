# Decision log · Phase 1
All analytical choices below are proposals. No observations have been removed.

| Decision | Rationale and alternative | Remaining risk |
|---|---|---|
| Preserve the original file at root, ignore raw and derived records | Moving it adds path churn. A fingerprint identifies this version. | Local combined file provenance remains uncertain. |
| Start with positive-rate checkouts with positive nights and valid parties | Closest available proxy for paid stays. Compare zero-inclusive stays and all recorded bookings separately. | Selection on completion changes the estimand. A checkout does not prove payment. |
| Retain exact matches pending sensitivity analysis | Group reservations can look identical. Compare one row per exact pattern. | No booking key confirms independence. |
| Review extreme rates individually | Automatic IQR trimming can erase genuine seasonal peaks. Compare robust summaries and influence with and without suspect values. | No ledger to verify corrections. |
| Interpret agency and company NULL as inapplicable | Source distinguishes these from unknown data. Preserve raw codes. Compare no-meal codes together after verification. | Local transformation history unknown. |
| Prefer within-property contrasts and a calendar interaction | Pooled room codes may mean different things. Compare additive fit first. | Small cells limit inference. |
| Use time-ordered validation and a conservative predictor list | Random splits can use future information. Initial entry snapshots are unavailable. | Even archived reservation fields can reflect amendments. |
| Defer model choice and app publication | Compare transparent baselines before complex models. Keep local simulation until tested. | Cloud resources and redistribution rights require review. |

## Phase 2 · implemented after approval

| Decision | Evidence and alternative | Limitation |
|---|---|---|
| Use positive-rate checkouts with known positive guest and night totals | Including eligible zero-rate stays changes the development mean from 96.97 to 95.51. | Payment is unverified. |
| Keep exact repeats and extreme positives | One row per pattern gives 98.90. Excluding above the development 99th percentile gives 95.24. | The same group can contribute correlated rows. |
| Reserve January–April 2017 for validation and May–August for testing | Whole arrival months separate 77,174 training, 18,223 validation and 21,998 test bookings. Entry values may have changed. | Test share is about 18.7%. Windows differ by season. Check label availability in each fold. |
| Target positive recorded ADR at arrival | Retain cancellations for prediction and exclude status from inputs. The canceled 5,400 observation affects training risk. | This cannot recover the initial quote. |
| Limit sparse displays | Room and guest bars require 30 observations. Smoothing uses points with at least ten. Full tables retain all levels. | Small groups need separate review. |
| Embed Plotly for offline viewing | Avoid external services. | Larger file and browser rendering requirements. |

## Phase 3 · statistical testing and multiple linear regression

| Decision | Basis and alternative | Remaining limitation |
|---|---|---|
| Restrict room tests and OLS to site codes with at least 30 records | Excludes City C (5), resort B (1) and L (4). Pooling would invent a shared product. | Results apply only to supported codes. |
| Use Welch comparisons, date-clustered joint tests and Holm follow-ups | Spreads differ and dates repeat. Independent Games–Howell comparisons cannot account for date clustering. | Discovery and testing share data. Within-family correction cannot undo exploratory selection. |
| Retain property-specific monthly terms and nonlinear timing | Fit improves over additive and raw timing alternatives on the same rows. Avoid stepwise p-value selection. | Reference coding inflates the property VIF. Interpret combined scenarios. |
| Use 14-lag daily covariance as a sensitivity check | Lag-one daily residual correlation is 0.68. Date-only and weekly estimates provide comparisons. | Two weeks do not capture all temporal shocks. |
| Fit distribution route separately and check family overlap | Segment and route overlap. Matched comparisons over 150 three-person cells show −8.12, while four-person support is weak. | Comparisons remain observational. |
| Preserve the explanatory equation as JSON | Reconstruct coefficients and covariance without serializing booking records. | Residual misspecification prevents using it directly for pricing. |

## Phase 4 · machine learning

| Decision | Basis and alternative | Remaining limitation |
|---|---|---|
| Score only labels with final status before the selection cutoff | Exclude 397 validation records to prevent using later outcomes. | Final status approximates label availability and may change the observed booking mix. |
| Use three expanding historical windows plus recent validation | Full prior calendar cycle before the first score. Use equal weights on historical mean MAE and recent MAE. | The three folds cover different seasons. |
| Choose nine-leaf histogram boosting | Score 25.71 versus 26.35 for the more stable and interpretable depth-six tree. Fit time under one second on the recorded validation run. | A narrow advantage does not establish superiority in future years. |
| Preserve the locked fit after one evaluation | Error was 3.37% lower than a seasonal reference. Recalibration on this holdout would bias evaluation. | Estimates were 27.99 low on average. Require new data to evaluate updates. |
| Use historical comparisons only | Partial dependence and permutation summaries suffice for four inputs. Leave SHAP and larger models for a justified extension. | No optimal prices or causal interpretations. |

## Phase 5 · local application and recommendations

| Decision | Basis and alternative | Limitation |
|---|---|---|
| Use eight callable pages in a shared module | One navigation entry point and reusable presentation logic instead of separate page scripts. | Split the module if page complexity grows. |
| Keep exploration filters local | Only Step 3 recomputes summaries. Subsequent inference and evaluation retain their original populations. | No interactive refitting. |
| Derive month and weekday from a bounded historical date | Avoid incompatible dropdowns. Use nights only for full-precision multiplication. | No date-specific repricing or taxes. |
| Show historical median and test errors beside estimates | Support summaries use 95,000 refit bookings and observed lead ranges. | Range membership cannot establish dense support. No calibrated interval. |
| Share recommendation records between notebook and app | Same evidence, risks and data requirements on both surfaces. | Management must establish practical thresholds and verify new data. |

## Phase 6 · review and release preparation

| Decision | Reason and alternative | Remaining limitation |
|---|---|---|
| Package aggregates and exclude the combined CSV and row exports | The supplied combined file lacks distributor terms. A one-group explorer preserves useful comparisons without distributing the full records. | The portable app cannot reproduce combined row filters. |
| Use a separate deployment entry point and adjacent runtime pins | Excludes notebook and report tooling on the server. Tested locally in a fresh environment. | Hosted performance and availability need verification after approval. |
| Replay the eight notebooks in isolated kernels | Reuses the recorded predictions and checks their arithmetic without another test-based selection. | The original private cache is required for exact replay. A fresh rebuild is a separate mode. |
| Include the fitted pipeline, saved evidence and project-only author identity in Git | Reviewers can run the example from a checkout. Root ignore rules continue to exclude arbitrary new models and source files. | Load the trusted pipeline with matching versions. External publication is pending. |
