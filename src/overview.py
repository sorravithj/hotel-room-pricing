"""Build the descriptive overview independently of development analyses."""
import pandas as pd
from prepare import DATA, TABLE


def completed_months():
    d = pd.read_parquet(DATA / 'explanatory_all.parquet', columns=[
        'hotel', 'arrival', 'arrival_month', 'adr', 'reservation_status'])
    if (d.isna().any().any() or not d.reservation_status.eq('Check-Out').all()
            or not d.adr.gt(0).all() or not d.arrival.dt.month.eq(d.arrival_month).all()):
        raise ValueError('Expected completed bookings with positive ADR and valid arrival months.')
    monthly = d.groupby(['hotel', 'arrival_month'], observed=True).adr.agg(
        n='size', mean='mean').reset_index()
    # Carry full-sample statistics with the groups for the aggregate-only deployment.
    return monthly.assign(overall_median=d.adr.median(),
                          first_arrival=d.arrival.min().date(), last_arrival=d.arrival.max().date())


if __name__ == '__main__':
    completed_months().to_csv(TABLE / 'arrival_month_all.csv', index=False)
