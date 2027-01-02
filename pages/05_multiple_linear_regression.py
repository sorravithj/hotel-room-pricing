import streamlit as st
import plotly.graph_objects as go
from src.completed_bookings import completed_summary
from src.streamlit_helpers import P3, chart, file, fit, forest, kpis, lines, probs, seasonal, table


st.title('Which differences survive adjustment?',anchor=False)
reg = fit()
diag = file(P3+'diagnostics.csv').iloc[0]
st.caption(f"{reg.n:,.0f} completed bookings · {completed_summary()[2]-reg.n:,.0f} sparse room observations excluded · Fixed regression")
raw = file(P3+'cluster.csv').set_index('question').loc['Returning minus other','estimate']
adjusted = file(P3+'hac14.csv').set_index('scenario').loc['Returning vs other','estimate']
st.write(f"Returning minus other guests · {raw:+.2f} before adjustment and {adjusted:+.2f} after. Unmeasured contract terms may still matter.")
kpis(('Adjusted R²',f'{reg.adj_r2:.2%}'),('Residual standard error',f'{reg.rse:.2f}'),('Arrival dates',f'{diag.clusters:,.0f}'))
lines(file(P3+'profile.csv'),'Adjusted monthly profiles',seasonal()+' Whiskers show 95% intervals for fitted means. Reference profile · 2016, code A, two guests without minors, first recorded visit, Online TA, transient, bed and breakfast, three weekday nights, 30 days ahead.','Fitted ADR')
a=file(P3+'hac14.csv')
forest(a,'scenario','Adjusted differences with 95% intervals','Compare each interval with zero. Intervals account for error dependence through 14 daily lags.')
with st.expander('Individual coefficients and reference levels'):
    c=file(P3+'coefficients.csv').iloc[1:]
    category=st.radio('Coefficient group',['Room and guest','Commercial','Calendar','Timing'],horizontal=True,key='terms')
    prefixes={'Room and guest':('Guests','Family','Returning','City room','Resort room'),'Commercial':('Segment','Meal','Customer'),'Calendar':('Month','Year','Resort month'),'Timing':('Log','Weekend')}
    sub=c[c.term.str.startswith(prefixes[category])]
    forest(sub,'term','Model coefficients','January and the city are calendar references. Coefficients use different scales. Read quadratic and interaction terms jointly. The 95% intervals here cluster by date.')
    table(probs(c),'Full coefficient table with date-clustered standard errors and VIF.')
with st.expander('Model fit and diagnostic checks'):
    table(file(P3+'model_comparison.csv').round(4),'Compare adjusted R² across nested specifications.')
    r=file(P3+'residual_bins.csv')
    chart(go.Figure(go.Scatter(x=r.fitted,y=r.mean_error,mode='markers',error_y=dict(array=r.sd))),'Residual spread by fitted rate','Mean fitted ADR','Mean error ± SD',f'Whiskers show residual spread. Daily lag-one correlation · {diag.daily_lag1:.2f}.')
    def probability(value):
        return "< 0.0001" if value < .0001 else f"= {value:.4f}"

    st.write(f"Unequal variance test p {probability(diag.BP_p)}. RESET p {probability(diag.RESET_p)}. Maximum VIF · {diag.max_vif:.2f}. Retained Cook flags · {diag.cook_flags:,.0f}. Negative fits · {diag.negative_fits:,.0f}. Use this equation for explanation only.")
st.write('Historical fit cannot establish future accuracy. The next chapter reports a separate prediction study frozen before this full-period analysis.')
