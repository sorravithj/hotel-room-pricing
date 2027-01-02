"""Rebuild the report exhibits using local numerical outputs only."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
ROOT=Path(__file__).resolve().parents[1]
A=ROOT/'assets/portfolio'
A.mkdir(exist_ok=True)
T=ROOT/'outputs/tables'
F=T/'phase3'
L=ROOT/'outputs/metrics/phase4'
N='#15344E'
G='#00756D'
B='#B04B22'
M='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':10.5,'axes.spines.top':False,
    'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,
    'axes.labelcolor':N,'axes.titlecolor':N,'text.color':N,'xtick.color':N,'ytick.color':N,
    'xtick.major.size':0,'ytick.major.size':0,'axes.grid':True,'axes.grid.axis':'y','grid.color':'#d9e4e7',
    'axes.axisbelow':True,'axes.titleweight':'bold','legend.frameon':False})


def save(name):
    plt.tight_layout(pad=.65)
    plt.savefig(A/(name+'.png'),dpi=200,facecolor='white')
    plt.close()


def seasonal(name,data):
    fig,ax=plt.subplots(figsize=(8.4,3.55))
    for (site,g),color,marker,line in zip(data.groupby('site'),[N,G],['o','D'],['--','-']):
        ax.plot(g.month,g.estimate,color=color,marker=marker,ls=line,label=site.split()[0],lw=2.5,ms=5)
        if 'lo' in g:
            ax.fill_between(g.month.to_numpy(),g.lo.to_numpy(),g.hi.to_numpy(),color=color,alpha=.13)
    ax.set_xticks(range(1,13),M)
    ax.set_ylabel('Mean ADR in source units')
    ax.set_ylim(0,1.13*data.estimate.max())
    ax.legend(ncol=2,loc='upper left')
    save(name)


def forest(frame,name,label,height):
    fig,ax=plt.subplots(figsize=(8.4,height))
    ax.grid(False)
    ax.xaxis.grid(True,color='#d9e4e7')
    ax.axvline(0,color=N,ls='--',lw=1)
    for i,(_,r) in enumerate(frame.iterrows()):
        ax.errorbar(r.estimate,i,xerr=r.hi-r.estimate,color=G if r.lo*r.hi>0 else B,fmt='o',capsize=4,lw=2)
    ax.set_yticks(range(len(frame)),frame[label])
    ax.invert_yaxis()
    ax.set_xlabel('Difference in nightly rate units with 95% intervals')
    save(name)


def build(analysis_only=False):
    monthly = pd.read_csv(T/'monthly.csv')
    monthly['date'] = pd.to_datetime(dict(year=monthly.arrival_date_year, month=monthly.arrival_month, day=1))
    counts = monthly.pivot(index='date',columns='hotel',values='n').fillna(0)
    counts.index = counts.index.strftime('%b %y')
    ax = counts.plot.bar(stacked=True, color=[N,G],figsize=(8.4,3.4),width=.8)
    ax.set(xlabel='',ylabel='Completed bookings',ylim=(0,counts.sum(axis=1).max()*1.26))
    ax.legend(ncol=2,loc='upper left')
    save('overview')
    seasonal('seasonal',pd.read_csv(T/'arrival_month.csv').rename(columns={'hotel':'site','mean':'estimate','arrival_month':'month'}))
    seasonal('adjusted',pd.read_csv(F/'profile.csv'))
    a=pd.read_csv(F/'hac14.csv')
    forest(a.iloc[[0,1,2,3,4,5,6,7,12,13]],'contrasts','scenario',4.2)
    c=pd.read_csv(F/'coefficients.csv')
    forest(c[c.term.isin(['City room D','Resort room D','Family','Returning','Guests 3','Segment Direct','Segment Corporate','Meal HB'])],'coefficients','term',3.5)
    a=pd.read_csv(F/'months.csv')
    a['calendar']=M
    forest(a,'months','calendar',4.4)
    fig,(ax,bx)=plt.subplots(1,2,figsize=(8.4,3.4))
    d=pd.read_csv(F/'residual_bins.csv')
    ax.errorbar(d.fitted,d.mean_error,yerr=d.sd,color=G,fmt='o',ms=4,lw=1)
    ax.axhline(0,color=N,ls='--')
    ax.set(xlabel='Fitted ADR',ylabel='Mean error ± one SD',title='Error by fitted band')
    q=pd.read_csv(F/'qq.csv')
    bx.plot(q.normal,q.observed,color=G,lw=2)
    bx.plot([-3,3],[-3,3],ls='--',color=N)
    bx.set(xlabel='Normal quantile',ylabel='Scaled residual',title='Normal quantile check')
    save('diagnostics')
    a=pd.read_csv(T/'lead_band.csv')
    fig,ax=plt.subplots(figsize=(8.4,2.85))
    bars=ax.bar(a.lead_band,a['mean'],color=[N,N,G,G,G,N],width=.68)
    ax.bar_label(bars,fmt='%.1f',padding=3)
    ax.set(ylabel='Mean ADR',xlabel='Days from entry to arrival',ylim=(0,a['mean'].max()*1.2))
    save('lead')
    if analysis_only:
        return
    a=pd.read_csv(L/'importance.csv').sort_values('mae_increase')
    fig,ax=plt.subplots(figsize=(8.4,2.65))
    ax.grid(False)
    ax.barh(['Weekday','Lead days','Month','Property'],a.mae_increase,color=[N,N,G,G],xerr=a.sd)
    for i,v in enumerate(a.mae_increase):
        ax.text(v+.15,i,f'{v:.2f}',va='center')
    ax.set(xlim=(0,8.3),xlabel='Increase in validation MAE after shuffling')
    save('importance')
    data=json.loads((ROOT/'outputs/metrics/phase5/display.json').read_text())
    x,y,n=data['xy']
    fig,(ax,bx)=plt.subplots(1,2,figsize=(8.4,3.35))
    ax.scatter(x,y,c=np.log1p(n),cmap='viridis_r',marker='s',s=18)
    ax.plot([0,255],[0,255],ls='--',color=B)
    ax.set(xlabel='Recorded ADR',ylabel='Estimated ADR',title='Recorded and estimated')
    h,c=data['hist']
    bx.bar(h,c,width=h[1]-h[0],color=G)
    bx.axvline(0,ls='--',color=B)
    bx.set(xlabel='Recorded minus estimated ADR',ylabel='Bookings',title='Direction of errors')
    save('errors')
    a=pd.read_csv(L/'segments.csv').query("group=='month'")
    fig,ax=plt.subplots(figsize=(8.4,3.0))
    x=np.arange(4)
    for y,shift,color,label in [(a.actual,-.18,N,'Recorded'),(a.predicted,.18,G,'Estimated')]:
        bars=ax.bar(x+shift,y,width=.36,color=color,label=label)
        ax.bar_label(bars,fmt='%.1f',padding=3)
    ax.set_xticks(x,M[4:8])
    ax.set_ylim(0,205)
    ax.legend(ncol=2,loc='upper left')
    ax.set_ylabel('Mean ADR')
    save('summer')
    print('Figures ready')


if __name__=='__main__':
    build()
