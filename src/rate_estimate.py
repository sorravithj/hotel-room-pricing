"""Strict input boundary for the historical benchmark. No Streamlit required."""
from pathlib import Path
import hashlib,json
from numbers import Integral
import pandas as pd
import joblib

ROOT=Path(__file__).resolve().parents[1]


def load_model():
    artifact=ROOT/'models/adr_pipeline.joblib'
    lock=json.loads((ROOT/'outputs/metrics/phase4/selection.json').read_text())
    if hashlib.sha256(artifact.read_bytes()).hexdigest()!=lock['sha256']:
        raise ValueError('The local model differs from the approved training run.')
    return joblib.load(artifact)


def estimate(model,hotel,month,weekday,lead):
    if hotel not in ('City Hotel','Resort Hotel'):
        raise ValueError('Choose one of the two observed properties.')
    for value,low,high in [(month,1,12),(weekday,0,6),(lead,0,709)]:
        if isinstance(value,bool) or not isinstance(value,Integral) or not low<=value<=high:
            raise ValueError(f'Expected an integer from {low} through {high}.')
    row=pd.DataFrame([dict(hotel=hotel,arrival_month=month,arrival_dow=weekday,lead_time=lead)])
    return float(model.predict(row)[0])
