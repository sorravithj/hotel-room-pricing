"""Verify cross-output consistency without opening the held-out booking file."""
from pathlib import Path
from unittest.mock import patch
import sys,json,nbformat
import pandas as pd
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from src.advice import actions
from src import rate_estimate
from src.scenarios import OUT
from tempfile import TemporaryDirectory

a=json.loads((OUT/'display.json').read_text())
assert sum(a['xy'][2])==sum(a['hist'][1])==21998
assert sum(row[-1] for row in a['support'])==95000
pd.testing.assert_frame_equal(actions(),pd.read_csv(root/'outputs/tables/action_register.csv'))
for name in ['07','08']:
    p,=(root/'notebooks').glob(name+'_*.ipynb')
    b=nbformat.read(p,as_version=4)
    nbformat.validate(b)
    cells=[c for c in b.cells if c.cell_type=='code']
    assert [c.execution_count for c in cells]==list(range(1,len(cells)+1))
    out=[o for c in cells for o in c.outputs]
    assert all(o.output_type!='error' for o in out)
    assert any('application/vnd.plotly.v1+json' in o.get('data',{}) for o in out)
    print(p.name,len(cells),'cells')
    if name=='08':
        assert sum('text/markdown' in o.get('data',{}) for o in out)==6
    else:
        assert all(v in str(out) for v in ['55.58','192.93','137.35','412.04'])
with TemporaryDirectory() as temp,patch.object(rate_estimate,'ROOT',Path(temp)):
    try:
        rate_estimate.load_model()
    except FileNotFoundError:
        pass
    else:
        raise AssertionError('Missing files must prevent loading.')
    dest=Path(temp)/'outputs/metrics/phase4'
    dest.mkdir(parents=True)
    (dest/'selection.json').write_text('{"sha256":"invalid"}')
    (Path(temp)/'models').mkdir()
    (Path(temp)/'models/adr_pipeline.joblib').write_bytes(b'bad')
    try:
        rate_estimate.load_model()
    except ValueError as exc:
        assert 'differs' in str(exc)
    else:
        raise AssertionError('Invalid artifact must not be loaded.')
print('PASS: notebooks, scenario values, recommendations, aggregate counts and missing/changed model guards')
