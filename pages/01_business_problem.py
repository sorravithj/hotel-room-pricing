from datetime import date
import streamlit as st
from src.rate_estimate import ROOT
from src.advice import bias_text
from src.streamlit_helpers import P3, cohort, evaluation, file, kpis, leaders, lines, fit, seasonal


st.title('Overview of Hotel Room Pricing',anchor=False)
st.write('Uncovering the Drivers of Hotel Room Pricing Through Statistical Analysis and Machine Learning')
st.image((ROOT/'assets/horizon.svg').read_text(encoding='utf-8-sig'),width='stretch',alt='')
st.subheader('What drives hotel room pricing?',anchor=False)
st.write('How do property, month and booking mix affect comparisons? Can those patterns estimate later rates?')

#cohort() loads the data, the three variables store the returned results, and kpis() displays them.
audit, positive, eligible = cohort()
test = evaluation()['overall'][0]

g = file('outputs/tables/arrival_month_all.csv').rename(
    columns={'hotel':'site','arrival_month':'month','mean':'estimate'})
if g.n.sum() != eligible:
    raise ValueError('Completed booking counts disagree in arrival_month_all.csv and cleaning.csv.')
start = date.fromisoformat(g.first_arrival.iloc[0])
end = date.fromisoformat(g.last_arrival.iloc[0])

kpis(('Total bookings',f"{audit['shape'][0]:,}"),('Completed bookings',f"{eligible:,}"),
     ('Median ADR of completed bookings',f"{g.overall_median.iloc[0]:.2f}"),('Model MAE',f"{test['mae']:.2f}"))
st.caption(' – '.join(audit['dates']['arrival'])+' · ADR is lodging transactions divided by stay nights. Currency is unverified. All rates use source units.')

monthly = g.pivot(index='month', columns='site', values='estimate')
gap = monthly['Resort Hotel'] - monthly['City Hotel']
lines(g, 'Mean ADR by arrival month for completed bookings',
      f'{eligible:,} eligible completed bookings · {start:%B %Y}–{end:%B %Y}. '
      'Each month combines arrivals across years. '+leaders(gap.dropna()))


st.subheader('Executive summary',anchor=False)
st.caption(f'Adjusted comparisons use {fit().n:,.0f} completed bookings in room categories with at least 30 stays per property, {start:%B %Y}–{end:%B %Y}.')

st.write('**Seasonal differences:** '+seasonal()+' These comparisons describe the observed properties only.')

gaps = file(P3+'hac14.csv').set_index('scenario').estimate

st.write(
    "**Room and guest comparisons:** "
    f"room D costs {gaps['City D vs A']:.2f} more than room A at the City Hotel. "
    f"A booking for three guests costs {gaps['Three vs two guests']:.2f} more than one for two guests."
)

st.write(
    "**Model performance:** "
    f"{bias_text(test['bias'])} "
    f"Mean absolute error (MAE) was {test['mae']:.2f} units."
)
