"""Development and one-time holdout summaries. No fitting or test rescoring."""
import json
from html import escape
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs
from learning import ROOT,OUT,digest
from holdout import CACHE,locked

TEAL,ORANGE,NAVY='#007971','#bf551d','#19344a'
STORIES=[
('Which model balances historical and recent errors?',
'Each score averages historical fold MAE and January–April validation MAE with equal weight. Lower is better. Boosting with nine leaves scores 25.71 versus 26.35 for the depth-six tree. Their small gap makes season-by-season stability important.'),
('Does the ranking hold across windows?',
'The depth-six tree has lower average historical MAE (30.98 versus 31.39), while boosting wins the recent comparison (20.04 versus 21.71). The selected model misses by 42.80 in July–August 2016. That early summer warning matters for interpreting the later test.'),
('Which inputs does the validation model rely on?',
'Shuffling the property raises validation MAE by 7.21 units. Month adds 4.13, lead time 0.87 and weekday 0.20. Bars show the mean increase over eight permutations and whiskers show one standard deviation. These are sensitivities to shuffling, not causal effects. What seasonal pattern is the model using?'),
('How does estimated seasonality differ by site?',
'Holding the validation mix of weekdays and lead times fixed, the validation model averages 175.46 at the resort in August versus 52.27 in January. The city comparison is 110.92 versus 78.89. These synthetic profiles may include uncommon combinations. Does the final refit generalize to later arrivals?'),
('How close are the locked estimates to recorded rates?',
'Color shows the log of one plus the count of bookings in each bin. The diagonal marks perfect agreement. Recorded ADR averages 137.84 and estimates average 109.85. The model compresses high rates toward the middle. Compare its error with a simple seasonal benchmark.'),
('How large is the advantage over historical prices?',
'The model averages 36.84 absolute error versus 38.13 for the historical property-month median. That is a 3.37% reduction in error, with no evidence here of revenue gains. Inspect the direction of the errors before using the estimates.'),
('Are errors symmetric?',
'Positive residuals mean the recorded price exceeded the estimate. The average residual is +27.99. Half of absolute errors are at most 26.60, while one in ten is above about 82.58. These sample percentiles are not individual prediction intervals. Where is the shortfall concentrated?'),
('Do misses vary with fitted price?',
'Each point summarizes one fitted-price band. Whiskers span its tenth to ninetieth residual percentiles. Persistent positive residuals indicate underestimation. High actual rates can occur even in moderate fitted bands. Compare by property and season next.'),
('Which groups need the most caution?',
'Resort MAE is 42.25 versus 34.36 in the city. May averages 30.94 and June–August 39.18. For recorded ADR of 175 or above, error reaches 85.12. Price bands use known outcomes for diagnosis only. The simple seasonal benchmark wins below 125. Treat the model as a historical comparison tool.')]
 

def read_table(name):
    return pd.read_csv(OUT/(name+'.csv'))


def graphs():
    lock=locked()
    result=json.loads((OUT/'test.json').read_text())
    assert result['cache_hash']==digest(CACHE) and result['model_hash']==lock['sha256']
    z=pd.read_parquet(CACHE)
    f=read_table('leaderboard').iloc[::-1]
    figs=[]
    def add(fig,x,y,h=440):
        fig.update_layout(template='plotly_white',height=h,font=dict(family='Arial',color=NAVY),
                          colorway=[TEAL,ORANGE,NAVY],margin=dict(t=20,b=70,l=65,r=25),
                          legend=dict(orientation='h',y=-.22))
        fig.update_xaxes(title=x,automargin=True)
        fig.update_yaxes(title=y,automargin=True)
        figs.append(fig)
    add(go.Figure(go.Bar(x=f.score,y=f.model,orientation='h',marker_color=[TEAL if a==lock['winner'] else NAVY for a in f.model],
        text=f.score.round(2),textposition='auto')),'Selection score · lower is better','',540)
    fig=go.Figure()
    for name in [lock['winner'],'Tree 6','Median']:
        a=read_table('folds').query('model==@name')
        fig.add_scatter(x=['Jul–Aug 16','Sep–Oct 16','Nov–Dec 16','Jan–Apr 17'],y=a.mae,name=name)
    add(fig,'Scoring window','Mean absolute error')
    a=read_table('importance').sort_values('mae_increase')
    add(go.Figure(go.Bar(x=a.mae_increase,y=a.feature,orientation='h',error_x=dict(array=a.sd))),'Increase in MAE','',300)
    fig=go.Figure()
    for hotel,g in read_table('dependence').groupby('hotel'):
        fig.add_scatter(x=g.month,y=g.average,name=hotel)
    fig.update_xaxes(dtick=1)
    add(fig,'Arrival month','Average estimate')
    high=int(np.ceil(z.adr.max()/10)*10)
    counts,xe,ye=np.histogram2d(z.adr,z.prediction,bins=[np.arange(0,high+6,5),np.arange(0,high+6,5)])
    fig=go.Figure(go.Heatmap(x=xe[:-1]+2.5,y=ye[:-1]+2.5,z=np.log1p(counts.T),customdata=counts.T,
        hovertemplate='Recorded bin %{x} · estimate bin %{y} · n=%{customdata}<extra></extra>',
        colorscale=['#f1f5f6',TEAL,NAVY],colorbar_title='log(1+n)'))
    fig.add_shape(type='line',x0=0,y0=0,x1=high,y1=high,line_color=ORANGE)
    add(fig,'Recorded ADR','Estimated ADR',510)
    overall=pd.DataFrame(result['overall'])
    add(go.Figure(go.Bar(x=overall.mae,y=overall.model,orientation='h',text=overall.mae.round(2))),'Test MAE','',310)
    n,edges=np.histogram(z.residual,bins=60)
    fig=go.Figure(go.Bar(x=(edges[1:]+edges[:-1])/2,y=n))
    fig.add_vline(x=0,line_color=ORANGE)
    add(fig,'Recorded minus estimated ADR','Bookings')
    g=z.groupby(pd.qcut(z.prediction,20,duplicates='drop'),observed=True)
    avg=g.residual.mean()
    fig=go.Figure(go.Scatter(x=g.prediction.mean(),y=avg,mode='markers',
        error_y=dict(symmetric=False,array=g.residual.quantile(.9)-avg,arrayminus=avg-g.residual.quantile(.1))))
    fig.add_hline(y=0,line_color=ORANGE)
    add(fig,'Mean estimate in band','Mean residual')
    s=read_table('segments').query("group!='month'").iloc[::-1]
    fig=go.Figure()
    for title,col in [('Boosting','mae'),('Property-month median','seasonal_mae')]:
        fig.add_bar(y=s.level,x=s[col],name=title,orientation='h',customdata=s.n,hovertemplate='%{y} · %{x:.2f} · n=%{customdata}')
    add(fig,'Test MAE','',520)
    return figs


def report(figs):
    parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Hotel Room Pricing · Machine learning</title>
    <style>body{background:#edf3f4;color:#19344a;margin:3% auto;max-width:1000px;font:17px/1.55 system-ui}
    header,section{padding:4%;background:white;margin:1em;border-radius:14px}header{background:#19344a;color:white}
    small{font-weight:bold;color:#007971}h1,h2{line-height:1.2}</style>
    <header>HOTEL ROOM PRICING &nbsp; / &nbsp; STEP 6<h1>What did the model miss in summer 2017?</h1>
    May–August 2017 · 21,998 bookings · Positive recorded ADR, including cancellations.
    MAE is the average absolute error in nightly rate units. The model underestimated prices by 27.99 on average.</header>''',
    '<script>'+get_plotlyjs()+'</script>']
    for i,(fig,(title,story)) in enumerate(zip(figs,STORIES,strict=True),1):
        parts.append(f'<section><small>EXHIBIT {i:02}</small><h2>{escape(title)}</h2>')
        parts.append(fig.to_html(full_html=False,include_plotlyjs=False,div_id=f'ml-{i}',config={'displaylogo':False}))
        parts.append('<p>'+escape(story)+'</p></section>')
    (ROOT/'outputs/figures/step6.html').write_text(''.join(parts)+'</html>',encoding='utf8')
