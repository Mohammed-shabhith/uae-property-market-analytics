# How to present this project in an interview (2 minutes)

**The problem (20s):** "Investors in the UAE ask one question: buy for rent,
for growth, or both? I built an end-to-end analysis of ~6,000 property
transactions across Dubai, Abu Dhabi and Sharjah from 2023 to 2026 to
answer it with data."

**What I did (60s):**
- "The raw export was messy — duplicates, missing rents, area names in
  different cases, extreme price outliers. I cleaned it in Python with
  pandas: deduplicated on transaction ID, removed per-area price outliers,
  imputed missing rents using the area-and-property-type median yield, and
  recomputed price per sqft instead of trusting the exported column.
  6,045 rows became 5,982 analysis-ready rows, and I logged every step."
- "Then I answered the business questions three ways so any team can use
  it: 12 SQL queries with CTEs and window functions, a Python analysis with
  charts, and dashboard specs for Power BI (DAX measures), Tableau and Excel."
- "I built a transparent investment score — 40% yield, 35% price growth,
  25% liquidity — instead of a black-box model, so a manager can challenge
  the weights."

**The findings (30s):** "Median price per sqft grew about 25% from 2023 to
2026. Jumeirah Village Circle scored best overall; International City had
the highest yield at 8.2% but slower growth; prime areas like Palm Jumeirah
trade yield for capital value. Off-plan was about 3% cheaper per sqft and
38% of deals."

**Honesty + next steps (10s):** "The dataset is synthetic, modelled on the
real market structure, because official DLD transaction data isn't freely
redistributable — the pipeline runs unchanged on a real export. Next I'd add
service charges for net yield and mortgage rates to improve the forecast."

## Likely questions — short answers

- **Why median, not mean?** Luxury sales skew the mean; the median is the
  typical transaction. I report both in SQL and lead with the median.
- **How did you handle missing data?** 138 missing rents imputed with the
  median yield for that area + property type — better than dropping rows or
  using one global average.
- **Is the metro premium causal?** Not proven — prime districts sit on the
  metro line, so part is area mix. I'd test within-area next.
- **How does the forecast work?** Linear trend on monthly median price/sqft.
  Simple and explainable; I'd add supply and interest-rate features with
  real data, and back-test it.
