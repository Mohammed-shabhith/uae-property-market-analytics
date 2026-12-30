-- UAE Property Market Analytics — SQL analysis (SQLite / standard SQL)
-- Table: transactions (loaded from data/processed/uae_property_transactions_clean.csv
-- by src/run_sql.py). The same queries run on PostgreSQL with minor date changes.

-- Q1. Market size and median price by year
SELECT year,
       COUNT(*)                              AS transactions,
       ROUND(SUM(price_aed) / 1e9, 2)        AS total_value_aed_bn,
       CAST(AVG(price_aed) AS INTEGER)       AS avg_price_aed
FROM transactions
GROUP BY year
ORDER BY year;

-- Q2. Year-on-year growth in average price per sqft (window function)
WITH yearly AS (
    SELECT year, AVG(price_per_sqft_aed) AS avg_ppsf
    FROM transactions GROUP BY year
)
SELECT year,
       ROUND(avg_ppsf) AS avg_price_per_sqft,
       ROUND((avg_ppsf / LAG(avg_ppsf) OVER (ORDER BY year) - 1) * 100, 1)
           AS yoy_growth_pct
FROM yearly ORDER BY year;

-- Q3. Top 10 areas by transaction value
SELECT emirate, area,
       COUNT(*)                          AS transactions,
       ROUND(SUM(price_aed) / 1e9, 2)    AS total_value_aed_bn,
       CAST(AVG(price_per_sqft_aed) AS INTEGER) AS avg_price_per_sqft
FROM transactions
GROUP BY emirate, area
ORDER BY total_value_aed_bn DESC
LIMIT 10;

-- Q4. Highest rental-yield areas (income investor view)
SELECT area,
       COUNT(*) AS transactions,
       ROUND(AVG(gross_rental_yield_pct), 2) AS avg_gross_yield_pct,
       CAST(AVG(price_aed) AS INTEGER)       AS avg_price_aed,
       CAST(AVG(annual_rent_aed) AS INTEGER) AS avg_annual_rent_aed
FROM transactions
GROUP BY area
ORDER BY avg_gross_yield_pct DESC
LIMIT 10;

-- Q5. Ready vs off-plan pricing gap
SELECT status,
       COUNT(*) AS transactions,
       CAST(AVG(price_per_sqft_aed) AS INTEGER) AS avg_price_per_sqft,
       ROUND(AVG(gross_rental_yield_pct), 2)    AS avg_yield_pct
FROM transactions
GROUP BY status;

-- Q6. Demand by bedroom segment
SELECT bedroom_label,
       COUNT(*) AS transactions,
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS share_pct,
       CAST(AVG(price_aed) AS INTEGER) AS avg_price_aed
FROM transactions
GROUP BY bedroom_label
ORDER BY transactions DESC;

-- Q7. Metro-proximity premium
SELECT metro_band,
       COUNT(*) AS transactions,
       CAST(AVG(price_per_sqft_aed) AS INTEGER) AS avg_price_per_sqft
FROM transactions
GROUP BY metro_band
ORDER BY AVG(distance_to_metro_km);

-- Q8. Investor share by area (where is investor money going?)
SELECT area,
       COUNT(*) AS transactions,
       ROUND(AVG(CASE WHEN buyer_type = 'Investor' THEN 1.0 ELSE 0 END) * 100, 1)
           AS investor_share_pct
FROM transactions
GROUP BY area
ORDER BY investor_share_pct DESC;

-- Q9. Best value: areas below market price/sqft with above-market yield
SELECT area,
       CAST(AVG(price_per_sqft_aed) AS INTEGER) AS avg_price_per_sqft,
       ROUND(AVG(gross_rental_yield_pct), 2)    AS avg_yield_pct,
       COUNT(*) AS transactions
FROM transactions
GROUP BY area
HAVING AVG(price_per_sqft_aed) < (SELECT AVG(price_per_sqft_aed) FROM transactions)
   AND AVG(gross_rental_yield_pct) > (SELECT AVG(gross_rental_yield_pct) FROM transactions)
ORDER BY avg_yield_pct DESC;

-- Q10. Monthly trend with 3-month rolling average (window function)
WITH monthly AS (
    SELECT month, AVG(price_per_sqft_aed) AS avg_ppsf, COUNT(*) AS transactions
    FROM transactions GROUP BY month
)
SELECT month, transactions,
       ROUND(avg_ppsf) AS avg_price_per_sqft,
       ROUND(AVG(avg_ppsf) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW))
           AS rolling_3m_avg_ppsf
FROM monthly ORDER BY month;

-- Q11. Rank areas within each emirate by yield (RANK window function)
WITH area_yield AS (
    SELECT emirate, area, AVG(gross_rental_yield_pct) AS avg_yield
    FROM transactions GROUP BY emirate, area
)
SELECT emirate, area, ROUND(avg_yield, 2) AS avg_yield_pct,
       RANK() OVER (PARTITION BY emirate ORDER BY avg_yield DESC) AS yield_rank_in_emirate
FROM area_yield
ORDER BY emirate, yield_rank_in_emirate;

-- Q12. Payment-plan popularity for off-plan sales
SELECT payment_plan,
       COUNT(*) AS transactions,
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS share_pct,
       CAST(AVG(price_aed) AS INTEGER) AS avg_price_aed
FROM transactions
WHERE status = 'Off-plan'
GROUP BY payment_plan
ORDER BY transactions DESC;
