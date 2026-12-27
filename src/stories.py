"""Editorial findings tied to the fingerprinted source and development period."""
STORIES = {
'distribution':('What does a typical booking cost per night?',
'The median is 89.75 and the mean is 96.97. The middle half runs from 66 to 118, with a right tail to 508. The boxes show quartiles with whiskers spanning the full observed range. The resort median is 70 versus 96 in the city, yet the resort has a wider middle range. A single average hides the variation a revenue manager faces. When does that gap change direction?'),
'trend':('Does the city property always have the higher rate?',
'In January 2016 the city averaged 77.91 against 47.02 at the resort. By August the resort averaged 189.47 against 123.43 in the city. The reversal makes month-specific benchmarks more useful than a single annual comparison. Does this survive a comparison of matching months across years?'),
'calendar':('How do the same six months compare across years?',
'Blank cells have no coverage. For July–December, city ADR rose from 92.09 in 2015 to 113.31 in 2016. The resort moved from 92.24 to 105.83. These booking-weighted differences can reflect a different mix of months and products. Two partial cycles cannot establish a durable trend. Which reserved room codes contribute to that mix?'),
'rooms':('How much do reserved codes differ within each property?',
'City codes D and A average 123.15 and 95.45. At the resort the corresponding means are 96.89 and 72.74. Codes are anonymous and may describe different products across sites. Bars require 30 observations for readability. The full table retains small cells such as resort B with one record. Compare like codes within a property before examining booking timing.'),
'timing':('Are earlier bookings and longer stays consistently cheaper?',
'Same-day bookings average 88.3, compared with 101.8 at 8–30 days and 89.3 at 181 days or more. Four to seven nights average 99.3 versus 90.6 for one night. Weekend-only stays average 93.2 versus 96.0 on weekdays. Mixed stays often run longer. A uniform early-booking discount would overlook this variation. Are the patterns sensitive to bin edges?'),
'curves':('What do the individual day counts reveal?',
'Each point is a mean for at least ten bookings. The orange line weights adjacent supported values by booking count, using 15 lead values or three stay lengths. The long-stay comparison is fragile because only 102 bookings last 15 nights or longer. The curves describe the observed mix and cannot price an extra night. How much does the size of the party vary with ADR?'),
'party':('How does the guest mix change the comparison?',
'Mean ADR rises from 78.15 for one guest to 132.26 for three. Parties with children or babies average 142.09 versus 93.23 for other parties. Only guest counts with at least 30 bookings appear above. Larger parties may reserve different rooms, so compare similar rooms and dates before attributing a difference to family travel. Does guest history matter too?'),
'customer':('How do returning guests and customer arrangements compare?',
'The 1,565 returning bookings average 69.3 compared with 97.9 for those without a repeat flag. Transient bookings average 101.2 versus 87.6 for Transient-Party. Contracted rates and customer mix could explain the difference. Review segment composition before treating it as a loyalty discount.'),
'commercial':('Which commercial comparisons merit closer review?',
'Direct and Online TA segments average 110.6 and 109.2, while the corporate segment averages 67.8. Distribution route is a separate classification. Undefined has only one booking. Half board (HB) averages 112.6 against 94.1 for bed and breakfast (BB). FB means full board and SC means no meal package. Neither commissions nor meal costs are observed. Which numerical associations remain visible across the pooled sample?'),
'correlations':('Which numerical relationships are consistent across measures?',
'Pearson measures linear association and Spearman compares ranks. Guests show a moderate positive association with ADR (0.419 and 0.359). Lead time is weak and changes sign (−0.044 and 0.035). Nights (0.017 and 0.042) and weekend share (−0.001 and 0.010) are near zero. Pooled correlations can obscure curves and property differences. Next, test the property-by-month interaction and compare party sizes within comparable products.')}

