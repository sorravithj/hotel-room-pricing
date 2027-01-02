"""Run from the project root after notebook execution. No test ADR is evaluated."""
from pathlib import Path
import sys
import nbformat
import pandas as pd
import numpy as np
import json

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from prepare import TABLE, DATA, INPUTS
from stories import STORIES

base = pd.read_parquet(DATA/'bookings_flagged.parquet')
assert base.index.is_unique and len(base)==119390
assert (base.entry_estimate + pd.to_timedelta(base.lead_time,unit='D')).equals(base.arrival)
assert base.arrival.dt.month.eq(base.arrival_month).all()
assert base.arrival.dt.day.eq(base.arrival_date_day_of_month).all()
assert base.arrival.dt.year.eq(base.arrival_date_year).all()
assert base.guests.isna().sum()==4 and base.family.isna().sum()==4
assert base.nights.eq(base.stays_in_week_nights+base.stays_in_weekend_nights).all()
assert base.weekend_share.isna().equals(base.nights.eq(0))
assert base.weekend_share.dropna().between(0,1).all()
assert base.lead_band.notna().all() and base.stay_band.isna().equals(base.nights.eq(0))
assert base.meal_group.isin(['BB','FB','HB','SC']).all()
assert set(base.season)=={'Spring','Summer','Autumn','Winter'}
assert base.is_canceled.eq(base.reservation_status.ne('Check-Out')).all()
assert base.extra_copy.sum()==31994
ledger = pd.read_csv(TABLE/'cleaning.csv')
assert (ledger.before-ledger.removed).equals(ledger.after)
assert ledger.before.tolist()==[len(base)]+ledger.after.tolist()[:-1]
valid = base[(base.adr>0)&(base.nights>0)&(base.guests>0)]
full = pd.read_parquet(DATA/'explanatory_all.parquet')
assert full.index.equals(valid[valid.is_canceled==0].index)
assert len(full)==ledger.after.iloc[-1]==73388
dev = pd.read_parquet(DATA/'explanatory_train.parquet')
assert dev.index.equals(full[full.arrival<'2017-01-01'].index)
assert len(dev)==48860 and dev.adr.median()==89.75
assert np.isclose(dev.adr.mean(),96.972868)
assert dev.columns[dev.isna().any()].tolist()==['country']
splits = [pd.read_parquet(DATA/f'prediction_{s}.parquet') for s in ['train','validation','test']]
assert INPUTS==['hotel','arrival_month','arrival_dow','lead_time']
for part in splits:
    assert part.columns.tolist()==['arrival',*INPUTS,'adr']
    assert part[INPUTS].notna().all().all()
    assert part.arrival.is_monotonic_increasing
assert splits[0].arrival.max()<splits[1].arrival.min()<=splits[1].arrival.max()<splits[2].arrival.min()
assert pd.concat(splits).index.sort_values().equals(valid.index)
assert [len(x) for x in splits]==[77174,18223,21998]
for field in ['hotel','lead_band','stay_band','weekend_band','party','guests','meal_group','customer_type','market_segment','distribution_channel','is_repeated_guest','monthly','rooms','season','arrival_month','arrival_date_year']:
    table = pd.read_csv(TABLE/(field+'.csv'))
    assert table.n.sum()==len(full)
    assert np.isclose(np.average(table['mean'],weights=table.n),full.adr.mean())
for method in ['pearson','spearman']:
    matrix = pd.read_csv(TABLE/(method+'.csv'),index_col=0)
    assert np.allclose(matrix,full[matrix.columns].corr(method))
monthly = pd.read_csv(TABLE/'monthly.csv')
aug = monthly[(monthly.arrival_date_year==2016)&(monthly.arrival_month==8)]
assert aug['mean'].round(2).tolist()==[123.43,189.47]
html = (root/'outputs/figures/pricing.html').read_text(encoding='utf8')
assert '<script src=' not in html and html.count('<section id=')==10
for key in STORIES:
    assert f'id="plot-{key}"' in html
for number,expected in enumerate([1,1,10],1):
    path, = (root/'notebooks').glob(f'0{number}_*.ipynb')
    book = nbformat.read(path,as_version=4)
    nbformat.validate(book)
    cells = [c for c in book.cells if c.cell_type=='code']
    assert [c.execution_count for c in cells]==list(range(1,len(cells)+1))
    outputs = [o for c in cells for o in c.outputs]
    assert not any(o.output_type=='error' for o in outputs)
    figs = [o.data['application/vnd.plotly.v1+json'] for o in outputs if 'application/vnd.plotly.v1+json' in o.get('data',{})]
    assert len(figs)==expected and all(f['data'] for f in figs)
    assert str(root) not in json.dumps(book,ensure_ascii=False).replace('\\\\','\\')
    print(path.name,len(cells),'executed cells,',len(figs),'charts')
print('PASS: cohort, feature, time, aggregate, chart and notebook checks')
