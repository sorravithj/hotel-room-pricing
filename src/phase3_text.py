TESTS = [
('Which groups have different variability?',
'The city standard deviation is 34.53 versus 54.18 at the resort. The six median-centered variance checks reject equal spread after Holm correction. Labels 1 and 0 denote the first and second groups in each binary contrast. Different spreads favor Welch comparisons. Shared arrival dates motivate a separate uncertainty check.'),
('How far apart are the unadjusted means?',
'Across 48,860 stays, the city averages 14.81 more than the resort. Returning guests average 28.60 less and parties with minors average 48.86 more than their respective comparison groups. Date-clustered intervals are shown. Resampling weeks widens the city gap interval to 6.01–22.47. Booking mix could explain part of each difference. Does a pooled property gap even apply throughout the year?'),
('When does the resort overtake the city?',
'The joint interaction test rejects a constant difference across months. The resort is 30.89 below the city in January and 63.17 above it in August. July and August are the only positive contrasts. Months 07–12 combine two years, while 01–06 cover 2016 alone. Use property-specific seasonal benchmarks and check whether products also differ.'),
('Which group differences survive multiple comparisons?',
'There are 54 rejections among 57 date-clustered contrasts after Holm correction. The exceptions are resort G versus C, Online TA versus Direct and Offline TA/TO versus Groups. The plotted intervals are pointwise, so exclusion of zero alone does not establish a corrected decision. Absence of evidence cannot establish equal prices. Timing and party size merit separate checks.'),
('Are numeric associations large enough to investigate?',
'Guest count has the clearest pooled signal (Pearson 0.419 and Spearman 0.359). The absolute correlations for lead, duration and weekend fraction are below 0.05. Independent-row intervals can exaggerate precision. With date clustering and Holm correction, neither weekend measure rejects zero. Examine timing curves and adjusted scenarios before inferring that a small pooled correlation makes a variable irrelevant.')]
MODELS = [
('What does the seasonal interaction add?',
'Across the same 48,850 bookings, adjusted R² rises from 56.02% with additive terms to 69.38% with property-specific monthly patterns. Flexible timing lifts it to 69.68%. The seasonal interaction supplies the larger improvement. These are historical fit statistics. Look next at a common illustrative profile.'),
('How do the fitted seasonal profiles differ?',
'For room code A within each site, two guests without minors, no repeat flag, Online TA, transient, bed and breakfast, three weekday nights and 30 days of notice in 2016, the city August–January contrast is 30.94 and the resort contrast is 126.96. Bars are date-clustered intervals for fitted means. The profile is illustrative and exact combinations can be uncommon. Compare scenarios with uncertainty that also allows nearby dates to be related.'),
('Which adjusted gaps remain clear with time dependence?',
'Intervals allow correlated daily errors over 14 lags. D versus A averages +15.39 in the city and +12.03 at the resort. The returning-guest gap shrinks to −7.43. Direct versus Online TA is +0.46 with an interval spanning zero. The family estimate reverses to −12.62 within size bands, but overlap varies sharply by party size. These comparisons describe recorded rates. Check the detailed coefficients before interpreting any single term.'),
('How should individual coefficients be read?',
'Each coefficient uses its own reference and scale. For example, the resort coefficient of −36.50 is the January gap for the reference codes. The August interaction adds about 96.02 to that gap. These date-clustered intervals are descriptive and unadjusted for multiple browsing. Quadratic log terms must be evaluated together. The next question is where this specification struggles.'),
('Where does the model miss?',
'The lowest fitted band underestimates ADR by 12.54 on average. Bars in that panel show one residual standard deviation. Errors widen toward the upper end and the Q–Q tail bends away from normality. The last panel shows the largest Cook distance per leverage band, with a 4/n screen. Keep flagged observations in the primary analysis. Eight negative fitted values and remaining curvature rule out using this equation as a pricing engine.')]

