"""
ingest_new_month.py
---------------------
Simulates a NEW month's raw sales data dropping into data/raw/, exactly as
would happen in production when a POS/ERP system exports the latest month's
transactions. Run this, then run 01_refresh_pipeline.py to ingest it.

This demonstrates the "ongoing monthly reporting cycle" from the resume --
in production this generation step would be replaced by an actual file
drop / database export; the refresh pipeline doesn't care where the file
came from, only that it appears in data/raw/.

Run:
    python scripts/ingest_new_month.py
"""

import pandas as pd
import numpy as np
from faker import Faker
import random
from datetime import datetime
import glob
import os
import calendar
import re

RAW_DIR = "data/raw"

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
fake = Faker()
SALES_REPS = [fake.name() for _ in range(14)]


def get_next_period() -> pd.Period:
    files = glob.glob(os.path.join(RAW_DIR, "sales_*.csv"))
    files = [f for f in files if "_manifest" not in f]
    periods = []
    for f in files:
        m = re.search(r"sales_(\d{4})_(\d{2})\.csv", f)
        if m:
            periods.append(pd.Period(f"{m.group(1)}-{m.group(2)}", freq="M"))
    if not periods:
        return pd.Period("2023-01", freq="M")
    return max(periods) + 1


def seasonal_factor(month: int) -> float:
    if month in (11, 12):
        return np.random.uniform(1.4, 1.9)
    if month in (1, 2):
        return np.random.uniform(0.75, 0.95)
    if month in (6, 7, 8):
        return np.random.uniform(0.85, 1.05)
    return np.random.uniform(0.95, 1.25)


def generate_month(period: pd.Period, order_id_start: int) -> pd.DataFrame:
    year, month = period.year, period.month
    days_in_month = calendar.monthrange(year, month)[1]
    rows = []
    order_id = order_id_start

    for product, (category, min_p, max_p) in PRODUCTS.items():
        base_units = np.random.uniform(40, 220) * seasonal_factor(month)
        n_orders = max(1, int(np.random.poisson(base_units / 3)))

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

    return pd.DataFrame(rows)


def main():
    next_period = get_next_period()
    order_id_start = 900000 + np.random.randint(0, 50000)

    df = generate_month(next_period, order_id_start)
    fname = os.path.join(RAW_DIR, f"sales_{next_period.strftime('%Y_%m')}.csv")
    df.to_csv(fname, index=False)

    print(f"New monthly file arrived: {fname} ({len(df):,} rows)")
    print("Run scripts/01_refresh_pipeline.py to ingest it into the tracker.")


if __name__ == "__main__":
    main()
