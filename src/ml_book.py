"""Generate the Step 6 notebook from source and run in a clean kernel."""
from pathlib import Path
import nbformat as nb
from nbclient import NotebookClient
from ml_report import STORIES
ROOT=Path(__file__).resolve().parents[1]
cells=[]


def md(s):
    cells.append(nb.v4.new_markdown_cell(s.strip()))


def code(s):
    cells.append(nb.v4.new_code_cell(s.strip()))


def chart(i,why,body=''):
    title,story=STORIES[i]
    md(f'## 6.{i+3} {title}\n\n{why}')
    code(body+f'\nfigs[{i}].show()')
    md(story)


md("""# STEP 6 — Machine Learning
## 6.1 Can historical booking records estimate later ADR?
Estimate positive recorded ADR at arrival for the two observed properties, including cancellations. This is a retrospective benchmark. The data do not establish initial quotes, future demand or the revenue-maximizing price. A revenue analyst needs a comparison with simple historical prices and a clear account of the largest misses.

**Inputs.** Run Step 2 first. The project environment supplies pandas, NumPy, scikit-learn, PyArrow, joblib and Plotly. The next cell locates the modules, checks date separation and reads only training and validation records plus the status-date ledger. Output includes a frozen model, metrics, local predictions and an [offline review](../outputs/figures/step6.html).""")
code("""from pathlib import Path
import sys,json
root=Path.cwd()
if root.name=='notebooks':
    root=root.parent
sys.path.insert(0,str(root/'src'))
from learning import development,windows,pipeline,X,FINAL,OUT,MODEL,evaluate,freeze,sklearn,SEED
from holdout import locked,benchmark,score,CACHE
from ml_report import read_table,graphs,report
from IPython.display import display
import pandas as pd
import numpy as np
import plotly.io as pio
pio.renderers.default='plotly_mimetype'
pd.set_option('display.max_columns',25)
d=development()
print('Python',sys.version.split()[0],'scikit-learn',sklearn.__version__,'seed',SEED)
print(X)
for name,a,b in windows(d):
    print(name,'training',len(a),'scored',len(b),'last training status',a.known.max().date())""")
md("""Three expanding time splits score July–August, September–October and November–December 2016. This starts after a full year of history. Validation uses January–April 2017. All earlier arrivals can train once final status predates each origin. Final status is a conservative proxy for rate availability, which was never timestamped directly. Of 18,223 validation bookings, 397 lacked mature outcomes by May 1. Their exclusion may change the mix near the boundary. The frozen refit includes 95,000 eligible records. The final window is retrospective and scored after outcomes are known.

## 6.2 Which methods deserve comparison?
Historical means minimize squared error among constants and medians minimize absolute error. OLS estimates additive price differences. Ridge shrinks coefficients, Lasso can set some to zero and Elastic Net combines these penalties. KNN uses 40 nearby examples. A single tree allows thresholds, forests average 60 trees, and histogram gradient boosting successively corrects errors. All return continuous rate estimates. Skip SVR and neural networks because four inputs and limited annual cycles give little reason to accept their extra cost.

Inside each fit, impute categorical modes and one-hot encode property, month and weekday. Unseen categories are ignored by the encoder, while the serving wrapper rejects unsupported values. Drop reference levels for OLS. Fill lead time with the training median and scale by training variation. No late booking fields, status or row identifiers enter X. Retain the canceled 5,400 record in training. Its leverage on squared loss motivates absolute-loss trials.

The code below runs the full workflow in a fresh project and otherwise reuses the recorded experiment. Inspect src/learning.py for the 15 configurations. Tree depth is 6 or 12, forest leaf minimum 15 or 80 and boosting uses 9 or 31 leaves with squared or absolute loss. Boosting runs 100 iterations at 0.08 with internal random early stopping disabled. Rank by half average fold MAE plus half recent MAE, breaking ties by stability then fit time. Fit the winner again, record hashes and score the test only after selection. Subsequent notebook runs rebuild figures from cached errors.""")
code("""# Protect the evaluated run. Only a new experiment trains from scratch.
if not (OUT/'selection.json').exists():
    assert not CACHE.exists() and not (OUT/'test.json').exists()
    leaderboard=evaluate(d)
    freeze(d,leaderboard)
if not (OUT/'seasonal_reference.csv').exists():
    benchmark()
lock=locked()
if not (OUT/'test.json').exists():
    score()
result=json.loads((OUT/'test.json').read_text())
assert result['model_hash']==lock['sha256']
board=read_table('leaderboard')
figs=graphs()
report(figs)
display(read_table('windows'))
print(lock['winner'],lock['n'],'refit rows',lock['bytes'],'bytes')
display(pipeline(lock['winner']))""")
md("""The selected histogram boosting pipeline caps each tree at nine leaves and uses squared loss. Its compact model fits a portfolio application. A lower score only indicates a preference under the stated weighting. The latest validation season is not a substitute for a full year.""")
chart(0,"""MAE averages absolute misses. RMSE squares errors before averaging and taking a square root, so large misses matter more. Both use source rate units. R² compares squared errors with the evaluated sample's own mean. A negative value means worse performance than that retrospective constant. Read each row as one configuration. Unprefixed metrics are validation results. Gap is validation minus training MAE. CV standard deviations measure variation across three calendar windows. Fit seconds and per-row batch milliseconds are machine-specific.""",
"""display(board.round(4))""")
chart(1,"""Inspect the three time windows and validation separately. The seasonal reference uses prior property-month medians and was evaluated as an additional benchmark outside the selection contest. Compare training gaps with the calendar shifts before diagnosing overfitting.""",
"""folds=read_table('folds')
display(folds[folds.model==lock['winner']].round(3))
display(read_table('seasonal_reference').round(3))""")
md("""Validation MAE of 20.04 is below training MAE of 23.02. This alone cannot rule out overfitting because the seasons differ. The depth-12 tree fits training more closely than depth six. The additive linear methods miss site-specific seasonality. The shallow tree is easier to explain and more stable. Boosting wins narrowly on the declared score, fits in about half a second in the recorded validation run and preserves nonlinear interactions.""")
chart(2,"""Shuffle each original validation column eight times while holding the trained model fixed. Measure the increase in MAE against the unshuffled validation error. Shuffling before encoding moves an entire set of related indicators together. Correlated predictors can dilute importance or create unusual combinations.""",
"""display(read_table('importance').round(3))""")
chart(3,"""Average validation-model estimates over the same lead and weekday distribution after setting property and month. These two-way partial dependence profiles are scenario summaries. SHAP was deferred because four original inputs are covered by permutation and these profiles.""")
md("""The property-specific seasonal curves agree qualitatively with Step 5. That analysis used completed stays, additional explanatory fields and in-sample fit. Its R² cannot be read as a forecast benchmark for this different target population.""")
chart(4,"""Use the locked May–August results. The binned scatterplot shows booking density in five-unit squares without embedding individual bookings. Compare later average levels to the same four months in 2016 to check for calendar drift.""",
"""prior=d[(d.arrival.dt.year==2016)&d.arrival_month.between(5,8)]
print('May–August 2016 mean',round(prior.adr.mean(),2))
print('May–August 2017 mean',round(lock['training_mean']-result['overall'][2]['bias'],2))""")
md("""Recorded rates rose from 118.87 to 137.84 across matching months. Changes in product mix, demand or policy could all contribute. The model lacks a direct measure of market conditions.""")
chart(5,"""Compare the refit with constants and property-month medians computed from the same mature history. Bias is mean estimate minus observation. The check uses cached results and cannot change selection.""",
"""display(pd.DataFrame(result['overall']).round(4))""")
md("""The test R² of 0.049 and RMSE of 49.79 indicate weak generalization. The seasonal reference is the commercially relevant comparator because it uses simple information already available to the revenue team.""")
chart(6,"""Use the opposite sign to bias for the residual plot, so positive values mean underestimation. Compare median and upper-tail absolute errors to see what a typical and a difficult booking look like.""",
"""print('Absolute error percentiles',round(result['median_absolute_error'],2),round(result['p90_absolute_error'],2))""")
chart(7,"""Group by quantiles of fitted value to reveal systematic misses and spread. Repeated predictions can reduce the number of distinct bins. Zero marks an unbiased band.""")
chart(8,"""Compare like rows by property, available season, month and recorded rate. Each partition totals 21,998. R² within narrow outcome bands is unstable because the denominator is restricted. Prioritize absolute error and signed bias.""",
"""display(read_table('segments').round(3))""")
md("""## 6.12 Decision and handoff
Use the saved estimator only for a clearly labeled historical scenario demonstration. Report test MAE and systematic underpricing next to estimates. Avoid a live quote recommendation or a guaranteed interval. The data contain one property per type and no occupancy, competing offers or contemporaneous demand. New evaluation periods and verified as-of snapshots are needed before changing features or recalibrating. The May–August test remains closed. Step 7 requires approval.""")
book=nb.v4.new_notebook(cells=cells,metadata={'kernelspec':dict(name='python3',display_name='Python 3',language='python')})
NotebookClient(book,kernel_name='python3',timeout=1800,record_timing=False).execute(cwd=str(ROOT/'notebooks'))
nb.validate(book)
nb.write(book,ROOT/'notebooks/06_machine_learning.ipynb')
print('Step 6 passed')
