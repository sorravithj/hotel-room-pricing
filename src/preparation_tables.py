"""Display metadata for the Data Preparation page."""
import pandas as pd

from src.streamlit_helpers import P4, file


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
