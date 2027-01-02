import streamlit as st
from src.completed_bookings import scope
from src.streamlit_helpers import M, P3, file, forest, kpis, probs, table


st.title('Does the property gap persist all year?',anchor=False)
st.caption(scope()+' · Fixed analysis, independent of Step 3 filters.')
joint = file(P3+'primary.csv').set_index('question').loc['Property by month']
decision = 'reject' if joint.holm < .05 else 'do not reject'
st.write(f"We {decision} the constant-gap hypothesis at 5% (F = {joint.statistic:.2f}, Holm p = {joint.holm:.3g}).")
g=file(P3+'months.csv')
g['name']=g.month.map(lambda v:M[v])
forest(g,'name','Resort minus city by month','Positive values favor the resort. Pointwise 95% intervals allow shared arrival dates. Positive gaps · '+(', '.join(g.loc[g.estimate>0,'name']) or 'none')+'.')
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
    total = len(a)
    a=a[a.question==name]
    st.write(f"{(a.holm<.05).sum()} of {len(a)} pairwise differences survive correction across {total} comparisons. The remaining comparisons do not establish equality.")
    table(probs(a[['comparison','estimate','lo','hi','holm','decision']]),'Post-hoc rate differences with 95% bounds and Holm adjustment.')
with st.expander('Methods, assumptions and Python'):
    st.write('These exploratory tests use a 5% threshold within each family. Welch tests allow unequal spread. Hedges’ g scales a raw gap by pooled variation. Eta squared describes the fraction of total variation between groups. The interaction uses the reduction in residual variation relative to an additive model.')
    st.latex(r't=\frac{\bar x_1-\bar x_2}{\sqrt{s_1^2/n_1+s_2^2/n_2}}')
    st.write('Separate cluster checks allow shared date shocks. Same-party dependence across dates may remain. Room tests exclude observations in codes with fewer than 30 records per site. Pointwise intervals do not include the multiple-test adjustment.')
    table(probs(tests),'Primary tests with degrees of freedom, effect sizes and adjusted decisions.')
    table(probs(file(P3+'correlations.csv')),'Pearson and Spearman associations with ADR.')
    st.code('from src.inference import sample, run_tests\nresults = run_tests(sample())\nprint(results["primary"])',language='python')
st.write('A statistically detectable difference may have limited commercial value. Next, compare similar bookings after adjustment.')
