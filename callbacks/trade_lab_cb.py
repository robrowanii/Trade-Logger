# callbacks/trade_lab_cb.py
import dash
from dash import Input, Output, State
import sqlite3
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from core.database import get_all_trades

def register_trade_lab_callbacks(app):
    
    # --- THE TRADE LAB ANALYTICS ENGINE ---
    @app.callback(
        Output("lab-heatmap", "figure"),
        Output("lab-strat", "figure"),
        Output("lab-psych", "figure"),
        Output("lab-duration", "figure"),
        Input("url", "pathname"),
        Input("lab-apply-btn", "n_clicks"),
        State("lab-asset-filter", "value"),
        State("lab-time-filter", "value"),
        State("lab-strat-filter", "value")
    )
    def update_lab_charts(pathname, n_clicks, asset_filter, time_filter, strat_filter):
        if pathname != "/lab":
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update

        try:
            trades = get_all_trades()
            df = pd.DataFrame(trades) if trades else pd.DataFrame(columns=["date", "pnl", "setup", "pre_emotion"])
            if not df.empty:
                df["date"] = pd.to_datetime(df["date"], errors="coerce")
                df["pnl"] = pd.to_numeric(df["pnl"], errors="coerce").fillna(0)
        except Exception as e:
            print(f"Error fetching or processing trades: {e}")
            df = pd.DataFrame(columns=["date", "pnl", "setup", "pre_emotion"])

        # PnL distribution by pre-trade emotion (box plot).
        if not df.empty and "pre_emotion" in df.columns:
            emotion_df = df[df["pre_emotion"].astype(str).str.strip() != ""]
            fig_emotion = px.box(emotion_df, x="pre_emotion", y="pnl", color="pre_emotion", template="plotly_dark")
            fig_emotion.update_layout(showlegend=False, margin=dict(l=0, r=0, t=30, b=0))
        else:
            fig_emotion = go.Figure().update_layout(template="plotly_dark")

        # Strategy edge comparison (bar chart).
        if not df.empty and "setup" in df.columns:
            strat_df = df.groupby("setup")["pnl"].sum().reset_index()
            strat_df = strat_df[strat_df["setup"].astype(str).str.strip() != ""]
            fig_strategy = px.bar(strat_df, x="setup", y="pnl", color="pnl", color_continuous_scale="RdYlGn", template="plotly_dark")
            fig_strategy.update_layout(margin=dict(l=0, r=0, t=30, b=0))
        else:
            fig_strategy = go.Figure().update_layout(template="plotly_dark")

        # Time and day profitability heatmap.
        if not df.empty:
            df["day_of_week"] = df["date"].dt.day_name()
            df["hour"] = df["date"].dt.hour
            heatmap_df = df.groupby(["day_of_week", "hour"])["pnl"].sum().reset_index()
            
            fig_time = px.density_heatmap(heatmap_df, x="day_of_week", y="hour", z="pnl", histfunc="sum", color_continuous_scale="RdYlGn", template="plotly_dark")
            
            fig_time.update_layout(
                margin=dict(l=0, r=0, t=30, b=0),
                xaxis=dict(categoryorder="array", categoryarray=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]),
                yaxis=dict(range=[23.5, -0.5], dtick=2)
            )
        else:
            fig_time = go.Figure().update_layout(template="plotly_dark")
            
        # Gross profit vs. loss (waterfall chart).
        if not df.empty:
            gross_profit = df[df["pnl"] > 0]["pnl"].sum()
            gross_loss = df[df["pnl"] < 0]["pnl"].sum()
            fig_waterfall = go.Figure(go.Waterfall(
                name="20", orientation="v",
                measure=["relative", "relative", "total"],
                x=["Gross Profit", "Gross Loss", "Net PnL"],
                y=[gross_profit, gross_loss, gross_profit + gross_loss],
                connector={"line":{"color":"rgb(63, 63, 63)"}}
            )).update_layout(template="plotly_dark", margin=dict(l=0, r=0, t=30, b=0))
        else:
            fig_waterfall = go.Figure().update_layout(template="plotly_dark")

        return fig_time, fig_strategy, fig_emotion, fig_waterfall