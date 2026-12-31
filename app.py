"""Local portfolio entrypoint. Only precomputed analyses and the saved pipeline are loaded."""
import streamlit as st
from src.rate_estimate import ROOT

st.set_page_config(layout="wide",page_icon=":material/apartment:")
routes=[
 ("Business Problem","Overview","overview",'pages/01_business_problem.py'),
 ("Data Preparation","Data preparation","preparation",'pages/02_data_preparation.py'),
 ("Exploratory Data Analysis","Pricing patterns","patterns",'pages/03_exploratory_data_analysis.py'),
 ("Statistical Testing","Statistical testing","evidence",'pages/04_statistical_testing.py'),
 ("Multiple Linear Regression","Pricing drivers","drivers",'pages/05_multiple_linear_regression.py'),
 ("Machine Learning","Machine learning","performance",'pages/06_machine_learning.py'),
 ("Interactive Price Simulator","Price simulator","simulator",'pages/07_price_simulator.py'),
 ("Business Recommendations","Recommendations","recommendations",'pages/08_business_recommendations.py')]
pages=[st.Page(ROOT / fn,title=f'{i}. {title}',url_path=slug,default=i==1)
       for i,(title,label,slug,fn) in enumerate(routes,1)]
active=st.navigation(pages,position='hidden')
i=next(k for k,p in enumerate(pages) if p.url_path==active.url_path)
with st.sidebar:
    st.subheader("Hotel Room Pricing",anchor=False)
    from src.scenarios import LOW, HIGH
    st.caption(f"REVENUE ANALYTICS   /   {LOW.year}–{HIGH.year}")
    st.divider()
    for j,p in enumerate(pages):
        st.page_link(p,label=f'{j+1:02}　{routes[j][1]}',width='stretch')
    st.divider()
    st.caption("Two properties  ·  Historical bookings")
    st.markdown("[Dataset source ↗](https://doi.org/10.1016/j.dib.2018.11.126)")
st.caption(f'STEP {i+1:02}   /   08　　 {routes[i][0].upper()}')
try:
    active.run()
except Exception as exc:
    import logging
    logging.exception('Could not load chapter')
    st.error("This chapter could not load. Check the local project files and environment, then refresh.")
    if isinstance(exc, (KeyError, AttributeError, IndexError, ValueError)):
        st.caption(f"Check analytical fields and output versions · {exc}")
    if isinstance(exc,FileNotFoundError):
        from pathlib import Path
        st.caption(f"Missing file · {Path(exc.filename).name}")
st.divider()
with st.container(horizontal=True,horizontal_alignment="distribute"):
    if i:
        st.page_link(pages[i-1],label="Previous",icon=":material/arrow_back:")
    st.page_link(pages[(i+1)%8],label=("Next · " if i<7 else "Return to ")+routes[(i+1)%8][1],
                 icon=":material/arrow_forward:",icon_position="right")
