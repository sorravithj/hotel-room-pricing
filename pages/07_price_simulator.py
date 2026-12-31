import streamlit as st
from datetime import date
from src.scenarios import HIGH, LOW, difference, scenario
from src.advice import bias_text
from src.streamlit_helpers import display_data, evaluation, kpis, model, reliance


def simulator():
    st.title('How do two stays compare?',anchor=False)
    st.write('Historical estimates only. Rates use **source units per night**. Currency is unverified. The model includes canceled bookings and cannot provide a live quote.')
    test = evaluation()['overall'][0]
    st.warning(f"Test MAE was {test['mae']:.2f} units. "+bias_text(test['bias'])+' No validated individual prediction interval is available.')
    support = display_data()['support']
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
        st.write('Arrival determines month and weekday. '+reliance()+' Lead days and weekday add context. Year, room category and guests are outside this model.')
        st.write('Totals multiply the unrounded nightly estimate by nights at a constant rate. Taxes, fees and daily repricing are not modeled. The historical median uses positive rates for the property and month in the refit. Even an in-range stay may be uncommon.')
    st.write('Use these comparisons to frame questions for the revenue team. The final chapter suggests checks before changing any policy.')




simulator()
