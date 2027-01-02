# Hotel Room Pricing

*Uncovering the Drivers of Hotel Room Pricing Through Statistical Analysis and Machine Learning*

**The city hotel had the higher average rate in ten months. The resort led in July and August.** After accounting for booking mix, the August–January difference was **134.34** nightly units at the resort and **39.62** in the city. That seasonal reversal is the starting point for a revenue management decision. Should these properties use the same pricing calendar?

[Full Word report](documentation/Hotel_Room_Pricing_Full_Project_Documentation.docx) · [Eight notebooks](notebooks/) · [Model card](documentation/MODEL_CARD.md) · [Run locally](#run-the-application) · [Deployment guide](documentation/DEPLOYMENT.md)

[Open the Streamlit app](https://sorravithj-hotel-room-pricing-deploymentstreamlit-app-4qbz7x.streamlit.app/) · [Page-by-page architecture and code walkthrough](documentation/LOCAL_REVIEW.md#application-architecture)

![Completed bookings by property and arrival month](assets/portfolio/overview.png)

## What the analysis found

The original file contains **119,390 bookings** at two properties. The outcome is average daily rate (ADR), defined as lodging transactions divided by stay nights. Across **73,388 eligible completed bookings**, mean ADR was 102.38 and median ADR was 94.50. Each booking receives equal weight. Currency is unconfirmed, so all rate differences use the original nightly units.

| Question | Evidence | Management implication |
|---|---|---|
| Is one property always more expensive? | The unadjusted resort-minus-city gap was −34.15 in January and +62.74 in August. The interaction test gave F(11, 792) = 241.05, adjusted p < 0.001. | Benchmark each property by month and monitor remaining inventory. |
| Does room code matter within a property? | Adjusted D versus A was +16.07 in the city and +11.29 at the resort. | Verify what each code includes before changing the room ladder. |
| Do returning guests pay less? | The gap shrank from −28.78 to −7.17 after adjustment. | Review contract and guest mix before attributing it to loyalty discounts. |
| Do family bookings carry a premium? | The raw gap of +53.38 reversed to −13.40 within modeled guest-count bands. Matched three-person parties differed by −9.08. | Compare similar parties and rooms. Four-person overlap was weak. |
| Does direct business command a premium? | Direct versus Online TA segment was +0.56 with a 95% interval from −1.25 to +2.37. | Evaluate commissions and net contribution. The observed gap remains uncertain. |

![Property-specific fitted mean ADR with pointwise confidence intervals](assets/portfolio/adjusted.png)

The fitted profiles use a common reference booking. The city and resort room codes are anonymized. Shading allows for bookings sharing arrival dates. The [adjusted scenario table](outputs/tables/phase3/hac14.csv) also allows nearby dates to be related. All findings are observational. A change in price could alter demand, which these records cannot measure.

## How well did later predictions work?

The explanatory regression used **73,375 completed stays** after excluding 13 bookings in property and room groups with fewer than 30 observations. Adjusted R² was 74.12%. The full July 2015–August 2017 review took place after prediction decisions were frozen. The separate prediction task estimates positive recorded ADR at arrival, including cancellations. Only property, arrival month, weekday and lead days were accepted. These records cannot reconstruct an initial quote.

Fifteen configurations competed on three expanding historical windows and one later validation period. Selection used equal weights for historical and recent mean absolute error (MAE). The nine-leaf histogram gradient boosting model was frozen before the May–August 2017 test on **21,998 bookings**.

| Held-out method | MAE ↓ | RMSE ↓ | R² ↑ | Mean bias |
|---|---:|---:|---:|---:|
| Histogram gradient boosting | 36.84 | 49.79 | 0.049 | −27.99 |
| Historical property-month median | 38.13 | 52.26 | −0.048 | −29.12 |
| Historical mean | 48.85 | 66.29 | −0.685 | −42.27 |
| Historical median | 53.19 | 70.66 | −0.915 | −48.84 |

The model reduced MAE by **3.37%** against the seasonal median. It still underestimated later rates by **27.99** on average. August MAE reached 46.93. Historical fit and future accuracy answer different questions across different populations. Use the app to explore scenarios, with no claim of live pricing accuracy or revenue optimization.

[Validation leaderboard](outputs/metrics/phase4/leaderboard.csv) · [Test errors by segment](outputs/metrics/phase4/segments.csv) · [Six management actions](outputs/tables/action_register.csv)

## Interactive simulator

![Two resort stays compared with the verified historical pipeline](assets/portfolio/comparison.png)

Two Monday arrivals at the resort, booked 30 days ahead, illustrate the seasonal difference. Estimates are 55.58 in January and 192.93 in August. Three nights cost 166.74 and 578.78 in the same source units. Nights multiply the unrounded estimate. The comparison does not establish the effect of changing dates.

## Analytical workflow

```mermaid
flowchart TD
    A["1 Business Problem"] --> B["2 Data Preparation"]
    B --> C["3 Exploratory Data Analysis"]
    C --> D["4 Statistical Testing"]
    D --> E["5 Multiple Linear Regression"]
    B --> F["6 Machine Learning"]
    E --> H
    F --> G["7 Interactive Price Simulator and Streamlit Application"]
    G --> H["8 Business Recommendations"]
```

| Step | Review the work | Outcome |
|---|---|---|
| 1 | [Business Problem](notebooks/01_business_problem.ipynb) | Stakeholders, decision, hypotheses and scope |
| 2 | [Data Preparation](notebooks/02_data_preparation.ipynb) | Missing codes, repeated rows, feature timing and separate populations |
| 3 | [Exploratory Data Analysis](notebooks/03_exploratory_data_analysis.ipynb) | Seasonal comparisons, distributions and guest mix |
| 4 | [Statistical Testing](notebooks/04_statistical_testing.ipynb) | Welch tests, corrected comparisons and clustered uncertainty |
| 5 | [Multiple Linear Regression](notebooks/05_multiple_linear_regression.ipynb) | Adjusted contrasts, diagnostics and sensitivity checks |
| 6 | [Machine Learning](notebooks/06_machine_learning.ipynb) | Pipelines, chronological selection, held-out errors and interpretation |
| 7 | [Interactive Price Simulator and Streamlit Application](notebooks/07_price_simulator_validation.ipynb) | Estimate validation, edge cases and scenario arithmetic |
| 8 | [Business Recommendations](notebooks/08_business_recommendations.ipynb) | Evidence, proposed actions, risks and validation needs |

## Run the application

From the repository root in Windows PowerShell with Python 3.13 installed, use a new environment for app-only review. Run only trusted copies of serialized model files.

```powershell
py -3.13 -m venv .appenv
.\.appenv\Scripts\python.exe -m pip install -r deployment/requirements.txt
.\.appenv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1 --server.port=8501
```

Open [localhost](http://127.0.0.1:8501/). For the existing research workspace, use the installed `.venv` interpreter instead. The portable version reads summaries and the saved pipeline. It allows one grouping per property and suppresses groups below 30 bookings in the explorer. Combined filters become available locally with the Step 2 `explanatory_all.parquet` file.

## Reproduce the research

Use [the reproduction guide](documentation/REPRODUCTION.md) for clean setup, exact order, verification, and the distinction between replaying saved predictions and a fresh training run. An authorized matching source CSV is required for the research path. It is excluded from Git. The application and report can be reviewed without it.

**Stack** — Python 3.13, pandas, NumPy, SciPy, statsmodels, scikit-learn, Plotly, Streamlit, PyArrow, joblib and Jupyter. The report uses Matplotlib and python-docx.

| Location | Purpose |
|---|---|
| `app.py`, `.streamlit/`, `pages/`, `src/streamlit_helpers.py` | Navigation, theme, eight page scripts and shared readers and charts |
| `src/`, `tests/` | Analysis, notebook builders, simulator logic and checks |
| `data/`, `models/` | [Dictionary](data/data_dictionary.csv), local research frames and frozen artifacts |
| `outputs/tables/`, `outputs/metrics/` | Grouped evidence, validation scores and selection record |
| `assets/portfolio/`, `documentation/` | App screenshots, report exhibits and operating guides |
| `deployment/` | Cloud entry point and app-only dependencies |

## Source, limits and acknowledgments

Nuno Antonio, Ana de Almeida and Luis Nunes (2019), [Hotel booking demand datasets](https://doi.org/10.1016/j.dib.2018.11.126), *Data in Brief* 22, 41–49. The authors describe one city and one resort property, July 2015–August 2017. Their article is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The supplied combined file matches the documented counts, but its distribution history remains unconfirmed. The original researchers did not conduct this portfolio analysis.

The study preserves repeated patterns, separates outcomes and checks alternative treatments. Only 2016 is complete. Offer history, competitor prices, remaining supply, events and demand are missing. Validate future models on new dates. No optimal price, causal effect or financial return is established.

**Reference CSV SHA-256**

```text
7c2ae42a7353905ea136e5c2287f17c92c5435826598bfbb8491c6f0c7b1fc06
```
