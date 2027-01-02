import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from src.rate_estimate import ROOT
from src.completed_bookings import COMPLETED, observations, scope
from src.streamlit_helpers import M, SEA, chart, file, kpis, lines, table


FILTERS={'hotel':'Hotel type','arrival_date_year':'Arrival year','arrival_month':'Arrival month','season':'Season',
         'reserved_room_type':'Reserved room','market_segment':'Market segment','customer_type':'Customer type',
         'lead_band':'Lead days','stay_band':'Stay nights','weekend_band':'Weekend mix','meal_group':'Meal plan','is_repeated_guest':'Repeat flag'}


def reset():
    for k in FILTERS:
        st.session_state['filter_'+k]='All'


def patterns():
    st.title('Where do rates diverge?',anchor=False)
    st.caption(scope()+' · Filters apply here only. Calendar years have unequal coverage.')
    if not (ROOT/COMPLETED).is_file():
        summary=file('outputs/metrics/phase6/explorer.json')
        st.info('Aggregate view. Compare one characteristic at a time within a property. Groups below 30 bookings are omitted. The local research version supports combined filters.')
        hotel=st.selectbox('Hotel type',['City Hotel','Resort Hotel'],key='summary_site')
        field=st.selectbox('Compare groups',list(summary),format_func=FILTERS.get,key='summary_field')
        a=pd.DataFrame(summary[field])
        a=a[a.hotel==hotel].copy()
        if field=='arrival_month':
            a['level']=a.level.map(lambda v:M[int(v)])
        fig=go.Figure(go.Bar(x=a.level,y=a['mean'],customdata=a.n,marker_color=SEA,
                      hovertemplate='%{x} · %{y:.2f} ADR · n=%{customdata}<extra></extra>'))
        fig.update_xaxes(type='category')
        chart(fig,hotel+' by '+FILTERS[field].lower(),FILTERS[field],'Mean ADR',
              f"Displayed group averages range from {a['mean'].min():.2f} to {a['mean'].max():.2f}. Differences can reflect the mix of bookings.")
        table(a.round(2),'Booking counts, means and medians for the selected groups.')
        st.write('The next chapter tests differences in the full set of completed bookings.')
        return
    d=observations()
    mask=pd.Series(True,index=d.index)
    with st.expander('Filter the bookings',expanded=True):
        for i,(k,label) in enumerate(FILTERS.items()):
            if i%4==0:
                cols=st.columns(4)
            s=d[k].map(lambda v:M[int(v)]) if k=='arrival_month' else d[k].astype(str)
            options=[M[v] for v in range(1,13)] if k=='arrival_month' else sorted(s.unique())
            v=cols[i%4].selectbox(label,['All',*options],key='filter_'+k)
            if v!='All':
                mask &= s.eq(v)
        st.button('Reset filters',key='reset',on_click=reset)
    s=d[mask]
    if s.empty:
        st.info('No checkouts match this combination. Reset filters or widen the date window.')
        return
    kpis(('Matching stays',f'{len(s):,}'),('Mean ADR',f'{s.adr.mean():.2f}'),('Median ADR',f'{s.adr.median():.2f}'))
    if len(s)<30:
        st.warning('Fewer than 30 bookings. Treat these summaries cautiously.')
    g=s.groupby(['hotel','arrival_month']).adr.mean().rename('estimate').reset_index().rename(columns={'hotel':'site','arrival_month':'month'})
    peak=g.loc[g.estimate.idxmax()]
    lines(g,'Monthly rates in the selected sample',f"The highest displayed property-month mean is {peak.estimate:.2f} for {peak.site} in {M[int(peak.month)]}. Only months with observations appear.")
    field=st.selectbox('Compare groups',['reserved_room_type','market_segment','customer_type','guests','lead_band','stay_band','meal_group','weekend_band'],format_func=lambda k:FILTERS.get(k,'Guests'),key='breakdown')
    a=s.groupby(field,observed=True).adr.agg(['size','mean','median']).sort_values('mean')
    fig=go.Figure(go.Bar(x=a['mean'],y=a.index.astype(str),orientation='h',customdata=a['size'],marker_color=SEA,hovertemplate='%{y} · %{x:.2f} ADR · n=%{customdata}<extra></extra>'))
    fig.update_yaxes(type='category')
    chart(fig,'Average nightly rate by '+FILTERS.get(field,'guest count').lower(),'Mean ADR','',
          f"Displayed group means range from {a['mean'].min():.2f} to {a['mean'].max():.2f}. Counts vary from {a['size'].min():,} to {a['size'].max():,}. Small groups can be misleading.")
    n,e=np.histogram(s.adr,bins=30)
    chart(go.Figure(go.Bar(x=(e[1:]+e[:-1])/2,y=n)),'Rate distribution','ADR bin midpoint','Bookings',f"The middle half of selected rates falls between {s.adr.quantile(.25):.2f} and {s.adr.quantile(.75):.2f}. Next, review uncertainty for the full set of completed bookings.")




patterns()
