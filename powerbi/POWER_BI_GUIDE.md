# Power BI Dashboard — Build Guide (Monthly Sales Tracker)

This guide rebuilds the Monthly Sales Tracker as a Power BI dashboard using
`powerbi/sales_data_for_powerbi.csv` (the master dataset maintained by the
refresh pipeline).

> Don't have Power BI Desktop? Free download (Windows):
> https://aka.ms/pbidesktopstore

---

## 1. Import the data

1. **Home → Get Data → Text/CSV** → select `powerbi/sales_data_for_powerbi.csv`.
2. Click **Transform Data**.
3. Set data types: `OrderDate` → Date, `Quantity`/`Year`/`Month` → Whole
   Number, `UnitPrice`/`DiscountPct`/`Revenue` → Decimal Number.
4. **Close & Apply**.

## 2. Build measures

```DAX
Total Revenue = SUM(sales_data_for_powerbi[Revenue])
Units Sold = SUM(sales_data_for_powerbi[Quantity])
Total Orders = DISTINCTCOUNT(sales_data_for_powerbi[OrderID])

Revenue MoM % =
VAR Curr = [Total Revenue]
VAR Prev = CALCULATE([Total Revenue], DATEADD('sales_data_for_powerbi'[OrderDate], -1, MONTH))
RETURN DIVIDE(Curr - Prev, Prev)

Revenue 3Mo Avg =
AVERAGEX(
    DATESINPERIOD('sales_data_for_powerbi'[OrderDate], LASTDATE('sales_data_for_powerbi'[OrderDate]), -3, MONTH),
    [Total Revenue]
)
```

## 3. Report pages

### Page 1 — Revenue Growth
- **Line chart**: Axis = `YearMonth`, Values = `Total Revenue` AND
  `Revenue 3Mo Avg` (two lines) — shows growth trend smoothed against
  seasonal noise.
- **Card visuals**: `Total Revenue`, `Revenue MoM %`, `Total Orders`.

### Page 2 — Seasonal Trends
- **Clustered column chart**: Axis = `MonthName` (sorted Jan→Dec via a
  sort-by-column on month number), Values = average `Revenue`.
- Highlights the Nov/Dec holiday spike and Jan/Feb dip baked into the data.

### Page 3 — Product Velocity
- **Line chart**: Axis = `YearMonth`, Values = `Units Sold`,
  Legend = `ProductName`. Add a **Top N filter** (top 5 by total units)
  so the chart stays readable.
- This is your "product velocity KPI" visual referenced on the resume.

## 4. Set up the refresh (mirrors the repeatable pipeline)

In production you'd point Power BI at a live data source and use
**Scheduled Refresh** (Power BI Service) so the report updates automatically
every time the underlying table changes — exactly what
`scripts/01_refresh_pipeline.py` does for the Python/Dash version.

1. Publish the report: **File → Publish → Publish to Power BI**.
2. In the Power BI Service, go to the dataset → **Settings → Scheduled
   Refresh** → set to **Monthly** (or your preferred cadence).
3. If your source CSV lived in OneDrive/SharePoint instead of a local file,
   Power BI can refresh automatically without manual re-upload — the
   no-code equivalent of the Python ingestion script.

## 5. Formatting polish

- **View → Themes** → choose a clean theme.
- Title: "Monthly Sales Tracker — Management Report".
- Use consistent number formatting ($ with thousands separator) across all
  card and axis values: select visual → **Format → Data labels/Values →
  Display units: None, Decimal places: 0**.

---

### Tip for your portfolio
Export each page as PDF/PNG and add to this folder, then embed in your
GitHub README so the dashboard is visible without opening Power BI.
