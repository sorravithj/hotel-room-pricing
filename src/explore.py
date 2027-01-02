"""Aggregate-only Plotly exhibits shared by the notebook and offline report."""
import calendar
from html import escape
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from prepare import ROOT, TABLE

INK, TEAL, GOLD = '#18334b','#007974','#ba521d'
COLORS = [TEAL,GOLD]
LABEL = dict(lead_time='Lead days',nights='Nights',guests='Guests',weekend_share='Weekend share',adr='ADR')
MONTH = list(calendar.month_abbr)[1:]


def summary(d, keys):
    return d.groupby(keys,observed=True).adr.agg(n='size',mean='mean',median='median',sd='std').reset_index()


def exhibits(d):
    charts = {}
    def save(key,fig,height=390):
        fig.update_layout(template='plotly_white',font=dict(family='Arial',color=INK),
                          height=height,margin=dict(l=60,r=24,t=58,b=74),
                          legend=dict(orientation='h',y=-.23),colorway=COLORS)
        charts[key] = fig

    # Bin counts and precomputed quartiles avoid embedding booking records.
    fig = make_subplots(rows=1,cols=2,subplot_titles=['Distribution · bin width 10','Middle 50% and full range'])
    n,edges = np.histogram(d.adr,bins=np.arange(0, int(d.adr.max())+11,10))
    fig.add_trace(go.Bar(x=edges[:-1]+5,y=n,width=9,marker_color=TEAL,
                         hovertemplate='Bin midpoint %{x} · %{y:,} stays<extra></extra>'),1,1)
    for hotel,g in d.groupby('hotel'):
        a = g.adr
        fig.add_trace(go.Box(q1=[a.quantile(.25)],median=[a.median()],q3=[a.quantile(.75)],
                             lowerfence=[a.min()],upperfence=[a.max()],name=hotel,boxpoints=False),1,2)
    fig.update_layout(showlegend=False)
    fig.update_xaxes(title_text='ADR',row=1,col=1)
    fig.update_yaxes(title_text='Bookings',row=1,col=1)
    fig.update_yaxes(title_text='ADR',row=1,col=2)
    save('distribution',fig)

    monthly = summary(d,['hotel','arrival_date_year','arrival_month'])
    monthly.to_csv(TABLE/'monthly.csv',index=False)
    fig = go.Figure()
    for hotel,g in monthly.groupby('hotel'):
        dates = pd.to_datetime(dict(year=g.arrival_date_year,month=g.arrival_month,day=1))
        fig.add_scatter(x=dates,y=g['mean'],customdata=g.n,name=hotel,mode='lines+markers',
                        hovertemplate='%{x|%b %Y} · %{y:.2f} ADR · n=%{customdata:,}')
    fig.update_yaxes(title='Mean ADR',rangemode='tozero')
    save('trend',fig)
    tab = monthly.pivot(index=['hotel','arrival_date_year'],columns='arrival_month',values='mean')
    fig = go.Figure(go.Heatmap(x=MONTH,y=[f'{h.split()[0]} {y}' for h,y in tab.index],
                    z=tab.values,colorscale=['#edf6f6',TEAL,INK],texttemplate='%{z:.0f}',
                    hoverongaps=False,colorbar_title='ADR'))
    save('calendar',fig,320)

    rooms = summary(d,['hotel','reserved_room_type'])
    rooms.to_csv(TABLE/'rooms.csv',index=False)
    fig = go.Figure()
    for hotel,g in rooms[rooms.n>=30].groupby('hotel'):
        fig.add_bar(x=g.reserved_room_type,y=g['mean'],name=hotel,customdata=g.n,
                    hovertemplate='Code %{x} · %{y:.2f} ADR · n=%{customdata:,}')
    fig.update_yaxes(title='Mean ADR')
    fig.update_xaxes(title='Reserved code within property')
    save('rooms',fig)

    def panel(key,fields):
        fig = make_subplots(rows=len(fields),cols=1,subplot_titles=list(fields.values()),vertical_spacing=.16)
        for row,field in enumerate(fields,1):
            g = summary(d,field)
            g.to_csv(TABLE/(field+'.csv'),index=False)
            if field=='guests':
                g = g[g.n>=30]
            labels = g[field].astype(str).tolist()
            if field=='is_repeated_guest':
                labels = ['First recorded','Returning']
            fig.add_trace(go.Bar(x=labels,y=g['mean'],customdata=g.n,marker_color=COLORS[(row-1)%2],
                                 text=g['mean'].round(1),textposition='auto',
                                 hovertemplate='%{x} · %{y:.2f} ADR · n=%{customdata:,}<extra></extra>'),row,1)
            fig.update_xaxes(type='category',row=row,col=1)
            fig.update_yaxes(title_text='Mean ADR',row=row,col=1)
        fig.update_layout(showlegend=False)
        save(key,fig,len(fields)*245)
    panel('timing',dict(lead_band='Days before arrival',stay_band='Nights booked',weekend_band='Weekend exposure'))
    panel('party',dict(guests='Guests · at least 30 observations',party='Party composition'))
    panel('customer',dict(is_repeated_guest='Guest history',customer_type='Customer arrangement'))
    panel('commercial',dict(market_segment='Market segment',distribution_channel='Distribution channel',meal_group='Meal plan'))

    fig = make_subplots(rows=1,cols=2,subplot_titles=['Lead time · days','Length of stay · nights'])
    for col,k in enumerate(['lead_time','nights'],1):
        g = summary(d,k)
        g = g[g.n>=10].copy()
        # Rolling weighted averages across successive supported x values.
        window = 15 if col==1 else 3
        smooth = (g['mean']*g.n).rolling(window,center=True,min_periods=1).sum()/g.n.rolling(window,center=True,min_periods=1).sum()
        fig.add_trace(go.Scatter(x=g[k],y=g['mean'],mode='markers',marker=dict(color=TEAL,opacity=.45),
                                 customdata=g.n,hovertemplate='%{x} · %{y:.2f} ADR · n=%{customdata}<extra></extra>'),1,col)
        fig.add_trace(go.Scatter(x=g[k],y=smooth,mode='lines',line_color=GOLD),1,col)
    fig.update_layout(showlegend=False)
    fig.update_yaxes(title_text='Mean ADR')
    save('curves',fig)

    fig = make_subplots(rows=2,cols=1,subplot_titles=['Pearson · linear','Spearman · ranks'],vertical_spacing=.19)
    for row,method in enumerate(['pearson','spearman'],1):
        mat = d[list(LABEL)].corr(method)
        mat.to_csv(TABLE/(method+'.csv'))
        fig.add_trace(go.Heatmap(z=mat.values,x=list(LABEL.values()),y=list(LABEL.values()),
                                 zmin=-1,zmax=1,colorscale=[GOLD,'#f6f7fa',TEAL],showscale=False,texttemplate='%{z:.3f}'),row,1)
    save('correlations',fig,760)
    for field in ['hotel','season','arrival_month','arrival_date_year']:
        summary(d,['hotel',field] if field!='hotel' else field).to_csv(TABLE/(field+'.csv'),index=False)
    return charts


def publish(charts,stories,d):
    from plotly.offline import get_plotlyjs
    parts = ['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Hotel Room Pricing | Completed bookings</title>
    <style>body{background:#eff4f5;color:#18334b;font:17px/1.6 system-ui;margin:auto;max-width:990px;padding:3%}
    section,header{background:white;padding:4%;margin:24px auto;border-radius:12px}header{background:#18334b;color:white}
    h1,h2{line-height:1.15}small,a{color:#007974;font-weight:bold}a{margin-right:1em}h1{font-size:2.5em}</style>
    <header>HOTEL ROOM PRICING &nbsp; / &nbsp; STEP 3<h1>When do the two properties change places?</h1>
    '''+f'{len(d):,} completed bookings · {d.arrival.min():%B %Y} – {d.arrival.max():%B %Y}'+''' · ADR in source units per night.
    Each booking counts once. Hover for detail and double-click to reset zoom.</header>''',
    '<script>'+get_plotlyjs()+'</script>']
    for i,(key,(question,story)) in enumerate(stories.items(),1):
        parts.append(f'<section id="{key}"><small>EXHIBIT {i:02}</small><h2>{escape(question)}</h2>')
        parts.append(charts[key].to_html(full_html=False,include_plotlyjs=False,div_id='plot-'+key,config={'displaylogo':False,'responsive':True}))
        parts.append('<p>'+escape(story)+'</p></section>')
    (ROOT/'outputs/figures/pricing.html').write_text(''.join(parts)+'</html>',encoding='utf8')
