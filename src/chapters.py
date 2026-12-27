"""Presentation layer. No estimators are fitted during a session."""
import calendar
from datetime import date
import json
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from src.rate_estimate import ROOT,load_model
from src.scenarios import scenario,difference,LOW,HIGH
from src.advice import actions

NAVY,SEA,BRASS='#163955','#007369','#B25323'
M=list(calendar.month_abbr)
SCOPE='Development sample · July 2015–December 2016 · 48,860 positive-rate checkouts'
P3='outputs/tables/phase3/'
P4='outputs/metrics/phase4/'
SUMMARY='outputs/metrics/phase5/display.json'


@st.cache_data(show_spinner=False)
def file(path):
    p=ROOT/path
    if path.endswith('.json'):
        return json.loads(p.read_text(encoding='utf-8-sig'))
    return pd.read_csv(p)


@st.cache_data(show_spinner=False)
def observations():
    fields=['hotel','arrival_date_year','arrival_month','season','reserved_room_type','market_segment',
            'customer_type','lead_band','stay_band','adr','guests','is_repeated_guest','meal_group','weekend_band']
    return pd.read_parquet(ROOT/'data/processed/explanatory_train.parquet',columns=fields)


@st.cache_resource(show_spinner='Opening the saved prediction pipeline…')
def model():
    return load_model()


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


def overview():
    st.title('Hotel Room Pricing',anchor=False)
    st.write('Uncovering the Drivers of Hotel Room Pricing Through Statistical Analysis and Machine Learning')
    st.image((ROOT/'assets/horizon.svg').read_text(encoding='utf-8-sig'),width='stretch',alt='')
    st.subheader('What drives hotel room pricing?',anchor=False)
    st.write('The resort overtakes the city in July and August. A revenue manager comparing rates needs to know the property, the month and what the guest booked. How much of the gap remains for comparable stays? Can those patterns estimate later rates?')
    kpis(('Source bookings','119,390'),('Eligible checkouts','73,388'),('Development median','89.75'),('Test MAE','36.84'))
    st.caption('July 2015–August 2017 · Two properties · ADR is lodging transactions divided by stay nights. The currency is unverified. All rates use source units.')
    g=file('outputs/tables/arrival_month.csv').rename(columns={'hotel':'site','arrival_month':'month','mean':'estimate'})
    lines(g,'The seasonal crossover','The city leads in ten months. The resort leads in July and August. '+SCOPE+'.')
    st.subheader('Executive summary',anchor=False)
    st.write('**Season matters differently at each property.** After accounting for booking mix, August exceeds January by 126.96 at the resort and 30.94 in the city. The observed differences describe these properties only.')
    st.write('**Room and party composition matter.** Within the city, reserved code D averages 15.39 above A after adjustment. Three guests versus two corresponds to +27.00.')
    st.write('**Forecasts missed the rise in rates.** The historical model underestimated later ADR by 27.99 on average. Review the input records before deciding how to use these comparisons.')


def preparation():
    st.title('Which bookings belong in the comparison?',anchor=False)
    audit=file('outputs/metrics/audit.json')
    kpis(('Source rows',f"{audit['shape'][0]:,}"),('Positive-rate bookings','117,395'),('Eligible checkouts','73,388'))
    st.write('Use eligible checkouts to study completed stays. Keep eligible cancellations for estimating recorded rates so future cancellation status cannot select the model population.')
    ledger=file('outputs/tables/cleaning.csv')
    table(ledger.rename(columns={'rule':'Sequential rule','before':'Before','removed':'Removed','after':'Remaining'}),'Five sequential rules reconcile 119,390 rows to 73,388 checkouts.')
    with st.expander('Missing values and quality flags',expanded=True):
        st.write('Four child counts and 488 countries are unknown. A missing agent or company code means no intermediary under the source conventions. The 31,994 extra exact matches remain because identical group reservations may be genuine.')
        st.caption('715 zero-night stays, 1,959 zero rates and one negative rate overlap. The ledger removes each row once. The 5,400 extreme belongs to a cancellation.')
    with st.expander('Feature engineering and time boundaries'):
        st.write('Nights combine weekday and weekend nights. Weekend share divides weekend nights by positive stay length. Guests include adults, children and babies. The family flag marks any children or babies. Estimated entry subtracts lead days from arrival.')
        st.write('Exploration ends in December 2016. Model validation uses January–April 2017 and testing uses May–August. Final status date approximates label availability. Only property, arrival month, weekday and lead days enter the estimator.')
        table(file('outputs/tables/sensitivity.csv').rename(columns={'Unnamed: 0':'Sample'}).round(2),'Keeping one row per pattern changes the development mean from 96.97 to 98.90.')
    st.subheader('Data dictionary',anchor=False)
    dictionary=file('data/data_dictionary.csv')
    query=st.text_input('Search names or definitions',key='dictionary',placeholder='Try lead time')
    subset=dictionary[dictionary[['field','label','definition']].apply(lambda c:c.str.contains(query.strip(),case=False,regex=False)).any(axis=1)]
    st.caption(f'{len(subset)} of 32 fields · Scroll across for analytical roles and timing.')
    table(subset,'Source field definitions, missing percentages and analytical roles.',340)
    st.write('The next chapter restricts every chart to the selected development checkouts.')


FILTERS={'hotel':'Hotel type','arrival_date_year':'Arrival year','arrival_month':'Arrival month','season':'Season',
         'reserved_room_type':'Reserved room','market_segment':'Market segment','customer_type':'Customer type',
         'lead_band':'Lead days','stay_band':'Stay nights','weekend_band':'Weekend mix','meal_group':'Meal plan','is_repeated_guest':'Repeat flag'}


def reset():
    for k in FILTERS:
        st.session_state['filter_'+k]='All'


def patterns():
    st.title('Where do rates diverge?',anchor=False)
    st.caption(SCOPE+' · Filters apply here only. Calendar years have unequal coverage.')
    if not (ROOT/'data/processed/explanatory_train.parquet').is_file():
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
        st.write('The next chapter tests differences in the full development sample.')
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
    chart(go.Figure(go.Bar(x=(e[1:]+e[:-1])/2,y=n)),'Rate distribution','ADR bin midpoint','Bookings',f"The middle half of selected rates falls between {s.adr.quantile(.25):.2f} and {s.adr.quantile(.75):.2f}. Next, review uncertainty for the original development cohort.")


def evidence():
    st.title('Does the property gap persist all year?',anchor=False)
    st.caption(SCOPE+' · Fixed analysis, independent of Step 3 filters.')
    st.write('The resort averages 30.89 below the city in January but 63.17 above it in August. A joint test rejects the hypothesis of a constant property gap across months (F = 153.84, p < 0.001).')
    g=file(P3+'months.csv')
    g['name']=g.month.map(lambda v:M[v])
    forest(g,'name','Resort minus city by month','Positive values favor the resort. Pointwise 95% intervals allow shared arrival dates. Only July and August have positive gaps.')
    st.subheader('Which differences merit a closer look?',anchor=False)
    tests=file(P3+'primary.csv')
    name=st.selectbox('Statistical comparison',tests.question.tolist(),key='hypothesis')
    row=tests[tests.question==name].iloc[0]
    gap=row.test=='Welch t'
    interaction=row.test=='Cluster F'
    null='the property gap is constant across months' if interaction else 'all group means are equal'
    st.write('**Null hypothesis** — '+null+'. **Alternative** — '+('at least one month has a different gap.' if interaction else 'at least one mean differs.'))
    effect=('Hedges’ g',f'{row.g:.3f}') if gap else ('Partial R²',f'{row.partial_r2:.1%}') if interaction else ('Eta squared',f'{row.eta2:.1%}')
    kpis((row.test,f'{row.statistic:.2f}'),('Holm-adjusted p','<0.0001' if row.holm<.0001 else f'{row.holm:.4f}'),effect)
    if gap:
        a=file(P3+'cluster.csv').set_index('question').loc[name]
        st.write(f'The first group averages **{a.estimate:+.2f} ADR** relative to the second. The date-clustered 95% interval runs from {a.lo:+.2f} to {a.hi:+.2f}. This comparison precedes adjustment for booking mix.')
    elif interaction:
        table(probs(g[['name','estimate','lo','hi','holm']]),'Month-specific resort minus city contrasts with corrected p-values.')
    else:
        a=file(P3+'posthoc.csv')
        a=a[a.question==name]
        st.write(f"{(a.holm<.05).sum()} of {len(a)} pairwise differences survive correction across 57 comparisons. The remaining comparisons do not establish equality.")
        table(probs(a[['comparison','estimate','lo','hi','holm','decision']]),'Post-hoc rate differences with 95% bounds and Holm adjustment.')
    with st.expander('Methods, assumptions and Python'):
        st.write('These exploratory tests use a 5% threshold within each family. Welch tests allow unequal spread. Hedges’ g scales a raw gap by pooled variation. Eta squared describes the fraction of total variation between groups. The interaction uses the reduction in residual variation relative to an additive model.')
        st.latex(r't=\frac{\bar x_1-\bar x_2}{\sqrt{s_1^2/n_1+s_2^2/n_2}}')
        st.write('Separate cluster checks allow shared date shocks. Same-party dependence across dates may remain. Room tests exclude ten observations across three codes with fewer than 30 records per site. Pointwise intervals do not include the multiple-test adjustment.')
        table(probs(tests),'Primary tests with degrees of freedom, effect sizes and adjusted decisions.')
        table(probs(file(P3+'correlations.csv')),'Pearson and Spearman associations with ADR.')
        st.code('from src.inference import sample, run_tests\nresults = run_tests(sample())\nprint(results["primary"])',language='python')
    st.write('A statistically detectable difference may have limited commercial value. Next, compare similar bookings after adjustment.')


def drivers():
    st.title('Which differences survive adjustment?',anchor=False)
    st.caption('48,850 development checkouts · Ten observations in sparse room codes excluded · Fixed regression')
    st.write('The returning-guest difference shrinks from −28.60 to −7.43 after accounting for other characteristics. Regression compares otherwise similar modeled bookings, but unmeasured contract terms can still matter.')
    kpis(('Adjusted R²','69.68%'),('Residual standard error','24.21'),('Arrival dates','550'))
    lines(file(P3+'profile.csv'),'Adjusted monthly profiles','The August–January difference is 126.96 at the resort and 30.94 in the city. Whiskers show 95% intervals for fitted means. Reference profile · 2016, code A, two guests without minors, first recorded visit, Online TA, transient, bed and breakfast, three weekday nights, 30 days ahead.','Fitted ADR')
    a=file(P3+'hac14.csv')
    forest(a,'scenario','Adjusted differences with 95% intervals','The D versus A gap is positive at both hotels. Direct versus Online TA spans zero. Intervals account for error dependence through 14 daily lags.')
    with st.expander('Individual coefficients and reference levels'):
        c=file(P3+'coefficients.csv').iloc[1:]
        category=st.radio('Coefficient group',['Room and guest','Commercial','Calendar','Timing'],horizontal=True,key='terms')
        prefixes={'Room and guest':('Guests','Family','Returning','City room','Resort room'),'Commercial':('Segment','Meal','Customer'),'Calendar':('Month','Year','Resort month'),'Timing':('Log','Weekend')}
        sub=c[c.term.str.startswith(prefixes[category])]
        forest(sub,'term','Model coefficients','January and the city are calendar references. Coefficients use different scales. Read quadratic and interaction terms jointly. The 95% intervals here cluster by date.')
        table(probs(c),'Full coefficient table with date-clustered standard errors and VIF.')
    with st.expander('Model fit and diagnostic checks'):
        table(file(P3+'model_comparison.csv').round(4),'Adding property-specific months improved adjusted R² from 56.02% to 69.38%.')
        r=file(P3+'residual_bins.csv')
        chart(go.Figure(go.Scatter(x=r.fitted,y=r.mean_error,mode='markers',error_y=dict(array=r.sd))),'Residual spread by fitted rate','Mean fitted ADR','Mean error ± SD','Spread widens at high rates. Errors also persist across adjacent days (lag-one correlation 0.68).')
        st.write('Unequal variance and remaining curvature were detected (both p < 0.001). The property indicator has VIF 29.55 alongside its interactions. We retained 2,584 Cook flags and checked sensitivity. Eight negative fits make this equation unsuitable for quoting.')
    st.write('Historical fit cannot establish future accuracy. The next chapter uses later arrivals to test a separate model.')


def performance():
    st.title('How well did the model travel to 2017?',anchor=False)
    st.caption('May–August 2017 · 21,998 positive recorded rates, including cancellations · One final evaluation')
    result=file(P4+'test.json')
    r=result['overall'][0]
    kpis(('Mean absolute error',f"{r['mae']:.2f}"),('RMSE',f"{r['rmse']:.2f}"),('Test R²',f"{r['r2']:.3f}"))
    st.write('Nine-leaf gradient boosting reduced mean absolute error by 3.37% relative to a property-month median. It still underestimated rates by 27.99 units on average. The model is suitable for exploring historical scenarios only.')
    a=file(SUMMARY)
    x,y,n=a['xy']
    fig=go.Figure(go.Scatter(x=x,y=y,mode='markers',customdata=n,marker=dict(size=8,color=np.log1p(n),colorscale=['#b0cec9',SEA,NAVY]),hovertemplate='Recorded %{x} · estimate %{y} · %{customdata} bookings<extra></extra>'))
    fig.add_shape(type='line',x0=0,x1=max(x),y0=0,y1=max(x),line_color=BRASS,line_dash='dot')
    chart(fig,'Recorded versus estimated rates','Recorded ADR','Estimated ADR','Each point represents a 10-unit bin. Darker points contain more bookings. Points below the diagonal show underestimation, particularly for high recorded rates.')
    h,c=a['hist']
    fig=go.Figure(go.Bar(x=h,y=c,marker_color=SEA))
    fig.add_vline(x=0,line_dash='dot',line_color=NAVY)
    chart(fig,'How large were the misses?','Recorded minus estimated ADR','Bookings','Positive errors indicate underestimation. Median absolute error was 26.60. One in ten errors exceeded roughly 82.58 in absolute terms.')
    with st.expander('Model comparison and selection',expanded=True):
        st.write('Fifteen configurations competed over three expanding windows and a January–April validation window. The score equally weights mean historical MAE and recent validation MAE. Lower wins. A depth-six tree was more stable, but boosting won the combined comparison.')
        board=file(P4+'leaderboard.csv')
        table(board[['model','score','mae','cv_mae_mean','cv_mae_std','train_mae','rmse','r2','fit_seconds']].round(3),'Validation leaderboard sorted by selection score.',285)
        st.caption('Unprefixed metrics above are validation results. MAE averages absolute misses, RMSE gives more weight to large misses and R² compares squared errors against the evaluated sample mean.')
        table(pd.DataFrame(result['overall']).round(3),'Held-out results for the frozen model and three benchmarks.')
    imp=file(P4+'importance.csv').sort_values('mae_increase')
    chart(go.Figure(go.Bar(x=imp.mae_increase,y=imp.feature,orientation='h',error_x=dict(array=imp.sd))),'Which inputs mattered in validation?','Increase in MAE after shuffling','', 'Shuffling property added 7.21 units of error, month 4.13. Whiskers show one standard deviation across eight permutations. Importance describes model reliance, not causation.',255)
    st.write('The simulator uses these four inputs. Compare its estimates against the historical median and the measured errors.')


def simulator():
    st.title('How do two stays compare?',anchor=False)
    st.write('Historical estimates only. Rates use **source units per night**. Currency is unverified. The model includes canceled bookings and cannot provide a live quote.')
    st.warning('Test MAE was 36.84 units. Estimates were 27.99 too low on average. No validated individual prediction interval is available.')
    support=file(SUMMARY)['support']
    fitted=model()
    results=[]
    for i,col in enumerate(st.columns(2)):
        slot='AB'[i]
        with col.container(border=True):
            st.subheader('Scenario '+slot,anchor=False)
            hotel=st.selectbox('Property',['City Hotel','Resort Hotel'],index=1,key='hotel'+slot)
            day=st.date_input('Arrival date',value=date(2016,1 if i==0 else 8,11 if i==0 else 8),min_value=LOW,max_value=HIGH,key='date'+slot)
            lead=st.number_input('Days booked ahead',min_value=0,max_value=709,value=30,key='lead'+slot)
            nights=st.number_input('Nights for cost calculation',min_value=1,max_value=69,value=3,key='stay'+slot)
            try:
                r=scenario(fitted,support,hotel,day,lead,nights)
            except ValueError as exc:
                st.error(str(exc))
                continue
            results.append(r)
            st.caption(f"{day:%A} arrival · Booked {r['booking']:%d %b %Y} · Checkout {r['checkout']:%d %b %Y}")
            st.metric('Estimated nightly ADR',f"{r['adr']:,.2f}")
            st.markdown(f"**{r['total']:,.2f}** estimated accommodation total")
            st.caption(f"Historical property-month median · {r['benchmark']:.2f}. The training data include {r['n']:,} bookings at this property for this month and weekday.")
            for warning in r['warnings']:
                st.warning(warning)
    if len(results)!=2:
        st.info('Complete both scenarios to compare estimates.')
        return
    delta=difference(*results)
    st.subheader('Scenario B compared with A',anchor=False)
    kpis(('Absolute nightly gap',f"{delta['absolute']:,.2f}"),('Change from A',f"{delta['percent']:+.1f}%"),('Total change',f"{delta['total']:+,.2f}"))
    if abs(delta['gap'])<.005:
        st.write('The nightly estimates match to two decimals. Stay length changes the total only.')
    else:
        st.write(f"B is **{delta['absolute']:.2f} units {'higher' if delta['gap']>0 else 'lower'} per night** than A. The gap reflects the model’s historical patterns. It cannot measure the effect of changing a booking.")
    with st.expander('How to interpret the comparison'):
        st.write('Arrival determines month and weekday. Property and month produced the largest validation error increases when shuffled. Lead days and weekday add context. Year, room category and guests are outside this model.')
        st.write('Totals multiply the unrounded nightly estimate by nights at a constant rate. Taxes, fees and daily repricing are not modeled. The historical median uses positive rates for the property and month in the refit. Even an in-range stay may be uncommon.')
    st.write('Use these comparisons to frame questions for the revenue team. The final chapter suggests checks before changing any policy.')


def recommendations():
    st.title('What should the revenue team do first?',anchor=False)
    st.write('**Start with separate seasonal reviews.** The adjusted August–January contrast is 126.96 units at the resort and 30.94 in the city. Room code, package, party composition and commercial segment add context. The historical estimator missed the later rise in rates.')
    st.caption('Adjusted comparisons use 48,850 checkouts and 95% intervals allowing 14 daily lags. Prediction evidence uses 21,998 later bookings. All differences use source rate units.')
    for j,r in actions().iterrows():
        with st.expander(f"0{j+1}   ·   {r['Area']}",expanded=j==0):
            st.markdown('**'+r.Issue+'**')
            st.write(r.Evidence)
            st.write(r.Meaning)
            st.info(r.Action)
            for k in ['Potential benefit','Risk','Validation data']:
                st.markdown(f"**{k}** — {r[k]}")
    st.subheader('What drives hotel room pricing?',anchor=False)
    st.write('The strongest recurring pattern is how season and property interact. The same month can carry very different rates at the two properties. Match rooms, party sizes, packages and segments before comparing prices. With one property per type and no demand curve, the study cannot establish an optimal price or a causal revenue gain.')
    st.write('A useful next study would collect inventory, occupancy, competitor offers, local events and verified quote-time snapshots, then evaluate a new period prospectively.')

