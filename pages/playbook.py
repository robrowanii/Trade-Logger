import dash_mantine_components as dmc
from dash import html

def layout_playbook():
    return dmc.Container([
        dmc.Title("The Playbook", order=2, c="teal", mb="xl"),
        dmc.Grid(gutter="xl", children=[
            # --- Global Risk Guardrails ---
            dmc.GridCol(span=5, children=[
                dmc.Card(withBorder=True, shadow="sm", radius="md", p="lg", children=[
                    dmc.Title("Global Risk Guardrails", order=4, c="teal", mb="xs"),
                    dmc.Text("These rules feed the engine's tilt detection and warning system.", size="sm", c="dimmed", mb="lg"),
                    dmc.NumberInput(label="Max Daily Loss Limit ($)", value=500, mb="sm"),
                    dmc.NumberInput(label="Max Risk Per Trade (%)", value=2, mb="sm"),
                    dmc.NumberInput(label="Max Open Positions", value=5, mb="sm"),
                    dmc.NumberInput(label="Consecutive Losses to Trigger 'Tilt'", value=3, mb="lg"),
                    dmc.Button("UPDATE GLOBAL GUARDRAILS", variant="outline", color="teal", fullWidth=True)
                ])
            ]),
            # --- Strategy Dictionary ---
            dmc.GridCol(span=7, children=[
                dmc.Card(withBorder=True, shadow="sm", radius="md", p="lg", children=[
                    dmc.Title("Strategy Dictionary", order=4, c="teal", mb="xs"),
                    dmc.Text("Define your exact edge. The engine grades your trades against these rules.", size="sm", c="dimmed", mb="lg"),
                    
                    dmc.Accordion(variant="separated", children=[
                        dmc.AccordionItem(value="breakout", children=[
                            dmc.AccordionControl("Breakout (Momentum)"),
                            dmc.AccordionPanel(dmc.Text("Entry: Price crosses high-volume resistance. Stop: Below breakout candle. Rules: Must have relative volume > 1.5x.", size="sm"))
                        ]),
                        dmc.AccordionItem(value="mean_reversion", children=[
                            dmc.AccordionControl("Mean Reversion (Pullback)"),
                            dmc.AccordionPanel(dmc.Text("Entry: Asset is severely overextended (e.g., RSI < 30) and touches major moving average support. Stop: 1 ATR below support.", size="sm"))
                        ]),
                        dmc.AccordionItem(value="wheel", children=[
                            dmc.AccordionControl("Cash Secured Puts (The Wheel)"),
                            dmc.AccordionPanel(dmc.Text("Entry: Sell OTM puts on a stock you want to own at a strong support level. Rules: 30-45 DTE, Delta < 0.30.", size="sm"))
                        ]),
                        dmc.AccordionItem(value="iron_condors", children=[
                            dmc.AccordionControl("Iron Condors"),
                            dmc.AccordionPanel(dmc.Text("Entry: Sell an OTM Call Spread and an OTM Put Spread simultaneously. Rules: Low-volatility markets. Close at 50% max profit.", size="sm"))
                        ])
                    ])
                ])
            ])
        ])
    ], fluid=True, p="xl")