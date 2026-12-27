"""Historical positive recorded-rate estimation. Selection never opens the test file."""
from pathlib import Path
import time,json,hashlib
import numpy as np
import pandas as pd
import joblib,sklearn
from threadpoolctl import threadpool_limits
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import make_pipeline
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression,Ridge,Lasso,ElasticNet
from sklearn.tree import DecisionTreeRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.ensemble import RandomForestRegressor,HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error,root_mean_squared_error,r2_score

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/processed'
OUT=ROOT/'outputs/metrics/phase4'
OUT.mkdir(exist_ok=True,parents=True)
MODEL=ROOT/'models/adr_pipeline.joblib'
PRIVATE=ROOT/'outputs/private'
PRIVATE.mkdir(exist_ok=True)
X=['hotel','arrival_month','arrival_dow','lead_time']
SEED=42
LIMIT=threadpool_limits(1)
FINAL=pd.Timestamp('2017-05-01')
CUTS=pd.to_datetime(['2016-07-01','2016-09-01','2016-11-01','2017-01-01','2017-05-01'])


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(name):
    d=pd.read_parquet(DATA/f'prediction_{name}.parquet')
    assert d.columns.tolist()==['arrival',*X,'adr'] and d.index.is_unique
    assert d.adr.gt(0).all() and d.arrival.is_monotonic_increasing
    return d


def development():
    a,b=read('train'),read('validation')
    assert a.arrival.max()<CUTS[-2]<=b.arrival.min() and b.arrival.max()<FINAL
    d=pd.concat([a,b],verify_integrity=True)
    d['known']=pd.read_parquet(DATA/'bookings_flagged.parquet',columns=['status_date']).loc[d.index,'status_date']
    assert d.known.notna().all()
    return d


def windows(d):
    for i,(start,end) in enumerate(zip(CUTS[:-1],CUTS[1:])):
        train=d[(d.arrival<start)&(d.known<start)]
        # Use only validation outcomes available by selection day.
        valid=d[(d.arrival>=start)&(d.arrival<end)&(d.known<FINAL)]
        assert train.known.max()<start and train.arrival.max()<valid.arrival.min()
        assert valid.index.intersection(train.index).empty
        yield ('validation' if i==3 else f'cv{i+1}'),train,valid


def candidates():
    options={'Mean':DummyRegressor(strategy='mean'),'Median':DummyRegressor(strategy='median'),
        'OLS':LinearRegression(),'Ridge':Ridge(alpha=10),'Lasso':Lasso(alpha=.03,max_iter=3000),
        'Elastic Net':ElasticNet(alpha=.04,l1_ratio=.5,max_iter=3000),
        'KNN 40':KNeighborsRegressor(n_neighbors=40,algorithm='kd_tree',n_jobs=1)}
    for depth in [6,12]:
        options[f'Tree {depth}']=DecisionTreeRegressor(max_depth=depth,min_samples_leaf=40,random_state=SEED)
    for leaf in [15,80]:
        options[f'Forest {leaf}']=RandomForestRegressor(n_estimators=60,min_samples_leaf=leaf,n_jobs=1,random_state=SEED)
    for loss in ['absolute_error','squared_error']:
        for leaves in [9,31]:
            options[f'Boost {loss.split("_")[0]} {leaves}']=HistGradientBoostingRegressor(
                loss=loss,max_leaf_nodes=leaves,min_samples_leaf=40,max_iter=100,learning_rate=.08,
                early_stopping=False,random_state=SEED)
    return options


def pipeline(name):
    cat=make_pipeline(SimpleImputer(strategy='most_frequent'),
                      OneHotEncoder(handle_unknown='ignore',sparse_output=False,drop='first' if name=='OLS' else None))
    num=make_pipeline(SimpleImputer(strategy='median'),StandardScaler())
    return make_pipeline(ColumnTransformer([('category',cat,X[:3]),('days',num,X[3:])]),candidates()[name])


def metrics(y,p):
    return dict(mae=mean_absolute_error(y,p),rmse=root_mean_squared_error(y,p),r2=r2_score(y,p),
                bias=np.mean(p-np.asarray(y)))


def evaluate(d):
    results=[]
    ledger=[]
    for fold,a,b in windows(d):
        start=b.arrival.min()
        ledger.append(dict(fold=fold,train=len(a),excluded_late=int((d.arrival<start).sum()-len(a)),
                           last_label=str(a.known.max().date()),first_score=str(start.date()),
                           last_score=str(b.arrival.max().date()),scored=len(b)))
        for name in candidates():
            model=pipeline(name)
            t=time.perf_counter()
            model.fit(a[X],a.adr)
            elapsed=time.perf_counter()-t
            train=metrics(a.adr,model.predict(a[X]))
            t=time.perf_counter()
            prediction=model.predict(b[X])
            ms=(time.perf_counter()-t)*1000/len(b)
            results.append(dict(fold=fold,model=name,fit_seconds=elapsed,ms_per_row=ms,
                **{'train_'+k:v for k,v in train.items()},**metrics(b.adr,prediction)))
        print(fold,'finished',flush=True)
    f=pd.DataFrame(results)
    f.to_csv(OUT/'folds.csv',index=False)
    pd.DataFrame(ledger).to_csv(OUT/'windows.csv',index=False)
    cv=f[f.fold!='validation'].groupby('model')[['mae','rmse','r2']].agg(['mean','std'])
    cv.columns=['cv_'+a+'_'+b for a,b in cv.columns]
    rank=f[f.fold=='validation'].set_index('model').drop(columns='fold').join(cv)
    rank['gap']=rank.mae-rank.train_mae
    # Equal weight to average historical performance and the most recent window.
    rank['score']=.5*(rank.mae+rank.cv_mae_mean)
    rank=rank.sort_values(['score','cv_mae_std','fit_seconds'])
    rank.to_csv(OUT/'leaderboard.csv')
    return rank


def freeze(d,rank):
    if (OUT/'test.json').exists():
        raise RuntimeError('Test already scored. Preserve the locked run.')
    name=rank.index[0]
    _,a,b=list(windows(d))[-1]
    check=pipeline(name).fit(a[X],a.adr)
    imp=permutation_importance(check,b[X],b.adr,n_repeats=8,random_state=SEED,scoring='neg_mean_absolute_error')
    pd.DataFrame(dict(feature=X,mae_increase=imp.importances_mean,sd=imp.importances_std)).to_csv(OUT/'importance.csv',index=False)
    # Marginal predictions on a fixed validation mix. These are model summaries only.
    rows=[]
    for hotel in sorted(b.hotel.unique()):
        for month in range(1,13):
            scenario=b[X].assign(hotel=hotel,arrival_month=month)
            rows.append(dict(hotel=hotel,month=month,average=check.predict(scenario).mean()))
    pd.DataFrame(rows).to_csv(OUT/'dependence.csv',index=False)
    mature=d[d.known<FINAL]
    fitted=pipeline(name).fit(mature[X],mature.adr)
    joblib.dump(fitted,MODEL,compress=3)
    assert np.allclose(joblib.load(MODEL).predict(b[X]),fitted.predict(b[X]))
    lock=dict(winner=name,score=rank.score.iloc[0],rule='Half mean CV MAE plus half validation MAE',
              features=X,sklearn=sklearn.__version__,seed=SEED,n=len(mature),cutoff=str(FINAL.date()),
              last_status=str(mature.known.max().date()),bytes=MODEL.stat().st_size,sha256=digest(MODEL),
              leaderboard=digest(OUT/'leaderboard.csv'),training_median=mature.adr.median(),training_mean=mature.adr.mean())
    (OUT/'selection.json').write_text(json.dumps(lock,indent=2))
    return lock


if __name__=='__main__':
    assert not (OUT/'selection.json').exists()
    d=development()
    rank=evaluate(d)
    print(rank[['mae','cv_mae_mean','cv_mae_std','score','fit_seconds']].round(3).to_string())
    print(freeze(d,rank))
