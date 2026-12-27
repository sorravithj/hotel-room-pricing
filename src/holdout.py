"""One locked evaluation. Subsequent reports reuse the saved predictions."""
import json
import numpy as np
import pandas as pd
import joblib
from learning import OUT,PRIVATE,MODEL,X,FINAL,read,development,digest,metrics,windows

CACHE=PRIVATE/'phase4_predictions.parquet'


def seasonal(a,b):
    medians=a.groupby(['hotel','arrival_month']).adr.median()
    return medians.reindex(pd.MultiIndex.from_frame(b[['hotel','arrival_month']])).to_numpy()


def benchmark():
    rows=[]
    for fold,a,b in windows(development()):
        rows.append(dict(fold=fold,**metrics(b.adr,seasonal(a,b))))
    pd.DataFrame(rows).to_csv(OUT/'seasonal_reference.csv',index=False)
    return rows


def locked():
    lock=json.loads((OUT/'selection.json').read_text())
    assert lock['sha256']==digest(MODEL) and lock['leaderboard']==digest(OUT/'leaderboard.csv')
    assert lock['features']==X and pd.Timestamp(lock['last_status'])<FINAL
    return lock


def score():
    lock=locked()
    if CACHE.exists() or (OUT/'test.json').exists():
        raise RuntimeError('Evaluation is already recorded. Use the saved metrics.')
    d=development()
    mature=d[d.known<FINAL]
    assert len(mature)==lock['n']
    model=joblib.load(MODEL)
    b=read('test')
    assert len(b)==21998 and b.arrival.min()>=FINAL and b.index.intersection(d.index).empty
    prediction=model.predict(b[X])
    assert np.isfinite(prediction).all()
    z=b[['arrival','hotel','adr']].copy()
    z['prediction']=prediction
    z['seasonal']=seasonal(mature,b)
    z['residual']=z.adr-z.prediction
    z['season']=np.where(z.arrival.dt.month==5,'Spring (May)','Summer (Jun-Aug)')
    z['month']=z.arrival.dt.month
    z['rate_band']=pd.cut(z.adr,[0,75,125,175,np.inf],right=False,labels=['Below 75','75 to <125','125 to <175','175+'])
    z.to_parquet(CACHE)
    return summarize(z,lock)


def summarize(z,lock):
    overall=[]
    for name,p in [(lock['winner'],z.prediction),('Property-month median',z.seasonal),
                   ('Mean',np.full(len(z),lock['training_mean'])),('Median',np.full(len(z),lock['training_median']))]:
        overall.append(dict(model=name,n=len(z),**metrics(z.adr,p)))
    slices=[]
    for group in ['hotel','season','month','rate_band']:
        for key,g in z.groupby(group,observed=True):
            slices.append(dict(group=group,level=str(key),n=len(g),actual=g.adr.mean(),predicted=g.prediction.mean(),
                               seasonal_mae=metrics(g.adr,g.seasonal)['mae'],**metrics(g.adr,g.prediction)))
    pd.DataFrame(slices).to_csv(OUT/'segments.csv',index=False)
    result=dict(overall=overall,model_hash=lock['sha256'],cache_hash=digest(CACHE),
                median_absolute_error=z.residual.abs().median(),p90_absolute_error=z.residual.abs().quantile(.9),
                min_estimate=z.prediction.min(),max_estimate=z.prediction.max())
    (OUT/'test.json').write_text(json.dumps(result,indent=2))
    return result


if __name__=='__main__':
    print(score())
