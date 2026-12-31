import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from src.advice import bias_text
from src.streamlit_helpers import BRASS, NAVY, P4, SEA, chart, display_data, evaluation, file, importance, kpis, reliance, table


lock = file(P4+'selection.json')
st.title(f"How well did the model travel to {lock['cutoff'][:4]}?",anchor=False)
result = evaluation()
r=result['overall'][0]
st.caption(f"{lock['cutoff']} through {file('outputs/metrics/audit.json')['dates']['arrival'][1]} · {r['n']:,} positive recorded rates, including cancellations · One final evaluation")
kpis(('Mean absolute error',f"{r['mae']:.2f}"),('RMSE',f"{r['rmse']:.2f}"),('Test R²',f"{r['r2']:.3f}"))
benchmark = next(x for x in result['overall'] if x['model']=='Property-month median')
change = r['mae']/benchmark['mae'] - 1
st.write(f"{r['model']} · MAE change versus property-month median {change:+.2%}. "+bias_text(r['bias'])+' Use for historical scenarios only.')
a = display_data()
x,y,n=a['xy']
fig=go.Figure(go.Scatter(x=x,y=y,mode='markers',customdata=n,marker=dict(size=8,color=np.log1p(n),colorscale=['#b0cec9',SEA,NAVY]),hovertemplate='Recorded %{x} · estimate %{y} · %{customdata} bookings<extra></extra>'))
fig.add_shape(type='line',x0=0,x1=max(x),y0=0,y1=max(x),line_color=BRASS,line_dash='dot')
chart(fig,'Recorded versus estimated rates','Recorded ADR','Estimated ADR','Each point represents a 10-unit bin. Darker points contain more bookings. Points below the diagonal show underestimation.')
h,c=a['hist']
fig=go.Figure(go.Bar(x=h,y=c,marker_color=SEA))
fig.add_vline(x=0,line_dash='dot',line_color=NAVY)
chart(fig,'How large were the misses?','Recorded minus estimated ADR','Bookings',f"Positive errors indicate underestimation. Absolute error · median {result['median_absolute_error']:.2f}, 90th percentile {result['p90_absolute_error']:.2f}.")
with st.expander('Model comparison and selection',expanded=True):
    board = file(P4+'leaderboard.csv').sort_values('score')
    if board.iloc[0].model != lock['winner']:
        raise ValueError('Leaderboard winner differs from selection.json.')
    windows = file(P4+'windows.csv')
    st.write(f"{len(board)} configurations · {len(windows)-1} expanding windows and one validation window. {lock['rule']}. Lowest score wins · {lock['winner']}.")

    table(board[['model','score','mae','cv_mae_mean','cv_mae_std','train_mae','rmse','r2','fit_seconds']].round(3),'Validation leaderboard sorted by selection score.',285)
    st.caption('Unprefixed metrics above are validation results. MAE averages absolute misses, RMSE gives more weight to large misses and R² compares squared errors against the evaluated sample mean.')
    table(pd.DataFrame(result['overall']).round(3),'Held-out results for the frozen model and benchmarks.')
imp = importance()
chart(go.Figure(go.Bar(x=imp.mae_increase,y=imp.feature,orientation='h',error_x=dict(array=imp.sd))),'Which inputs mattered in validation?','Increase in MAE after shuffling','', reliance()+' Whiskers show one standard deviation across eight permutations. Importance describes model reliance, not causation.',255)
st.write('The simulator uses these four inputs. Compare its estimates against the historical median and the measured errors.')
