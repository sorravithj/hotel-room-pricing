"""Read-only profile of the supplied CSV. Run with Python 3.13."""
from pathlib import Path
import hashlib
import json
import pandas as pd

root = Path(__file__).resolve().parents[1]
source = root / "hotel_bookings.csv"
out = root / "outputs"
private = out / "private"
private.mkdir(exist_ok=True)
raw = pd.read_csv(source, dtype=str, keep_default_na=False)
d = pd.read_csv(source, keep_default_na=False, na_values=["NULL", "", "NA"])
assert list(d) == list(raw)
# One row per source column, in verified header order. Stop on schema drift.
spec = """hotel|Property label, one property per type|base|Site comparison
is_canceled|Cancellation indicator|outcome|Cohort and consistency checks
lead_time|Days from booking entry to scheduled arrival|base|Advance purchase
arrival_date_year|Scheduled arrival year|base|Calendar trend
arrival_date_month|Scheduled arrival month|base|Seasonality
arrival_date_week_number|Scheduled arrival week number|check|Overlaps month and date
arrival_date_day_of_month|Day within scheduled arrival month|base|Construct arrival date
stays_in_weekend_nights|Saturday and Sunday nights booked or stayed|mutable|Derive stay length and weekend share
stays_in_week_nights|Monday through Friday nights booked or stayed|mutable|Derive stay length
adults|Adult count|mutable|Party composition
children|Child count|mutable|Party composition
babies|Baby count|mutable|Party composition
meal|Meal plan code|mutable|Package mix
country|Guest origin country code|check|Missing codes and geographic proxy
market_segment|Commercial segment code|mutable|Demand mix
distribution_channel|Booking distribution route|mutable|May overlap segment
is_repeated_guest|Guest identified as returning|history|Recognition may change
previous_cancellations|Earlier cancellations linked to guest|history|Verify as-of history
previous_bookings_not_canceled|Earlier noncancelled bookings linked to guest|history|Verify as-of history
reserved_room_type|Anonymized reserved room code|mutable|Product mix within property
assigned_room_type|Anonymized allocated room code|late|May reflect reassignment
booking_changes|Recorded reservation amendments|late|Accumulates after entry
deposit_type|Deposit classification|check|Payment timing and policy proxy
agent|Anonymized travel agency identifier|id|High cardinality, no agency possible
company|Anonymized booking or paying company identifier|id|High cardinality, no company possible
days_in_waiting_list|Days awaiting confirmation|late|Elapsed after request
customer_type|Reservation arrangement category|mutable|Contract and group mix
adr|Lodging transaction total divided by stay nights|target|Response in unspecified rate units
required_car_parking_spaces|Parking spaces requested|check|Request timing uncertain
total_of_special_requests|Number of recorded special requests|check|Requests may accumulate
reservation_status|Final booking disposition|outcome|Define completed stays
reservation_status_date|Date of final recorded status|outcome|Outcome timing only""".splitlines()
rows = []
freq = []
for c, line in zip(d, spec, strict=True):
    key, meaning, role, why = line.split('|')
    assert c == key
    s = d[c]
    counts = raw[c].value_counts()
    freq.extend((c,k,int(n)) for k,n in counts.items())
    timing = dict(base='Provisional at entry', mutable='May change', history='Verify timestamp',
                  check='Unverified or redundant', outcome='After booking', late='Too late',
                  id='Unverified', target='Response')[role]
    rows.append([c,c.replace('_',' ').title(),str(s.dtype),meaning,', '.join(s.dropna().astype(str).unique()[:3]),
                 s.nunique(),s.isna().sum(),round(s.isna().mean()*100,4),timing,
                 'Profile', 'Response' if role=='target' else 'Candidate' if role in ('base','mutable','history') else 'Exclude as predictor',
                 'Response' if role=='target' else 'Candidate' if role=='base' else 'Exclude pending evidence' if role in ('history','mutable') else 'Exclude',why])
dictionary = pd.DataFrame(rows,columns='field label inferred_dtype definition examples distinct_nonnull null_count null_pct timing EDA testing_and_OLS prediction rationale'.split())
dictionary['missing_pct'] = dictionary.null_pct.mask(dictionary.field.isin(['agent','company']),0)
dictionary.to_csv(root/'data/data_dictionary.csv',index=False)
pd.DataFrame(freq,columns=['field','raw_value','count']).to_csv(private/'frequencies.csv',index=False)

arrival = pd.to_datetime(d.arrival_date_year.astype(str)+'-'+d.arrival_date_month+'-'+d.arrival_date_day_of_month.astype(str),format='%Y-%B-%d',errors='coerce')
booking = arrival-pd.to_timedelta(d.lead_time,unit='D')
status = pd.to_datetime(d.reservation_status_date,errors='coerce')
nights = d.stays_in_weekend_nights+d.stays_in_week_nights
guests = d[['adults','children','babies']].sum(axis=1,min_count=3)
a = d.adr
q1,q3 = a.quantile([.25,.75])
complete = d.reservation_status.eq('Check-Out')
flags = {'extra_exact_copies':raw.duplicated(),'all_matching_rows':raw.duplicated(keep=False),
         'zero_nights':nights.eq(0),'zero_guests':guests.eq(0),'no_adult':d.adults.eq(0),
         'negative_counts':d[['adults','children','babies','stays_in_weekend_nights','stays_in_week_nights','lead_time']].lt(0).any(axis=1),
         'bad_arrival':arrival.isna(),'bad_status_date':status.isna(),
         'status_conflict':complete.ne(d.is_canceled.eq(0)),
         'checkout_date_mismatch':complete & (status!=arrival+pd.to_timedelta(nights,unit='D')),
         'negative_adr':a.lt(0),'zero_adr':a.eq(0),'missing_adr':a.isna(),
         'outside_IQR_fences':~a.between(q1-1.5*(q3-q1),q3+1.5*(q3-q1)),
         'reserved_differs_assigned':d.reserved_room_type.ne(d.assigned_room_type)}
pd.DataFrame(flags).to_csv(private/'flags.csv',index_label='zero_based_row')
report = dict(sha256=hashlib.sha256(source.read_bytes()).hexdigest(),shape=list(d.shape),
              dates={k:[str(s.min().date()),str(s.max().date())] for k,s in [('arrival',arrival),('estimated_entry',booking),('status',status)]},
              properties=d.hotel.value_counts().to_dict(),status=d.reservation_status.value_counts().to_dict(),
              nulls=d.isna().sum().loc[lambda s:s>0].to_dict(),
              placeholders={k:int(raw.eq(k).sum().sum()) for k in ['NULL','NA','','Undefined']},
              counts={k:[int(v.sum()),int((v&complete).sum())] for k,v in flags.items()},
              count_order=['all','Check-Out'],adr=a.describe(percentiles=[.01,.25,.5,.75,.99]).round(4).to_dict(),
              adr_fences=[round(q1-1.5*(q3-q1),3),round(q3+1.5*(q3-q1),3)])
assert len(rows)==32 and sum(n for _,_,n in freq)==d.size
(out/'metrics/audit.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(report)
