# Power BI build — UAE Property Market Analytics

**Data:** Get Data → Text/CSV → `data/processed/uae_property_transactions_clean.csv`
(rename the table `Transactions`). Add a date table and relate it to
`transaction_date`:

```dax
DateTable = CALENDAR(DATE(2023,1,1), DATE(2026,12,31))
```

## Measures

```dax
Total Transactions = COUNTROWS(Transactions)

Total Value (AED bn) = SUM(Transactions[price_aed]) / 1000000000

Median Price = MEDIAN(Transactions[price_aed])

Median Price per Sqft = MEDIAN(Transactions[price_per_sqft_aed])

Median Gross Yield % = MEDIAN(Transactions[gross_rental_yield_pct])

Investor Share % =
DIVIDE(
    CALCULATE([Total Transactions], Transactions[buyer_type] = "Investor"),
    [Total Transactions]
) * 100

Off-Plan Share % =
DIVIDE(
    CALCULATE([Total Transactions], Transactions[status] = "Off-plan"),
    [Total Transactions]
) * 100

Price per Sqft LY =
CALCULATE([Median Price per Sqft], SAMEPERIODLASTYEAR(DateTable[Date]))

Price per Sqft YoY % =
DIVIDE([Median Price per Sqft] - [Price per Sqft LY], [Price per Sqft LY]) * 100

Area Yield Rank =
RANKX(ALL(Transactions[area]), [Median Gross Yield %], , DESC)
```

## Page layout

1. **Executive Overview** — KPI cards (Total Value, Median Price, Median
   Yield, Investor Share), line chart of Median Price per Sqft by month,
   slicers: Emirate, Area, Property Type, Status.
2. **Area Investment** — bar chart of areas by Median Gross Yield, scatter
   (Median Price per Sqft vs Median Gross Yield, bubble = Total
   Transactions), table with Area Yield Rank and conditional formatting.
3. **Buyer & Product** — donut of Ready vs Off-plan, bar of transactions by
   bedroom_label, bar of payment_plan share for off-plan.

Theme colours: teal `#0F766E`, sand `#D9A441`, ink `#1F2937`.
