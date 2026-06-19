"""
generate_historical_data.py
-----------------------------
Generates the INITIAL historical raw data for the Monthly Sales Tracker.
Simulates 18 months of sales data ingested from a POS/ERP export, with
seasonal trends and product velocity differences baked in.

This represents "month 0" of the pipeline. After running this once,
use scripts/ingest_new_month.py repeatedly to simulate new monthly
data drops arriving and being refreshed into the tracker.

Run:
    python scripts/generate_historical_data.py
Output:
    data/raw/sales_2023_01.csv ... data/raw/sales_2024_06.csv  (one file per month)
"""

import numpy as np
import pandas as pd
from faker import Faker
import random
from datetime import datetime
import os
import calendar

SEED = 7
random.seed(SEED)
np.random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

REGIONS = ["North", "South", "East", "West", "Central"]
PRODUCTS = {
    "Wireless Mouse": ("Electronics", 18, 35),
    "Mechanical Keyboard": ("Electronics", 45, 90),
    "27in Monitor": ("Electronics", 140, 260),
    "Bluetooth Speaker": ("Electronics", 30, 75),
    "Office Chair": ("Furniture", 90, 220),
    "Standing Desk": ("Furniture", 150, 380),
    "Desk Lamp": ("Furniture", 15, 45),
    "Printer Paper (Ream)": ("Office Supplies", 3, 8),
    "Stapler": ("Office Supplies", 4, 12),
    "Notebook Pack": ("Office Supplies", 5, 15),
    "Coffee Maker": ("Home & Kitchen", 25, 80),
    "Air Fryer": ("Home & Kitchen", 40, 130),
}

# Each product has a "velocity" -- baseline units sold per month, used to
# simulate product popularity trends over time.
VELOCITY = {p: np.random.uniform(40, 220) for p in PRODUCTS}

SALES_REPS = [fake.name() for _ in range(14)]

MONTHS = pd.period_range("2023-01", "2024-06", freq="M")


def seasonal_factor(month: int) -> float:
    if month in (11, 12):
        return np.random.uniform(1.4, 1.9)   # holiday season spike
    if month in (1, 2):
        return np.random.uniform(0.75, 0.95)  # post-holiday dip
    if month in (6, 7, 8):
        return np.random.uniform(0.85, 1.05)  # summer
    return np.random.uniform(0.95, 1.25)


def trend_factor(period_index: int, total_periods: int, product: str) -> float:
    """Some products trend up over time, some trend down -- creates realistic
    'product velocity' KPI differences for the dashboard."""
    drift = np.sin(hash(product) % 7) * 0.15  # deterministic per-product drift direction
    return 1 + drift * (period_index / total_periods)


def generate_month(period: pd.Period, order_id_start: int) -> pd.DataFrame:
    year, month = period.year, period.month
    days_in_month = calendar.monthrange(year, month)[1]
    rows = []
    order_id = order_id_start
    total_periods = len(MONTHS)
    period_index = list(MONTHS).index(period)

    for product, (category, min_p, max_p) in PRODUCTS.items():
        base_units = VELOCITY[product] * seasonal_factor(month) * trend_factor(period_index, total_periods, product)
        n_orders = max(1, int(np.random.poisson(base_units / 3)))  # avg 3 units/order

        for _ in range(n_orders):
            day = random.randint(1, days_in_month)
            order_date = datetime(year, month, day)
            region = random.choice(REGIONS)
            rep = random.choice(SALES_REPS)
            unit_price = round(np.random.uniform(min_p, max_p), 2)
            quantity = int(np.random.choice([1, 2, 3, 4, 5], p=[0.4, 0.25, 0.15, 0.12, 0.08]))
            discount = np.random.choice([0, 0, 0.05, 0.1, 0.15], p=[0.55, 0.15, 0.15, 0.1, 0.05])
            revenue = round(unit_price * quantity * (1 - discount), 2)

            rows.append({
                "OrderID": order_id,
                "OrderDate": order_date.strftime("%Y-%m-%d"),
                "Region": region,
                "ProductCategory": category,
                "ProductName": product,
                "SalesRep": rep,
                "Quantity": quantity,
                "UnitPrice": unit_price,
                "DiscountPct": discount,
                "Revenue": revenue,
            })
            order_id += 1

    return pd.DataFrame(rows), order_id


def main():
    os.makedirs("data/raw", exist_ok=True)
    order_id = 500000
    manifest = []

    for period in MONTHS:
        df, order_id = generate_month(period, order_id)
        fname = f"data/raw/sales_{period.strftime('%Y_%m')}.csv"
        df.to_csv(fname, index=False)
        manifest.append({"period": str(period), "file": fname, "rows": len(df)})
        print(f"{period}: {len(df):4d} rows -> {fname}")

    pd.DataFrame(manifest).to_csv("data/raw/_manifest.csv", index=False)
    print(f"\nGenerated {len(MONTHS)} monthly files, {sum(m['rows'] for m in manifest):,} total rows")
    print("This represents the historical backlog as of the pipeline's first run.")


if __name__ == "__main__":
    main()
