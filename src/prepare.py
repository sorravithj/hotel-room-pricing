"""Cohort construction. No estimation or learned transformations."""
from pathlib import Path
import json, hashlib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data/processed'
TABLE = ROOT/'outputs/tables'
START_VALID = pd.Timestamp('2017-01-01')
START_TEST = pd.Timestamp('2017-05-01')
INPUTS = ['hotel','arrival_month','arrival_dow','lead_time']


def load():
    path = ROOT/'hotel_bookings.csv'
    audit = json.loads((ROOT/'outputs/metrics/audit.json').read_text())
    assert hashlib.sha256(path.read_bytes()).hexdigest() == audit['sha256'], 'Repeat the source audit first'
    raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    d = pd.read_csv(path, keep_default_na=False, na_values=['NULL','NA',''],
                    dtype={'company':'string','agent':'string'})
    assert list(d.shape) == audit['shape']
    d.index.name = 'row_id'
    d['extra_copy'] = raw.duplicated()
    for c in ['agent','company']:
        d[c] = d[c].fillna('Not applicable')
    d['meal_group'] = d.meal.replace({'Undefined':'SC'})
    d['arrival'] = pd.to_datetime(d.arrival_date_year.astype(str)+'-'+d.arrival_date_month+'-'+d.arrival_date_day_of_month.astype(str),format='%Y-%B-%d')
    d['entry_estimate'] = d.arrival-pd.to_timedelta(d.lead_time,unit='D')
    d['status_date'] = pd.to_datetime(d.reservation_status_date)
    d['arrival_month'] = d.arrival.dt.month
    d['arrival_dow'] = d.arrival.dt.day_of_week
    d['season'] = ((d.arrival_month%12)//3).map(dict(enumerate(['Winter','Spring','Summer','Autumn'])))
    d['nights'] = d.stays_in_weekend_nights+d.stays_in_week_nights
    d['weekend_share'] = d.stays_in_weekend_nights/d.nights.where(d.nights>0)
    d['guests'] = d.adults+d.children+d.babies
    d['family'] = (d.children+d.babies).gt(0).astype('boolean').mask(d.children.isna())
    d['party'] = np.select([d.family.isna(),d.family.fillna(False),d.adults.eq(1),d.adults.eq(2)],
                           ['Unknown','With minors','One adult','Two adults'],'Other adults')
    d['lead_band'] = pd.cut(d.lead_time,[-1,0,7,30,90,180,np.inf],labels=['Same day','1–7','8–30','31–90','91–180','181+'])
    d['stay_band'] = pd.cut(d.nights,[0,1,3,7,14,np.inf],labels=['1','2–3','4–7','8–14','15+'])
    d['weekend_band'] = np.select([d.weekend_share.eq(0),d.weekend_share.eq(1),d.weekend_share.isna()],['Weekdays','Weekend only','No stay'],'Mixed')
    d['split'] = np.select([d.arrival<START_VALID,d.arrival<START_TEST],['train','validation'],'test')
    return d


def prepare(d):
    # A shared validity screen precedes outcome-specific rules.
    rules = {'Positive nights':d.nights.gt(0),'Complete positive party':d.guests.gt(0),
             'Nonnegative rate':d.adr.ge(0),'Positive rate':d.adr.gt(0),
             'Checked out':d.reservation_status.eq('Check-Out')}
    keep = pd.Series(True,index=d.index)
    ledger = []
    masks = {}
    for label, rule in rules.items():
        before = int(keep.sum())
        keep &= rule
        after = int(keep.sum())
        ledger.append([label,before,before-after,after])
        masks[label] = keep.copy()
    ledger = pd.DataFrame(ledger,columns=['rule','before','removed','after'])
    ledger.to_csv(TABLE/'cleaning.csv',index=False)
    valid = masks['Nonnegative rate']
    paid = masks['Positive rate']
    complete = d.reservation_status.eq('Check-Out')
    dev = d.split.eq('train')
    # Preserve the original training-period audit separately from full-period analysis.
    variants = {'All recorded':dev,'Eligible positive bookings':dev&paid,
                'Eligible checkouts incl zero':dev&valid&complete,'Primary':dev&keep,
                'One per pattern':dev&keep&~d.extra_copy,'Adult present':dev&keep&d.adults.gt(0),
                'Consistent departure':dev&keep&d.status_date.eq(d.arrival+pd.to_timedelta(d.nights,unit='D'))}
    primary = d.loc[dev&keep].copy()
    variants['Below or at training P99'] = dev&keep&d.adr.le(primary.adr.quantile(.99))
    sensitivity = pd.DataFrame({k:d.loc[v,'adr'].agg(['count','mean','median','max']) for k,v in variants.items()}).T
    sensitivity.to_csv(TABLE/'sensitivity.csv')
    primary.to_parquet(DATA/'explanatory_train.parquet')
    d.loc[keep].to_parquet(DATA/'explanatory_all.parquet')
    d.to_parquet(DATA/'bookings_flagged.parquet')
    for split in ['train','validation','test']:
        # Arrival and row_id are metadata. Exclude both from feature matrices.
        x = d.loc[paid & d.split.eq(split),['arrival',*INPUTS,'adr']].sort_values('arrival')
        x.to_parquet(DATA/f'prediction_{split}.parquet')
    sizes = pd.crosstab(d.split,[paid,keep])
    sizes.columns = ['ineligible','other_positive','primary']
    sizes.to_csv(TABLE/'split_counts.csv')
    return ledger,sensitivity,sizes


if __name__ == '__main__':
    for table in prepare(load()):
        print(table.to_string())
