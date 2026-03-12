# main.py
from dash import dcc, html
import dash_mantine_components as dmc

from app_instance import app
from core.database import init_db
init_db()
from callbacks.routing_cb import register_routing_callbacks
from callbacks.the_log_cb import register_the_log_callbacks
from callbacks.trade_lab_cb import register_trade_lab_callbacks
from callbacks.playbook_cb import register_playbook_callbacks
import callbacks.close_trade_cb


from pages.the_log import layout_the_log
from pages.trade_lab import layout_the_lab

HIDDEN = {"position": "absolute", "top": "-9999px", "left": "-9999px", "opacity": 0, "pointerEvents": "none", "width": "100%"}
VISIBLE = {"position": "relative", "top": "0", "left": "0", "opacity": 1, "pointerEvents": "auto", "width": "100%"}

# --- MAIN APP SHELL ---
app.layout = dmc.MantineProvider(
    id="mantine-provider",
    forceColorScheme="dark",
    theme={"primaryColor": "blue"},
    children=[
        dcc.Location(id="url"),
        dcc.Store(id="theme-store", storage_type="local", data="LCARS Tactical"),
        
        html.Div(id="master-wrapper", className="theme-lcars", children=[
            html.Div(id="nav-container"),
            
            # --- THE SPA MOUNTING ZONES ---
            html.Div(id="view-cmd", style=VISIBLE),
            html.Div(layout_the_log(), id="view-log", style=HIDDEN),
            html.Div(layout_the_lab(), id="view-lab", style=HIDDEN),
            html.Div(id="view-playbook", style=HIDDEN),
        ])
    ]
)

# --- REGISTER CALLBACKS ---
register_routing_callbacks(app)
register_the_log_callbacks(app)
register_trade_lab_callbacks(app)
register_playbook_callbacks(app)

if __name__ == "__main__":
    app.run(debug=True, dev_tools_ui=False, dev_tools_props_check=False)
