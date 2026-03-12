import dash
from dash import Input, Output, State, dcc, html, callback, no_update
import dash_mantine_components as dmc
from dash_iconify import DashIconify
import sqlite3
import pandas as pd
import gspread
import base64
import io
import time
from datetime import datetime
from core.database import insert_trade, get_all_trades, nuke_ledger, delete_trade, set_setting, update_trade_context
from core.universal import detect_broker, smart_read_csv, normalize_trade_log, stitch_trades

from components.ui_builders import PLAYBOOK_STRATEGIES

def register_the_log_callbacks(app):

    @app.callback(
        [
            Output('log-feedback', 'children'),
            Output('log-ticker', 'value'), Output('log-asset', 'value'), Output('log-direction', 'value'),
            Output('log-quantity', 'value'), Output('log-entry', 'value'), Output('log-exit', 'value'),
            Output('log-stop', 'value'), Output('log-target', 'value'), Output('log-option-type', 'value'),
            Output('log-strike-price', 'value'), Output('log-expiration', 'value'), Output('log-legs', 'value'),
            Output('log-setup', 'value'), Output('log-grade', 'value'), Output('log-pre-emotion', 'value'),
            Output('log-post-emotion', 'value'), Output('log-violations', 'value'), Output('log-notes', 'value'),
            Output('log-datetime', 'value')  
        ],
        Input('log-submit-btn', 'n_clicks'),
        [
            State('log-ticker', 'value'), State('log-asset', 'value'), State('log-direction', 'value'),
            State('log-quantity', 'value'), State('log-entry', 'value'), State('log-exit', 'value'),
            State('log-stop', 'value'), State('log-target', 'value'), State('log-option-type', 'value'),
            State('log-strike-price', 'value'), State('log-expiration', 'value'), State('log-legs', 'value'),
            State('log-setup', 'value'), State('log-grade', 'value'), State('log-pre-emotion', 'value'),
            State('log-post-emotion', 'value'), State('log-violations', 'value'), State('log-notes', 'value'),
            State("log-datetime", "value")  
        ]
    )
    def manual_trade_entry(
        n_clicks, ticker, asset, direction, quantity, entry, exit_price, stop, target,
        opt_type, strike, exp, legs, setup, grade, pre_emotion, post_emotion, violations, notes,
        trade_datetime  
    ):
        if not n_clicks:
            return (dash.no_update,) * 20  
        
        if trade_datetime:
            final_date = trade_datetime.replace('T', ' ')[:19]
        else:
            final_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Format options string.
        strike_str = f"{opt_type or ''} | {strike or ''} | {exp or ''} | {legs or ''}".strip(" |")
        if not strike_str: strike_str = None

        # Format violations.
        violation_str = ", ".join(violations) if violations else None

        # Calculate PnL.
        try:
            pnl = (float(exit_price) - float(entry)) * float(quantity) if exit_price and entry and quantity else 0.0
            if direction == "Short":
                pnl = -pnl
        except (TypeError, ValueError):
            pnl = 0.0

        trade_data = {
                'date': final_date,
                'quantity': quantity,  
                'ticker': ticker,
                'asset_class': asset,
                'direction': direction,
                'strike_legs': strike_str,
                'entry_price': entry,
                'exit_price': exit_price,
                'stop_loss': stop,
                'take_profit': target,
                'setup': setup,
                'grade': grade,
                'pre_emotion': pre_emotion,
                'post_emotion': post_emotion,
                'violations': violation_str,
                'notes': notes,
                'pnl': pnl
            }

        try:
            insert_trade(trade_data)
            success_alert = dmc.Alert('Trade successfully logged to the vault.', color='teal', variant='filled')
            
            return success_alert, "", None, None, "", "", "", "", "", "", None, "", "", "", None, None, None, None, [], ""
            
        except Exception as e:
            error_alert = dmc.Alert(f'Database error: {str(e)}', color='red', variant='filled')
            return error_alert, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update

    
    # --- THE MASTER LEDGER LOADER ---
    @app.callback(
        Output("ledger-table", "data"),
        Output("ledger-table", "columns"),
        Input("url", "pathname"),
        Input("log-submit-btn", "n_clicks")
    )
    def load_master_ledger(pathname, n_clicks):
        try:
            conn = sqlite3.connect("trading_journal.db")
            df = pd.read_sql_query("""
                SELECT id, entry_date, symbol, direction, net_pnl, 
                setup, setup_grade, emotion_pre, rule_violations, notes 
                FROM trades ORDER BY id DESC
            """, conn)
            conn.close()
            
            if df.empty:
                return [], []
                
            columns = [{"name": i.upper().replace("_", " "), "id": i} for i in df.columns]
            return df.to_dict('records'), columns
            
        except Exception as e:
            print(f"Ledger Load Error: {e}")
            return [], []

    # --- THE DELETE TRADE ENGINE ---
    @app.callback(
        Output("delete-feedback", "children"),
        Input("ledger-table", "data_previous"),
        State("ledger-table", "data"),
        prevent_initial_call=True
    )
    def process_row_deletion(previous_data, current_data):
        if previous_data is None:
            return dash.no_update
            
        previous_ids = set([row['id'] for row in previous_data if 'id' in row])
        current_ids = set([row['id'] for row in current_data if 'id' in row])
        deleted_ids = previous_ids - current_ids
        
        if deleted_ids:
            deleted_id = list(deleted_ids)[0]
            try:
                conn = sqlite3.connect("trading_journal.db")
                cursor = conn.cursor()
                cursor.execute("DELETE FROM trades WHERE id = ?", (int(deleted_id),))
                conn.commit()
                conn.close()
                
                return dmc.Alert(
                    f"Trade #{deleted_id} has been permanently flushed from the database.",
                    title="Trade Deleted", color="red", variant="light",
                    icon=DashIconify(icon="tabler:trash")
                )
            except Exception as e:
                return dmc.Text(f"Delete Error: {str(e)}", c="red")
                
        return dash.no_update

    # --- THE GOOGLE SHEETS API ENGINE ---
    @app.callback(
        Output("gsheet-feedback", "children"),
        Input("export-gsheets-btn", "n_clicks"),
        State("gsheet-url", "value"),
        prevent_initial_call=True
    )
    def export_to_google_sheets(n_clicks, sheet_url):
        if not n_clicks:
            return dash.no_update

        try:
            if not sheet_url:
                return dmc.Alert("Please paste a valid Google Sheet URL first.", color="red", variant="light", icon=DashIconify(icon="tabler:alert-circle"))

            from core.database import get_all_trades
            trades = get_all_trades()

            if not trades:
                return dmc.Alert("Database is empty. Nothing to export.", color="orange", variant="light")
            
            df = pd.DataFrame(trades)
                
            # Format date column ('date' or 'entry_date').
            date_col = 'date' if 'date' in df.columns else 'entry_date'
            if date_col in df.columns:
                df[date_col] = pd.to_datetime(df[date_col], errors='coerce').dt.strftime('%Y-%m-%d %H:%M:%S')
            
            df = df.fillna("") 

            try:
                gc = gspread.service_account(filename='credentials.json')
            except FileNotFoundError:
                return dmc.Alert("credentials.json not found! Make sure it is in your project folder.", color="red", variant="light")

            sh = gc.open_by_url(sheet_url)
            worksheet = sh.sheet1 
            
            worksheet.clear() 
            worksheet.update(values=[df.columns.values.tolist()] + df.values.tolist(), range_name='A1')

            return dmc.Alert("Success! Live database pushed to Google Cloud.", color="teal", variant="light", icon=DashIconify(icon="tabler:check"))
            
        except ImportError as e:
            return dmc.Alert(f"Missing Library: Open your terminal and run 'pip install gspread' ({str(e)})", color="red", variant="light")
        except Exception as e:
            error_msg = str(e)
            if "APIError" in error_msg or "gspread" in error_msg:
                 return dmc.Alert(f"Google API Error: Did you share the sheet with the Service Account email? Details: {error_msg}", color="red", variant="light")
            return dmc.Alert(f"Export Error: {error_msg}", color="red", variant="light")

    @callback(
        Output('upload-feedback', 'children'),
        Input('upload-data', 'contents'),
        State('upload-data', 'filename'),
        prevent_initial_call=True
    )
    def process_csv_import(contents, filename):
        if contents is None:
            return no_update
            
        try:
            content_type, content_string = contents.split(',')
            decoded = base64.b64decode(content_string)
            
            # Read and detect broker.
            df = smart_read_csv(io.BytesIO(decoded))
            broker = detect_broker(df, filename)
            
            # Normalize and stitch trades.
            df_norm = normalize_trade_log(df, broker)
            df_stitched = stitch_trades(df_norm)
            
            if df_stitched.empty:
                return dmc.Alert('No closed trades could be stitched from this file.', color='orange', variant='filled')
                
            # Insert into database.
            for index, row in df_stitched.iterrows():
                trade_data = {
                    'date': row['Exit_Date'].strftime('%Y-%m-%d %H:%M:%S') if pd.notnull(row['Exit_Date']) else None,
                    'ticker': row['Symbol'],
                    'asset_class': row['Asset_Type'],
                    'direction': row['Direction'],
                    'strike_legs': None,
                    'entry_price': row['Entry_Price'],
                    'exit_price': row['Exit_Price'],
                    'stop_loss': None,
                    'take_profit': None,
                    'setup': 'CSV Import',
                    'grade': None,
 'pre_emotion': None,
                    'post_emotion': None,
                    'violations': None,
                    'notes': f"Broker: {row['Broker']}",
                    'pnl': row['Net_PNL']
                }
                insert_trade(trade_data)
                
            return dmc.Alert(f'Success! {len(df_stitched)} stitched trades securely imported.', color='teal', variant='filled')
            
        except Exception as e:
            return dmc.Alert(f'Error processing file: {str(e)}', color='red', variant='filled')

    # --- PENDING TRADE ENRICHMENT ---
    @app.callback(
        Output("enrichment-ui-container", "children"),
        Input("log-tabs", "value"), 
        Input("enrich-save-btn", "n_clicks"), 
        State("enrich-trade-id", "data"),
        State("enrich-setup", "value"),
        State("enrich-grade", "value"),
        State("enrich-emo", "value"),
        prevent_initial_call=False
    )
    def process_enrichment_queue(tab_value, n_clicks, trade_id, setup, grade, emo):
        if tab_value != "enrich" and tab_value is not None:
            return dash.no_update

        ctx = dash.callback_context
        trigger_id = ctx.triggered[0]["prop_id"].split(".")[0] if ctx.triggered else None

        try:
            # Save trade context to database.
            success_msg = None
            if trigger_id == "enrich-save-btn" and trade_id:
                update_trade_context(trade_id, setup, grade, emo)
                success_msg = dmc.Alert(f"Trade #{trade_id} successfully logged!", color="teal", variant="filled", mb="md", icon=DashIconify(icon="tabler:check"))

            # Fetch updated trade data.
            from core.database import get_all_trades
            trades = get_all_trades()
            if not trades:
                return dmc.Alert("All caught up! No pending trades to enrich.", title="Queue Empty", color="teal", variant="light", icon=DashIconify(icon="tabler:check"))
            
            df = pd.DataFrame(trades)

            # Filter pending trades.
            def is_pending(r):
                s = str(r.get('setup', '')).strip().lower()
                g = str(r.get('grade', r.get('setup_grade', ''))).strip().lower()
                if s in ['', 'nan', 'none', '<na>', 'csv import']: return True
                if g in ['', 'nan', 'none', '<na>']: return True
                return False

            pending_df = df[df.apply(is_pending, axis=1)].copy()
            pending_count = len(pending_df)

            # Render empty queue message.
            if pending_count == 0:
                return html.Div([
                    success_msg if success_msg else "",
                    dmc.Alert("All caught up! No pending trades to enrich.", title="Queue Empty", color="teal", variant="light", icon=DashIconify(icon="tabler:check"))
                ])

            # Render next trade for enrichment.
            row = pending_df.iloc[0]
            current_id = int(row.get('id', 0))
            symbol = str(row.get('ticker', row.get('symbol', 'UNKNOWN')))
            direction = str(row.get('direction', 'UNKNOWN'))
            date_str = str(row.get('date', row.get('entry_date', 'UNKNOWN')))
            broker = str(row.get('imported_from', 'CSV')).upper()

            card_ui = [
                dcc.Store(id="enrich-trade-id", data=current_id)
            ]
            
            if success_msg: 
                card_ui.append(success_msg)
                
            card_ui.append(dmc.Alert(f"You have {pending_count} trades waiting for context.", title="Action Required", color="orange", variant="light", mb="md", icon=DashIconify(icon="tabler:alert-circle")))
            
            card_ui.append(
                dmc.Card(withBorder=True, shadow="sm", radius="md", p="md", children=[
                    dmc.Group(justify="space-between", mb="sm", children=[
                        dmc.Group([dmc.Badge(f"{broker} IMPORT", color="blue", variant="dot"), dmc.Text(f"{symbol} | {direction} | {date_str}", fw=700)]),
                        dmc.Badge(f"Trade ID: #{current_id}", color="gray", variant="outline")
                    ]),
                    dmc.Group(grow=True, align="flex-end", children=[
                        dmc.Select(id="enrich-setup", label="Assign Strategy", placeholder="Required...", searchable=True, data=PLAYBOOK_STRATEGIES[1:]),
                        dmc.Select(id="enrich-grade", label="Execution Grade", data=["A+ (Textbook)", "A (Great)", "B (Good)", "C (Subpar)", "F (Impulse)"], placeholder="Required..."),
                        dmc.Select(id="enrich-emo", label="Pre-Trade Emotion", data=["Confident", "Neutral", "Anxious", "FOMO", "Revenge", "Hesitant", "Greedy", "Rushed"], placeholder="Required..."),
                        dmc.Button("Save Context", id="enrich-save-btn", color="teal", variant="light", leftSection=DashIconify(icon="tabler:device-floppy"))
                    ])
                ])
            )

            return html.Div(card_ui)

        except Exception as e:
            return dmc.Alert(f"Queue Error: {str(e)}", color="red", variant="light")


    # --- OPTIONS CARD VISIBILITY ---
    @app.callback(
        Output("options-card", "style"),
        Input("log-asset", "value")
    )
    def toggle_options_card(asset_class):
        if asset_class == "Options":
            return {"display": "block"}
        return {"display": "none"}



    @callback(
        Output('master-ledger-table', 'data'),
        Input('log-tabs', 'value')
    )
    def update_ledger(tab_value):
        if tab_value != 'ledger':
            return no_update
        
        return get_all_trades()

    @callback(
        Output('ledger-alert', 'children'),
        Input('master-ledger-table', 'data_previous'),
        State('master-ledger-table', 'data'),
        prevent_initial_call=True
    )
    def handle_row_deletion(previous_data, current_data):
        if previous_data is None or current_data is None:
            return no_update
            
        current_ids = [row.get('id') for row in current_data if row.get('id') is not None]
        
        deleted_id = None
        for row in previous_data:
            trade_id = row.get('id')
            if trade_id not in current_ids and trade_id is not None:
                deleted_id = int(trade_id)
                break
                
        if deleted_id:
            try:
                delete_trade(deleted_id)
                return dmc.Alert(f'Target eliminated: Trade #{deleted_id} wiped from vault.', color='blue', variant='filled')
            except Exception as e:
                return dmc.Alert(f'Missile failure: {str(e)}', color='red', variant='filled')
                
        return no_update

    @callback(
        Output('master-ledger-table', 'data', allow_duplicate=True),
        Input('nuke-db-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    def execute_nuke(n_clicks):
        if n_clicks:
            nuke_ledger()
            return []
        return no_update




    @callback(
        Output('sync-feedback', 'children', allow_duplicate=True),
        Input('kraken-keys-btn', 'n_clicks'),
        State('kraken-api-key', 'value'),
        State('kraken-secret-key', 'value'),
        prevent_initial_call=True
    )
    def save_kraken_keys(n_clicks, api_key, secret_key):
        if not n_clicks: return dash.no_update
        set_setting('kraken_api_key', api_key)
        set_setting('kraken_secret_key', secret_key)
        return dmc.Alert("Kraken API keys updated successfully.", color="teal", variant="filled")

    @callback(
        Output('sync-feedback', 'children', allow_duplicate=True),
        Input('btn-update-wallets', 'n_clicks'),
        State('input-crypto-wallets', 'value'),
        prevent_initial_call=True
    )
    def save_wallet_balances(n_clicks, wallet_text):
        if not n_clicks: return dash.no_update
        from core.database import set_setting
        set_setting('crypto_wallets', wallet_text if wallet_text else "")
        return dmc.Alert("Crypto wallet balances updated successfully.", color="teal", variant="filled")

    @app.callback(
        Output('sync-feedback', 'children', allow_duplicate=True),
        Input('btn-update-cash', 'n_clicks'),
        State('input-schwab-cash', 'value'),
        State('input-kraken-cash', 'value'),
        prevent_initial_call=True
    )
    def save_cash_balances(n_clicks, schwab_cash, kraken_cash):
        if not n_clicks: return dash.no_update
        set_setting('schwab_cash', schwab_cash if schwab_cash else 0)
        set_setting('kraken_cash', kraken_cash if kraken_cash else 0)
        return dmc.Alert("Cash balances updated successfully.", color="teal", variant="filled")