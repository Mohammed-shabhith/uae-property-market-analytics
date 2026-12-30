"""Load the clean CSV into SQLite and run every query in sql/analysis_queries.sql."""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    df = pd.read_csv(ROOT / "data/processed/uae_property_transactions_clean.csv")
    con = sqlite3.connect(":memory:")
    df.to_sql("transactions", con, index=False)

    sql = (ROOT / "sql/analysis_queries.sql").read_text()
    queries = [q.strip() for q in sql.split(";") if "SELECT" in q.upper()]
    for i, query in enumerate(queries, 1):
        title = next((ln[3:].strip() for ln in query.splitlines()
                      if ln.strip().startswith("-- Q")), f"Query {i}")
        result = pd.read_sql(query, con)
        print(f"\n=== {title} ===")
        print(result.head(12).to_string(index=False))
    print(f"\nAll {len(queries)} SQL queries ran successfully.")


if __name__ == "__main__":
    main()
