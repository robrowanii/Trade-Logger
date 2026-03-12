# components/ui_builders.py
import dash_mantine_components as dmc
from dash_iconify import DashIconify

# --- PLAYBOOK STRATEGIES ---
PLAYBOOK_STRATEGIES = [
    "All Strategies", "Breakout", "Mean Reversion", "Trend Follow", "Gap & Go", "S/R Fade", "Momentum/Scalp", 
    "Iron Condor", "Iron Butterfly", "Calendar Spread", "Diagonal Spread", 
    "Vertical Spread", "Straddle / Strangle", "The Wheel", "LEAPS",
    "Custom Strategy", "No Setup / Random"
]

def create_top_nav_link(icon_name, label, href, current_path):
    active = current_path == href
    return dmc.Anchor(
        dmc.Button(
            label, leftSection=DashIconify(icon=icon_name, height=18), 
            variant="light" if active else "subtle", color="blue" if active else "gray", radius="xl", size="sm"
        ), href=href, underline=False
    )

def create_kpi_card(title, value, icon, color):
    return dmc.Card(withBorder=True, shadow="sm", radius="md", p="md", children=[
        dmc.Group(justify="space-between", mb="xs", children=[
            dmc.Text(title, size="xs", fw=700, c="dimmed", tt="uppercase"),
            dmc.ThemeIcon(DashIconify(icon=icon, height=16), size="md", variant="light", color=color),
        ]),
        dmc.Text(value, size="xl", fw=700, c="white"),
    ])

def create_slim_trade_card(symbol, asset, side, net_pnl, entry_date, strategy_tag, grade, emotion, violations):
    pnl_color = "teal" if net_pnl >= 0 else "red"
    pnl_str = f"+${net_pnl:,.2f}" if net_pnl >= 0 else f"-${abs(net_pnl):,.2f}"
    badge_color = "gray" # Default for stocks and others
    if 'BTC' in symbol:
        badge_color = 'orange'
    elif 'ETH' in symbol:
        badge_color = 'violet'
    elif asset == "Options":
        badge_color = "blue"
    
    # Check for violations: truthy and not 'nan' string.
    has_violation = bool(violations) and str(violations).lower() != 'nan'
    
    return dmc.Card(
        withBorder=True, shadow="sm", radius="sm", p="sm", mb="sm",
        children=[
            dmc.Group(justify="space-between", mb=4, children=[
                dmc.Group(gap="xs", children=[
                    dmc.Badge(symbol, color=badge_color, variant="filled"),
                    dmc.Badge(side, color="gray", variant="outline"),
                    dmc.Badge(grade, color="violet", variant="light", size="xs") if grade else None
                ]),
                dmc.Text(pnl_str, c=pnl_color, fw=700)
            ]),
            dmc.Group(justify="space-between", mt="xs", children=[
                dmc.Text(f"Felt: {emotion}" if emotion else "", size="xs", c="dimmed", fs="italic"),
                dmc.Group(gap="xs", children=[
                    dmc.Badge("RULES BROKEN", color="red", variant="filled", size="xs") if has_violation else None,
                    dmc.Badge(strategy_tag, color="violet", variant="dot", size="xs") if strategy_tag else None
                ])
            ])
        ]
    )
