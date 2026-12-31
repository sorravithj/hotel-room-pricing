"""Decision notes for Step 8. Each contrast comes from a saved result."""
from src.rate_estimate import ROOT
import pandas as pd
import json


def bias_text(bias):
    if bias == 0:
        return 'Mean signed test error was zero.'
    direction = 'underestimated' if bias < 0 else 'overestimated'
    return f'The model {direction} later rates by {abs(bias):.2f} units on average.'


def actions():
    t=pd.read_csv(ROOT/'outputs/tables/phase3/hac14.csv').set_index('scenario')
    def gap(k):
        r=t.loc[k]
        return f'{r.estimate:+.2f} ({r.lo:+.2f} to {r.hi:+.2f})'
    metrics=json.loads((ROOT/'outputs/metrics/phase4/test.json').read_text())['overall']
    raw=pd.read_csv(ROOT/'outputs/tables/phase3/cluster.csv').set_index('question').loc['Returning minus other','estimate']
    def excludes_zero(key):
        row=t.loc[key]
        return row.lo > 0 or row.hi < 0
    resort=t.loc['Resort Aug vs Jan','estimate']
    city=t.loc['City Aug vs Jan','estimate']
    stronger=resort > 2*abs(city)
    # These cutoffs govern wording only. They never select or evaluate a model.
    selected = metrics[0]
    benchmark = next(row for row in metrics if row['model'] == 'Property-month median')
    reduction = 1 - selected['mae'] / benchmark['mae']
    small_gain = 0 < reduction < .05
    shortfall = -selected['bias']
    substantial_shortfall = shortfall > .5 * selected['mae']
    bias = f"Average shortfall {shortfall:.2f}." if shortfall > 0 else bias_text(selected['bias'])
    raw_text = f"{raw:.2f}".replace('-', '−')
    return pd.DataFrame([
        ('Seasonal calendar','A single calendar masks property differences.' if stronger else 'Do the properties need separate calendars?',
         f"August versus January · resort {gap('Resort Aug vs Jan')}, city {gap('City Aug vs Jan')}.",
         'The resort has a much larger adjusted summer swing.' if stronger else 'Compare the signed seasonal contrasts before setting targets.',
         'Review summer inventory weekly at the resort. Pilot separate monthly booking targets at each property.' if stronger else 'Check inventory and demand by property before changing monthly targets.',
         'Earlier detection of supply pressure. Track occupancy and revenue per available room.',
         'One site per type and limited full years constrain transfer.',
         'Daily inventory, occupancy, local events and competitor rates.'),
        ('Room ladder','Are reserved categories priced consistently?',
         f"Code D versus A · city {gap('City D vs A')}, resort {gap('Resort D vs A')}.",
         'Differences persist within each site, but code meanings are anonymous.' if all(excludes_zero(k) for k in ['City D vs A','Resort D vs A']) else 'At least one room interval includes zero.',
         'Map the codes to actual amenities and audit category gaps on matched arrival dates.',
         'More consistent upgrade offers. Track uptake and realized rate by room.',
         'Availability and product differences could explain the gaps.',
         'Room features, remaining stock, upgrade records and conversion.'),
        ('Customer mix','Do returning guests receive lower rates?',
         f"Returning versus other · {gap('Returning vs other')}. The raw gap was {raw_text}.",
         'The smaller adjusted gap suggests a role for booking mix.' if abs(t.loc['Returning vs other','estimate']) < abs(raw) else 'Adjustment does not reduce the absolute difference.',
         'Compare repeat and first-time bookings within the same product and contract before changing loyalty terms.',
         'Better targeting of retention offers. Track repeat stays and contribution per guest.',
         'Repeat recognition is imperfect. Unmeasured contracts may matter.',
         'Consented guest history, loyalty rules, negotiated rates and servicing costs.'),
        ('Distribution','Does direct business justify a premium?',
         f"Direct versus Online TA segment · {gap('Direct vs Online TA')}.",
         'The interval spans zero. The data do not establish a direct rate premium.' if not excludes_zero('Direct vs Online TA') else 'The interval excludes zero. Check the direction and net contribution.',
         'Compare net contribution by route for equivalent rooms, dates and packages.',
         'Clearer allocation of acquisition spend. Track contribution per occupied night.',
         'Segment and distribution channel differ. A rate comparison excludes commissions.',
         'Acquisition costs, commissions, cancellations and refund terms.'),
        ('Booking window','Should early or long stays receive blanket discounts?',
         f"90 versus 30 days ahead · {gap('Lead 90 vs 30 days')}. Seven versus three nights · {gap('Seven vs three nights')}.",
         'Both comparisons are lower on average, with other regressors fixed.' if max(t.loc[k,'estimate'] for k in ['Lead 90 vs 30 days','Seven vs three nights']) < 0 else 'Check the sign of each contrast separately.',
         'Test advance-purchase terms separately from length-of-stay offers on low-demand dates.',
         'Better control of discount exposure. Track conversion and displaced higher-rate nights.',
         'Observed gaps cannot measure demand response or intervening price changes.',
         'Quote history, booking pace, inventory, refusals and cancellation timing.'),
        ('Prediction controls','Can the estimator guide live offers?',
         f"Test MAE {selected['mae']:.2f} versus {benchmark['mae']:.2f} for the seasonal median. {bias}",
         'The small benchmark improvement leaves substantial underestimation.' if small_gain and substantial_shortfall else 'Compare absolute errors and signed bias separately.',
         'Keep the simulator educational. Run an offline comparison on a new rolling period before operational use.',
         'Reduced exposure to underpricing. Monitor signed error and MAE by property and month.',
         'The model omits market changes and only covers positive historical rates.',
         'Verified offer-time snapshots, demand, holidays, star ratings and economic indicators.')
    ],columns=['Area','Issue','Evidence','Meaning','Action','Potential benefit','Risk','Validation data'])
