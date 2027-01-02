"""Check published figures, notebook execution, effect estimates and covariance."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
import nbformat
from scipy import stats

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from regression import design, sample, OUT
read = lambda key:pd.read_csv(OUT/(key+'.csv'))
d = sample()
assert len(d)==pd.read_csv(OUT.parent/'cleaning.csv').after.iloc[-1]
assert d.arrival.nunique()==read('diagnostics').clusters.iloc[0]
for k,charts in [('04',5),('05',5)]:
    path, = (root/'notebooks').glob(k+'_*.ipynb')
    b = nbformat.read(path,as_version=4)
    nbformat.validate(b)
    code = [c for c in b.cells if c.cell_type=='code']
    assert [c.execution_count for c in code]==list(range(1,len(code)+1))
    out = [o for c in code for o in c.outputs]
    assert all(o.output_type!='error' for o in out)
    assert sum('application/vnd.plotly.v1+json' in o.get('data',{}) for o in out)==charts
    h=(root/'outputs/figures'/f'step{k[-1]}.html').read_text(encoding='utf8')
    assert h.count('<section>')==charts and '<script src=' not in h
    print(k,len(code),'cells passed')
for name in ['primary','variance','cluster','posthoc','months','correlations','blocks','scenarios','weekly','hac14','channels']:
    tab=read(name).sort_values('p')
    # Independently reconstruct Holm step-down probabilities.
    assert np.allclose(tab.holm,np.minimum(1,np.maximum.accumulate(tab.p.to_numpy()*np.arange(len(tab),0,-1))),atol=1e-14)
    assert tab.decision.eq('Reject').equals(tab.holm.lt(.05))
groups=d.groupby(['arrival_month','site']).adr.mean().unstack()
assert np.allclose(groups.Resort-groups.City,read('months').estimate)
levels=read('groups').groupby('question').size()
assert len(read('posthoc'))==sum(k*(k-1)//2 for k in levels if k>2)
for i,key in enumerate([d.site=='City',d.is_repeated_guest==1,d.family]):
    a,b=d.loc[key,'adr'],d.loc[~key,'adr']
    t=(a.mean()-b.mean())/np.sqrt(a.var()/len(a)+b.var()/len(b))
    assert np.isclose(t,read('primary').statistic.iloc[i])
    assert np.isclose(a.mean()-b.mean(),read('cluster').estimate.iloc[i])
s=d[d.supported]
assert len(s)==read('model_comparison').n.iloc[-1]
m=json.loads((root/'models/explanatory_ols.json').read_text())
x=design(s)
assert ['const',*x.columns]==m['columns']
X=np.column_stack([np.ones(len(s)),x])
y=s.adr.to_numpy()
b=np.array(m['coefficients'])
assert np.allclose(b,np.linalg.lstsq(X,y,rcond=None)[0])
e=y-X@b
n,k=X.shape
assert np.isclose(e@e,read('anova').SS.iloc[1])
assert np.isclose(1-e@e/np.sum((y-y.mean())**2),read('model_comparison').r2.iloc[-1])
assert np.allclose(read('coefficients').estimate,b)
assert (X@b<0).sum()==read('diagnostics').negative_fits.iloc[0]
# Reconstruct date-cluster and 14-day Bartlett sandwich matrices from scores.
daily=pd.DataFrame(X*e[:,None]).groupby(s.arrival.to_numpy()).sum().to_numpy()
bread=np.linalg.inv(X.T@X)
meat=daily.T@daily
factor=len(daily)/(len(daily)-1)*(n-1)/(n-k)
assert np.allclose(bread@meat@bread*factor,m['date_covariance'])
for lag in range(1,15):
    off=daily[:-lag].T@daily[lag:]
    meat+=(1-lag/15)*(off+off.T)
assert np.allclose(bread@meat@bread*factor,m['daily_hac14'])
w=np.array([c in ('Month 08','Resort month 08') for c in m['columns']],float)
row=read('hac14').set_index('scenario').loc['Resort Aug vs Jan']
assert np.isclose(w@b,row.estimate)
assert np.isclose(w@np.array(m['daily_hac14'])@w,row.se**2)
assert np.isclose(row.hi,row.estimate+stats.t.ppf(.975,len(daily)-1)*row.se)
assert np.allclose(read('robustness').query("variant=='Primary'").estimate,read('scenarios').estimate)
print('PASS: Holm, Welch, monthly contrasts, model reload, least squares, sums of squares, clustered and serial covariance, confidence interval')
