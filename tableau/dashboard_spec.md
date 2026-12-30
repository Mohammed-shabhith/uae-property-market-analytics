# Tableau build — UAE Property Market Analytics

**Data:** Connect → Text File →
`data/processed/uae_property_transactions_clean.csv`.
Set `transaction_date` to Date, `area`/`emirate` to geographic roles if desired.

## Calculated fields

```
Gross Yield %        = [annual_rent_aed] / [price_aed] * 100
Price per Sqft       = [price_aed] / [size_sqft]
Is Investor          = [buyer_type] = "Investor"
Investor Share %     = AVG(IF [Is Investor] THEN 1 ELSE 0 END) * 100
Metro Band           = IF [distance_to_metro_km] <= 0.5 THEN "≤500 m"
                       ELSEIF [distance_to_metro_km] <= 1 THEN "500 m–1 km"
                       ELSEIF [distance_to_metro_km] <= 2 THEN "1–2 km"
                       ELSEIF [distance_to_metro_km] <= 5 THEN "2–5 km"
                       ELSE ">5 km" END
```

Use **MEDIAN** aggregation for price, price/sqft and yield (means are skewed
by luxury sales — say this in interviews).

## Worksheets

1. **Price Trend** — Line: MONTH(transaction_date) × MEDIAN(Price per Sqft),
   colour by emirate, trend line on, forecast (Tableau built-in) for 12 months.
2. **Yield by Area** — Horizontal bar: area × MEDIAN(Gross Yield %), sorted
   descending, colour by emirate.
3. **Price vs Yield** — Scatter: MEDIAN(Price per Sqft) × MEDIAN(Gross
   Yield %), detail = area, size = COUNT(transactions), label = area.
4. **Metro Premium** — Bar: Metro Band × MEDIAN(Price per Sqft).
5. **Demand Mix** — Treemap: property_type → bedroom_label, size = transactions.

## Dashboard

Combine 1–4 with filters for Emirate, Property Type and Status applied to
all worksheets. Title: "UAE Property Market — where does the money work
hardest?" Colours: teal `#0F766E`, sand `#D9A441`, ink `#1F2937`.
