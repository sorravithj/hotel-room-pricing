"""Display metadata and split summaries for the Data Preparation page."""
import pandas as pd
import streamlit as st

from src.streamlit_helpers import P4, ROOT, TRAIN, file, version


FEATURES = {
    'nights': ('Total nights', 'Weekday nights + weekend nights', '3 + 2 = 5 nights'),
    'weekend_share': ('Weekend share', 'Weekend nights ÷ total nights', '2 ÷ 5 = 40%'),
    'guests': ('Total guests', 'Adults + children + babies', '2 + 1 + 0 = 3 guests'),
    'family': ('Family flag', 'Whether the booking includes children or babies', 'Yes / No'),
    'entry_estimate': ('Estimated booking date', 'Arrival date − lead time', '30 Jan − 10 days = 20 Jan'),
}

INPUTS = {
    'hotel': ('Hotel', 'Type of hotel', 'City Hotel or Resort Hotel'),
    'arrival_month': ('Arrival month', 'Month of arrival', 'August'),
    'arrival_dow': ('Arrival day of week', 'Day of the week of arrival', 'Monday'),
    'lead_time': ('Lead time', 'Number of days booked in advance', '30 days'),
}


def model_inputs():
    fields = file(P4 + 'selection.json')['features']
    dictionary = file('data/data_dictionary.csv').set_index('field')
    rows = []
    for field in fields:
        if field in INPUTS:
            rows.append(INPUTS[field])
        elif field in FEATURES:
            rows.append(FEATURES[field])
        elif field in dictionary.index:
            row = dictionary.loc[field]
            rows.append((row.label, row.definition, row.examples))
        else:
            rows.append((field.replace('_', ' ').capitalize(), '—', '—'))
    return pd.DataFrame(rows, columns=['Input variable', 'Description', 'Example'])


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
        (start, train_end, counts.loc['train', 'primary']),
        (start, train_end, eligible['train']),
        (validation, pd.Timestamp(window.last_score), eligible['validation']),
        (pd.Timestamp(file(P4 + 'selection.json')['cutoff']), end, eligible['test']),
    ]


def dataset_splits():
    paths = [TRAIN] + [f'data/processed/prediction_{s}.parquet' for s in ('train', 'validation', 'test')]
    summaries = _published_splits()
    for i, path in enumerate(paths):
        if (ROOT / path).is_file():
            summaries[i] = _arrival_summary(path, version(path))
    return {
        'Dataset': ['Historical completed bookings', 'Training set', 'Validation set', 'Testing set'],
        'Arrival period': [f'{start:%b %Y} – {end:%b %Y}' for start, end, _ in summaries],
        'Number of bookings': [f'{count:,}' for _, _, count in summaries],
        'Purpose': ['EDA and statistical analysis', 'Train machine learning models',
                    'Compare, tune and select the best model', 'Evaluate the final model on unseen data'],
    }
