import streamlit as st
from src.streamlit_helpers import P4, cohort, file, kpis, scope, table


st.title('Which bookings belong in the comparison?',anchor=False)
audit, positive, eligible = cohort()
kpis(('Source rows',f"{audit['shape'][0]:,}"),('Positive-rate bookings',f"{positive:,}"),('Eligible checkouts',f"{eligible:,}"))
st.write('Use eligible checkouts to study completed stays. Keep eligible cancellations for estimating recorded rates so future cancellation status cannot select the model population.')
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
with st.expander('Feature engineering and time boundaries'):
    st.write('Nights combine weekday and weekend nights. Weekend share divides weekend nights by positive stay length. Guests include adults, children and babies. The family flag marks any children or babies. Estimated entry subtracts lead days from arrival.')
    window = file(P4+'windows.csv').set_index('fold').loc['validation']
    st.write(f"{scope()}. Validation runs from {window.first_score} to {window.last_score}. Test arrivals start {file(P4+'selection.json')['cutoff']}. Final status date approximates label availability. Model inputs · {', '.join(file(P4+'selection.json')['features'])}.")
    table(file('outputs/tables/sensitivity.csv').rename(columns={'Unnamed: 0':'Sample'}).round(2),'Compare the primary cohort with one row per pattern and other sensitivity checks.')
st.subheader('Data dictionary',anchor=False)
dictionary=file('data/data_dictionary.csv')
query=st.text_input('Search names or definitions',key='dictionary',placeholder='Try lead time')
subset=dictionary[dictionary[['field','label','definition']].apply(lambda c:c.str.contains(query.strip(),case=False,regex=False)).any(axis=1)]
st.caption(f'{len(subset)} of {len(dictionary)} fields · Scroll across for analytical roles and timing.')
table(subset,'Source field definitions, missing percentages and analytical roles.',340)
st.write('The next chapter restricts every chart to the selected development checkouts.')
