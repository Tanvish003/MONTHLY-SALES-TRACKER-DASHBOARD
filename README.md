# Monthly Sales Tracker Dashboard

An end-to-end analytics pipeline built around **repeatable monthly data
refresh logic** — the core idea is that the pipeline can be re-run every
month as new raw sales data lands, automatically detecting, cleaning, and
merging only the new data, with a full audit trail of every run.

## What this project demonstrates

- **Repeatable ingestion pipeline**: idempotent monthly refresh — re-running
  with no new data is a safe no-op; running with a new file ingests only
  what's new and logs the run.
- **End-to-end flow**: raw monthly file drop → Python cleaning → master
  dataset merge → trend analysis → BI dashboard, simulating a real
  production reporting cycle.
- **Trend & velocity KPIs**: revenue growth (with 3-month rolling average),
  seasonal patterns, and per-product "velocity" (units sold per month).

## Project structure

```
monthly-sales-tracker-dashboard/
├── data/
│   ├── raw/                          # one CSV per month (simulated POS export)
│   │   ├── sales_2023_01.csv ... sales_2024_07.csv
│   │   └── _manifest.csv
│   ├── master_sales_data.csv         # cumulative cleaned dataset
│   ├── _processed_log.csv            # tracks which raw files are ingested
│   ├── refresh_log.csv               # audit trail of every pipeline run
│   ├── monthly_kpi_trend.csv
│   ├── product_velocity.csv
│   └── seasonal_summary.csv
├── scripts/
│   ├── generate_historical_data.py   # creates 18 months of initial raw data
│   ├── ingest_new_month.py           # simulates a NEW month's file arriving
│   ├── 01_refresh_pipeline.py        # repeatable ingest/clean/merge pipeline
│   └── 02_analyze_trends.py          # KPI & trend engineering
├── dashboard/
│   └── app.py                        # Plotly Dash interactive dashboard
├── powerbi/
│   ├── sales_data_for_powerbi.csv
│   └── POWER_BI_GUIDE.md
├── requirements.txt
└── README.md
```

## How to run (end-to-end)

```bash
# 1. Set up environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Generate 18 months of historical raw data (the pipeline's starting backlog)
python scripts/generate_historical_data.py

# 3. Run the refresh pipeline (ingests all historical files, builds master dataset)
python scripts/01_refresh_pipeline.py

# 4. Engineer trend & velocity KPIs
python scripts/02_analyze_trends.py

# 5. Launch the dashboard
python dashboard/app.py
# open http://127.0.0.1:8060

# --- Simulating an ongoing monthly cycle ---
# 6. Simulate next month's data arriving, then refresh again:
python scripts/ingest_new_month.py
python scripts/01_refresh_pipeline.py
python scripts/02_analyze_trends.py
# Refresh the browser tab — the dashboard now reflects the new month.
```

## Proof of repeatable refresh logic

Each pipeline run appends to `data/refresh_log.csv`:

| run_timestamp | new_files | new_rows | master_rows |
|---|---|---|---|
| ...T06:37:43 | 18 | 10,137 | 10,137 |
| ...T06:37:46 | 0  | 0      | 10,137 |  ← re-run is a safe no-op
| ...T06:38:05 | 1  | 417    | 10,554 |  ← new month ingested correctly

## Tech stack

Python · Pandas · NumPy · Plotly · Dash · Power BI
