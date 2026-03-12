import dash
from dash import dcc, html
import dash_mantine_components as dmc
from dash_iconify import DashIconify
from core.database import get_setting

from components.ui_builders import PLAYBOOK_STRATEGIES

def safe_float_get(key):
    try: return float(get_setting(key, 0))
    except: return 0.0

def layout_the_log():
    return dmc.Container([
        dmc.Title("The Workspace & Log", order=2, mb="xl"),
        dmc.Tabs(id="log-tabs",
            value="manual",
            children=[
                dmc.TabsList([
                    dmc.TabsTab("Manual Entry", value="manual", leftSection=DashIconify(icon="tabler:edit")),
                    dmc.TabsTab("Data & API Sync", value="import", leftSection=DashIconify(icon="tabler:cloud-upload")),
                    dmc.TabsTab("Pending Enrichment", value="enrich", leftSection=DashIconify(icon="tabler:alert-circle", color="orange")),
                    dmc.TabsTab("Master Ledger", value="ledger", leftSection=DashIconify(icon="tabler:database")),
                ], mb="lg"),
                
                # --- TAB 1: MANUAL ENTRY ---
                dmc.TabsPanel(value="manual", children=[
                    dmc.Card(withBorder=True, shadow="sm", radius="md", p="xl", children=[
                        dmc.Grid(children=[
                            dmc.GridCol(span=6, children=[
                                dmc.Title("Trade Details", order=5, mb="md", c="dimmed"),
                                dmc.Group(grow=True, mb="md", children=[
                                dmc.TextInput(id="log-ticker", label="Ticker Symbol", placeholder="e.g., AAPL, BTC/USD"),
                                dmc.Select(id="log-asset", label="Asset Class", data=["Stock", "Crypto", "Options"], value="Stock"),
                                dmc.DateTimePicker(id="log-datetime", label="Date & Time (Optional)", placeholder="Defaults to NOW", clearable=True),
                                ]),
                                dmc.Group(grow=True, mb="md", children=[
                                    dmc.Select(id="log-direction", label="Direction", data=["Long", "Short", "Multi-Leg"], value="Long"),
                                    dmc.NumberInput(id="log-quantity", label="Quantity / Contracts", placeholder="0"),
                                ]),
                                dmc.Group(grow=True, mb="md", children=[
                                    dmc.NumberInput(id="log-entry", label="Entry Price / Premium", placeholder="$0.00"),
                                    dmc.NumberInput(id="log-exit", label="Exit Price", placeholder="$0.00"),
                                ]),
                                dmc.Group(grow=True, mb="md", children=[
                                    dmc.NumberInput(id="log-stop", label="Stop Loss Placed", placeholder="$0.00"),
                                    dmc.NumberInput(id="log-target", label="Take Profit Target", placeholder="$0.00"),
                                ]),
                            ]),

                                 dmc.GridCol(span=12, id='options-card-container', children=[
                                 dmc.Card([
                                     dmc.Title("Options Details", order=5, mb="md", c="dimmed"),
                                     dmc.Group(grow=True, children=[
                                         dmc.Select(id="log-option-type", label="Option Type", data=["Call", "Put", "Both (Multi-Leg)"]),
                                         dmc.TextInput(id="log-strike-price", label="Strike(s)", placeholder="e.g. 150 or 100/105/110/115"),
                                         dmc.TextInput(id="log-expiration", label="Expiration", placeholder="YYYY-MM-DD"),
                                         dmc.TextInput(id="log-legs", label="Legs / Structure", placeholder="e.g., Iron Condor"),
                                     ])
                                 ], withBorder=True, shadow="sm", radius="md", p="xl", my="md")
                             ]),
                             dmc.GridCol(span=6, children=[
                                 dmc.Title("Context & Psychology", order=5, mb="md", c="dimmed"),
                                 dmc.Group(grow=True, mb="md", children=[
                                     dmc.Select(
                                         id="log-setup", label="Playbook Setup / Strategy", 
                                         data=PLAYBOOK_STRATEGIES[1:], 
                                         placeholder="Type or select...", searchable=True,
                                     ),
                                     dmc.Select(
                                         id="log-grade", label="Setup Quality", data=["A+ (Textbook)", "A (Great)", "B (Good)", "C (Subpar)", "F (Impulse)"], placeholder="Grade...", 
                                     ),
                                 ]),
                                 dmc.Group(grow=True, mb="md", children=[
                                     dmc.Select(id="log-pre-emotion", label="Pre-Trade Emotion", description="Your dominant feeling right now.", data=["Confident", "Neutral", "Anxious", "FOMO", "Revenge", "Hesitant", "Greedy", "Rushed"], placeholder="Select..."),
                                     dmc.Select(id="log-post-emotion", label="Post-Trade Emotion", description="How you feel after closing.", data=["Satisfied", "Relieved", "Frustrated", "Angry", "Bored", "Regretful", "Disciplined", "Exhausted"], placeholder="Select..."),
                                 ]),
                                 dmc.MultiSelect(
                                     id="log-violations", label="Rule Violations (If Any)", description="Did you break any playbook rules?",
                                     data=["Moved Stop Loss", "Sized Too Large", "Chased Entry", "Exited Too Early", "Revenge Trade", "Traded PnL, Not Chart"],
                                     placeholder="Select all that apply...", searchable=True, clearable=True, mb="md"
                                 ),
                                 dmc.Textarea(id="log-notes", label="Trading Journal Notes", placeholder="What were you seeing? Why did you take this trade? Did you follow your rules?", minRows=4, mb="md"),
                             ])
                         ]),
                         dmc.Button("Submit to Master Record", id="log-submit-btn", color="blue", fullWidth=True, mt="md", leftSection=DashIconify(icon="tabler:database-export")),
                         html.Div(id="log-feedback", style={"marginTop": "15px", "textAlign": "center"})
                     ])
                 ]),
                 
                # --- TAB 2: DATA & API SYNC ---
                 dmc.TabsPanel(value="import", children=[
                     dmc.Grid(gutter="xl", children=[
                         dmc.GridCol(span=6, children=[
                             dmc.Card(withBorder=True, shadow="sm", radius="md", p="xl", ta="center", h="100%", children=[
                                 DashIconify(icon="tabler:file-spreadsheet", height=50, color="#4DABF7", style={"opacity": 0.8}),
                                 dmc.Title("Manual CSV Import", order=4, mt="md"),
                                 dmc.Text("Drag and drop your export files from Schwab or Kraken.", c="dimmed", mt="sm", size="sm"),
                                 dmc.Text("The engine will normalize the data automatically.", c="dimmed", size="sm", mb="xl"),
                                 dcc.Upload(
                                     id="upload-data", children=html.Div(["Drag and Drop or ", html.A("Select Files", style={"color": "#4DABF7", "cursor": "pointer"})]),
                                     style={"width": "100%", "height": "120px", "lineHeight": "120px", "borderWidth": "2px", "borderStyle": "dashed", "borderColor": "#373A40", "borderRadius": "8px"}
                                 ),
                                 html.Div(id="upload-feedback", style={"marginTop": "15px"})
                             ])
                         ]),
                         dmc.GridCol(span=6, children=[
                             dmc.Card(withBorder=True, shadow="sm", radius="md", p="xl", h="100%", children=[
                                 dmc.Title("Data Sync Status & API Inputs", order=4, mb="lg"),
                                 
                                 dmc.Text("Broker & Exchange Cash", fw=700, size="sm", mb="xs"),
                                 dmc.Text("Enter liquid cash balances for your accounts.", size="sm", c="dimmed", mb="sm"),
                                 dmc.Group([
                                     dmc.NumberInput(id='input-schwab-cash', label="Schwab Cash ($)", value=safe_float_get('schwab_cash'), style={"width": 200}),
                                     dmc.NumberInput(id='input-kraken-cash', label="Kraken Cash ($)", value=safe_float_get('kraken_cash'), style={"width": 200}),
                                 ], mb="sm"),
                                 dmc.Button("UPDATE CASH BALANCES", id='btn-update-cash', variant="outline", color="teal", size="xs", mb="xl"),
                                 
                                 dmc.Text("Kraken Pro", fw=700, size="sm", mb="xs"),
                                 dmc.Group(grow=True, mb="sm", children=[
                                     dmc.PasswordInput(id='kraken-api-key', placeholder="Kraken API Key"),
                                     dmc.PasswordInput(id='kraken-secret-key', placeholder="Kraken Private Key"),
                                 ]),
                                 dmc.Group(justify="space-between", mb="xl", children=[
                                     dmc.Badge("CONNECTED", color="teal", variant="dot"), 
                                     dmc.Button("Update Keys", id='kraken-keys-btn', size="xs", variant="light", color="gray")
                                 ]),
                                 
                                 dmc.Text("Cold/Hot Wallets", fw=700, size="sm", mb="xs"),
                                 dmc.Text("Enter total balances for any wallets you want to track.", size="xs", c="dimmed", mb="xs"),
                                 dmc.Text("Enter your coin balances, one per line (e.g., BTC: 1.5).", size="sm", c="dimmed", mb="sm"),
                                 dmc.Textarea(
                                     id='input-crypto-wallets',
                                     value=get_setting('crypto_wallets', ''),
                                     placeholder="BTC: 1.5...",
                                     minRows=4,
                                     maxRows=10,
                                     autosize=True,
                                     mb="sm",
                                     style={"width": "100%", "maxWidth": "400px"}
                                 ),
                                 dmc.Button("UPDATE WALLET BALANCES", id='btn-update-wallets', variant="outline", color="teal", size="xs", mb="xl"),
                                 
                                 html.Div(id='sync-feedback', style={'marginTop': '10px'})
                             ])
                         ])
                     ]),

                     dmc.Card(withBorder=True, shadow="sm", radius="md", p="xl", mt="xl", children=[
                         dmc.Group(justify="space-between", align="flex-start", children=[
                             dmc.Group(align="flex-start", children=[
                                 DashIconify(icon="tabler:brand-google", height=28, color="#40C057"),
                                 html.Div([
                                     dmc.Title("Export to Google Sheets API", order=5),
                                     dmc.Text("Authenticate and push your live SQLite database directly to the cloud.", size="sm", c="dimmed"),
                                     dmc.TextInput(
                                         id="gsheet-url", 
                                         placeholder="Paste the full Google Sheet URL here...", 
                                         style={"width": "400px", "marginTop": "10px"}
                                     )
                                 ])
                             ]),
                             dmc.Button("Push Live Data to Sheets", id="export-gsheets-btn", color="teal", variant="light", leftSection=DashIconify(icon="tabler:cloud-upload"))
                         ]),
                         html.Div(id="gsheet-feedback", style={"marginTop": "15px", "textAlign": "right"})
                     ]),
                 ]),
                 
                # --- TAB 3: PENDING ENRICHMENT ---
                 dmc.TabsPanel(value="enrich", children=[
                    html.Div(id="enrichment-ui-container", style={"marginTop": "20px"}, children=[
                         dcc.Store(id="enrich-trade-id"),
                         dmc.Select(id="enrich-setup", data=[], style={"display": "none"}),
                         dmc.Select(id="enrich-grade", data=[], style={"display": "none"}),
                         dmc.Select(id="enrich-emo", data=[], style={"display": "none"}),
                         dmc.Button(id="enrich-save-btn", style={"display": "none"})
                     ])
                 ]),
                 
                # --- TAB 4: MASTER LEDGER ---
                 dmc.TabsPanel(value="ledger", children=[
                     dmc.Card(withBorder=True, shadow="sm", radius="md", p="xl", children=[
                         dmc.Group(justify="space-between", mb="lg", children=[
                             dmc.Title("Master Trade Ledger", order=4),
                             dmc.Group([
                                 dmc.Text("Click the 'X' on the left side of any row to permanently delete a mistake.", size="sm", c="dimmed"),
                                 dmc.Button("Nuke Database", id="nuke-db-btn", color="red", variant="outline", leftSection=DashIconify(icon="tabler:skull"))
                             ])
                         ]),
                         html.Div(id="nuke-feedback", style={"marginBottom": "15px"}),
                         
                         html.Div(id='ledger-alert', style={'marginBottom': '10px'}),
                         
                         dash.dash_table.DataTable(
                             id="master-ledger-table",
                             columns=[
            {'name': 'ID', 'id': 'id'},
            {'name': 'Date', 'id': 'date'},
            {'name': 'Ticker', 'id': 'ticker'},
            {'name': 'Asset', 'id': 'asset_class'},
            {'name': 'Direction', 'id': 'direction'},
            {'name': 'Strike/Legs', 'id': 'strike_legs'},
            {'name': 'Entry Price', 'id': 'entry_price'},
            {'name': 'Exit Price', 'id': 'exit_price'},
            {'name': 'Pre-Emotion', 'id': 'pre_emotion'},
            {'name': 'Post-Emotion', 'id': 'post_emotion'},
            {'name': 'Rule Violations', 'id': 'violations'},
            {'name': 'PnL', 'id': 'pnl'}
        ],
                             row_deletable=True,
                             style_header={'backgroundColor': '#25262b', 'color': 'white', 'fontWeight': 'bold'},
                             style_cell={'backgroundColor': '#1A1B1E', 'color': '#C1C2C5', 'textAlign': 'left'},
                             style_table={'overflowX': 'auto'},
                         ),
                         html.Div(id="delete-feedback", style={"marginTop": "15px"})
                     ])
                 ]),
             ])
    ], fluid=True, p="xl")
