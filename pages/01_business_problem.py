import streamlit as st
from src.rate_estimate import ROOT
from src.advice import bias_text
from src.streamlit_helpers import P3, cohort, development, evaluation, file, kpis, leaders, lines, scope, seasonal


st.title('Hotel Room Pricing',anchor=False)
st.write('Uncovering the Drivers of Hotel Room Pricing Through Statistical Analysis and Machine Learning')
st.image((ROOT/'assets/horizon.svg').read_text(encoding='utf-8-sig'),width='stretch',alt='')
st.subheader('What drives hotel room pricing?',anchor=False)
st.write('How do property, month and booking mix affect comparisons? Can those patterns estimate later rates?')
audit, positive, eligible = cohort()
test = evaluation()['overall'][0]
kpis(('Source bookings',f"{audit['shape'][0]:,}"),('Eligible checkouts',f"{eligible:,}"),
     ('Development median',f"{development()['median']:.2f}"),('Test MAE',f"{test['mae']:.2f}"))
st.caption(' – '.join(audit['dates']['arrival'])+' · ADR is lodging transactions divided by stay nights. Currency is unverified. All rates use source units.')
g=file('outputs/tables/arrival_month.csv').rename(columns={'hotel':'site','arrival_month':'month','mean':'estimate'})
monthly = g.pivot(index='month', columns='site', values='estimate')
gap = monthly['Resort Hotel'] - monthly['City Hotel']
title = 'The seasonal crossover' if gap.min() < 0 < gap.max() else 'Seasonal comparisons'
lines(g,title,leaders(gap.dropna())+' '+scope()+'.')
st.subheader('Executive summary',anchor=False)
st.write('**Season by property.** '+seasonal()+' These comparisons describe the observed properties only.')
gaps = file(P3+'hac14.csv').set_index('scenario').estimate
st.write(f"**Booking mix.** Adjusted city D minus A · {gaps['City D vs A']:+.2f}. Three versus two guests · {gaps['Three vs two guests']:+.2f}.")
st.write('**Later arrivals.** '+bias_text(test['bias']))
