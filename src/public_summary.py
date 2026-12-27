"""Aggregate local development bookings for the data-minimized portfolio view."""
from pathlib import Path
import json,pandas as pd
ROOT=Path(__file__).resolve().parents[1]


def build():
    d=pd.read_parquet(ROOT/'data/processed/explanatory_train.parquet')
    assert len(d)==48860 and d.arrival.max()<pd.Timestamp('2017-01-01')
    items={}
    for field in ['arrival_date_year','arrival_month','season','reserved_room_type','market_segment',
                  'customer_type','lead_band','stay_band','weekend_band','meal_group','is_repeated_guest']:
        g=d.groupby(['hotel',field],observed=True).adr.agg(n='size',mean='mean',median='median').reset_index()
        g=g[g.n>=30].rename(columns={field:'level'})
        g['level']=g.level.astype(str)
        items[field]=g.round(4).to_dict('records')
    dest=ROOT/'outputs/metrics/phase6'
    dest.mkdir(exist_ok=True,parents=True)
    (dest/'explorer.json').write_text(json.dumps(items,ensure_ascii=False),encoding='utf8')


if __name__=='__main__':
    build()
