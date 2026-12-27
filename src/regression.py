"""Named model matrices and estimated contrasts for the explanatory cohort."""
from inference import sample, save, fit, contrast, joint, adjust, OUT, ROOT
import json
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.diagnostic import het_breuschpagan


def design(d,stage=3):
    x = pd.DataFrame({'Resort':d.site.eq('Resort').astype(float)})
    def add(s,key,ref):
        assert ref in s.unique()
        for level in sorted(s.unique()):
            if level!=ref:
                x[key+' '+level] = s.eq(level).astype(float)
    if stage==0:
        return x
    add(d.month,'Month','01')
    x['Year 2015'] = d.arrival_date_year.eq(2015).astype(float)
    for site in ['City','Resort']:
        add(d.room.where(d.site==site,'A'),site+' room','A')
    add(d.guests.clip(upper=4).astype(int).astype(str),'Guests','2')
    x['Family'] = d.family.astype(float)
    x['Returning'] = d.is_repeated_guest
    add(d.market_segment,'Segment','Online TA')
    add(d.meal_group,'Meal','BB')
    add(d.customer_type,'Customer','Transient')
    x['Weekend share'] = d.weekend_share
    if stage<3:
        x['Lead days'] = d.lead_time-30
        x['Nights'] = d.nights-3
    else:
        x['Log lead'] = np.log((d.lead_time+1)/31)
        x['Log nights'] = np.log(d.nights/3)
        for col in ['Log lead','Log nights']:
            x[col+' squared'] = x[col]**2
    if stage>=2:
        for i in range(2,13):
            x[f'Resort month {i:02}'] = x.Resort*x[f'Month {i:02}']
    return x.astype(float)


def estimates(m):
    comparisons = {'City D vs A':{'City room D':1},'Resort D vs A':{'Resort room D':1},
        'Returning vs other':{'Returning':1},'Family within size band':{'Family':1},
        'Three vs two guests':{'Guests 3':1},'Direct vs Online TA':{'Segment Direct':1},
        'Corporate vs Online TA':{'Segment Corporate':1},'HB vs BB':{'Meal HB':1},
        'City Aug vs Jan':{'Month 08':1},'Resort Aug vs Jan':{'Month 08':1,'Resort month 08':1},
        'Resort vs City Jan A':{'Resort':1},'Resort vs City Aug A':{'Resort':1,'Resort month 08':1}}
    for label,col,val in [('Lead 90 vs 30 days','Log lead',np.log(91/31)),('Seven vs three nights','Log nights',np.log(7/3))]:
        comparisons[label]={col:val,col+' squared':val**2}
    return adjust(pd.DataFrame([dict(scenario=k,**contrast(m,v)) for k,v in comparisons.items()]))


def regress(data):
    d = data[data.supported].copy()
    assert len(d)==48850
    comparison = []
    for stage,label in enumerate(['Property','Additive','Monthly interaction','Flexible timing']):
        x = design(d,stage)
        m = fit(d.adr,x,d.arrival)
        comparison.append(dict(model=label,n=m.nobs,parameters=len(m.params),r2=m.rsquared,
            adj_r2=m.rsquared_adj,aic=m.aic,bic=m.bic,rse=np.sqrt(m.mse_resid),rss=m.ssr))
    assert m.model.rank==len(m.params)
    names = m.params.index
    X = m.model.exog
    e = m.resid.to_numpy()
    n,k = X.shape
    inv = m.normalized_cov_params.to_numpy()
    leverage = ((X@inv)*X).sum(1)
    cook = e**2*leverage/(k*m.mse_resid*(1-leverage)**2)
    vif = np.diag(np.linalg.inv(x.corr().to_numpy()))
    coef = pd.DataFrame(dict(term=names,estimate=m.params,se=m.bse,t=m.tvalues,p=m.pvalues,
        lo=m.conf_int()[0],hi=m.conf_int()[1],hc3_se=m.HC3_se,vif=np.r_[np.nan,vif])).reset_index(drop=True)
    blocks = []
    for block,prefix in [('Property × month','Resort month'),('Within-site room',('Resort room','City room')),
                         ('Guest mix',('Guests','Family')),('Segment','Segment'),('Repeat','Returning'),
                         ('Meal','Meal'),('Arrangement','Customer'),('Advance','Log lead'),('Duration','Log nights'),
                         ('Weekend','Weekend share'),('All calendar and site terms',('Month','Year','Resort month'))]:
        cols = [c for c in names if c.startswith(prefix)]
        if block.startswith('All'):
            cols.append('Resort')
        idx = [names.get_loc(c) for c in cols]
        # Extra residual sum of squares from imposing zero restrictions.
        b = m.params.iloc[idx].to_numpy()
        extra = b@np.linalg.solve(inv[np.ix_(idx,idx)],b)
        blocks.append(dict(block=block,partial_r2=extra/(extra+m.ssr),**joint(m,cols)))
    anova = pd.DataFrame({'source':['Regression','Residual','Total'],'df':[k-1,n-k,n-1],
                          'SS':[m.ess,m.ssr,m.centered_tss]})
    anova['MS'] = anova.SS/anova.df
    anova.loc[2,'MS']=np.nan
    bp = het_breuschpagan(e,X,robust=True)
    overall = joint(m,list(x.columns))
    zfit = (m.fittedvalues-m.fittedvalues.mean())/m.fittedvalues.std()
    auxiliary = fit(d.adr,x.assign(square=zfit**2,cube=zfit**3),d.arrival)
    reset = joint(auxiliary,['square','cube'])
    diag = dict(**overall,clusters=d.arrival.nunique(),BP_LM=bp[0],BP_df=k-1,BP_p=bp[1],
                skew=stats.skew(e),excess_kurtosis=stats.kurtosis(e),max_vif=vif.max(),
                cook_cut=4/n,cook_flags=int((cook>4/n).sum()),max_cook=cook.max(),max_leverage=leverage.max(),
                negative_fits=int((m.fittedvalues<0).sum()),daily_lag1=m.resid.groupby(d.arrival).mean().autocorr())
    diag.update({'RESET_'+key:value for key,value in reset.items()})
    scenarios = estimates(m)
    monthly = []
    for site in ['City','Resort']:
        for month in sorted(d.month.unique()):
            w = {'const':1}
            if month!='01':
                w['Month '+month]=1
            if site=='Resort':
                w['Resort']=1
                if month!='01':
                    w['Resort month '+month]=1
            monthly.append(dict(site=site,month=month,**contrast(m,w)))
    sens = []
    for label,mask in [('Primary',np.ones(n,dtype=bool)),('Distinct patterns',~d.extra_copy),
                       ('Through P99',d.adr<=d.adr.quantile(.99)),('Below Cook screen',cook<=4/n),
                       ('Adult present',d.adults>0),('Consistent departure',d.status_date==d.arrival+pd.to_timedelta(d.nights,unit='D'))]:
        alt = fit(d.adr[mask],x[mask],d.arrival[mask])
        assert alt.model.rank==len(alt.params)
        s = estimates(alt)
        s['variant']=label
        s['n']=len(alt.resid)
        sens.append(s)
    # Test the size of uncertainties under broader time clusters.
    weekly = fit(d.adr,x,d.week)
    week = estimates(weekly)
    # Aggregate score contributions by calendar day before Bartlett weighting.
    from statsmodels.stats.sandwich_covariance import cov_nw_groupsum
    import copy
    hac = copy.deepcopy(m)
    day = (d.arrival-d.arrival.min()).dt.days.to_numpy()
    assert day.max()+1==len(np.unique(day))
    hac._results.cov_params_default = cov_nw_groupsum(m,14,day,use_correction='cluster')
    hac._results._cache.clear()
    timecheck = estimates(hac)
    # Exact matching on a limited set of observed attributes. Retain both groups.
    match = d.loc[d.adults.gt(0)&d.guests.between(2,4)].copy()
    keys = ['site','room','arrival_date_year','month','guests']
    cells = match.groupby(keys+['family']).adr.agg(['mean','size']).unstack().dropna()
    cells['gap'] = cells['mean'][True]-cells['mean'][False]
    cells['weight'] = 1/(1/cells['size'][True]+1/cells['size'][False])
    overlap = []
    for size,g in cells.groupby(level='guests'):
        overlap.append(dict(guests=size,cells=len(g),family_n=g['size'][True].sum(),
                            other_n=g['size'][False].sum(),gap=np.average(g.gap,weights=g.weight)))
    # Replace segment instead of adding nearly duplicate channel indicators.
    channel = pd.get_dummies(d.distribution_channel,prefix='Channel',dtype=float).drop(columns='Channel_TA/TO')
    ok = d.distribution_channel!='Undefined'
    altx = pd.concat([x.loc[:,~x.columns.str.startswith('Segment')],channel.drop(columns='Channel_Undefined')],axis=1)
    alt = fit(d.adr[ok],altx[ok],d.arrival[ok])
    channels = adjust(pd.DataFrame([dict(route=c,**contrast(alt,{c:1})) for c in altx if c.startswith('Channel')]))
    residual = pd.DataFrame(dict(fitted=m.fittedvalues,error=e,cook=cook,leverage=leverage))
    bins = residual.groupby(pd.qcut(residual.fitted,20,duplicates='drop'),observed=True).agg(
        fitted=('fitted','mean'),mean_error=('error','mean'),sd=('error','std'),n=('error','size')).reset_index(drop=True)
    q = np.linspace(.001,.999,199)
    qq = pd.DataFrame(dict(normal=stats.norm.ppf(q),observed=np.quantile(e/np.sqrt(m.mse_resid),q)))
    outputs = dict(model_comparison=comparison,anova=anova,coefficients=coef,diagnostics=[diag],overlap=overlap,hac14=timecheck,
        blocks=adjust(pd.DataFrame(blocks)),scenarios=scenarios,weekly=week,profile=monthly,
        robustness=pd.concat(sens,ignore_index=True),channels=channels,residual_bins=bins,qq=qq)
    tables = {key:save(key,value) for key,value in outputs.items()}
    # Export fitted equation and covariance only. No booking-level data.
    artifact = dict(target='adr',purpose='Historical explanatory OLS',n=n,
                    design='src/regression.py design(stage=3)',columns=list(names),
                    coefficients=m.params.tolist(),date_covariance=m.cov_params().to_numpy().tolist(),
                    daily_hac14=hac.cov_params().to_numpy().tolist(),df=overall['df2'])
    (ROOT/'models/explanatory_ols.json').write_text(json.dumps(artifact,allow_nan=False),encoding='utf8')
    return tables,residual


if __name__=='__main__':
    t,r = regress(sample())
    for k in ['model_comparison','diagnostics','blocks','scenarios','channels']:
        print(t[k].round(5).to_string(index=False))
