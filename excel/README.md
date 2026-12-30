# Excel build — UAE Property Market Analytics

Open `data/processed/uae_property_transactions_clean.csv` in Excel
(Data → From Text/CSV so dates and numbers type correctly), format as a
Table (`Ctrl+T`, name it `Transactions`), then build:

1. **Yearly pivot** — Rows: `year`; Values: Count of `transaction_id`,
   Sum of `price_aed`, Median of `price_per_sqft_aed`
   (Value Field Settings → Median; in older Excel use the summary CSV
   `yearly_market_summary.csv` instead).
2. **Area pivot** — Rows: `emirate`, `area`; Values: transactions, median
   price, median yield. Sort by yield descending; add data bars
   (Home → Conditional Formatting) on the yield column.
3. **Ready vs Off-plan pivot** — Rows: `status`; Values: count and median
   price/sqft; add a % of grand total column for share.
4. **Charts** — line chart from `monthly_price_trend.csv`
   (month vs `ppsf_3m_rolling`), bar chart from
   `area_investment_ranking.csv` (area vs `investment_score`).
5. **Slicers** — Insert → Slicer for `emirate`, `property_type`, `status`,
   connected to all pivots (Report Connections).

Useful formulas on the clean table:

```excel
Gross yield check:   =[@[annual_rent_aed]]/[@[price_aed]]
Investor share:      =COUNTIF(Transactions[buyer_type],"Investor")/COUNTA(Transactions[transaction_id])
Median yield (area): =MEDIAN(IF(Transactions[area]="Jumeirah Village Circle",Transactions[gross_rental_yield_pct]))
```
