import streamlit as st
from src.advice import actions, bias_text
from src.streamlit_helpers import evaluation, fit, seasonal


st.title('What should the revenue team do first?',anchor=False)
st.write('**Start with separate seasonal reviews.** '+seasonal()+' '+bias_text(evaluation()['overall'][0]['bias']))
st.caption(f"Adjusted comparisons use {fit().n:,.0f} checkouts and 95% intervals allowing 14 daily lags. The separately frozen prediction study uses {evaluation()['overall'][0]['n']:,} test bookings. All differences use source rate units.")
for j,r in actions().iterrows():
    with st.expander(f"0{j+1}   ·   {r['Area']}",expanded=j==0):
        st.markdown('**'+r.Issue+'**')
        st.write(r.Evidence)
        st.write(r.Meaning)
        st.info(r.Action)
        for k in ['Potential benefit','Risk','Validation data']:
            st.markdown(f"**{k}** — {r[k]}")
st.subheader('What drives hotel room pricing?',anchor=False)
st.write('Compare seasonality separately for each property. Match rooms, party sizes, packages and segments before comparing prices. With one property per type and no demand curve, the study cannot establish an optimal price or a causal revenue gain.')
st.write('A useful next study would collect inventory, occupancy, competitor offers, local events and verified quote-time snapshots, then evaluate a new period prospectively.')
