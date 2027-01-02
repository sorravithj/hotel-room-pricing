"""Questions and calculated findings for the completed-booking exhibits."""
STORIES = {
    'distribution': 'What does a typical booking cost per night?',
    'trend': 'Does the city property always have the higher rate?',
    'calendar': 'Which months can be compared across every year?',
    'rooms': 'How much do reserved codes differ within each property?',
    'timing': 'Are earlier bookings and longer stays consistently cheaper?',
    'curves': 'What do the individual day counts reveal?',
    'party': 'How does the guest mix change the comparison?',
    'customer': 'How do returning guests and customer arrangements compare?',
    'commercial': 'Which commercial comparisons merit closer review?',
    'correlations': 'Which numerical relationships are consistent across measures?',
}


def findings(d):
    a = d.adr
    monthly = d.groupby(['arrival_month','hotel']).adr.mean().unstack()
    gap = monthly['Resort Hotel'] - monthly['City Hotel']
    rooms = d.groupby(['hotel','reserved_room_type']).adr.mean().unstack()
    common = d.groupby('arrival_month').arrival_date_year.nunique().eq(d.arrival_date_year.nunique())
    timing = d.groupby('lead_band', observed=True).adr.mean()
    repeat = d.groupby('is_repeated_guest').adr.mean()
    segment = d.groupby('market_segment').adr.mean()
    guests = d.groupby('guests').adr.mean()
    notes = {
        'distribution': f'{len(d):,} completed bookings averaged {a.mean():.2f} per night. The median was {a.median():.2f}. The middle half ranged from {a.quantile(.25):.2f} to {a.quantile(.75):.2f}.',
        'trend': f'Pooling years by calendar month, the resort minus city gap was {gap.loc[1]:+.2f} in January and {gap.loc[8]:+.2f} in August. Compare each property separately.',
        'calendar': f'Only {common.sum()} calendar months appear in every year. Blank cells indicate missing coverage. Compare the same months before drawing conclusions about growth.',
        'rooms': 'Mean D minus A within each property: ' + ', '.join(f'{k} {v:+.2f}' for k,v in (rooms.D-rooms.A).items()) + '. Check amenities before comparing codes.',
        'timing': f'The highest average was {timing.max():.2f} in the {timing.idxmax()} lead band. Booking mix can differ across bands.',
        'curves': 'Each point averages at least ten bookings. The orange line weights nearby averages by their booking counts. Sparse tails deserve caution.',
        'party': f'One guest averaged {guests.loc[1]:.2f} and three guests averaged {guests.loc[3]:.2f}. Control for party size when comparing bookings with children.',
        'customer': f'Returning guests averaged {repeat.loc[1]:.2f} versus {repeat.loc[0]:.2f} for others. Contracts and booking mix could explain the difference.',
        'commercial': f"Direct averaged {segment['Direct']:.2f} versus {segment['Online TA']:.2f} for Online TA. Rates alone omit distribution costs.",
        'correlations': f"Guest count and ADR have Pearson correlation {d.guests.corr(a):.3f} and rank correlation {d.guests.corr(a,method='spearman'):.3f}. Neither adjusts for room choice."
    }
    return {k:(question,notes[k]) for k,question in STORIES.items()}
