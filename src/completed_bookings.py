"""Full-period explanatory data and the separate prediction split summaries."""
import pandas as pd
import streamlit as st

from src.streamlit_helpers import P4, ROOT, file, version

COMPLETED = 'data/processed/explanatory_all.parquet'


def completed_summary():
    g = file('outputs/tables/arrival_month_all.csv')
    return pd.Timestamp(g.first_arrival.min()), pd.Timestamp(g.last_arrival.max()), int(g.n.sum())


def scope():
    start, end, count = completed_summary()
    return f'{count:,} completed bookings · {start:%B %Y}–{end:%B %Y}'


def observations():
    data = _observations(version(COMPLETED))
    if len(data) != completed_summary()[2]:
        raise ValueError('Completed bookings and arrival_month_all.csv disagree.')
    return data


@st.cache_data(show_spinner=False, max_entries=2)
def _observations(stamp):
    fields=['hotel','arrival_date_year','arrival_month','season','reserved_room_type','market_segment',
            'customer_type','lead_band','stay_band','adr','guests','is_repeated_guest','meal_group','weekend_band']
    return pd.read_parquet(ROOT / COMPLETED, columns=fields)


@st.cache_data(show_spinner=False, max_entries=8)
def _arrival_summary(path, stamp):
    arrivals = pd.read_parquet(ROOT / path, columns=['arrival'])['arrival']
    return arrivals.min(), arrivals.max(), len(arrivals)


def _published_splits():
    # Cloud deployments contain aggregate outputs only.
    counts = file('outputs/tables/split_counts.csv').set_index('split')
    eligible = counts['primary'] + counts['other_positive']
    start, end = map(pd.Timestamp, file('outputs/metrics/audit.json')['dates']['arrival'])
    window = file(P4 + 'windows.csv').set_index('fold').loc['validation']
    validation = pd.Timestamp(window.first_score)
    train_end = validation - pd.Timedelta(days=1)
    return [
        completed_summary(),
        (start, train_end, eligible['train']),
        (validation, pd.Timestamp(window.last_score), eligible['validation']),
        (pd.Timestamp(file(P4 + 'selection.json')['cutoff']), end, eligible['test']),
    ]


def dataset_splits():
    paths = [COMPLETED] + [f'data/processed/prediction_{s}.parquet' for s in ('train', 'validation', 'test')]
    summaries = _published_splits()
    for i, path in enumerate(paths):
        if (ROOT / path).is_file():
            summaries[i] = _arrival_summary(path, version(path))
    return {
        'Dataset': ['Completed bookings', 'Training set', 'Validation set', 'Testing set'],
        'Arrival period': [f'{start:%b %Y} – {end:%b %Y}' for start, end, _ in summaries],
        'Number of bookings': [f'{count:,}' for _, _, count in summaries],
        'Purpose': ['EDA and statistical analysis', 'Train machine learning models',
                    'Compare, tune and select the best model', 'Evaluate the final model on unseen data'],
    }
