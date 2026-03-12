# pages/trade_lab.py
import dash
from dash import dcc, html
import dash_mantine_components as dmc
from dash_iconify import DashIconify
import plotly.graph_objects as go

from components.ui_builders import PLAYBOOK_STRATEGIES

def layout_the_lab():
        
    # Initialize empty charts; populated by callback.
    empty_fig = go.Figure().update_layout(template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")

    return dmc.Container([
        dmc.Title("The Trade Lab", order=2, mb="xl"),
        
        dmc.Card(withBorder=True, shadow="sm", radius="md", p="md", mb="lg", children=[
            dmc.Group(grow=True, children=[
                dmc.Select(id="lab-asset-filter", label="Asset Filter", data=["All Assets", "Stock", "Crypto", "Options"], value="All Assets"),
                dmc.Select(id="lab-time-filter", label="Timeframe", data=["Daily", "Weekly", "Monthly", "Annual", "All Time"], value="All Time"),
                dmc.Select(id="lab-strat-filter", label="Strategy Filter", data=PLAYBOOK_STRATEGIES, value="All Strategies", searchable=True),
                dmc.Button("Apply Filters", id="lab-apply-btn", mt=25, variant="light", color="blue", leftSection=DashIconify(icon="tabler:filter"))
            ])
        ]),

        dmc.SimpleGrid(cols=2, spacing="md", mb="lg", children=[
            dmc.Card(withBorder=True, radius="md", p="sm", children=[dcc.Graph(id="lab-heatmap", figure=empty_fig, config={"displayModeBar": False})]),
            dmc.Card(withBorder=True, radius="md", p="sm", children=[dcc.Graph(id="lab-strat", figure=empty_fig, config={"displayModeBar": False})]),
        ]),

        dmc.SimpleGrid(cols=2, spacing="md", children=[
            dmc.Card(withBorder=True, radius="md", p="sm", children=[dcc.Graph(id="lab-psych", figure=empty_fig, config={"displayModeBar": False})]),
            dmc.Card(withBorder=True, radius="md", p="sm", children=[dcc.Graph(id="lab-duration", figure=empty_fig, config={"displayModeBar": False})]),
        ]),

    ], fluid=True, p="xl")