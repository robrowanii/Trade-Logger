import dash
from dash import Input, Output, State, ALL, callback, no_update
from datetime import datetime
import sqlite3
import json
from core.database import DB_PATH 

@callback(
    Output("modal-close-trade", "opened"),
    Output("store-close-trade-id", "data"),
    Output("modal-close-ticker", "children"),
    Input({"type": "btn-open-close", "index": ALL}, "n_clicks"),
    Input("btn-confirm-close", "n_clicks"),
    State("store-close-trade-id", "data"),
    State("input-close-price", "value"),
    State("select-post-emotion", "value"),
    State("multi-rules-broken", "value"),
    State("text-close-notes", "value"),
    prevent_initial_call=True
)
def handle_close_modal(open_clicks, confirm_click, trade_id, exit_price, post_emotion, rules_broken, notes):
    ctx = dash.callback_context
    if not ctx.triggered:
        return no_update, no_update, no_update

    trigger_id = ctx.triggered[0]["prop_id"]
    
    if "btn-open-close" in trigger_id:
        try:
            trigger_dict = json.loads(trigger_id.split(".")[0])
            clicked_id = trigger_dict["index"]
            return True, clicked_id, f"Closing Trade ID: {clicked_id}"
        except (json.JSONDecodeError, KeyError, IndexError):
            return no_update, no_update, no_update

    elif "btn-confirm-close" in trigger_id:
        if not trade_id or not exit_price:
            return no_update, no_update, no_update

        today_str = datetime.now().strftime("%Y-%m-%d")
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            # Assume quantity 1; not in master_ledger.
            cursor.execute("SELECT entry_price, direction, ticker FROM master_ledger WHERE id=?", (trade_id,))
            row = cursor.fetchone()
            if row:
                entry, side, ticker = float(row[0] or 0), str(row[1]).upper(), row[2]
                qty = 1 
                
                # Calculate final PnL
                pnl = (entry - exit_price) * qty if "SHORT" in side else (exit_price - entry) * qty
                rules_str = ", ".join(rules_broken) if rules_broken else ""
                
                cursor.execute('''UPDATE trades SET exit_price=?, post_emotion=?, violations=?, notes=?, pnl=?, date=? WHERE id=?''', 
                               (exit_price, post_emotion, rules_str, notes, pnl, today_str, trade_id))
                conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error closing trade: {e}")
        
        return False, None, no_update
        
    return no_update, no_update, no_update
