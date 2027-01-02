"""Generate report interpretations from the same tables as each notebook."""
import calendar

TESTS = ['Which groups have different variability?', 'How far apart are the unadjusted means?', 'When does the resort overtake the city?', 'Which group differences survive multiple comparisons?', 'Are numeric associations large enough to investigate?']
MODELS = ['What does the seasonal interaction add?', 'How do the fitted seasonal profiles differ?', 'Which adjusted gaps remain clear with time dependence?', 'How should individual coefficients be read?', 'Where does the model miss?']


def test_notes(t):
    v, c, pairs = t['variance'], t['cluster'], t['posthoc']
    interaction = t['primary'].iloc[-1]
    months = t['months']
    higher = ', '.join(calendar.month_name[int(m)] for m in months.loc[months.estimate > 0,'month'])
    cor = t['correlations']
    strongest = cor.loc[cor.r.abs().idxmax()]
    notes = [
        f"{(v.holm < .05).sum()} of {len(v)} spread comparisons reject equal variance after correction. Welch tests allow unequal spreads. Check uncertainty across arrival dates too.",
        '. '.join(f'{r.question}: {r.estimate:+.2f} ADR' for r in c.iloc[:3].itertuples()) + f'. The weekly bootstrap interval for the city gap is {c.week_lo.iloc[0]:.2f} to {c.week_hi.iloc[0]:.2f}. These comparisons precede adjustment.',
        f"{interaction.decision} a constant gap across months. F({interaction.df1:.0f}, {interaction.df2:.0f}) = {interaction.statistic:.2f}, Holm p = {interaction.holm:.3g}. The interaction accounts for {interaction.partial_r2:.2%} of residual variation. Months with higher resort means: {higher or 'none'}.",
        f"{(pairs.holm < .05).sum()} of {len(pairs)} pairwise contrasts pass Holm correction. Pointwise intervals alone cannot establish a corrected decision. Group differences can reflect product mix.",
        f"The strongest absolute correlation is {strongest.method} for {strongest.field} ({strongest.r:+.3f}). {(cor.cluster_holm < .05).sum()} of {len(cor)} associations pass correction with date clustering. Check nonlinear patterns and room mix."
    ]
    return list(zip(TESTS, notes, strict=True))


def model_notes(t):
    fits = t['model_comparison']
    m = fits.iloc[-1]
    g = t['hac14'].set_index('scenario')
    diag = t['diagnostics'].iloc[0]
    robust = t['robustness'].query("scenario == 'Resort Aug vs Jan'").estimate
    def gap(name):
        r = g.loc[name]
        return f'{name}: {r.estimate:+.2f} ({r.lo:+.2f} to {r.hi:+.2f})'
    notes = [
        f"Across {m.n:,.0f} supported bookings, adjusted R² is {fits.adj_r2.iloc[1]:.2%} for additive terms, {fits.adj_r2.iloc[2]:.2%} with monthly interactions and {m.adj_r2:.2%} with flexible timing. Residual standard error is {m.rse:.2f}. This describes in-sample fit.",
        f"{gap('Resort Aug vs Jan')}. {gap('City Aug vs Jan')}. The interaction accounts for {t['blocks'].partial_r2.iloc[0]:.2%} of residual variation conditional on other terms. Review each property separately.",
        f"{gap('Returning vs other')}. {gap('Family within size band')}. {gap('Three vs two guests')}. These are conditional differences. Check party overlap before interpreting the family flag.",
        f"{gap('City D vs A')}. {gap('Resort D vs A')}. {gap('Direct vs Online TA')}. Check amenities and commissions. Maximum VIF is {diag.max_vif:.2f}. Interpret interactions jointly.",
        f"Daily mean errors have lag-one correlation {diag.daily_lag1:.2f}. The primary fit retains {diag.cook_flags:,.0f} Cook flags. Across sensitivity fits the resort August–January gap ranges from {robust.min():.2f} to {robust.max():.2f}. Demand and selection remain unmeasured."
    ]
    return list(zip(MODELS, notes, strict=True))
