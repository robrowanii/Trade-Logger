# callbacks/playbook_cb.py
import dash
from dash import Input, Output, State
import dash_mantine_components as dmc
from dash_iconify import DashIconify
import json


def register_playbook_callbacks(app):
    
    # --- THE PLAYBOOK GUARDRAILS ENGINE ---
    @app.callback(
        Output("guard-feedback", "children"),
        Input("guard-save-btn", "n_clicks"),
        State("guard-daily-loss", "value"),
        State("guard-max-risk", "value"),
        State("guard-max-open", "value"),
        State("guard-tilt", "value"),
        prevent_initial_call=True
    )
    def save_global_guardrails(n_clicks, daily_loss, max_risk, max_open, tilt):
        if not n_clicks:
            return dash.no_update
            
        try:
            config_data = {
                "daily_loss_limit": daily_loss,
                "max_risk_pct": max_risk,
                "max_open_positions": max_open,
                "tilt_threshold": tilt
            }
            
            with open("playbook_config.json", "w") as f:
                json.dump(config_data, f, indent=4)
                
            return dmc.Alert("Guardrails locked! System config updated.", color="teal", variant="light", icon=DashIconify(icon="tabler:check"))
            
        except Exception as e:
            return dmc.Alert(f"Error saving config: {str(e)}", color="red", variant="light")