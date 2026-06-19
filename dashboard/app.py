"""
app.py
------
Interactive Monthly Sales Tracker Dashboard built with Plotly Dash.
Focused on the resume claims: revenue growth, seasonal trends, and
product velocity KPIs, in a management-ready report.

Run:
    python dashboard/app.py
Then open:
    http://127.0.0.1:8060
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import dash
from dash import Dash, dcc, html, Input, Output, dash_table
import dash_bootstrap_components as dbc
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_PATH = os.path.join(BASE_DIR, "data", "master_sales_data.csv")
TREND_PATH = os.path.join(BASE_DIR, "data", "monthly_kpi_trend.csv")
VELOCITY_PATH = os.path.join(BASE_DIR, "data", "product_velocity.csv")
SEASONAL_PATH = os.path.join(BASE_DIR, "data", "seasonal_summary.csv")
REFRESH_LOG_PATH = os.path.join(BASE_DIR, "data", "refresh_log.csv")

df = pd.read_csv(MASTER_PATH, parse_dates=["OrderDate"])
trend = pd.read_csv(TREND_PATH)
velocity = pd.read_csv(VELOCITY_PATH)
seasonal = pd.read_csv(SEASONAL_PATH)
refresh_log = pd.read_csv(REFRESH_LOG_PATH) if os.path.exists(REFRESH_LOG_PATH) else pd.DataFrame()

PRODUCTS = sorted(velocity["ProductName"].unique())

app = Dash(__name__, external_stylesheets=[dbc.themes.FLATLY])
app.title = "Monthly Sales Tracker Dashboard"
server = app.server


def kpi_card(title, value, sub, color):
    return dbc.Card(
        dbc.CardBody(
            [
                html.H6(title, className="card-subtitle text-muted"),
                html.H3(value, className="card-title", style={"color": color}),
                html.Small(sub, className="text-muted"),
            ]
        ),
        style={"textAlign": "center", "padding": "16px"},
        className="shadow-sm",
    )


latest = trend.iloc[-1]
prev_label = f"{latest['RevenueMoMPct']:+.1f}% MoM" if pd.notna(latest["RevenueMoMPct"]) else "—"
units_label = f"{latest['UnitsMoMPct']:+.1f}% MoM" if pd.notna(latest["UnitsMoMPct"]) else "—"

kpi_row = dbc.Row(
    [
        dbc.Col(kpi_card("Latest Month Revenue", f"${latest['TotalRevenue']:,.0f}", prev_label, "#2C3E50"), width=3),
        dbc.Col(kpi_card("Latest Month Orders", f"{int(latest['Orders']):,}", latest["YearMonth"], "#18BC9C"), width=3),
        dbc.Col(kpi_card("Units Sold", f"{int(latest['UnitsSold']):,}", units_label, "#3498DB"), width=3),
        dbc.Col(kpi_card("Months Tracked", f"{len(trend)}", "Since 2023-01", "#E74C3C"), width=3),
    ],
    className="mb-4 g-3",
)

app.layout = dbc.Container(
    [
        html.Br(),
        html.H2("Monthly Sales Tracker Dashboard", className="mb-1"),
        html.P("Revenue growth, seasonal trends & product velocity — refreshed monthly",
               className="text-muted"),
        html.Hr(),

        kpi_row,

        dbc.Row(
            [
                dbc.Col(dcc.Graph(
                    id="revenue-growth-chart",
                    figure=px.line(
                        trend, x="YearMonth", y=["TotalRevenue", "Revenue3MoAvg"], markers=True,
                        title="Revenue Growth (with 3-Month Rolling Average)",
                        labels={"value": "Revenue ($)", "YearMonth": "Month", "variable": ""},
                    ).update_layout(template="plotly_white", height=420, legend=dict(orientation="h", y=-0.2)),
                ), width=8),
                dbc.Col(dcc.Graph(
                    id="seasonal-chart",
                    figure=px.bar(
                        seasonal, x="MonthName", y="AvgRevenue",
                        title="Seasonal Pattern (Avg Order Value by Month)",
                        labels={"AvgRevenue": "Avg Order Value ($)", "MonthName": ""},
                    ).update_layout(template="plotly_white", height=420),
                ), width=4),
            ],
            className="mb-4",
        ),

        html.H5("Product Velocity Tracker", className="mt-2"),
        html.P("Select products to compare units-sold trends month over month.", className="text-muted small"),
        dcc.Dropdown(
            id="product-filter",
            options=[{"label": p, "value": p} for p in PRODUCTS],
            value=PRODUCTS[:4],
            multi=True,
            className="mb-3",
        ),
        dcc.Graph(id="velocity-chart"),

        html.Hr(),
        html.H5("Refresh Audit Trail", className="mt-2"),
        html.P("Every time this pipeline runs, it logs what changed — proof of repeatable, "
               "idempotent monthly ingestion.", className="text-muted small"),
        dash_table.DataTable(
            id="refresh-log-table",
            columns=[{"name": c, "id": c} for c in refresh_log.columns] if not refresh_log.empty else [],
            data=refresh_log.to_dict("records") if not refresh_log.empty else [],
            style_cell={"textAlign": "left", "padding": "8px"},
            style_header={"fontWeight": "bold", "backgroundColor": "#2C3E50", "color": "white"},
        ) if not refresh_log.empty else html.P("No refresh log found yet."),

        html.Footer(
            "Monthly Sales Tracker Dashboard — Built with Python, Pandas & Plotly Dash",
            className="text-muted text-center my-3",
        ),
    ],
    fluid=True,
)


@app.callback(Output("velocity-chart", "figure"), Input("product-filter", "value"))
def update_velocity(selected_products):
    if not selected_products:
        selected_products = PRODUCTS[:4]
    dff = velocity[velocity["ProductName"].isin(selected_products)]
    fig = px.line(
        dff, x="YearMonth", y="UnitsSold", color="ProductName", markers=True,
        title="Product Velocity — Units Sold per Month",
        labels={"UnitsSold": "Units Sold", "YearMonth": "Month", "ProductName": "Product"},
    )
    fig.update_layout(template="plotly_white", height=450, legend=dict(orientation="h", y=-0.3))
    return fig


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=8060)
