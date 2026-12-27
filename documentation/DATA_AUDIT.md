# Phase 1 | Booking data audit
Run `.venv\Scripts\python.exe src\audit.py` from the root. The script profiles the original CSV without cleaning it. See [metrics](../outputs/metrics/audit.json) for the SHA-256, precise summaries and count pairs. Local outputs/private/frequencies.csv covers every raw value. flags.csv uses zero-based source row order. Flags overlap and cannot be added to estimate exclusions.

## Scope and provenance
119,390 rows × 32 columns. City Hotel accounts for 79,330 and Resort Hotel for 40,060. Scheduled arrivals span 1 July 2015 through 31 August 2017. Only 2016 is complete. Entry approximated by subtracting lead days spans 24 June 2013 through 31 August 2017. This is an arrival-window sample, which omits bookings outside that window.

The counts, fields and dates agree with N. Antonio, A. de Almeida and L. Nunes (2019), [Hotel booking demand datasets](https://doi.org/10.1016/j.dib.2018.11.126), Data in Brief 22, 41–49. See [Table 1 and extraction methodology](https://pmc.ncbi.nlm.nih.gov/articles/PMC6297060/). The article is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit authors, link the license and identify changes when using covered material. The supplied combined CSV has no accompanying origin or license record. Confirm the distributor and derivative terms before sharing records. No currency label has been assumed.

## Booking outcomes and rates
75,166 Check-Out, 43,017 Canceled and 1,207 No-Show. Cancellation flags agree with this grouping. Source ADR divides summed lodging transactions by stay nights. It is neither a verified initial quote nor total booking revenue. For canceled and zero-night records its economic interpretation is uncertain.

All rows have recorded ADR. The unweighted mean is 101.8311, median 94.575 and standard deviation 50.5358 in source units. The 99th percentile is 252 and the maximum 5,400. The 1.5 IQR rule flags 3,793 rows above 211.065 or below −15.775. It misses the minimum of −6.38, so a separate sign check matters.

| Flag | All bookings | Check-Out |
|---|---:|---:|
| Negative rate | 1 | 1 |
| Zero rate | 1,959 | 1,746 |
| Zero nights | 715 | 680 |
| Known zero guests | 180 | 155 |
| No adults | 403 | 294 |
| Extra exact copies | 31,994 | 11,795 |
| Assigned room differs from reserved | 14,917 | 14,115 |

40,165 rows belong to repeated patterns including first occurrences. There were no negative guest, stay or lead counts and no unparseable arrival or status dates. For 27 checkouts the final status date differs from arrival plus recorded nights. Review amendments and administrative posting delays before declaring errors.

## Missingness and timing
Four child counts and 488 countries are unknown. Agency (16,340) and company (112,593) NULL codes indicate non-applicability under the source conventions. The dictionary separates parsed null percentages from substantive missingness. Treat identifier codes as nominal even where numeric. Undefined meal (1,169) shares the source no-package definition with SC. Inspect Undefined segment (2) and channel (5) separately.

Source extraction used change histories near arrival where available. Entry-date reconstruction cannot recover original inputs. Keep final status, its date, cancellation, allocated room, amendments and waiting duration out of entry prediction. Verify mutable fields before use. A restricted benchmark can use property, calendar and lead time under explicit snapshot assumptions. Reserve completed outcomes for explanatory analysis and evaluate recorded booking rates separately to avoid conditioning a quote model on future completion.
