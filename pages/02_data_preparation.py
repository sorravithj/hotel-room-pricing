import pandas as pd
import streamlit as st
from src.preparation_tables import FEATURES, dataset_splits, model_inputs
from src.streamlit_helpers import cohort, file, kpis, table


st.title('Data Preparation', anchor=False)
st.write('Cleaning, transforming and preparing hotel booking data for statistical analysis and machine learning.')
audit, positive, eligible = cohort()
st.html("""
<style>
[data-testid="stMetricLabel"] p {
    white-space: normal;
    overflow-wrap: anywhere;
}
</style>
""")
kpis(
    ('Total bookings', f"{audit['shape'][0]:,}"),
    ('Positive-rate bookings with cancellations', f"{positive:,}"),
    ('Completed bookings without cancellations', f"{eligible:,}"),
)
st.write('Use completed bookings for statistical analysis and include eligible cancellations in machine learning because future cancellation status is unknown at the time of prediction.')
ledger=file('outputs/tables/cleaning.csv')
rule_labels = {
    'Positive nights': 'Zero-night stays',
    'Complete positive party': 'Invalid or missing guest counts',
    'Nonnegative rate': 'Negative ADR',
    'Positive rate': 'Zero ADR',
    'Checked out': 'Cancellations and no-shows',
}
st.table({
    'Cleaning rule': [
        'Original dataset', *ledger['rule'].replace(rule_labels), '**Completed bookings**',
    ],
    'Removed': [
        '—', *ledger['removed'].map('{:,}'.format), f"**{ledger['removed'].sum():,}**",
    ],
    'Remaining': [
        f"{ledger['before'].iloc[0]:,}", *ledger['after'].map('{:,}'.format),
        f"**{ledger['after'].iloc[-1]:,}**",
    ],
}, hide_index=True, alt='Bookings removed at each cleaning step and total completed bookings remaining.')
with st.expander('Missing values and quality flags',expanded=True):
    counts = audit['counts']
    total = audit['shape'][0]
    st.markdown('**Missing values**')
    st.write(f'The original dataset contains {total:,} bookings.')
    explanations = {
        'children': 'Unknown number of children',
        'country': 'Unknown customer country',
        'agent': 'No booking agent',
        'company': 'No company intermediary',
    }
    missing = [audit['nulls'][field] for field in explanations]
    st.table({
        'Column': [field.title() for field in explanations],
        'Missing records': [f'{n:,}' for n in missing],
        '% Missing': [f'{n / total:.2%}' for n in missing],
        'Explanation': list(explanations.values()),
    }, hide_index=True, alt='Missing booking details as a share of all original bookings.')
    st.write('Missing agent and company codes are considered normal rather than data quality issues.')

    st.markdown('**Duplicate records**')
    st.write(
        f"There are {counts['extra_exact_copies'][0]:,} additional records with identical booking details. "
        "These records are retained because group reservations may have identical dates, room types, prices and guest counts."
    )
    st.caption(
        f"Zero-night stays · {counts['zero_nights'][0]:,}. Zero ADR · {counts['zero_adr'][0]:,}. "
        f"Negative ADR · {counts['negative_adr'][0]:,}. Quality flags may overlap. Maximum ADR · {audit['adr']['max']:,.2f}."
    )
with st.expander('Feature engineering and dataset splitting'):
    st.markdown('**1. Feature engineering**')
    st.write('New variables are created from existing columns to support statistical analysis and machine learning.')
    features = pd.DataFrame(FEATURES.values(), columns=['New variable', 'Calculation or definition', 'Example'])
    st.table(features, hide_index=True, alt='How booking details are combined to create new variables.')

    st.markdown('**2. Dataset splitting**')
    st.table(dataset_splits(), hide_index=True, alt='Arrival periods, booking counts and purpose of each dataset.')
    st.write('Statistical analysis uses historical completed bookings, while machine learning includes all eligible bookings, including cancellations and no-shows.')
    st.write('We use the final reservation status date to estimate when the recorded ADR became available for model training.')

    st.markdown('**3. Machine learning inputs**')
    inputs = model_inputs()
    st.write(f'The model uses {len(inputs):,} input variables to estimate ADR.')
    st.table(inputs, hide_index=True, alt='Booking details used by the model to estimate ADR.')
st.subheader('Data dictionary',anchor=False)
dictionary=file('data/data_dictionary.csv')
query=st.text_input('Search names or definitions',key='dictionary',placeholder='Try lead time')
subset=dictionary[dictionary[['field','label','definition']].apply(lambda c:c.str.contains(query.strip(),case=False,regex=False)).any(axis=1)]
st.caption(f'{len(subset)} of {len(dictionary)} fields · Scroll across for analytical roles and timing.')
table(subset,'Source field definitions, missing percentages and analytical roles.',340)
st.write('The next chapter uses historical completed bookings for every chart.')
