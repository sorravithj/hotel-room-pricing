"""Scenario calculations shared by notebooks, tests and UI."""
from datetime import date,timedelta
import json
from numbers import Integral
import numpy as np
import pandas as pd
from src.rate_estimate import ROOT,estimate

OUT=ROOT/'outputs/metrics/phase5'
LOW=date(2015,7,1)
HIGH=date(2017,8,31)


def build():
    """Derive display summaries from saved predictions, never fit or rescore."""
    from hashlib import sha256
    meta=ROOT/'outputs/metrics/phase4'
    file=ROOT/'outputs/private/phase4_predictions.parquet'
    assert json.loads((meta/'test.json').read_text())['cache_hash']==sha256(file.read_bytes()).hexdigest()
    z=pd.read_parquet(file)
    assert len(z)==21998
    edges=np.arange(0,int(max(z.adr.max(),z.prediction.max()))+11,10)
    n,_,_=np.histogram2d(z.adr,z.prediction,bins=[edges,edges])
    mid=edges[:-1]+5
    i,j=np.nonzero(n)
    counts,e=np.histogram(z.residual,bins=45)
    d=pd.read_parquet(ROOT/'data/processed/bookings_flagged.parquet',
        columns=['hotel','arrival_month','arrival_dow','lead_time','status_date','arrival','adr','guests','nights'])
    d=d[(d.arrival<'2017-05-01')&(d.status_date<'2017-05-01')&(d.adr>0)&(d.guests>0)&(d.nights>0)]
    assert len(d)==95000
    by=d.groupby(['hotel','arrival_month']).adr.median()
    support=[]
    for (hotel,m,w),g in d.groupby(['hotel','arrival_month','arrival_dow']):
        support.append([hotel,int(m),int(w),float(by[hotel,m]),int(g.lead_time.min()),int(g.lead_time.max()),len(g)])
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'display.json').write_text(json.dumps(dict(
        xy=[mid[i].tolist(),mid[j].tolist(),n[i,j].astype(int).tolist()],
        hist=[((e[1:]+e[:-1])/2).tolist(),counts.tolist()],support=support)))


def scenario(model,support,hotel,arrival,lead,nights):
    if type(arrival) is not date or not LOW<=arrival<=HIGH:
        raise ValueError('Choose an arrival date within the historical window.')
    if isinstance(nights,bool) or not isinstance(nights,Integral) or not 1<=nights<=69:
        raise ValueError('Enter a whole number of nights from 1 to 69.')
    m,w=arrival.month,arrival.weekday()
    rate=estimate(model,hotel,m,w,lead)
    if not np.isfinite(rate) or rate<=0:
        raise ValueError('The model could not provide a positive estimate.')
    _,_,_,median,lo,hi,n=next(r for r in support if r[:3]==[hotel,m,w])
    warnings=[]
    if not lo<=lead<=hi:
        warnings.append(f'Outside the observed {lo}–{hi} day lead range for this property, month and weekday.')
    if nights>14:
        warnings.append('Long stay. A single nightly rate may poorly approximate the total.')
    if arrival>=date(2017,5,1):
        warnings.append('This arrival is in the later test period. Average estimates fell short by 27.99.')
    return dict(adr=rate,total=rate*nights,benchmark=median,n=n,booking=arrival-timedelta(days=int(lead)),
                checkout=arrival+timedelta(days=int(nights)),warnings=warnings)


def difference(a,b):
    gap=b['adr']-a['adr']
    return dict(gap=gap,absolute=abs(gap),percent=100*gap/a['adr'],total=b['total']-a['total'])


if __name__=='__main__':
    build()
