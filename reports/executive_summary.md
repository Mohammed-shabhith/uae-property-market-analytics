# Executive Summary — UAE Property Market Analytics

**Period:** Jan 2023 – Dec 2026 · **Transactions analysed:** 5,982
(cleaned from 6,045 raw rows) · **Total value:** AED 13.35bn

> Portfolio dataset: synthetic transactions modelled on the UAE market's
> structure and price levels (see README → Data & limitations). The pipeline,
> questions and methods are exactly those used on a real DLD/portal export.

## Headline findings

1. **Prices rose 25.5%** — median price per sqft moved from
   AED 1,373 in 2023 to
   AED 1,723 in 2026.
   The linear-trend forecast puts Dec 2027 at about
   AED 1,878/sqft if the trend holds.
2. **Best risk-adjusted areas:** Jumeirah Village Circle, Business Bay, Dubai Marina top the investment score
   (40% rental yield + 35% price growth + 25% transaction liquidity).
3. **Highest income:** International City offers the highest median
   gross yield at 8.2%, versus a market median of
   6.4%. Prime areas (Palm Jumeirah, Downtown)
   trade yield for capital value — see the price-vs-yield chart.
4. **Off-plan is 2.9% cheaper per sqft**
   than ready property at the median, and makes up
   38% of transactions — the entry route for
   first-time investors, with handover risk attached.
5. **Metro proximity is associated with higher prices:** homes within 500 m of
   a station sell at a 36.8% higher
   median price per sqft than homes over 5 km away. Part of that gap is area
   mix (prime districts sit on the metro line), so it is an association to
   investigate area-by-area, not proof the station alone adds that much.
6. **Investors are 45% of buyers**, concentrated
   in high-yield, lower-ticket areas; end-users dominate villa communities.

## Recommendations

- **Income-first investors:** target high-yield, liquid areas from the ranking
  table rather than prime postcodes; underwrite on net yield after service
  charges (not in this dataset — flagged as a next step).
- **Capital-growth buyers:** favour areas combining above-average growth with
  metro access; the premium is real but smaller than the yield gap.
- **Developers/brokers:** off-plan demand is deep; 60/40 and post-handover
  plans should be marketed on monthly-payment affordability, not headline price.
- **Next data to add:** service charges, mortgage rates, handover dates and
  actual DLD transactions to move from gross to net yield and validate the forecast.

## Data quality log

| Check | Result |
|---|---|
| Raw rows | 6,045 |
| Duplicate transactions removed | 45 |
| Extreme price outliers removed | 18 |
| Missing rents imputed (area + type median yield) | 138 |
| Clean rows analysed | 5,982 |
