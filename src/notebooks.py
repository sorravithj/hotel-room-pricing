"""Build the first three notebooks, then run each in a separate Python kernel."""
import sys
from pathlib import Path
import nbformat as nb
from nbclient import NotebookClient
from stories import STORIES

ROOT = Path(__file__).resolve().parents[1]
cells = []


def md(text):
    cells.append(nb.v4.new_markdown_cell(text.strip()))


def code(text):
    cells.append(nb.v4.new_code_cell(text.strip()))


def finish(name):
    book = nb.v4.new_notebook(cells=cells.copy(),metadata={'kernelspec':dict(name='python3',language='python',display_name='Python 3')})
    cells.clear()
    if len(sys.argv)>1 and name[:2] not in sys.argv[1:]:
        return
    client = NotebookClient(book,kernel_name='python3',timeout=180,record_timing=False)
    client.execute(cwd=str(ROOT/'notebooks'))
    nb.validate(book)
    nb.write(book,ROOT/'notebooks'/(name+'.ipynb'))
    print(name,'passed',flush=True)


def start():
    code("""from pathlib import Path
import sys
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from IPython.display import display

# Resolve modules from either the repository root or notebooks directory.
root = Path.cwd()
if root.name == 'notebooks':
    root = root.parent
sys.path.insert(0,str(root/'src'))
from prepare import ROOT, TABLE, DATA
pio.renderers.default = 'plotly_mimetype'
assert ROOT == root
print('Python',sys.version.split()[0], '· pandas',pd.__version__)""")


md("""# STEP 1 — Business Problem
## 1.1 What drives hotel room pricing?
A revenue manager needs a fair comparison for a proposed stay. A high average may reflect a different season, package or guest mix. Commercial teams also need to separate the rates recorded by each channel from the profit left after costs. This study compares two properties and asks how much of the variation can be described, explained conditionally and predicted for later arrivals.

**Input and output.** Use the Phase 1 audit and dictionary to define scope, research questions and measurable success criteria. Python, pandas and Plotly are pinned in the project requirements. The setup checks the working directory so all later files resolve identically.""")
start()
md("""## 1.2 What does one row represent?
The [source article](https://doi.org/10.1016/j.dib.2018.11.126) defines average daily rate (ADR) as lodging transactions divided by stay nights. A three-night stay with 300 in lodging transactions would yield 100 per night. This illustration assumes consistent posting. The source does not confirm the currency here. The booking-level mean gives every booking equal weight. Weighting by nights would instead describe the rate of a typical stay-night.

Read the audited outcome counts and reconcile their sum with the file size. This identifies how many observations can support a completed-stay question before eligibility screens.""")
code("""import json
audit = json.loads((ROOT/'outputs/metrics/audit.json').read_text())
outcomes = pd.Series(audit['status'],name='Bookings')
assert outcomes.sum()==audit['shape'][0]
display(outcomes.to_frame().assign(percent=(100*outcomes/outcomes.sum()).round(2)))
fig = go.Figure(go.Bar(x=outcomes.index,y=outcomes.values,marker_color=['#007974','#18334b','#ba521d']))
fig.update_layout(title='Which bookings reached checkout?',yaxis_title='Bookings',template='plotly_white').show()""")
md("""Use all eligible completed bookings across the recorded period for analysis. The prediction study was frozen separately before the full-period review. Quoted terms for canceled bookings need separate treatment because they do not establish realized lodging revenue. Checkout is itself a selection event and does not prove payment.

## 1.3 What can each analysis answer?
| Lens | Question | Evidence and decision |
|---|---|---|
| Descriptive | What did comparable stays cost? | Distributions and monthly benchmarks for revenue managers |
| Diagnostic | Where does the mix differ? | Within-property comparisons of dates, products, guests and channels |
| Explanatory | Which differences persist after adjustment? | Regression contrasts and confidence intervals for commercial teams |
| Predictive | Can recorded ADR be estimated for later arrivals? | Time-ordered errors against historical benchmarks for analysts |

ADR is the dependent variable. Candidate independent variables include property, calendar, reserved code, length, advance notice, party, guest history and package. They can be related to one another. No factor is presumed important.

## 1.4 Research commitments
Test equal mean ADR across properties and repeat flags, equal rates across supported room codes within a property, and equal monthly patterns across sites. Compare each equality with a two-sided difference. Explore nonlinear lead and stay associations. Later tests should report uncertainty, multiple-comparison corrections and differences in source units. A useful size threshold requires management input.

Success means a reproducible cohort, reconciled outputs, transparent uncertainty, an honest comparison with a baseline and a simulator that clearly identifies unsupported scenarios. A failure to improve on a baseline is informative. Price optimization would require demand response, availability and costs.

**Limitations and handoff.** One property of each type confounds type with location and management. Two partial years surround one complete year. Historical snapshots may include changes. Step 2 distinguishes observed outcomes from information plausibly available before arrival.""")
finish('01_business_problem')

md("""# STEP 2 — Data Preparation
## 2.1 Can we reconstruct the source?
**Objective.** Separate completed-stay analysis from recorded-rate prediction and preserve every original booking for review. Inputs are hotel_bookings.csv, the audit fingerprint and dictionary. Outputs are five analytical Parquet files plus the flagged source, reconciliation tables and sensitivity comparisons. Use pandas, NumPy, PyArrow and Plotly. The setup locates the shared preparation functions.""")
start()
md("""Load the source twice in the preparation module. Raw strings allow exact matching, while typed fields support arithmetic. A SHA-256 fingerprint stops execution if the audited version changes. Review the dictionary for parsed nulls and substantive missingness.""")
code("""from prepare import load, prepare, INPUTS
d = load()
dictionary = pd.read_csv(ROOT/'data/data_dictionary.csv')
display(dictionary[['field','inferred_dtype','distinct_nonnull','null_count','missing_pct','timing']])
print('Rows',len(d),'· additional exact matches',d.extra_copy.sum())
display(d.loc[d.split.eq('train')].nlargest(1,'adr')[['adr','reservation_status','nights']])""")
md("""The source contains repeated patterns. Group bookings can legitimately repeat. Agency and company NULL codes indicate no intermediary. Country remains unknown where missing. Unknown child counts propagate to party totals. Keep original meal codes alongside an SC grouping that includes Undefined.

## 2.2 How are comparisons defined?
The [feature guide](../documentation/FEATURES.md) documents each calculation. The module reconstructs arrival, estimates entry by subtracting lead days and uses calendar bands fixed before analysis. The following reconciliation applies one rule at a time so overlapping anomalies count only once. The split table partitions eligible bookings into completed and other outcomes.""")
code("""# Read saved outputs so this review cannot overwrite frozen prediction files.
ledger = pd.read_csv(TABLE/'cleaning.csv')
sizes = pd.read_csv(TABLE/'split_counts.csv',index_col=0)
completed = pd.read_parquet(DATA/'explanatory_all.parquet')
assert completed.index.equals(d.index[d.nights.gt(0) & d.guests.gt(0) & d.adr.gt(0) & d.reservation_status.eq('Check-Out')])
print(f'{len(completed):,} completed bookings, {completed.arrival.min():%d %b %Y} to {completed.arrival.max():%d %b %Y}')
display(ledger,sizes)
assert ledger.removed.sum()+ledger.after.iloc[-1]==len(d)
assert sizes.to_numpy().sum()==len(d)
fig = go.Figure(go.Bar(x=ledger.removed,y=ledger.rule,orientation='h',text=ledger.removed,marker_color='#007974'))
fig.update_layout(title='How many rows leave at each successive screen?',xaxis_title='Bookings removed',template='plotly_white').show()""")
md("""The last row gives the number of completed bookings. The prediction population retains those other outcomes to avoid selecting on future cancellation.

## 2.3 Do the choices move the benchmark?
Compare the full-period benchmark with distinct patterns and an upper-tail sensitivity check. The original training-only audit remains archived separately.""")
code("""a = completed.adr
sensitivity = pd.DataFrame({name: values.agg(['count','mean','median','max']) for name, values in {
    'Completed bookings': a, 'One per pattern': a[~completed.extra_copy],
    'Through P99': a[a <= a.quantile(.99)]}.items()}).T
sensitivity.to_csv(TABLE/'completed_sensitivity.csv')
display(sensitivity.round(3))
display(d.groupby('split').arrival.agg(['min','max','size']))
print('Prediction inputs',INPUTS)""")
md("""The primary analysis preserves repeated patterns, upper-tail rates, positive parties without an adult and departure mismatches. These remain reviewable in the source.

## 2.4 What information is available?
Use arrival as the historical comparison point. Lead time and calendar are plausible inputs for an arrival-stage estimate of positive recorded ADR. Initial quotes cannot be reconstructed. The prediction files contain only allowlisted inputs plus target, date and row index. No learned transformation has run. Training dates end in December 2016, validation spans January–April 2017 and testing spans May–August 2017. Each later window covers different seasons. Purge records without available labels at each future fold before fitting. Entry-based splits would truncate long leads near the end of coverage.

**Next.** Step 3 reads all eligible completed bookings. This retrospective analysis does not change prediction model selection or evaluation.""")
finish('02_data_preparation')

md("""# STEP 3 — Exploratory Data Analysis
## 3.1 How do rates vary among eligible checkouts?
Use the full-period explanatory Parquet file to identify questions worth testing. Outputs include ten interactive exhibits, grouped tables and an offline [report](../outputs/figures/pricing.html). Python, pandas, NumPy, PyArrow and Plotly power the summaries. The setup resolves local modules. Rates are in source units per night and every booking has equal weight.""")
start()
md("""Verify the time boundary before constructing charts. The shared exhibit function computes counts, means, medians and standard deviations by group. The distribution summary shows dispersion and the upper tail. Shared dates with the frozen prediction study are used only for retrospective analysis.""")
code("""from explore import exhibits, publish, summary
from stories import STORIES
d = pd.read_parquet(DATA/'explanatory_all.parquet')
assert d.reservation_status.eq('Check-Out').all() and d.adr.gt(0).all()
from stories import findings
stories = findings(d)
charts = exhibits(d)
assert set(charts)==set(STORIES)
publish(charts,stories,d)
stats = d.adr.describe(percentiles=[.25,.5,.75,.99])
stats['skewness'] = d.adr.skew()
stats.to_csv(TABLE/'distribution.csv')
display(stats.round(3),summary(d,'hotel').round(2))""")
md("""Compare property averages alongside dispersion. The median is less sensitive to unusually high rates.""")
methods = ['Compare a ten-unit histogram with property quartiles to assess spread and long tails.',
           'Use actual arrival months to distinguish seasonal movement from a pooled difference.',
           'Align calendar months and restrict year comparisons to shared months to reduce coverage bias.',
           'Group booked codes by property to compare products before assignment.',
           'Use fixed booking bands to contrast advance notice, duration and weekend exposure.',
           'Show grouped means and count-weighted moving averages to check for curvature.',
           'Separate party size from the presence of children or babies to assess booking mix.',
           'Compare the repeat flag and arrangement categories before attributing a loyalty effect.',
           'Keep segment, booking route and meal package separate because they represent different decisions.',
           'Compare ordinary correlations with rank correlations to assess direction and monotonicity.']
for i,(key,question) in enumerate(STORIES.items()):
    md(f'## 3.{i+2} {question}\n\n{methods[i]}')
    extra = {'calendar':"display(summary(d[d.groupby('arrival_month').arrival_date_year.transform('nunique').eq(d.arrival_date_year.nunique())],['hotel','arrival_date_year']).round(2))",
             'party':"display(summary(d,'family').round(2))",
             'rooms':"display(pd.read_csv(TABLE/'rooms.csv').round(2))"}.get(key,'')
    code(f"# Render the completed-booking comparison.\n{extra}\ncharts['{key}'].show()\nprint(stories['{key}'][1])")
md("""## 3.12 Questions for statistical review
Prioritize the property-by-month interaction, D versus A within property, family composition and returning versus first-recorded guests. Examine curved lead and duration terms. Check commercial contrasts within overlapping dates and products. These are exploratory leads subject to selection and repeated booking patterns. No significance, causal effect or revenue gain has been established.""")
finish('03_exploratory_data_analysis')
