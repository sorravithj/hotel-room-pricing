"""Independently verify cached test errors. Never call predict on the final window."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
import nbformat

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from learning import development,windows,OUT,MODEL,FINAL,X,digest
from holdout import locked,CACHE
from rate_estimate import estimate,load_model
from ml_report import read_table

lock=locked()
d=development()
f=read_table('folds')
board=read_table('leaderboard').set_index('model')
assert len(board)==15 and len(f)==60 and not f.duplicated(['model','fold']).any()
for name,a,b in windows(d):
    assert a.known.max()<b.arrival.min() and a.arrival.max()<b.arrival.min()
    assert b.known.max()<FINAL and len(b)==read_table('windows').set_index('fold').loc[name,'scored']
for name,row in board.iterrows():
    g=f[f.model==name].set_index('fold')
    cv=g.loc[['cv1','cv2','cv3']]
    for key in ['mae','rmse','r2']:
        assert np.isclose(row['cv_'+key+'_mean'],cv[key].mean())
        assert np.isclose(row['cv_'+key+'_std'],cv[key].std())
    assert np.isclose(row.score,(cv.mae.mean()+g.loc['validation','mae'])/2)
assert board.score.idxmin()==lock['winner']
m=load_model()
assert m.feature_names_in_.tolist()==X==['hotel','arrival_month','arrival_dow','lead_time']
train=d[d.known<FINAL]
assert len(train)==lock['n']==95000
assert np.isclose(m[0].named_transformers_['days'][-1].mean_[0],train.lead_time.mean())
assert m[0].named_transformers_['days'][-1].n_samples_seen_==len(train)
for args in [('City Hotel',1,0,0),('Resort Hotel',12,6,709),('City Hotel',8,4,50)]:
    pred=estimate(m,*args)
    assert 0<pred<1000 and pred==estimate(load_model(),*args)
    assert pred==m.predict(pd.DataFrame([args],columns=X))[0]
for args in [('Other',2,1,3),('City Hotel',0,0,1),('City Hotel',13,0,1),('City Hotel',1,7,1),
             ('City Hotel',2,3,-1),('Resort Hotel',12,3,710),('City Hotel',2,1,True),('City Hotel',1,0,np.nan)]:
    try:
        estimate(m,*args)
    except ValueError:
        continue
    raise AssertionError(args)
result=json.loads((OUT/'test.json').read_text())
assert result['cache_hash']==digest(CACHE) and result['model_hash']==digest(MODEL)
z=pd.read_parquet(CACHE)
assert z.index.is_unique and not len(z.index.intersection(d.index))
assert len(z)==21998 and z.arrival.min()>=FINAL and z.arrival.max()==pd.Timestamp('2017-08-31')
assert np.allclose(z.residual,z.adr-z.prediction)


def check(g,p,row):
    e=p-g.adr
    assert np.isclose(e.abs().mean(),row['mae'])
    assert np.isclose(np.sqrt((e**2).mean()),row['rmse'])
    assert np.isclose(e.mean(),row['bias'])
    assert np.isclose(1-(e**2).sum()/((g.adr-g.adr.mean())**2).sum(),row['r2'])
    assert len(g)==row['n']


for p,row in zip([z.prediction,z.seasonal,train.adr.mean(),train.adr.median()],result['overall'],strict=True):
    check(z,p,row)
for group,table in read_table('segments').groupby('group'):
    assert table.n.sum()==len(z)
    for _,r in table.iterrows():
        g=z[z[group].astype(str)==r.level]
        check(g,g.prediction,r)
        assert np.isclose((g.adr-g.seasonal).abs().mean(),r.seasonal_mae)
book=nbformat.read(root/'notebooks/06_machine_learning.ipynb',as_version=4)
nbformat.validate(book)
code=[c for c in book.cells if c.cell_type=='code']
assert [c.execution_count for c in code]==list(range(1,12))
outputs=[o for c in code for o in c.outputs]
assert not any(o.output_type=='error' for o in outputs)
assert sum('application/vnd.plotly.v1+json' in o.get('data',{}) for o in outputs)==9
html=(root/'outputs/figures/step6.html').read_text(encoding='utf8')
assert html.count('<section>')==9 and '<script src=' not in html
print('PASS: time splits, model ranking, preprocessing, reload, inputs, cached metrics, slices and 9 exhibits')
