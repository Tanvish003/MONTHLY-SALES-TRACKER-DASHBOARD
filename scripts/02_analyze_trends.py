"""
02_analyze_trends.py
----------------------
Generates the trend analysis and product velocity KPIs for the Monthly
Sales Tracker, using the master dataset maintained by the refresh pipeline.

Run:
    python scripts/02_analyze_trends.py
Input:
    data/master_sales_data.csv
Output:
    data/monthly_kpi_trend.csv
    data/product_velocity.csv
    data/seasonal_summary.csv
"""

import pandas as pd
import os

MASTER_PATH = "data/master_sales_data.csv"


def load_master() -> pd.DataFrame:
    df = pd.read_csv(MASTER_PATH, parse_dates=["OrderDate"])
    return df


def monthly_kpi_trend(df: pd.DataFrame) -> pd.DataFrame:
    trend = (
        df.groupby("YearMonth")
        .agg(
            TotalRevenue=("Revenue", "sum"),
            Orders=("OrderID", "nunique"),
            UnitsSold=("Quantity", "sum"),
            AvgOrderValue=("Revenue", "mean"),
        )
        .reset_index()
        .sort_values("YearMonth")
    )
    trend["AvgOrderValue"] = trend["AvgOrderValue"].round(2)
    trend["RevenueMoMPct"] = trend["TotalRevenue"].pct_change().mul(100).round(2)
    trend["UnitsMoMPct"] = trend["UnitsSold"].pct_change().mul(100).round(2)

    # 3-month rolling average -- smooths seasonality for trend-line clarity
    trend["Revenue3MoAvg"] = trend["TotalRevenue"].rolling(3, min_periods=1).mean().round(2)
    return trend


def product_velocity(df: pd.DataFrame) -> pd.DataFrame:
    """Units sold per month per product -- shows which products are
    accelerating or decelerating over time."""
    velocity = (
        df.groupby(["YearMonth", "ProductName", "ProductCategory"])
        .agg(UnitsSold=("Quantity", "sum"), Revenue=("Revenue", "sum"))
        .reset_index()
    )
    return velocity


def seasonal_summary(df: pd.DataFrame) -> pd.DataFrame:
    seasonal = (
        df.groupby("MonthName")
        .agg(AvgRevenue=("Revenue", "mean"), TotalRevenue=("Revenue", "sum"), Orders=("OrderID", "nunique"))
        .reset_index()
    )
    month_order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    seasonal["MonthName"] = pd.Categorical(seasonal["MonthName"], categories=month_order, ordered=True)
    seasonal = seasonal.sort_values("MonthName")
    seasonal["AvgRevenue"] = seasonal["AvgRevenue"].round(2)
    return seasonal


def main():
    df = load_master()

    trend = monthly_kpi_trend(df)
    velocity = product_velocity(df)
    seasonal = seasonal_summary(df)

    os.makedirs("data", exist_ok=True)
    trend.to_csv("data/monthly_kpi_trend.csv", index=False)
    velocity.to_csv("data/product_velocity.csv", index=False)
    seasonal.to_csv("data/seasonal_summary.csv", index=False)

    print("=" * 60)
    print("MONTHLY SALES TRACKER -- TREND REPORT")
    print("=" * 60)
    print(f"\nData spans: {trend['YearMonth'].min()} to {trend['YearMonth'].max()} ({len(trend)} months)")
    print(f"Total Revenue (all-time): ${df['Revenue'].sum():,.2f}")
    print(f"\nLatest month ({trend.iloc[-1]['YearMonth']}):")
    latest = trend.iloc[-1]
    print(f"  Revenue: ${latest['TotalRevenue']:,.2f}  (MoM: {latest['RevenueMoMPct']:+.1f}%)")
    print(f"  Orders: {latest['Orders']:,}")
    print(f"  Units Sold: {latest['UnitsSold']:,.0f}  (MoM: {latest['UnitsMoMPct']:+.1f}%)")

    print("\nSeasonal pattern (avg revenue per order by month):")
    print(seasonal[["MonthName", "AvgRevenue"]].to_string(index=False))

    print("\nFiles written: monthly_kpi_trend.csv, product_velocity.csv, seasonal_summary.csv")


if __name__ == "__main__":
    main()
