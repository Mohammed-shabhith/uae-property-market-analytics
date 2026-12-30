"""
Clean the raw UAE property transactions and answer the business questions.

Outputs
-------
data/processed/uae_property_transactions_clean.csv   analysis-ready table
data/processed/*.csv                                 summary tables for BI/Excel
reports/charts/*.svg                                 charts used in the README
reports/executive_summary.md                         findings with real numbers
reports/key_metrics.json                             headline KPIs
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/uae_property_transactions_raw.csv"
PROC = ROOT / "data/processed"
CHARTS = ROOT / "reports/charts"
TEAL, SAND, INK, CORAL = "#0F766E", "#D9A441", "#1F2937", "#E4572E"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "axes.edgecolor": "#CBD5E1",
    "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "text.color": INK, "figure.facecolor": "white",
})

AREA_FIXES = {"JUMEIRAH VILLAGE CIRCLE": "Jumeirah Village Circle"}


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    report = {"raw_rows": int(len(raw))}
    df = raw.copy()
    df["transaction_date"] = pd.to_datetime(df["transaction_date"])
    df["area"] = (df["area"].str.strip().str.title()
                  .replace({k.title(): v for k, v in AREA_FIXES.items()}))

    before = len(df)
    df = df.drop_duplicates(subset="transaction_id", keep="first")
    report["duplicate_transactions_removed"] = int(before - len(df))

    # Recompute price/sqft from price and size; never trust the exported column.
    df["price_per_sqft_aed"] = df["price_aed"] / df["size_sqft"]

    # Remove extreme price-per-sqft outliers per area (1st-99th percentile band
    # widened x0.4 / x2.5) so genuine luxury sales survive but typos do not.
    def keep(group: pd.DataFrame) -> pd.DataFrame:
        lo, hi = group["price_per_sqft_aed"].quantile([0.01, 0.99])
        return group[group["price_per_sqft_aed"].between(lo * 0.4, hi * 2.5)]

    before = len(df)
    df = df.groupby("area", group_keys=False).apply(keep)
    report["price_outliers_removed"] = int(before - len(df))

    # Impute missing rent with the area + property-type median yield.
    df["gross_rental_yield_pct"] = df["annual_rent_aed"] / df["price_aed"] * 100
    missing = int(df["annual_rent_aed"].isna().sum())
    median_yield = df.groupby(["area", "property_type"])[
        "gross_rental_yield_pct"].transform("median")
    df["annual_rent_aed"] = df["annual_rent_aed"].fillna(
        df["price_aed"] * median_yield / 100)
    df["gross_rental_yield_pct"] = df["annual_rent_aed"] / df["price_aed"] * 100
    report["missing_rents_imputed"] = missing

    df["year"] = df["transaction_date"].dt.year
    df["month"] = df["transaction_date"].dt.to_period("M").dt.to_timestamp()
    df["bedroom_label"] = df["bedrooms"].replace(0, "Studio").astype(str)
    df["metro_band"] = pd.cut(
        df["distance_to_metro_km"], [-0.01, 0.5, 1, 2, 5, 100],
        labels=["≤500 m", "500 m–1 km", "1–2 km", "2–5 km", ">5 km"])
    report["clean_rows"] = int(len(df))
    return df.sort_values("transaction_date").reset_index(drop=True), report


def save_chart(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(CHARTS / name, format="svg", bbox_inches="tight")
    plt.close(fig)


def analyse(df: pd.DataFrame, report: dict) -> dict:
    PROC.mkdir(parents=True, exist_ok=True)
    CHARTS.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROC / "uae_property_transactions_clean.csv", index=False)

    # ---- Summary tables (also the Excel / Power BI / Tableau inputs) ----
    yearly = (df.groupby("year")
              .agg(transactions=("transaction_id", "count"),
                   total_value_aed=("price_aed", "sum"),
                   median_price_aed=("price_aed", "median"),
                   median_price_per_sqft=("price_per_sqft_aed", "median"),
                   median_yield_pct=("gross_rental_yield_pct", "median"))
              .round(1).reset_index())
    yearly["median_ppsf_yoy_pct"] = (
        yearly["median_price_per_sqft"].pct_change() * 100).round(1)
    yearly.to_csv(PROC / "yearly_market_summary.csv", index=False)

    first_year = df[df.year == df.year.min()].groupby("area")[
        "price_per_sqft_aed"].median()
    last_year = df[df.year == df.year.max()].groupby("area")[
        "price_per_sqft_aed"].median()
    area = (df.groupby(["emirate", "area"])
            .agg(transactions=("transaction_id", "count"),
                 median_price_aed=("price_aed", "median"),
                 median_price_per_sqft=("price_per_sqft_aed", "median"),
                 median_annual_rent_aed=("annual_rent_aed", "median"),
                 median_yield_pct=("gross_rental_yield_pct", "median"),
                 investor_share_pct=("buyer_type",
                                     lambda s: (s == "Investor").mean() * 100))
            .round(1).reset_index())
    area["ppsf_growth_first_to_last_year_pct"] = (
        (area["area"].map(last_year) / area["area"].map(first_year) - 1) * 100
    ).round(1)
    # Investment score: yield 40% + price growth 35% + liquidity 25%,
    # each min-max normalised across areas. Documented, not a black box.
    for col, weight in [("median_yield_pct", 0.40),
                        ("ppsf_growth_first_to_last_year_pct", 0.35),
                        ("transactions", 0.25)]:
        norm = (area[col] - area[col].min()) / (area[col].max() - area[col].min())
        area["investment_score"] = area.get("investment_score", 0) + norm * weight
    area["investment_score"] = (area["investment_score"] * 100).round(1)
    area = area.sort_values("investment_score", ascending=False)
    area.to_csv(PROC / "area_investment_ranking.csv", index=False)

    by_type = (df.groupby("property_type")
               .agg(transactions=("transaction_id", "count"),
                    share_pct=("transaction_id", lambda s: len(s) / len(df) * 100),
                    median_price_aed=("price_aed", "median"),
                    median_price_per_sqft=("price_per_sqft_aed", "median"),
                    median_yield_pct=("gross_rental_yield_pct", "median"))
               .round(1).reset_index().sort_values("transactions", ascending=False))
    by_type.to_csv(PROC / "property_type_summary.csv", index=False)

    by_status = (df.groupby("status")
                 .agg(transactions=("transaction_id", "count"),
                      median_price_per_sqft=("price_per_sqft_aed", "median"),
                      median_yield_pct=("gross_rental_yield_pct", "median"))
                 .round(1).reset_index())
    by_status.to_csv(PROC / "ready_vs_offplan.csv", index=False)

    metro = (df.groupby("metro_band", observed=True)
             .agg(transactions=("transaction_id", "count"),
                  median_price_per_sqft=("price_per_sqft_aed", "median"))
             .round(0).reset_index())
    metro["premium_vs_over_5km_pct"] = (
        (metro["median_price_per_sqft"]
         / metro.loc[metro.metro_band == ">5 km", "median_price_per_sqft"].iloc[0]
         - 1) * 100).round(1)
    metro.to_csv(PROC / "metro_proximity_premium.csv", index=False)

    monthly = (df.groupby("month")
               .agg(transactions=("transaction_id", "count"),
                    median_price_per_sqft=("price_per_sqft_aed", "median"))
               .reset_index())
    monthly["ppsf_3m_rolling"] = monthly["median_price_per_sqft"].rolling(3).mean()
    # Simple linear-trend forecast for the next 12 months, with caveats in docs.
    x = np.arange(len(monthly))
    slope, intercept = np.polyfit(x, monthly["median_price_per_sqft"], 1)
    future_months = pd.date_range(monthly["month"].max() + pd.offsets.MonthBegin(1),
                                  periods=12, freq="MS")
    forecast = pd.DataFrame({
        "month": future_months,
        "forecast_median_price_per_sqft":
            (intercept + slope * np.arange(len(monthly), len(monthly) + 12)).round(0),
    })
    monthly.to_csv(PROC / "monthly_price_trend.csv", index=False)
    forecast.to_csv(PROC / "forecast_2027.csv", index=False)

    # ---- Charts ----
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(monthly["month"], monthly["median_price_per_sqft"],
            color="#94A3B8", lw=1.2, label="Monthly median")
    ax.plot(monthly["month"], monthly["ppsf_3m_rolling"],
            color=TEAL, lw=2.6, label="3-month rolling median")
    ax.plot(forecast["month"], forecast["forecast_median_price_per_sqft"],
            color=CORAL, lw=2.2, ls="--", label="2027 trend forecast")
    ax.set_title("UAE median price per sqft (AED), 2023–2026 + 2027 forecast",
                 fontsize=12, weight="bold", loc="left")
    ax.set_ylabel("AED / sqft"); ax.grid(axis="y", alpha=.25); ax.legend(frameon=False)
    save_chart(fig, "01_price_trend_forecast.svg")

    top = area.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.barh(top["area"], top["investment_score"], color=TEAL)
    for y, v in enumerate(top["investment_score"]):
        ax.text(v + 1, y, f"{v:.0f}", va="center", fontsize=9)
    ax.set_xlim(0, 108)
    ax.set_title("Top 10 areas by investment score (yield + growth + liquidity)",
                 fontsize=12, weight="bold", loc="left")
    ax.set_xlabel("Score / 100"); ax.grid(axis="x", alpha=.25)
    save_chart(fig, "02_area_investment_score.svg")

    fig, ax = plt.subplots(figsize=(9, 4.4))
    colours = [TEAL if e == "Dubai" else SAND if e == "Abu Dhabi" else CORAL
               for e in area["emirate"]]
    ax.scatter(area["median_price_per_sqft"], area["median_yield_pct"],
               s=area["transactions"] / 2.2, c=colours, alpha=.78, edgecolors="white")
    for _, r in area.iterrows():
        ax.annotate(r["area"], (r["median_price_per_sqft"], r["median_yield_pct"]),
                    fontsize=7.5, xytext=(4, 4), textcoords="offset points")
    ax.set_title("Price vs rental yield by area (bubble = transaction volume)",
                 fontsize=12, weight="bold", loc="left")
    ax.set_xlabel("Median price (AED / sqft)"); ax.set_ylabel("Median gross yield (%)")
    ax.grid(alpha=.25)
    save_chart(fig, "03_price_vs_yield.svg")

    fig, ax = plt.subplots(figsize=(8.5, 4.0))
    ax.bar(metro["metro_band"].astype(str), metro["median_price_per_sqft"],
           color=[TEAL, "#14919B", SAND, "#94A3B8", "#CBD5E1"])
    ax.set_title("Median price per sqft by distance to metro station",
                 fontsize=12, weight="bold", loc="left")
    ax.set_ylabel("AED / sqft"); ax.grid(axis="y", alpha=.25)
    save_chart(fig, "04_metro_premium.svg")

    # ---- Headline metrics + executive summary ----
    ready = by_status.set_index("status").loc["Ready", "median_price_per_sqft"]
    offplan = by_status.set_index("status").loc["Off-plan", "median_price_per_sqft"]
    metrics = {
        **report,
        "period": f"{df.transaction_date.min():%b %Y} – {df.transaction_date.max():%b %Y}",
        "total_transaction_value_aed_bn": round(df.price_aed.sum() / 1e9, 2),
        "median_price_aed": int(df.price_aed.median()),
        "median_price_per_sqft_aed": int(df.price_per_sqft_aed.median()),
        "median_gross_yield_pct": round(float(df.gross_rental_yield_pct.median()), 2),
        "investor_share_pct": round(float((df.buyer_type == "Investor").mean() * 100), 1),
        "offplan_share_pct": round(float((df.status == "Off-plan").mean() * 100), 1),
        "offplan_discount_vs_ready_pct": round(float((offplan / ready - 1) * 100), 1),
        "metro_500m_premium_vs_over_5km_pct": float(
            metro.loc[metro.metro_band == "≤500 m",
                      "premium_vs_over_5km_pct"].iloc[0]),
        "top_investment_area": area.iloc[0]["area"],
        "highest_yield_area": area.loc[area.median_yield_pct.idxmax(), "area"],
        "highest_yield_pct": float(area.median_yield_pct.max()),
        "forecast_dec_2027_median_ppsf_aed": int(
            forecast.forecast_median_price_per_sqft.iloc[-1]),
    }
    (ROOT / "reports/key_metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False) + "\n")

    y = yearly.set_index("year")
    growth_total = (y.loc[y.index.max(), "median_price_per_sqft"]
                    / y.loc[y.index.min(), "median_price_per_sqft"] - 1) * 100
    top3 = ", ".join(area.head(3)["area"])
    summary = f"""# Executive Summary — UAE Property Market Analytics

**Period:** {metrics['period']} · **Transactions analysed:** {metrics['clean_rows']:,}
(cleaned from {metrics['raw_rows']:,} raw rows) · **Total value:** AED {metrics['total_transaction_value_aed_bn']}bn

> Portfolio dataset: synthetic transactions modelled on the UAE market's
> structure and price levels (see README → Data & limitations). The pipeline,
> questions and methods are exactly those used on a real DLD/portal export.

## Headline findings

1. **Prices rose {growth_total:.1f}%** — median price per sqft moved from
   AED {y.loc[y.index.min(), 'median_price_per_sqft']:,.0f} in {y.index.min()} to
   AED {y.loc[y.index.max(), 'median_price_per_sqft']:,.0f} in {y.index.max()}.
   The linear-trend forecast puts Dec 2027 at about
   AED {metrics['forecast_dec_2027_median_ppsf_aed']:,}/sqft if the trend holds.
2. **Best risk-adjusted areas:** {top3} top the investment score
   (40% rental yield + 35% price growth + 25% transaction liquidity).
3. **Highest income:** {metrics['highest_yield_area']} offers the highest median
   gross yield at {metrics['highest_yield_pct']:.1f}%, versus a market median of
   {metrics['median_gross_yield_pct']:.1f}%. Prime areas (Palm Jumeirah, Downtown)
   trade yield for capital value — see the price-vs-yield chart.
4. **Off-plan is {abs(metrics['offplan_discount_vs_ready_pct']):.1f}% cheaper per sqft**
   than ready property at the median, and makes up
   {metrics['offplan_share_pct']:.0f}% of transactions — the entry route for
   first-time investors, with handover risk attached.
5. **Metro proximity is associated with higher prices:** homes within 500 m of
   a station sell at a {metrics['metro_500m_premium_vs_over_5km_pct']:.1f}% higher
   median price per sqft than homes over 5 km away. Part of that gap is area
   mix (prime districts sit on the metro line), so it is an association to
   investigate area-by-area, not proof the station alone adds that much.
6. **Investors are {metrics['investor_share_pct']:.0f}% of buyers**, concentrated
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
| Raw rows | {report['raw_rows']:,} |
| Duplicate transactions removed | {report['duplicate_transactions_removed']:,} |
| Extreme price outliers removed | {report['price_outliers_removed']:,} |
| Missing rents imputed (area + type median yield) | {report['missing_rents_imputed']:,} |
| Clean rows analysed | {report['clean_rows']:,} |
"""
    (ROOT / "reports/executive_summary.md").write_text(summary)
    return metrics


def main() -> None:
    raw = pd.read_csv(RAW)
    df, report = clean(raw)
    metrics = analyse(df, report)
    print(json.dumps(metrics, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
