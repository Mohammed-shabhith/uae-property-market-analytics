"""
Generate a realistic, clearly-labelled synthetic UAE property-transaction dataset.

Why synthetic?
    Official transaction-level Dubai Land Department data is not freely
    redistributable as a single CSV. This generator models the structure,
    price levels, area mix and relationships an analyst would work with, so
    the full pipeline (cleaning -> SQL -> Python -> BI) can be reproduced.
    Replace data/raw/uae_property_transactions_raw.csv with a real export
    using the same schema and every downstream step still runs.

The raw file intentionally contains the problems real exports contain:
duplicate rows, missing rents, inconsistent area spellings and a small
number of extreme price outliers. src/clean_and_analyse.py handles them.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "uae_property_transactions_raw.csv"
RNG = np.random.default_rng(42)
N = 6_000

# area: (emirate, base AED/sqft in Jan-2023, annual growth, base gross yield %,
#        share of transactions, metro access 0-1)
AREAS = {
    "Palm Jumeirah":      ("Dubai",     2850, 0.085, 4.6, 0.04, 0.25),
    "Downtown Dubai":     ("Dubai",     2300, 0.080, 5.2, 0.08, 0.90),
    "Dubai Marina":       ("Dubai",     1750, 0.075, 5.9, 0.12, 0.95),
    "Business Bay":       ("Dubai",     1550, 0.090, 6.1, 0.11, 0.80),
    "Jumeirah Village Circle": ("Dubai", 1050, 0.095, 7.0, 0.14, 0.35),
    "Dubai Hills Estate": ("Dubai",     1650, 0.085, 5.6, 0.07, 0.30),
    "Arabian Ranches":    ("Dubai",     1350, 0.065, 5.4, 0.05, 0.10),
    "Deira":              ("Dubai",      850, 0.035, 7.4, 0.07, 0.85),
    "Al Barsha":          ("Dubai",     1100, 0.055, 6.6, 0.06, 0.70),
    "International City": ("Dubai",      620, 0.040, 8.2, 0.06, 0.20),
    "Yas Island":         ("Abu Dhabi", 1250, 0.070, 6.3, 0.06, 0.15),
    "Al Reem Island":     ("Abu Dhabi", 1050, 0.060, 6.8, 0.05, 0.40),
    "Al Majaz":           ("Sharjah",    650, 0.045, 7.6, 0.05, 0.30),
    "Muwaileh":           ("Sharjah",    580, 0.055, 7.9, 0.04, 0.15),
}


def main() -> None:
    names = list(AREAS)
    weights = np.array([AREAS[a][4] for a in names], dtype=float)
    weights /= weights.sum()
    area = RNG.choice(names, size=N, p=weights)

    start = pd.Timestamp("2023-01-01")
    days = RNG.integers(0, (pd.Timestamp("2026-12-20") - start).days, size=N)
    dates = start + pd.to_timedelta(days, unit="D")
    years_elapsed = days / 365.25

    property_type = RNG.choice(
        ["Apartment", "Villa", "Townhouse", "Penthouse"],
        size=N, p=[0.72, 0.13, 0.11, 0.04],
    )
    bedrooms = np.where(
        property_type == "Apartment",
        RNG.choice([0, 1, 2, 3, 4], size=N, p=[0.12, 0.34, 0.34, 0.16, 0.04]),
        RNG.choice([2, 3, 4, 5, 6], size=N, p=[0.08, 0.34, 0.34, 0.18, 0.06]),
    )
    base_size = 420 + bedrooms * 330
    size = np.clip(RNG.normal(base_size, base_size * 0.18), 320, 6500).round(0)
    size = np.where(property_type == "Villa", size * 1.55, size)
    size = np.where(property_type == "Penthouse", size * 1.35, size)

    base_ppsf = np.array([AREAS[a][1] for a in area], dtype=float)
    growth = np.array([AREAS[a][2] for a in area], dtype=float)
    base_yield = np.array([AREAS[a][3] for a in area], dtype=float)
    metro_access = np.array([AREAS[a][5] for a in area], dtype=float)

    status = RNG.choice(["Ready", "Off-plan"], size=N, p=[0.62, 0.38])
    furnishing = RNG.choice(["Unfurnished", "Furnished", "Semi-furnished"],
                             size=N, p=[0.58, 0.27, 0.15])
    distance_metro = np.clip(
        RNG.exponential(1.2 + (1 - metro_access) * 5.0), 0.05, 15).round(2)

    type_factor = np.select(
        [property_type == "Villa", property_type == "Townhouse",
         property_type == "Penthouse"],
        [1.12, 1.02, 1.38], default=1.0)
    status_factor = np.where(status == "Off-plan", 0.94, 1.0)
    furnished_factor = np.select(
        [furnishing == "Furnished", furnishing == "Semi-furnished"],
        [1.05, 1.02], default=1.0)
    # Homes within 500 m of a station carry a measurable premium.
    metro_factor = np.where(distance_metro <= 0.5, 1.07,
                            np.where(distance_metro <= 1.0, 1.03, 1.0))
    seasonal = 1 + 0.015 * np.sin(2 * np.pi * dates.dayofyear / 365.25)
    noise = RNG.lognormal(mean=0.0, sigma=0.11, size=N)

    ppsf = (base_ppsf * (1 + growth) ** years_elapsed * type_factor
            * status_factor * furnished_factor * metro_factor
            * seasonal * noise)
    price = (ppsf * size / 1000).round(0) * 1000

    yield_pct = np.clip(RNG.normal(base_yield, 0.55), 3.0, 10.5)
    annual_rent = (price * yield_pct / 100 / 500).round(0) * 500

    df = pd.DataFrame({
        "transaction_id": [f"UAE-{i:06d}" for i in range(1, N + 1)],
        "transaction_date": dates.strftime("%Y-%m-%d"),
        "emirate": [AREAS[a][0] for a in area],
        "area": area,
        "property_type": property_type,
        "bedrooms": bedrooms,
        "bathrooms": np.clip(bedrooms + RNG.choice([0, 1], size=N), 1, 7),
        "size_sqft": size.astype(int),
        "price_aed": price.astype(int),
        "price_per_sqft_aed": (price / size).round(0).astype(int),
        "status": status,
        "furnishing": furnishing,
        "annual_rent_aed": annual_rent.astype(float),
        "distance_to_metro_km": distance_metro,
        "building_age_years": np.where(
            status == "Off-plan", 0, RNG.integers(0, 22, size=N)),
        "payment_plan": np.where(
            status == "Off-plan",
            RNG.choice(["60/40", "70/30", "80/20", "Post-handover"], size=N),
            "Full payment"),
        "buyer_type": RNG.choice(["Investor", "End-user"], size=N, p=[0.46, 0.54]),
        "sales_channel": RNG.choice(
            ["Broker", "Developer direct", "Online portal"], size=N,
            p=[0.55, 0.27, 0.18]),
    }).sort_values("transaction_date").reset_index(drop=True)
    df["transaction_id"] = [f"UAE-{i:06d}" for i in range(1, len(df) + 1)]

    # --- Intentional raw-data problems for the cleaning step to solve ---
    df.loc[RNG.choice(df.index, 140, replace=False), "annual_rent_aed"] = np.nan
    messy = RNG.choice(df.index, 90, replace=False)
    df.loc[messy, "area"] = df.loc[messy, "area"].str.upper()
    outliers = RNG.choice(df.index, 18, replace=False)
    df.loc[outliers, "price_aed"] *= RNG.choice([0.08, 9.0], size=len(outliers))
    df = pd.concat([df, df.sample(45, random_state=7)], ignore_index=True)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df):,} raw rows -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
