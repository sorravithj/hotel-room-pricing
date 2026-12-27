"""Generate and execute the review notebooks without fitting or test rescoring."""
from pathlib import Path
import nbformat as nb
from nbclient import NotebookClient

ROOT=Path(__file__).resolve().parents[1]
cells=[]


def md(s):
    cells.append(nb.v4.new_markdown_cell(s.strip()))


def code(s):
    cells.append(nb.v4.new_code_cell(s.strip()))


def setup():
    code("""from pathlib import Path
import json,sys
root=Path.cwd()
if root.name=='notebooks':
    root=root.parent
sys.path.insert(0,str(root))
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio
from IPython.display import display,Markdown
from threadpoolctl import threadpool_limits
limit=threadpool_limits(1)
pio.renderers.default='plotly_mimetype'
print('Python',sys.version.split()[0], 'pandas',pd.__version__)""")


def finish(name):
    book=nb.v4.new_notebook(cells=cells.copy(),metadata={'kernelspec':dict(name='python3',display_name='Python 3',language='python')})
    cells.clear()
    NotebookClient(book,kernel_name='python3',timeout=180,record_timing=False).execute(cwd=str(ROOT/'notebooks'))
    nb.validate(book)
    nb.write(book,ROOT/'notebooks'/(name+'.ipynb'))
    print(name,'passed',flush=True)


md("""# STEP 7 — Interactive Price Simulator and Streamlit Application
## 7.1 Can two historical stays be compared reliably?
The simulator translates booking characteristics into a nightly estimate and an illustrative accommodation total. Verify the interface against the frozen pipeline. Use the project Python environment with pandas, NumPy, scikit-learn, joblib and Plotly. Inputs are the Step 6 pipeline, its selection manifest and precomputed training support. Outputs are two scenario estimates, a difference table and validation checks.

The setup resolves the root from either working directory and sets single-threaded numerical execution for repeatable small-batch checks. No models are trained.""")
setup()
md("""## 7.2 Do the inputs reach the right estimator?
The model loader checks the local artifact against the recorded hash. Read only trusted local files. The support table summarizes the 95,000 eligible development bookings. If absent, reconstruct aggregates from existing Step 6 artifacts. Verify that the model sees four fields in the recorded order. No status, observed price or guest count is passed.""")
code("""from datetime import date
from src.scenarios import scenario,difference,build,OUT,LOW,HIGH
from src.rate_estimate import load_model
if not (OUT/'display.json').exists():
    build()
support=json.loads((OUT/'display.json').read_text())['support']
model=load_model()
names=['hotel','arrival_month','arrival_dow','lead_time']
assert list(model.feature_names_in_)==names
assert sum(row[-1] for row in support)==95000
print(type(model[-1]).__name__,len(support),'property / month / weekday cells')""")
md("""All 168 property, month and weekday combinations have observations. The lead-time range inside each cell can still be narrow. The simulator warns about extrapolation. Dates are historical and the year is absent from the model.

## 7.3 What changes between the two default stays?
Compare two Monday arrivals at the resort. Keep 30 days of notice and three nights in each case. The scenario helper derives weekday and month from the selected date. Multiply the unrounded daily estimate by nights for a constant-rate illustration. The comparison median uses property and month only. Verify the estimates directly with the saved pipeline.""")
code("""days=[date(2016,1,11),date(2016,8,8)]
a,b=[scenario(model,support,'Resort Hotel',day,30,3) for day in days]
direct=model.predict(pd.DataFrame([['Resort Hotel',1,0,30],['Resort Hotel',8,0,30]],columns=names))
assert np.allclose(direct,[a['adr'],b['adr']])
assert np.allclose(direct*3,[a['total'],b['total']])
results=pd.DataFrame([a,b],index=['A · January','B · August'])
display(results[['adr','total','benchmark','booking','checkout']].round(2))
diff=difference(a,b)
assert np.isclose(diff['percent'],100*(direct[1]/direct[0]-1))
assert np.isclose(diff['total'],3*diff['gap'])
display(pd.DataFrame([diff]).round(2))
fig=go.Figure()
for col,label in [('adr','Simulated ADR'),('benchmark','Historical median')]:
    fig.add_bar(x=results.index,y=results[col],name=label)
fig.update_layout(title='Resort · weekday and notice held constant',yaxis_title='Source units per night',
                  template='plotly_white',colorway=['#163955','#007369'])
fig.show()""")
md("""The January estimate is 55.58 and the August estimate is 192.93. The estimated nightly difference is 137.35 and the total difference is 412.04. The small rounding discrepancy when multiplying displayed amounts comes from retaining full precision. The comparison illustrates the model’s seasonal sensitivity. It cannot establish a causal price increase.

## 7.4 How does the simulator handle invalid or unusual requests?
Exercise genuine boundary dates, invalid field types, unsupported dates, nonexistent properties and long stays. Reversing A and B must flip the signed gap. Changing only length must leave nightly ADR fixed. Verify that overlapping and equal scenarios remain well defined.""")
code("""from datetime import timedelta
valid=('City Hotel',date(2016,3,2),30,2)
for i,value in [(0,'Other'),(1,None),(1,LOW-timedelta(days=1)),(1,HIGH+timedelta(days=1)),
                (2,-1),(2,710),(2,False),(3,0),(3,70),(3,1.5)]:
    args=list(valid)
    args[i]=value
    try:
        scenario(model,support,*args)
    except ValueError:
        continue
    raise AssertionError(args)
for day in [LOW,HIGH,date(2016,2,29)]:
    assert scenario(model,support,'City Hotel',day,0,1)['adr']>0
long=scenario(model,support,'Resort Hotel',days[0],30,69)
assert long['adr']==a['adr'] and long['warnings']
assert difference(a,a)['absolute']==0
assert difference(b,a)['gap']==-diff['gap']
assert difference(a,long)['total']>0
print('Boundary, invalid input, long-stay and comparison checks passed.')""")
md("""## 7.5 Interpretation and handoff
The inputs behave as expected. Test MAE was 36.84 and the average prediction was 27.99 below the recorded outcome. These are sample statistics. Individual prediction intervals would require a separately calibrated and validated procedure. The historical target includes cancellations, the currency is unverified and the estimate excludes daily repricing and separate fees. Step 8 uses these limitations to set boundaries for management use.""")
finish('07_price_simulator_validation')

md("""# STEP 8 — Business Recommendations
## 8.1 What should hotel managers investigate first?
This executive review combines adjusted comparisons from Step 5 with locked forecast errors from Step 6. Required libraries are pandas, NumPy and Plotly. Outputs include a prioritized action register and an evidence plot. The setup resolves paths and records versions. The register uses the same text and source tables as the app.""")
setup()
md("""## 8.2 Which comparisons have a clear business interpretation?
Select representative comparisons in source rate units. Display the direction, magnitude and pointwise 95% interval allowing error dependence through fourteen daily lags. Each contrast represents a different comparison. The chart is not a measure of revenue or a ranking of causal impact.""")
code("""from src.advice import actions
data=root/'outputs'
est=pd.read_csv(data/'tables/phase3/hac14.csv').set_index('scenario')
keys=['Resort Aug vs Jan','City Aug vs Jan','City D vs A','Resort D vs A',
      'Returning vs other','Direct vs Online TA','Lead 90 vs 30 days','Seven vs three nights']
g=est.loc[keys]
assert (g.lo<g.estimate).all() and (g.hi>g.estimate).all()
display(g[['estimate','lo','hi','decision']].round(2))
fig=go.Figure(go.Scatter(y=g.index,x=g.estimate,mode='markers',marker_color='#007369',
                         error_x=dict(array=g.hi-g.estimate)))
fig.add_vline(x=0,line_dash='dot',line_color='#B25323')
fig.update_layout(title='Adjusted booking comparisons · 48,850 completed stays',template='plotly_white',
                  xaxis_title='Difference in ADR',yaxis_autorange='reversed',height=460)
fig.show()""")
md("""The August–January gap is 126.96 at the resort and 30.94 in the city. Prioritize property-specific seasonal reviews. D versus A is positive at both properties. Confirm the physical room mapping before comparing offers. Direct versus Online TA spans zero. A decision on distribution spending needs channel costs. Returning-guest differences are much smaller after adjustment. Avoid assuming a loyalty discount caused the raw gap.

## 8.3 Can a model safely automate pricing?
Read the previously scored comparison, without new test predictions. Compare the frozen estimator with a property-month median. Mean absolute error is the average size of a miss. Bias measures the average signed estimate minus observation.""")
code("""test=json.loads((data/'metrics/phase4/test.json').read_text())
metrics=pd.DataFrame(test['overall'])
display(metrics.round(3))
gain=100*(1-metrics.mae.iloc[0]/metrics.mae.iloc[1])
print(f'Error reduction against seasonal median: {gain:.2f}%')
assert metrics.bias.iloc[0]<0 and metrics.mae.iloc[0]<metrics.mae.iloc[1]""")
md("""The 3.37% improvement in error is small beside a mean shortfall of 27.99. The test covered May through August 2017 at two properties. Seasonal drift and missing demand signals limit generalization. Restrict the model to educational comparisons and evaluate new data before operational use.

## 8.4 How would we validate each recommendation?
Read six management decisions and check that each includes an issue, evidence, interpretation, proposed action, possible benefit, risk and additional data. Save the register for later documentation. No financial benefit is assumed.""")
code("""register=actions()
assert len(register)==6 and register.Area.is_unique
assert register.notna().all().all() and register.map(lambda x:len(x)>0).all().all()
register.to_csv(data/'tables/action_register.csv',index=False,encoding='utf-8-sig')
for _,r in register.iterrows():
    display(Markdown('### '+r.Area+'\\n\\n'+'\\n\\n'.join('**'+k+'** — '+r[k] for k in register.columns[1:])))""")
md("""## 8.5 What drives hotel room pricing?
The clearest recurring pattern is the interaction of month and property. Product, package, guest and commercial mix help explain variation within those comparisons. A useful next study would monitor competitor offers, occupancy, available rooms, events and demand alongside verified offer-time snapshots. Predefine a business threshold and evaluate a pilot on new dates. The observational evidence alone cannot establish optimal prices or revenue gains.

**Handoff.** Reconcile all eight notebooks, the app and the action register during the documentation phase after approval.""")
finish('08_business_recommendations')
