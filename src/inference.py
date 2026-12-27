"""Development-only ADR inference. All comparisons are observational."""
import itertools
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.oneway import anova_oneway
from statsmodels.stats.multitest import multipletests
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/tables/phase3'
OUT.mkdir(exist_ok=True)
LIMIT = threadpool_limits(limits=1)
 

def sample():
    d = pd.read_parquet(ROOT/'data/processed/explanatory_train.parquet')
    assert len(d)==48860 and d.split.eq('train').all() and d.arrival.max()<pd.Timestamp('2017-01-01')
    d['site'] = d.hotel.str.split().str[0]
    d['room'] = d.reserved_room_type
    d['supported'] = d.groupby(['site','room']).adr.transform('size').ge(30)
    d['month'] = d.arrival_month.astype(str).str.zfill(2)
    d['week'] = d.arrival.dt.to_period('W').astype(str)
    return d


def save(name,rows):
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT/(name+'.csv'),index=False)
    return frame


def adjust(frame):
    frame['holm'] = multipletests(frame.p,method='holm')[1]
    frame['decision'] = np.where(frame.holm<.05,'Reject','Do not reject')
    return frame


def fit(y,x,dates):
    return sm.OLS(y,sm.add_constant(x,has_constant='add').astype(float)).fit(
        cov_type='cluster',cov_kwds={'groups':dates},use_t=True)


def contrast(model,weights):
    w = np.array([weights.get(c,0) for c in model.params.index])
    assert set(weights)<=set(model.params.index)
    test = model.t_test(w)
    lo,hi = test.conf_int()[0]
    return dict(estimate=float(w@model.params),se=test.sd.item(),lo=lo,hi=hi,
                statistic=test.tvalue.item(),df=test.df_denom,p=test.pvalue.item())


def joint(model,cols):
    r = np.eye(len(model.params))[[model.params.index.get_loc(c) for c in cols]]
    f = model.f_test(r)
    return dict(statistic=float(f.fvalue),df1=f.df_num,df2=f.df_denom,p=float(f.pvalue))


def welch(a,b):
    test = stats.ttest_ind(a,b,equal_var=False)
    ci = test.confidence_interval()
    df = len(a)+len(b)-2
    pooled = np.sqrt(((len(a)-1)*a.var(ddof=1)+(len(b)-1)*b.var(ddof=1))/df)
    return dict(estimate=a.mean()-b.mean(),lo=ci.low,hi=ci.high,statistic=test.statistic,
                df=test.df,p=test.pvalue,g=(1-3/(4*df-1))*(a.mean()-b.mean())/pooled)


def bootstrap(d,flag,rng):
    # Resample whole calendar weeks, preserving both groups together.
    g = d.groupby(['week',flag]).adr.agg(['sum','size']).unstack(fill_value=0)
    idx = rng.integers(len(g),size=(3000,len(g)))
    means = g['sum'].to_numpy()[idx].sum(1)/g['size'].to_numpy()[idx].sum(1)
    return np.quantile(means[:,1]-means[:,0],[.025,.975])


def run_tests(d):
    rng = np.random.default_rng(42)
    top,groups,pairs,checks,robust = [],[],[],[],[]
    sets = [('City minus Resort',d,d.site.eq('City').astype(int)),
            ('Returning minus other',d,d.is_repeated_guest),
            ('Family minus other',d,d.family.astype(int))]
    for site in ['City','Resort']:
        s = d[(d.site==site)&d.supported]
        sets.append((site+' rooms',s,s.room))
    sets.append(('Market segments',d,d.market_segment))
    for name,s,flag in sets:
        arrays = {}
        for k,g in s.groupby(flag):
            a = g.adr.to_numpy()
            arrays[k]=a
            groups.append(dict(question=name,level=k,n=len(a),dates=g.arrival.nunique(),
                               mean=a.mean(),sd=a.std(ddof=1),skew=stats.skew(a),median=np.median(a)))
        vals = list(arrays.values())
        lev = stats.levene(*vals,center='median')
        checks.append(dict(question=name,F=lev.statistic,df1=len(vals)-1,df2=len(s)-len(vals),p=lev.pvalue))
        x = pd.get_dummies(flag.astype(str),drop_first=True,dtype=float)
        m = fit(s.adr,x,s.arrival)
        if len(vals)==2:
            result = welch(arrays[1],arrays[0])
            top.append(dict(question=name,test='Welch t',df1=1,df2=result.pop('df'),**result))
            bounds = bootstrap(s,flag,rng)
            robust.append(dict(question=name,week_lo=bounds[0],week_hi=bounds[1],**contrast(m,{'1':1})))
        else:
            f = anova_oneway(vals,use_var='unequal')
            eta = 1-sum(((a-a.mean())**2).sum() for a in vals)/((s.adr-s.adr.mean())**2).sum()
            top.append(dict(question=name,test='Welch F',statistic=f.statistic,df1=f.df[0],df2=f.df[1],p=f.pvalue,eta2=eta))
            robust.append(dict(question=name,**joint(m,x.columns)))
            for a,b in itertools.combinations(arrays,2):
                weights = {c:int(c==b)-int(c==a) for c in x.columns}
                pairs.append(dict(question=name,comparison=f'{b} minus {a}',**contrast(m,weights)))
    # A joint interaction test comes before month-specific simple contrasts.
    mo = pd.get_dummies(d.month,drop_first=True,dtype=float)
    resort = d.site.eq('Resort').astype(float)
    cross = mo.mul(resort,axis=0).add_prefix('R')
    m = fit(d.adr,pd.concat([resort.rename('resort'),mo,cross],axis=1),d.arrival)
    additive = fit(d.adr,pd.concat([resort.rename('resort'),mo],axis=1),d.arrival)
    top.append(dict(question='Property by month',test='Cluster F',partial_r2=1-m.ssr/additive.ssr,**joint(m,cross.columns)))
    monthly = []
    for month in sorted(d.month.unique()):
        w = {'resort':1}
        if month!='01':
            w['R'+month]=1
        monthly.append(dict(month=month,**contrast(m,w)))
    correlations = []
    for k in ['lead_time','nights','guests','weekend_share']:
        for method in ['Pearson','Spearman']:
            x,y = d[k],d.adr
            if method=='Spearman':
                x,y = x.rank(),y.rank()
            # Fisher intervals below assume independent observations.
            r,p = stats.pearsonr(x,y)
            low,high = np.tanh(np.arctanh(r)+np.array([-1,1])*1.959964/np.sqrt(len(x)-3))
            t = r*np.sqrt((len(x)-2)/(1-r*r))
            z = fit((y-y.mean())/y.std(),((x-x.mean())/x.std()).rename('x'),d.arrival)
            correlations.append(dict(field=k,method=method,r=r,lo=low,hi=high,statistic=t,df=len(x)-2,p=p,
                                     cluster_p=z.pvalues['x']))
    cor = adjust(pd.DataFrame(correlations))
    cor['cluster_holm'] = multipletests(cor.cluster_p,method='holm')[1]
    return {k:save(k,v) for k,v in dict(groups=groups,variance=adjust(pd.DataFrame(checks)),
        primary=adjust(pd.DataFrame(top)),cluster=adjust(pd.DataFrame(robust)),
        posthoc=adjust(pd.DataFrame(pairs)),months=adjust(pd.DataFrame(monthly)),correlations=cor).items()}


if __name__=='__main__':
    tables = run_tests(sample())
    for k in ['primary','cluster','months','correlations']:
        print(tables[k].to_string(index=False))
