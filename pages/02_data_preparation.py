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
    st.write('Missing values · '+', '.join(f"{k} {v:,} ({v/audit['shape'][0]:.2%})" for k,v in audit['nulls'].items()))
    st.write(f"Missing agent and company codes denote no intermediary. We retain {counts['extra_exact_copies'][0]:,} extra matches because group bookings can be identical.")
    st.caption(f"Zero nights · {counts['zero_nights'][0]:,}. Zero rates · {counts['zero_adr'][0]:,}. Negative rates · {counts['negative_adr'][0]:,}. Flags may overlap. Maximum recorded ADR · {audit['adr']['max']:,.2f}.")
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
