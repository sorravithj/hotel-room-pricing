"""Exercise changed artifacts in isolation without touching research outputs."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import streamlit_helpers as ui
from src.completed_bookings import completed_summary, dataset_splits
from src.advice import bias_text

assert 'underestimated' in bias_text(-1)
assert 'overestimated' in bias_text(1)
assert 'zero' in bias_text(0)
assert 'February' in ui.leaders(pd.Series([-1, 1], index=[1, 2]))
assert 'no months' in ui.leaders(pd.Series([0, -1], index=[1, 2]))
assert ui.cohort()[2] == 73388
assert completed_summary()[2] == ui.cohort()[2]
local = dataset_splits()
with patch('src.completed_bookings.ROOT', Path('missing')):
    assert local == dataset_splits()
assert round(ui.evaluation()['overall'][0]['mae'], 2) == 36.84
assert ui.fit().n == ui.file(ui.P3+'robustness.csv').iloc[0].n
gaps = ui.file(ui.P3+'hac14.csv').set_index('scenario').estimate
assert all(f'{gaps[k]:.2f}' in ui.seasonal() for k in ['Resort Aug vs Jan','City Aug vs Jan'])

with TemporaryDirectory() as directory, patch.object(ui, 'ROOT', Path(directory)):
    path = ui.ROOT / ui.P4
    path.mkdir(parents=True)
    lock = path / 'selection.json'
    lock.write_text(json.dumps(dict(sha256='a', winner='winner')))
    result = path / 'test.json'
    for value in (1, 123):
        result.write_text(json.dumps(dict(model_hash='a', overall=[dict(model='winner', mae=value)])))
        assert ui.evaluation()['overall'][0]['mae'] == value
        (ui.ROOT / 'sample.csv').write_text(f'n\n{value}\n')
        assert ui.file('sample.csv').n.iloc[0] == value
    lock.write_text(json.dumps(dict(sha256='different', winner='winner')))
    try:
        ui.evaluation()
    except ValueError as exc:
        assert 'selection.json' in str(exc)
    else:
        raise AssertionError('Mixed model runs accepted')
    artifact = ui.ROOT / 'models/adr_pipeline.joblib'
    artifact.parent.mkdir()
    artifact.write_bytes(b'fixture')
    with patch.object(ui, 'load_model', side_effect=['first', 'second']):
        assert ui.model() == ui.model() == 'first'
        artifact.write_bytes(b'updated fixture')
        assert ui.model() == 'second'
print('PASS · dynamic metrics, narrative direction, cache refresh and model mismatch')
