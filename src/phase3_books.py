"""Run from root with the project Python. Rebuilds Steps 4 and 5 only."""
from pathlib import Path
import sys
import nbformat as nb
from nbclient import NotebookClient
from phase3_text import TESTS, MODELS

ROOT=Path(__file__).resolve().parents[1]
cells=[]


def md(s):
    cells.append(nb.v4.new_markdown_cell(s.strip()))


def code(s):
    cells.append(nb.v4.new_code_cell(s.strip()))


def start():
    code("""from pathlib import Path
import sys
root = Path.cwd()
if root.name == 'notebooks':
    root = root.parent
sys.path.insert(0,str(root/'src'))
import numpy as np
import pandas as pd
import scipy, statsmodels, plotly
import plotly.io as pio
from IPython.display import display
from inference import sample, OUT
from phase3_plots import publish, test_plots, model_plots
from phase3_text import test_notes, model_notes
pio.renderers.default='plotly_mimetype'
pd.set_option('display.max_rows',100)
pd.set_option('display.max_columns',25)
# Display very small probabilities without implying exact zero.
def show(frame):
    f=frame.copy()
    for c in f.columns:
        if c in ('p','holm','cluster_p','cluster_holm','BP_p','RESET_p'):
            f[c]=f[c].map(lambda p:'<0.0001' if p<.0001 else f'{p:.4f}')
    display(f.round(5).astype(object).fillna('—'))
d=sample()
print('Versions',sys.version.split()[0],pd.__version__,scipy.__version__,statsmodels.__version__,plotly.__version__)
print(len(d),'bookings on',d.arrival.nunique(),'dates')
display(d.loc[~d.supported].groupby(['site','room']).size().rename('Sparse cells').to_frame())""")


def exhibit(i,stories,why,commands):
    title=stories[i]
    md(f"## {4 if stories is TESTS else 5}.{i+2} {title}\n\n{why}")
    code(commands+f"\nplots[{i}].show()")
    code(f"print(notes[{i}][1])")


def finish(name):
    b=nb.v4.new_notebook(cells=cells.copy(),metadata={'kernelspec':dict(name='python3',display_name='Python 3',language='python')})
    cells.clear()
    if len(sys.argv)>1 and name[:2] not in sys.argv[1:]:
        return
    NotebookClient(b,kernel_name='python3',timeout=300,record_timing=False).execute(cwd=str(ROOT/'notebooks'))
    nb.validate(b)
    nb.write(b,ROOT/'notebooks'/(name+'.ipynb'))
    print(name,'passed',flush=True)


md("""# STEP 4 — Statistical Testing
## 4.1 Which observed differences merit closer review?
The objective is to separate imprecise comparisons from meaningful historical gaps. Read only data/processed/explanatory_all.parquet. Verify the date boundary and identify room cells below the Step 3 display threshold of 30. Use pandas, NumPy, SciPy, statsmodels and Plotly. Outputs are stored in outputs/tables/phase3 and [the offline exhibits](../outputs/figures/step4.html).

**Protocol.** These hypotheses follow exploration on the same data. Treat them as exploratory. Use two-sided alternatives for signed contrasts, 5% familywise error and Holm correction within each declared family. Holm orders probabilities and applies progressively less stringent cutoffs. A p-value measures incompatibility with the null under model assumptions. Report size in source ADR units alongside uncertainty. No management threshold has been supplied. Pointwise 95% intervals describe individual comparisons. Zero probabilities in machine files indicate numerical underflow.""")
start()
md("""Use all eligible stays for general comparisons. Only room tests and regression require at least 30 observations per property and room code. Shared dates and repeated booking patterns may reduce effective sample size.""")
exhibit(0,TESTS,"""Use the shared test module to calculate all planned comparisons and save numeric tables. The Brown–Forsythe form of Levene's test compares absolute deviations from group medians. The null is equal spread versus a difference in at least one group. Its six checks form a separate diagnostic family. Inspect counts, distinct dates and skew alongside F statistics. These checks assume independent bookings and guide method choice only.""",
"""from inference import run_tests
t=run_tests(d)
plots=test_plots(t)
notes=test_notes(t)
publish('4 · Statistical Testing',plots,notes,d)
show(t['groups'])
show(t['variance'])""")
exhibit(1,TESTS,"""Test city versus resort, returning versus other and parties with minors versus others. Each null specifies zero mean difference. Welch divides the difference by √(s₁²/n₁ + s₂²/n₂) and uses approximate degrees of freedom. Hedges’ g expresses the gap in pooled standard deviations with a small-sample correction. Its scale can be less intuitive with unequal spreads.

The primary family combines three Welch t tests, three Welch omnibus tests and the joint monthly interaction. A second family uses arrival-date robust covariance for the six group comparisons. Blank entries indicate inapplicable measures. For binary comparisons resample whole Monday–Sunday weeks jointly 3,000 times with seed 42. Percentile bounds allow dependence within a week but assume exchangeable weeks and are sensitive to seasonality.""",
"""# Binary estimates are first group minus second.
show(t['primary'].iloc[:3])
show(t['cluster'].iloc[:3])""")
exhibit(2,TESTS,"""Fit a two-factor model for property and calendar month including their interaction. The null sets all 11 interaction terms to zero, meaning a constant property gap. A cluster-robust joint F test permits shared errors within arrival dates. Partial R² measures the residual fraction removed relative to the additive fit. Inspect the joint test first. Then test zero resort-minus-city difference in each month as a separate family of 12.""",
"""show(t['primary'].tail(1))

display(pd.crosstab(d.month,d.site))
show(t['months'])""")

exhibit(3,TESTS,"""Within each property test equal supported room means. Separately test equal segment means. Each alternative allows one or more means to differ. Welch ANOVA accommodates differing sample sizes and variances. Descriptive eta squared is between-group variation divided by total variation. It describes raw grouping, without adjustment. Cross-check omnibus results with date-clustered F tests. For follow-ups use cluster-robust pairwise differences and one Holm family rather than an independent-row Games–Howell calculation, because observations share dates. The null for each row is a zero mean gap.""",
"""show(t['primary'].iloc[3:6])
show(t['cluster'].iloc[3:])

show(t['posthoc'])""")

exhibit(4,TESTS,"""Test zero linear correlation and zero rank correlation separately for each variable. Pearson uses original values. Spearman uses average ranks for ties. The independent-row approximation uses t = r√((n−2)/(1−r²)) with n−2 degrees of freedom and approximate Fisher-transformed bounds. For ranks these are large-sample approximations. Refit standardized slopes with date-clustered uncertainty as a sensitivity check. Inspect Holm probabilities within each set of eight. Rank slope checks condition on sample ranks.""",
"""show(t['correlations'])""")
md("""## 4.7 Handoff
Study the property interaction before interpreting room, package and guest contrasts. Correlation does not adjust for room selection or calendar mix. Repeated parties across days cannot be identified. Step 5 compares adjusted scenarios and checks temporal uncertainty. No hypothesis here establishes a revenue gain.""")
finish('04_statistical_testing')

md("""# STEP 5 — Multiple Linear Regression
## 5.1 Which differences persist for comparable bookings?
Estimate adjusted associations for pricing review. Read the full completed-bookings Parquet independently. The setup verifies time coverage and sparse combinations. Use pandas, NumPy, SciPy, statsmodels and Plotly. Outputs include model tables, [interactive figures](../outputs/figures/step5.html) and sensitivity comparisons. Run after Step 4 for interpretation. Year indicators compare each year with 2016.""")
start()
md("""Use all observations with supported property and room codes for every main fit. The 30-observation rule is a pragmatic support screen, not a statistical guarantee. ADR is the response, with equal weight per booking. Exclude assigned room, outcome dates and amendments. Repeated guests and observed party composition are explanatory fields whose availability for initial quotes remains uncertain.""")
exhibit(0,MODELS,"""Least squares minimizes the sum of squared rate errors. Compare a property-only fit, an additive fit, property-specific monthly effects and flexible timing. Each includes an intercept. The additive stage adds year, month, room indicators nested in site, party-size bands, minor and repeat indicators, market segment, meal, customer arrangement, weekend share, lead and nights. The last stage replaces the two linear timing terms with log((lead+1)/31) and log(nights/3) and their squares. Centering makes 30 days and three nights the baseline.

Use adjusted R² for fit penalized by parameter count, residual standard error for typical squared-error scale, and AIC/BIC for relative fit with complexity penalties. Smaller criteria are preferable on the same rows, with the caveat that conventional likelihood assumes independent Gaussian errors. Keep business-defined terms together. Stepwise screening would make post-selection intervals overly optimistic.""",
"""from regression import regress
t,residual=regress(d)
plots=model_plots(t,residual)
notes=model_notes(t)
publish('5 · Multiple Linear Regression',plots,notes,d)
show(t['model_comparison'])
# Classical variance partition and robust joint test of all slopes.
show(t['anova'])
show(t['diagnostics'][['statistic','df1','df2','p','clusters']])""")
exhibit(1,MODELS,"""Estimate the reference profile at each property and month by adding relevant coefficients. Test each block jointly against zero with arrival-date covariance and Holm adjustment across 11 blocks. Partial R² equals the reduction in residual sum of squares divided by the reduced model's residual sum of squares. It allows group comparisons in a common scale, but blocks overlap and cannot be added. Check interaction first.""",
"""show(t['blocks'])
show(t['profile'][['site','month','estimate','lo','hi']])""")
exhibit(2,MODELS,"""Subtract fitted values for pairs of scenarios with remaining regressors fixed. Each null specifies zero difference. Use the full coefficient covariance for combinations and Holm correction over 14 contrasts per uncertainty method. Compare date clustering with calendar-week clustering and a Bartlett covariance that sums scores by day and discounts cross-products through lag 14. The latter allows local serial correlation with an approximate t reference based on distinct arrival dates. Fourteen days covers two weekly cycles, not all seasonal persistence.

Check the minor flag by matching bookings with an adult within exact party size, site, room, year and month. Average differences with weights n₁n₀/(n₁+n₀), favoring cells with both groups represented. Matching is descriptive and does not balance all covariates.""",
"""show(t['scenarios'])
show(t['weekly'][['scenario','lo','hi','holm']])
show(t['hac14'])
show(t['overlap'])""")
md("""Check matched differences by party size. Small comparison groups weaken the evidence. The raw family difference and the adjusted contrast answer different questions.""")
exhibit(3,MODELS,"""Read the coefficient t ratios as estimate divided by date-clustered standard error, with one fewer degree of freedom than distinct dates. HC3 is a comparison adjusting for unequal variance and leverage only. The variance inflation factor measures how strongly each column is explained by the others. Base levels are city, January 2016, A, two guests, no minors, no repeat flag, Online TA, BB, transient and zero weekend share. Guests 4 includes larger parties. For a secondary model replace segment with channel and omit undefined routes. Compare routes to TA/TO within a three-test Holm family. Segment and channel identify overlapping commercial structures.""",
"""show(t['coefficients'])
show(t['channels'])""")

exhibit(4,MODELS,"""Inspect residuals (observed minus fitted) in 20 fitted bands, their distribution and normal quantiles. Koenker's Breusch–Pagan variant tests constant variance. A clustered RESET test checks whether squared and cubed fitted values add information. Cook distance combines residual magnitude and leverage. Compare refits after changing one eligibility rule at a time. Screening is a sensitivity exercise, not a deletion rule.""",
"""show(t['diagnostics'])
display(t['robustness'].pivot(index='scenario',columns='variant',values='estimate').round(2))""")
md("""## 5.7 Limits and handoff
These retrospective associations cannot establish a causal effect. The predictive workflow was frozen before this review and receives no results from it.""")
finish('05_multiple_linear_regression')
