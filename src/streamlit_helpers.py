"""Shared presentation and versioned readers for the pricing pages."""
import calendar
import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# Import shared definitions from the existing analytical modules.
from src.rate_estimate import ROOT, load_model

NAVY,SEA,BRASS='#163955','#007369','#B25323'
M=list(calendar.month_abbr)
P3='outputs/tables/phase3/'
P4='outputs/metrics/phase4/'
SUMMARY='outputs/metrics/phase5/display.json'

TRAIN = 'data/processed/explanatory_train.parquet'


def version(path):
    stat = (ROOT / path).stat()
    return stat.st_mtime_ns, stat.st_size


def file(path):
    return _read(path, version(path))


@st.cache_data(show_spinner=False, max_entries=64)
def _read(path, stamp):
    p=ROOT/path
    if path.endswith('.json'):
        return json.loads(p.read_text(encoding='utf-8-sig'))
    return pd.read_csv(p)



def observations():
    data = _observations(version(TRAIN))
    if len(data) != development()['count']:
        raise ValueError('Development Parquet and sensitivity.csv disagree.')
    return data


@st.cache_data(show_spinner=False, max_entries=2)
def _observations(stamp):
    fields=['hotel','arrival_date_year','arrival_month','season','reserved_room_type','market_segment',
            'customer_type','lead_band','stay_band','adr','guests','is_repeated_guest','meal_group','weekend_band']
    return pd.read_parquet(ROOT / TRAIN, columns=fields)


def model():
    return _model(version('models/adr_pipeline.joblib'), version(P4+'selection.json'))


@st.cache_resource(show_spinner='Opening the saved prediction pipeline…', max_entries=1)
def _model(artifact_stamp, selection_stamp):
    return load_model()


def development():
    return file('outputs/tables/sensitivity.csv').set_index('Unnamed: 0').loc['Primary']


def scope():
    end = file(P4+'windows.csv').set_index('fold').loc['validation','first_score']
    last = pd.Timestamp(end) - pd.Timedelta(days=1)
    start = pd.Timestamp(file('outputs/metrics/audit.json')['dates']['arrival'][0])
    return f"Development sample · {start:%B %Y}–{last:%B %Y} · {development()['count']:,.0f} positive-rate checkouts"


def cohort():
    audit = file('outputs/metrics/audit.json')
    ledger = file('outputs/tables/cleaning.csv').set_index('rule')
    if ledger.before.iloc[0] != audit['shape'][0]:
        raise ValueError('Source counts disagree in audit.json and cleaning.csv.')
    return audit, ledger.loc['Positive rate','after'], ledger.loc['Checked out','after']


def evaluation():
    result = file(P4+'test.json')
    lock = file(P4+'selection.json')
    if result['model_hash'] != lock['sha256'] or result['overall'][0]['model'] != lock['winner']:
        raise ValueError('Test results do not match selection.json.')
    return result


def display_data():
    data = file(SUMMARY)
    n = evaluation()['overall'][0]['n']
    if (sum(data['hist'][1]) != n or sum(data['xy'][2]) != n
            or sum(row[-1] for row in data['support']) != file(P4+'selection.json')['n']):
        raise ValueError('Rebuild display.json for the selected training and test samples.')
    return data


def fit():
    return file(P3+'model_comparison.csv').set_index('model').loc['Flexible timing']


def seasonal():
    gaps = file(P3+'hac14.csv').set_index('scenario').estimate

    return (
        f"the resort hotel in August is {gaps['Resort Aug vs Jan']:.2f} more expensive than January and "
        f"the city hotel in August is {gaps['City Aug vs Jan']:.2f} more expensive than January."
    )


def leaders(gap):
    months = ', '.join(calendar.month_name[int(m)] for m in gap[gap > 0].index)
    return f"City leads in {(gap < 0).sum()} months. Resort leads in {months or 'no months'}. Ties · {(gap == 0).sum()}."


def importance():
    return file(P4+'importance.csv').sort_values('mae_increase')


def reliance():
    top = importance().tail(2).iloc[::-1]
    return 'Largest validation MAE changes after shuffling · ' + ', '.join(
        f"{r.feature} {r.mae_increase:+.2f}" for r in top.itertuples()) + '.'


def kpis(*items):
    for col,(label,value) in zip(st.columns(len(items)),items):
        col.metric(label,value,border=True)


def table(d,alt,height='auto'):
    st.dataframe(d,hide_index=True,alt=alt,height=height)


def chart(fig,title,x,y,alt,height=340,legend=False):
    st.markdown('**'+title+'**')
    fig.update_layout(height=height,template='plotly_white',margin=dict(t=12,r=16,b=12,l=6),
        font=dict(color=NAVY,size=13),colorway=[NAVY,SEA,BRASS],showlegend=legend,
        legend=dict(orientation='h',y=1.03,yanchor='bottom'),hovermode='closest')
    fig.update_xaxes(title=x,automargin=True,showgrid=False)
    fig.update_yaxes(title=y,automargin=True,gridcolor='#E7ECEE')
    st.plotly_chart(fig,theme=None,alt=alt,config={'displayModeBar':False,'scrollZoom':False})
    st.caption(alt)


def lines(d,title,alt,y='Mean ADR'):
    fig=go.Figure()
    for name,g in d.groupby('site'):
        g=g.sort_values('month')
        fig.add_scatter(x=g.month,y=g.estimate,name=name,mode='lines+markers',
            line=dict(width=3,dash='dot' if 'City' in name else 'solid'),
            marker=dict(size=7,symbol='circle' if 'City' in name else 'diamond'),
            error_y=dict(array=g.hi-g.estimate) if 'hi' in g else None,
            hovertemplate='%{y:.2f} ADR<extra>'+str(name)+'</extra>')
    fig.update_xaxes(tickmode='array',tickvals=list(range(1,13)),ticktext=M[1:],range=[.6,12.4])
    fig.update_yaxes(rangemode='tozero')
    chart(fig,title,'Arrival month',y,alt,330,True)


def forest(g,key,title,alt):
    fig=go.Figure(go.Scatter(x=g.estimate,y=g[key],mode='markers',marker=dict(size=9,color=SEA),
        error_x=dict(array=g.hi-g.estimate),hovertemplate='%{y} · %{x:.2f}<extra></extra>'))
    fig.add_vline(x=0,line_dash='dot',line_color=BRASS)
    fig.update_yaxes(type='category',autorange='reversed')
    chart(fig,title,'Difference in ADR','',alt,max(285,32*len(g)+90))


def probs(d):
    d=d.copy()
    for k in ['p','holm','cluster_holm']:
        if k in d:
            d[k]=d[k].map(lambda v:'<0.0001' if v<.0001 else f'{v:.4f}')
    return d.round(3)
