"""Plot only aggregates. The offline report embeds one copy of Plotly."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from plotly.offline import get_plotlyjs
from html import escape
from inference import ROOT

TEAL,ORANGE,NAVY='#007971','#be531d','#19344a'


def theme(f,h=420):
    f.update_layout(template='plotly_white',height=h,colorway=[TEAL,ORANGE,NAVY],
        font=dict(family='Arial',color=NAVY,size=13),margin=dict(t=58,r=28,b=64,l=50),
        legend=dict(orientation='h',y=-.16))
    return f


def intervals(g,key,axis='Difference in ADR'):
    f = go.Figure(go.Scatter(x=g.estimate,y=g[key].astype(str),mode='markers',
        marker=dict(size=9,color=TEAL),error_x=dict(type='data',array=g.hi-g.estimate,color=TEAL),
        hovertemplate='%{y} · %{x:.2f}<extra></extra>'))
    f.add_vline(x=0,line_color=ORANGE,line_dash='dot')
    f.update_xaxes(title=axis)
    f.update_yaxes(type='category',automargin=True,autorange='reversed')
    return theme(f,max(300,34*len(g)+100))


def test_plots(t):
    g = t['groups'].copy()
    g['label']=g.question+' · '+g.level.astype(str)
    f = go.Figure(go.Bar(x=g.sd,y=g.label,orientation='h',customdata=g.n,
        hovertemplate='%{y} · SD %{x:.1f} · n=%{customdata}<extra></extra>'))
    f.update_yaxes(automargin=True)
    f.update_xaxes(title='Standard deviation of ADR')
    return [theme(f,760),intervals(t['cluster'].iloc[:3],'question'),
            intervals(t['months'],'month','Resort minus city · ADR'),
            intervals(t['posthoc'].assign(pair=lambda g:g.question+' · '+g.comparison),'pair'),
            intervals(t['correlations'].assign(estimate=lambda g:g.r,label=lambda g:g.field+' · '+g.method),
                      'label','Correlation · approximate independent-row intervals')]


def model_plots(t,r):
    g=t['model_comparison']
    f=go.Figure(go.Bar(x=g.model,y=100*g.adj_r2,text=(100*g.adj_r2).round(2),textposition='auto'))
    f.update_yaxes(title='Adjusted R² (%)',range=[0,80])
    charts=[theme(f)]
    profile=go.Figure()
    for site,a in t['profile'].groupby('site'):
        profile.add_scatter(x=a.month,y=a.estimate,name=site,error_y=dict(array=a.hi-a.estimate),mode='lines+markers')
    profile.update_xaxes(type='category',title='Arrival month')
    profile.update_yaxes(title='Fitted mean ADR')
    charts.extend([theme(profile),intervals(t['hac14'],'scenario')])
    co=t['coefficients'].iloc[1:]
    charts.append(intervals(co,'term','Coefficient in model units'))
    b=t['residual_bins']
    q=t['qq']
    f=make_subplots(rows=2,cols=2,vertical_spacing=.20,horizontal_spacing=.15,
        subplot_titles=['Mean error by fitted band','Normal Q–Q','Error distribution','Influence by leverage'])
    f.add_trace(go.Scatter(x=b.fitted,y=b.mean_error,error_y=dict(array=b.sd),mode='markers'),1,1)
    f.add_hline(y=0,line_dash='dot',row=1,col=1)
    f.add_trace(go.Scatter(x=q.normal,y=q.observed,mode='markers'),1,2)
    f.add_trace(go.Scatter(x=[-3,3],y=[-3,3],mode='lines',line_color=NAVY),1,2)
    counts,edges=np.histogram(r.error,bins=100)
    f.add_trace(go.Bar(x=(edges[1:]+edges[:-1])/2,y=counts),2,1)
    # Max Cook distance within each of 50 equal-count leverage bins.
    g=r.sort_values('leverage')
    idx=g.groupby(np.arange(len(g))*50//len(g)).cook.idxmax()
    f.add_trace(go.Scatter(x=g.loc[idx].leverage,y=g.loc[idx].cook,mode='markers'),2,2)
    f.add_hline(y=4/len(r),line_dash='dot',row=2,col=2)
    for i,(x,y) in enumerate([('Fitted ADR','Error ± SD'),('Normal quantile','Scaled error'),('Observed − fitted','Bookings'),('Leverage','Max Cook distance')]):
        f.update_xaxes(title=x,row=i//2+1,col=i%2+1)
        f.update_yaxes(title=y,row=i//2+1,col=i%2+1)
    f.update_layout(showlegend=False)
    charts.append(theme(f,790))
    return charts


def publish(step,plots,stories,d):
    parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Hotel Room Pricing · Evidence</title>
    <style>body{background:#edf3f4;color:#19344a;margin:3% auto;max-width:1050px;font:17px/1.55 system-ui}
    header,section{padding:4%;background:white;margin:1em;border-radius:14px}header{background:#19344a;color:white}
    small{font-weight:bold;color:#007971}h1,h2{line-height:1.2}</style>
    <header>HOTEL ROOM PRICING &nbsp; / &nbsp; '''+f'{d.arrival.min():%b %Y} – {d.arrival.max():%b %Y}'+'''<h1>'''+step+'''</h1>
    Positive-rate checkouts at two properties. ADR is in source units per night.
    Intervals show pointwise 95% uncertainty unless labeled otherwise. All comparisons are observational.</header>''',
    '<script>'+get_plotlyjs()+'</script>']
    for i,(chart,(title,story)) in enumerate(zip(plots,stories,strict=True),1):
        parts.append(f'<section><small>EXHIBIT {i:02}</small><h2>{escape(title)}</h2>')
        parts.append(chart.to_html(include_plotlyjs=False,full_html=False,div_id=f'chart-{i}',config={'displaylogo':False}))
        parts.append('<p>'+escape(story)+'</p></section>')
    (ROOT/'outputs/figures'/('step'+step[0]+'.html')).write_text(''.join(parts)+'</html>',encoding='utf8')
