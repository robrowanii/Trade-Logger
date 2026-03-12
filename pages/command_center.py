import json
import os
from datetime import datetime
import plotly.graph_objects as go
from dash import dcc, html, ALL
import dash_mantine_components as dmc
from dash_iconify import DashIconify
import pandas as pd
import plotly.express as px
from core.database import get_all_trades, get_setting
from core.market_data import get_live_price, calculate_crypto_wallet_fiat
from components.ui_builders import create_kpi_card, create_slim_trade_card

def layout_command_center():
    trades = get_all_trades()
    df = pd.DataFrame(trades) if trades else pd.DataFrame(columns=["date", "pnl"])

    def safe_float(val):
        try: return float(val) if val else 0.0
        except ValueError: return 0.0

    schwab_cash = safe_float(get_setting("schwab_cash", 0))
    kraken_cash = safe_float(get_setting("kraken_cash", 0))
    
    # Calculate margin from active open positions.
    used_margin = 0.0
    if not df.empty:
        open_trades = df[pd.isna(df["exit_price"]) | (df["exit_price"] == "") | (df["exit_price"] == 0)]
        for _, row in open_trades.iterrows():
            entry = safe_float(row.get("entry_price", 0))
            qty = safe_float(row.get("quantity", 1)) # Default quantity to 1 if not set.
            used_margin += (entry * qty)

    # Calculate free equity (total cash - used margin).
    available_equity = max(0, (schwab_cash + kraken_cash) - used_margin)
    schwab_options = used_margin 

    # --- CAPITAL ALLOCATION CHART ---
    wallet_text = get_setting("crypto_wallets", "")
    crypto_fiat_dict = calculate_crypto_wallet_fiat(wallet_text)

    asset_names = ["Schwab Cash", "Kraken Cash", "Stock Equity", "Options"]
    asset_values = [schwab_cash, kraken_cash, available_equity, schwab_options]

    for coin, fiat_val in crypto_fiat_dict.items():
        asset_names.append(f"{coin} (Wallet)")
        asset_values.append(fiat_val)

    cap_df = pd.DataFrame({"Asset": asset_names, "Value": asset_values})
    cap_df = cap_df[cap_df["Value"] > 0]

    if cap_df.empty:
        fig_capital = px.pie(names=["Awaiting Funds"], values=[1], hole=0.7, color_discrete_sequence=["#2C2E33"])
        fig_capital.update_traces(textinfo="none", hoverinfo="none")
    else:
        fig_capital = px.pie(cap_df, names="Asset", values="Value", hole=0.7)
        fig_capital.update_traces(textinfo="percent", textposition="inside")
    
    fig_capital.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", 
        margin=dict(l=10, r=10, t=10, b=10), height=250, 
        showlegend=True, legend=dict(orientation="h", yanchor="top", y=-0.1, xanchor="center", x=0.5, font=dict(size=10))
    )

    # --- MARGIN UTILIZATION GAUGE ---
    margin_pct = (used_margin / (schwab_cash + kraken_cash) * 100) if (schwab_cash + kraken_cash) > 0 else 0.0
    fig_margin = go.Figure(go.Indicator(
        mode="gauge+number",
        value=margin_pct,
        title={"text": "Margin Utilization", "font": {"size": 14, "color": "gray"}},
        number={"suffix": "%", "valueformat": ".1f", "font": {"color": "white"}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "darkgray"},
            "bar": {"color": "#ff6b6b" if margin_pct >= 80 else "#fcc419" if margin_pct >= 50 else "#20c997"},
            "bgcolor": "rgba(0,0,0,0)",
            "borderwidth": 1,
            "bordercolor": "#2C2E33",
            "steps": [
                {"range": [0, 50], "color": "rgba(32, 201, 151, 0.1)"},
                {"range": [50, 80], "color": "rgba(252, 196, 25, 0.1)"},
                {"range": [80, 100], "color": "rgba(255, 107, 107, 0.1)"}
            ],
        }
    ))
    fig_margin.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=20, r=20, t=30, b=20), height=250)

    # --- INITIALIZE METRICS AND PLACEHOLDERS ---
    total_trades, win_rate, net_pnl, profit_factor, current_dd = 0, 0.0, 0.0, 0.0, 0.0
    pnl_color = "gray"
    
    fig_equity = go.Figure().update_layout(template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=0, r=0, t=40, b=0), height=250)
    fig_psych_live = go.Figure().update_layout(template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=0, r=0, t=30, b=0), title="Session Volatility (Recent Trade P&L)", height=250)
    fig_radar_live = go.Figure().update_layout(template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=25, r=25, t=10, b=10), height=110, polar=dict(radialaxis=dict(visible=False, range=[0, 100]), angularaxis=dict(tickfont=dict(size=9, color="gray"))))
    
    open_positions_ui = dmc.Text("No active positions.", c="dimmed", ta="center", mt="md")
    recent_closed_cards = [dmc.Text("No closed trades yet.", c="dimmed", ta="center", mt="md")]

    # --- DATA PROCESSING ---
    if not df.empty:
        if "pnl" not in df.columns: df["pnl"] = 0.0
        df["pnl"] = pd.to_numeric(df["pnl"], errors="coerce").fillna(0)
        
        pnl_color = "teal" if df["pnl"].sum() >= 0 else "red"
        
        # Process open positions.
        open_df = df[pd.isna(df["exit_price"]) | (df["exit_price"] == "") | (df["exit_price"] == 0)]
        if not open_df.empty:
            open_positions_ui = []
            for _, row in open_df.iterrows():
                trade_id = int(row.get("id", 0) if pd.notna(row.get("id")) else 0)
                ticker = str(row.get("ticker", "")).upper()
                entry = safe_float(row.get("entry_price", 0))
                side = str(row.get("direction", "LONG")).upper()
                asset = str(row.get("asset_class", "Stock"))
                
                # Fetch live prices.
                live_price = 0.0
                try:
                    if asset.upper() == "OPTIONS" or side == "MULTI-LEG":
                        live_price = 0.0
                    else:
                        fetch_ticker = ticker
                        if asset.upper() == "CRYPTO":
                            fetch_ticker = fetch_ticker.replace("/", "-")
                            if fetch_ticker.endswith("USD") and not fetch_ticker.endswith("-USD"):
                                fetch_ticker = fetch_ticker[:-3] + "-USD"
                            elif not fetch_ticker.endswith("USD"):
                                fetch_ticker = f"{fetch_ticker}-USD"
                                
                        live_price = get_live_price(fetch_ticker, asset_class=asset) if fetch_ticker else 0.0
                except:
                    live_price = 0.0
                
                # Calculate PnL and status badges.
                if entry > 0 and live_price > 0:
                    pct_diff = ((live_price - entry) / entry) * 100
                    if "SHORT" in side: 
                        pct_diff = -pct_diff
                    p_color = "teal" if pct_diff >= 0 else "red"
                    live_str = f"Live: ${live_price:,.2f} ({pct_diff:+.2f}%)"
                else:
                    p_color = "gray"
                    live_str = "Live: N/A"

                # Render UI card.
                open_positions_ui.append(
                    dmc.Card(withBorder=True, shadow="sm", mb="sm", p="xs", children=[
                        dmc.Group(justify="space-between", children=[
                            dmc.Text(f"{ticker} | {side} | Entry: ${entry:,.2f}", size="sm", fw=700),
                            dmc.Group([
                                dmc.Badge(live_str, color=p_color, variant="light"),
                                dmc.ActionIcon(
                                    DashIconify(icon="tabler:x"), 
                                    color="red", variant="subtle", 
                                    id={"type": "btn-open-close", "index": trade_id}
                                )
                            ])
                        ])
                    ])
                )
        
        # Process closed trades.
        closed_df = df[pd.notna(df["exit_price"]) & (df["exit_price"] != "") & (df["exit_price"] != 0)].copy()
        
        if not closed_df.empty:
            total_trades = len(closed_df)
            winning_trades = len(closed_df[closed_df["pnl"] > 0])
            win_rate = (winning_trades / total_trades) * 100 if total_trades > 0 else 0.0
            net_pnl = closed_df["pnl"].sum()
            
            gross_profit = closed_df[closed_df["pnl"] > 0]["pnl"].sum()
            gross_loss = abs(closed_df[closed_df["pnl"] < 0]["pnl"].sum())
            profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else 0.0
                    
            # --- DYNAMIC EQUITY & DRAWDOWN CHART ---
            if not closed_df.empty and 'pnl' in closed_df.columns:
                # 1. Calculate the running totals
                chart_df = closed_df.copy()
                chart_df["date"] = pd.to_datetime(chart_df["date"], errors="coerce")
                chart_df = chart_df.sort_values("date").dropna(subset=["date"])
                chart_df['cum_pnl'] = chart_df['pnl'].cumsum()
                
                # 2. Calculate the High-Water Mark (Peak Equity)
                chart_df['peak'] = chart_df['cum_pnl'].cummax()

                # Calculate drawdown for KPI
                drawdown = chart_df["cum_pnl"] - chart_df['peak']
                current_dd = drawdown.iloc[-1] if not drawdown.empty else 0.0

                fig_equity = go.Figure()

                # 3. Add the Peak Equity trace FIRST (This acts as our ceiling)
                fig_equity.add_trace(go.Scatter(
                    x=chart_df['date'],
                    y=chart_df['peak'],
                    mode='lines',
                    line=dict(color='rgba(255, 255, 255, 0.3)', dash='dot'), # Subtle gray dotted line
                    name='High Water Mark',
                    hoverinfo='skip'
                ))

                # 4. Add the Actual Equity trace SECOND, and fill the gap to the ceiling!
                fig_equity.add_trace(go.Scatter(
                    x=chart_df['date'],
                    y=chart_df['cum_pnl'],
                    mode='lines',
                    line=dict(color='#00ffcc', width=2), 
                    fill='tonexty', 
                    fillcolor='rgba(255, 0, 0, 0.25)', 
                    name='Net Profit'
                ))

                fig_equity.update_layout(
                    template="plotly_dark",
                    height=280,  
                    margin=dict(l=0, r=0, t=30, b=0),
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    showlegend=False
                )
            else:
                fig_equity = go.Figure().update_layout(template="plotly_dark")

            # Generate psychological impact bar chart.
            fig_psych_live = px.bar(closed_df, x=closed_df.index, y="pnl")
            fig_psych_live.update_traces(marker_color=["green" if pnl > 0 else "red" for pnl in closed_df["pnl"]])
            fig_psych_live.update_layout(template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=0, r=0, t=30, b=0), title="Session Volatility (Recent Trade P&L)", height=250, showlegend=False)

            # Render recent closed trade cards.
            df_recent_cards = closed_df.sort_values(by="id", ascending=False) if "id" in closed_df.columns else closed_df.iloc[::-1]
            df_recent_cards = df_recent_cards.head(10)
            recent_closed_cards = []
            for _, row in df_recent_cards.iterrows():
                violations = row.get("violations", "")
                if pd.isna(violations): violations = ""
                recent_closed_cards.append(
                    create_slim_trade_card(
                        symbol=row.get("ticker"), asset=row.get("asset_class"), side=row.get("direction"), 
                        net_pnl=row.get("pnl"), entry_date=row.get("date"), strategy_tag=row.get("setup"),
                        grade=row.get("grade"), emotion=row.get("pre_emotion"), violations=violations
                    )
                )

        # --- DYNAMIC PLAYBOOK GRADE ENGINE ---
        if not df.empty and 'violations' in df.columns:
            # Force nulls to string 'none' before checking
            df['clean_violations'] = df['violations'].fillna('none').astype(str).str.strip().str.lower()
            disciplined_trades = df[df['clean_violations'].isin(['', 'nan', 'none', 'null', '[]'])]
            
            # Calculate discipline ratio
            discipline_rate = (len(disciplined_trades) / len(df)) * 100
            
            # Assign the grade
            if discipline_rate >= 90:
                playbook_grade = "A+ (Textbook)"
                grade_color = "teal"
            elif discipline_rate >= 80:
                playbook_grade = "A (Great)"
                grade_color = "green"
            elif discipline_rate >= 70:
                playbook_grade = "B (Good)"
                grade_color = "yellow"
            elif discipline_rate >= 60:
                playbook_grade = "C (Sloppy)"
                grade_color = "orange"
            elif discipline_rate >= 50:
                playbook_grade = "D (Tilt Warning)"
                grade_color = "red"
            else:
                playbook_grade = "F (Impulse)"
                grade_color = "red"
        else:
            playbook_grade = "N/A"
            grade_color = "gray"

        # Generate performance radar chart.
        scores = {"Sizing": 100, "Patience": 100, "Stops": 100, "Take Profit": 100, "No FOMO": 100}
        if "violations" in df.columns:
            for violations in df["violations"].dropna():
                if "Sized Too Large" in violations: scores["Sizing"] -= 15
                if "Chased Entry" in violations: scores["Patience"] -= 15
                if "Moved Stop Loss" in violations: scores["Stops"] -= 15
                if "Exited Too Early" in violations: scores["Take Profit"] -= 15
                if "Revenge Trade" in violations: scores["No FOMO"] -= 20
        if "pre_emotion" in df.columns:
            for emotion in df["pre_emotion"].dropna():
                if emotion == "FOMO": scores["No FOMO"] -= 15
                if emotion == "Rushed": scores["Patience"] -= 10
        scores = {k: max(0, v) for k, v in scores.items()}
        
        fig_radar_live = go.Figure()
        fig_radar_live.add_trace(go.Scatterpolar(r=list(scores.values()), theta=list(scores.keys()), fill="toself", fillcolor="rgba(250, 176, 5, 0.4)", line_color="#FAB005"))
        fig_radar_live.update_layout(template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=25, r=25, t=10, b=10), height=110, polar=dict(radialaxis=dict(visible=False, range=[0, 100]), angularaxis=dict(tickfont=dict(size=9, color="gray"))), showlegend=False)

    close_modal = dmc.Modal(
        id="modal-close-trade", title="Close Open Position", centered=True, opened=False,
        children=[
            dmc.Text(id="modal-close-ticker", fw=700, mb="md"),
            dmc.NumberInput(id="input-close-price", label="Actual Exit Price ($)", mb="sm"),
            dmc.Select(id="select-post-emotion", label="Post-Trade Emotion", data=["Neutral", "Relieved", "Frustrated", "Euphoric", "Regretful", "Panicked"], value="Neutral", mb="sm"),
            dmc.MultiSelect(id="multi-rules-broken", label="Rules Broken on Exit", data=["Moved Stop Loss", "Exited Too Early", "Revenge Close", "Hesitated"], mb="sm"),
            dmc.Textarea(id="text-close-notes", label="Exit Notes", placeholder="Why are you closing this right now?", mb="md"),
            dmc.Button("CONFIRM CLOSE", id="btn-confirm-close", color="red", fullWidth=True),
            dcc.Store(id="store-close-trade-id")
        ]
    )

    return dmc.Container([
        dmc.SimpleGrid(cols=6, spacing="md", mb="lg", children=[
            create_kpi_card("Net P&L (All)", f"${net_pnl:,.2f}", "tabler:businessplan", pnl_color),
            create_kpi_card("Win Rate", f"{win_rate:.1f}%", "tabler:target-arrow", "blue"),
            create_kpi_card("Profit Factor", f"{profit_factor:.2f}", "tabler:scale", "violet"),
            create_kpi_card("Total Trades", f"{total_trades}", "tabler:hash", "gray"),
            create_kpi_card("Playbook Grade", playbook_grade, "tabler:award", grade_color),
            dmc.Card(withBorder=True, shadow="sm", radius="md", p="xs", children=[
                dmc.Text("EDGE PROFILE", size="xs", fw=700, c="dimmed", tt="uppercase", ml="xs", mt=4),
                dcc.Graph(figure=fig_radar_live, config={"displayModeBar": False})
            ])
        ]),
        dmc.SimpleGrid(cols=2, spacing="md", mb="lg", children=[
            dmc.Card(withBorder=True, radius="md", p="sm", children=[dcc.Graph(figure=fig_equity, config={"displayModeBar": False})]),
            dmc.Card(withBorder=True, radius="md", p="sm", children=[dcc.Graph(figure=fig_psych_live, config={"displayModeBar": False})]),
        ]),
        dmc.SimpleGrid(cols=2, spacing="md", mb="lg", children=[
            dmc.Card(withBorder=True, shadow="sm", radius="md", p="md", h=320, children=[
                dmc.Title("Active Open Positions", order=5, mb="md", c="dimmed", ta="center"),
                dmc.ScrollArea(h=240, offsetScrollbars=True, children=open_positions_ui)
            ]),
            dmc.Card(withBorder=True, shadow="sm", radius="md", p="md", h=320, children=[
                dmc.Title("Recently Closed", order=5, mb="md", c="dimmed", ta="center"),
                dmc.ScrollArea(h=240, offsetScrollbars=True, children=recent_closed_cards)
            ]),
        ]),
        dmc.Grid(gutter="md", children=[
            dmc.GridCol(span=4, children=[dmc.Card(withBorder=True, radius="md", p="sm", children=[dcc.Graph(figure=fig_capital, config={"displayModeBar": False})])]), 
            dmc.GridCol(span=4, children=[dmc.Card(withBorder=True, radius="md", p="sm", children=[dcc.Graph(figure=fig_margin, config={"displayModeBar": False})])]), 
            dmc.GridCol(span=4, children=[
                dmc.Card(
                    withBorder=True, shadow="sm", radius="md", p="xl",
                    style={"display": "flex", "flexDirection": "column", "justifyContent": "center", "alignItems": "center", "height": "250px"},
                    children=[
                        dmc.Group(justify="center", mb="md", children=[
                            dmc.Badge(f"Schwab: ${schwab_cash:,.2f}", color="teal", variant="outline"),
                            dmc.Badge(f"Kraken: ${kraken_cash:,.2f}", color="teal", variant="outline")
                        ]),
                        dmc.Text("CURRENT DRAWDOWN", size="sm", fw=700, c="dimmed", mb="xs"),
                        dmc.Text(f"${abs(current_dd):,.2f}", fz="50px", fw=900, c="red"),
                        dmc.Text("From Peak Equity", size="xs", c="dimmed")
                    ]
                )
            ]),
        ]),
        close_modal
    ], fluid=True, p="xl")