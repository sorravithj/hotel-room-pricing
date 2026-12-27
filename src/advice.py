"""Decision notes for Step 8. Each contrast comes from a saved result."""
from src.rate_estimate import ROOT
import pandas as pd
import json


def actions():
    t=pd.read_csv(ROOT/'outputs/tables/phase3/hac14.csv').set_index('scenario')
    def gap(k):
        r=t.loc[k]
        return f'{r.estimate:+.2f} ({r.lo:+.2f} to {r.hi:+.2f})'
    metrics=json.loads((ROOT/'outputs/metrics/phase4/test.json').read_text())['overall']
    return pd.DataFrame([
        ('Seasonal calendar','A single calendar masks property differences.',
         f"August versus January · resort {gap('Resort Aug vs Jan')}, city {gap('City Aug vs Jan')}.",
         'The resort has a much larger adjusted summer swing.',
         'Review summer inventory weekly at the resort. Pilot separate monthly booking targets at each property.',
         'Earlier detection of supply pressure. Track occupancy and revenue per available room.',
         'One site per type and limited full years constrain transfer.',
         'Daily inventory, occupancy, local events and competitor rates.'),
        ('Room ladder','Are reserved categories priced consistently?',
         f"Code D versus A · city {gap('City D vs A')}, resort {gap('Resort D vs A')}.",
         'Differences persist within each site, but code meanings are anonymous.',
         'Map the codes to actual amenities and audit category gaps on matched arrival dates.',
         'More consistent upgrade offers. Track uptake and realized rate by room.',
         'Availability and product differences could explain the gaps.',
         'Room features, remaining stock, upgrade records and conversion.'),
        ('Customer mix','Do returning guests receive lower rates?',
         f"Returning versus other · {gap('Returning vs other')}. The raw gap was −28.60.",
         'The smaller adjusted gap suggests a role for booking mix.',
         'Compare repeat and first-time bookings within the same product and contract before changing loyalty terms.',
         'Better targeting of retention offers. Track repeat stays and contribution per guest.',
         'Repeat recognition is imperfect. Unmeasured contracts may matter.',
         'Consented guest history, loyalty rules, negotiated rates and servicing costs.'),
        ('Distribution','Does direct business justify a premium?',
         f"Direct versus Online TA segment · {gap('Direct vs Online TA')}.",
         'The interval spans zero. The data do not establish a direct rate premium.',
         'Compare net contribution by route for equivalent rooms, dates and packages.',
         'Clearer allocation of acquisition spend. Track contribution per occupied night.',
         'Segment and distribution channel differ. A rate comparison excludes commissions.',
         'Acquisition costs, commissions, cancellations and refund terms.'),
        ('Booking window','Should early or long stays receive blanket discounts?',
         f"90 versus 30 days ahead · {gap('Lead 90 vs 30 days')}. Seven versus three nights · {gap('Seven vs three nights')}.",
         'Both comparisons are lower on average, with other regressors fixed.',
         'Test advance-purchase terms separately from length-of-stay offers on low-demand dates.',
         'Better control of discount exposure. Track conversion and displaced higher-rate nights.',
         'Observed gaps cannot measure demand response or intervening price changes.',
         'Quote history, booking pace, inventory, refusals and cancellation timing.'),
        ('Prediction controls','Can the estimator guide live offers?',
         f"Test MAE {metrics[0]['mae']:.2f} versus {metrics[1]['mae']:.2f} for the seasonal median. Average shortfall { -metrics[0]['bias']:.2f}.",
         'The small benchmark improvement leaves substantial underestimation.',
         'Keep the simulator educational. Run an offline comparison on a new rolling period before operational use.',
         'Reduced exposure to underpricing. Monitor signed error and MAE by property and month.',
         'The model omits market changes and only covers positive historical rates.',
         'Verified offer-time snapshots, demand, holidays, star ratings and economic indicators.')
    ],columns=['Area','Issue','Evidence','Meaning','Action','Potential benefit','Risk','Validation data'])
