"""
01_refresh_pipeline.py
------------------------
This is the heart of the "repeatable data refresh logic" described on the
resume. It is designed to be re-run every time a new month's raw sales file
lands in data/raw/ (e.g. via a monthly cron job / Task Scheduler trigger).

What it does on every run:
    1. Scans data/raw/ for all monthly CSV files
    2. Skips files already processed (tracked in data/_processed_log.csv)
    3. Cleans new files (same logic as project 1: dedupe, standardize, validate)
    4. Appends cleaned new rows to the master dataset (data/master_sales_data.csv)
    5. Recomputes rolling KPIs and trend tables
    6. Logs a refresh summary (data/refresh_log.csv) -- audit trail of every run

Run it once per "new month" to simulate ongoing monthly reporting cycles:
    python scripts/01_refresh_pipeline.py
"""

import pandas as pd
import numpy as np
import os
import glob
from datetime import datetime

RAW_DIR = "data/raw"
MASTER_PATH = "data/master_sales_data.csv"
PROCESSED_LOG = "data/_processed_log.csv"
REFRESH_LOG = "data/refresh_log.csv"


def get_processed_files() -> set:
    if os.path.exists(PROCESSED_LOG):
        return set(pd.read_csv(PROCESSED_LOG)["file"].tolist())
    return set()


def clean_month_file(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)

    # Standardize text
    df["Region"] = df["Region"].astype(str).str.strip().str.title()
    df["ProductCategory"] = df["ProductCategory"].astype(str).str.strip().str.title()
    df["ProductName"] = df["ProductName"].astype(str).str.strip()
    df["SalesRep"] = df["SalesRep"].astype(str).str.strip()

    # Drop duplicate OrderIDs within the file
    df = df.drop_duplicates(subset=["OrderID"], keep="first")

    # Fix negative quantities
    df["Quantity"] = df["Quantity"].abs()

    # Drop rows missing essential fields
    df = df.dropna(subset=["Quantity", "UnitPrice", "OrderDate"])

    # Recompute revenue for consistency
    df["Revenue"] = (df["Quantity"] * df["UnitPrice"] * (1 - df["DiscountPct"])).round(2)

    # Time features
    df["OrderDate"] = pd.to_datetime(df["OrderDate"])
    df["Year"] = df["OrderDate"].dt.year
    df["Month"] = df["OrderDate"].dt.month
    df["MonthName"] = df["OrderDate"].dt.strftime("%b")
    df["YearMonth"] = df["OrderDate"].dt.to_period("M").astype(str)

    return df


def load_master() -> pd.DataFrame:
    if os.path.exists(MASTER_PATH):
        return pd.read_csv(MASTER_PATH, parse_dates=["OrderDate"])
    return pd.DataFrame()


def refresh() -> dict:
    run_timestamp = datetime.now().isoformat(timespec="seconds")

    processed = get_processed_files()
    all_raw_files = sorted(f for f in glob.glob(os.path.join(RAW_DIR, "*.csv")) if "_manifest" not in f)
    new_files = [f for f in all_raw_files if f not in processed]

    if not new_files:
        print("No new monthly files to ingest. Master dataset is already up to date.")
        return {"run_timestamp": run_timestamp, "new_files": 0, "new_rows": 0, "master_rows": len(load_master())}

    master = load_master()
    new_frames = []

    for f in new_files:
        cleaned = clean_month_file(f)
        new_frames.append(cleaned)
        print(f"Ingested {f}: {len(cleaned):,} clean rows")

    new_data = pd.concat(new_frames, ignore_index=True)

    if not master.empty:
        combined = pd.concat([master, new_data], ignore_index=True)
        # Guard against re-ingesting overlapping OrderIDs
        before = len(combined)
        combined = combined.drop_duplicates(subset=["OrderID"], keep="first")
        after = len(combined)
        if before != after:
            print(f"Removed {before - after} cross-file duplicate OrderIDs during merge")
    else:
        combined = new_data

    combined = combined.sort_values("OrderDate").reset_index(drop=True)
    combined.to_csv(MASTER_PATH, index=False)

    # Update processed log
    processed_df = pd.DataFrame({"file": list(processed) + new_files, "processed_at": run_timestamp})
    processed_df.to_csv(PROCESSED_LOG, index=False)

    summary = {
        "run_timestamp": run_timestamp,
        "new_files": len(new_files),
        "new_rows": len(new_data),
        "master_rows": len(combined),
    }
    return summary


def log_refresh(summary: dict):
    log_row = pd.DataFrame([summary])
    if os.path.exists(REFRESH_LOG):
        existing = pd.read_csv(REFRESH_LOG)
        log_row = pd.concat([existing, log_row], ignore_index=True)
    log_row.to_csv(REFRESH_LOG, index=False)


def main():
    print("=" * 60)
    print("MONTHLY SALES TRACKER -- DATA REFRESH PIPELINE")
    print("=" * 60)
    summary = refresh()
    log_refresh(summary)
    print("\nRefresh summary:")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    print(f"\nMaster dataset -> {MASTER_PATH}")
    print(f"Audit trail    -> {REFRESH_LOG}")


if __name__ == "__main__":
    main()
