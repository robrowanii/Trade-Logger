import pandas as pd
from difflib import get_close_matches
import re
from pathlib import Path
from typing import Dict, List, Tuple
import io

# ====================== CORE CONFIG ======================
BROKER_CONFIGS: Dict[str, Dict[str, List[str]]] = {
    "schwab": {
        "date": ["Date", "Time"],
        "symbol": ["Symbol"],
        "side": ["Action"],
        "quantity": ["Quantity"],
        "price": ["Price"],
        "fee": ["Fees & Comm", "Commission"]
    },
    "kraken": {
        "date": ["time"],
        "symbol": ["asset", "pair"],
        "side": ["type"], 
        "quantity": ["amount", "vol", "volume"],
        "price": ["price"],
        "fee": ["fee"]
    },
    "binance": { 
        "date": ["UTC_Time", "Date", "Time", "Timestamp", "Trade Time"],
        "symbol": ["Coin", "Symbol", "Market", "Pair"],
        "side": ["Operation", "Buy/Sell", "Side", "Type", "Action"],
        "quantity": ["Change", "Quantity", "Amount", "Qty"],
        "price": ["Price"],
        "fee": ["Fee", "Fees", "Commission", "Remark"],
        "description": ["Remark", "Description", "Notes"]
    },
    "tastytrade": {  
        "date": ["Date", "Date/Time", "Transaction Date", "Execution Time"],
        "symbol": ["Symbol", "Root Symbol", "Underlying Symbol"],
        "side": ["Action", "Buy/Sell", "Type"],
        "quantity": ["Quantity"],
        "price": ["Price", "Average Price"],
        "fee": ["Commissions", "Fees"],
        "description": ["Description"],
        "instrument": ["Instrument Type", "Type"]
    },
    "coinbase": {  
        "date": ["Timestamp", "Date"],
        "symbol": ["Asset", "Currency"],
        "side": ["Transaction Type"],
        "quantity": ["Quantity Transacted", "Amount"],
        "price": ["USD Spot Price at Transaction", "Spot Price at Transaction"],
        "fee": ["USD Fees", "Fees"],
        "description": ["Notes"]
    },
    "webull": {  
        "date": ["Date"],
        "symbol": ["Symbol"],
        "side": ["Side", "Action"],
        "quantity": ["Quantity"],
        "price": ["Price"],
        "fee": ["Fee", "Commission"]  
    },
    "okx": {  
        "date": ["Date"],
        "symbol": ["Market"],
        "side": ["Type"],
        "quantity": ["Amount"],
        "price": ["Price"],
        "fee": ["Fee"]
    },
    "bybit": {  
        "date": ["Trade Time", "Time", "UTC Time", "Trade Time(UTC+0)"],
        "symbol": ["Symbol", "Contracts"],
        "side": ["Side", "Direction", "Closing Direction"],
        "quantity": ["Qty", "Quantity"],
        "price": ["Price", "Entry Price", "Exit Price"],
        "fee": ["Fee"]
    },
    "cryptocom": {  
        "date": ["Timestamp", "Date", "Time"],
        "symbol": ["Currency", "Asset"],
        "side": ["Transaction Kind", "Type"],
        "quantity": ["Amount", "Quantity"],
        "fee": ["Fee"]
    },
    "oanda": {  
        "date": ["Transaction Date", "Date"],
        "symbol": ["Instrument"],
        "side": ["Type", "Transaction Type"],
        "quantity": ["Units"],
        "price": ["Price"],
        "fee": ["Commission"],
        "pl": ["P/L"]
    },
    "mt4_mt5": {  
        "date_open": ["Open Time", "Open Date/Time"],
        "date_close": ["Close Time", "Close Date/Time"],
        "symbol": ["Symbol", "Item"],
        "side": ["Type"],
        "quantity": ["Volume", "Lots", "Size"],
        "price_open": ["Open Price"],
        "price_close": ["Close Price"],
        "fee": ["Commission", "Swap"],
        "pl": ["Profit"]
    },
    "ibkr": {  
        "date": ["Trade Date", "Date/Time"],
        "symbol": ["Symbol"],
        "side": ["Action", "Buy/Sell"],
        "quantity": ["Quantity"],
        "price": ["Price"],
        "fee": ["Commission"],
        "order_id": ["Order ID", "Exec ID"]
    },
    "robinhood": {
        "date": ["Date"],
        "symbol": ["Symbol"],
        "side": ["Action", "Type"],
        "quantity": ["Quantity"],
        "price": ["Price"],
        "fee": ["Fees"]
    },
    "ninjatrader": {
        "date": ["Time", "Execution Time"],
        "symbol": ["Market", "Instrument"],
        "side": ["Action"],
        "quantity": ["Qty"],
        "price": ["Price"]
    },
    "ctrader": {  
        "date_open": ["Open Time"],
        "date_close": ["Close Time"],
        "symbol": ["Symbol"],
        "side": ["Direction"],
        "quantity": ["Volume"],
        "price_open": ["Open Price"],
        "price_close": ["Close Price"],
        "fee": ["Commission", "Swap"],
        "pl": ["P/L"]
    },
    "generic": {
        "date": ["Date", "Time", "Timestamp", "Transaction Date"],
        "symbol": ["Symbol", "Instrument", "Ticker", "Pair", "Market"],
        "side": ["Side", "Action", "Buy/Sell", "Type", "Direction"],
        "quantity": ["Quantity", "Qty", "Volume", "Lots", "Amount", "Units"],
        "price": ["Price", "Average Price", "Entry Price", "Open Price"],
        "fee": ["Fee", "Fees", "Commission", "Commissions"]
    }
}

DEFAULT_CONFIG = BROKER_CONFIGS["generic"]

# --- SMART CSV READER ---
def smart_read_csv(file_obj) -> pd.DataFrame:
    """Identifies CSV header row, bypassing extraneous broker data."""
    file_obj.seek(0)
    lines = file_obj.readlines()
    file_obj.seek(0)
    
    header_idx = 0
    for i, line in enumerate(lines[:30]):
        try:
            line_str = line.decode("utf-8").lower()
        except AttributeError:
            line_str = str(line).lower()
            
        # Look for a combination of standard financial column names
        if ("symbol" in line_str or "action" in line_str or "asset" in line_str or "type" in line_str) and \
           ("price" in line_str or "quantity" in line_str or "amount" in line_str or "qty" in line_str):
            header_idx = i
            break
            
    return pd.read_csv(file_obj, skiprows=header_idx, dtype=str)

# ====================== DETECTION ======================
def detect_broker(df: pd.DataFrame, filename: str = "") -> str:
    fname = Path(filename).name.lower() if filename else ""

    if "schwab" in fname or "individual_" in fname: return "schwab"
    if "kraken" in fname or "ledger" in fname: return "kraken"
    if any(x in fname for x in ["binance", "bnb"]): return "binance"
    if any(x in fname for x in ["tasty", "tastyworks", "apex"]): return "tastytrade"
    if "coinbase" in fname: return "coinbase"
    if "webull" in fname: return "webull"
    if "okx" in fname: return "okx"
    if "bybit" in fname: return "bybit"
    if any(x in fname for x in ["crypto.com", "cryptocom"]): return "cryptocom"
    if "oanda" in fname: return "oanda"
    if any(x in fname for x in ["mt4", "mt5", "metatrader"]): return "mt4_mt5"
    if any(x in fname for x in ["ibkr", "interactive", "flex"]): return "ibkr"
    if "robinhood" in fname: return "robinhood"
    if "ninja" in fname: return "ninjatrader"
    if "ctrader" in fname: return "ctrader"

    col_set = {str(c).strip().lower() for c in df.columns}
    best_broker, best_score = "unknown", 0

    for broker, cfg in BROKER_CONFIGS.items():
        score = 0
        for possibles in cfg.values():
            for p in possibles:
                matches = get_close_matches(p.lower(), col_set, n=1, cutoff=0.75)
                if matches:
                    score += 1
                    break
        if score > best_score:
            best_score, best_broker = score, broker

    return best_broker if best_score >= 2 else "unknown" 

# --- BROKER DATA SCRUBBER ---
def scrub_broker_weirdness(df: pd.DataFrame, broker: str) -> pd.DataFrame:
    if "side" not in df.columns: return df
    
    # --- SCHWAB DATA CLEANUP ---
    if broker == "schwab":
        valid_sides = ["buy", "sell", "buy to open", "sell to close", "sell to open", "buy to close", "short", "cover", "sell short", "expire", "expired"]
        df = df[df["side"].astype(str).str.lower().isin(valid_sides)]
        
    # --- KRAKEN DATA CLEANUP ---
    if broker == "kraken":
        valid_sides = ["buy", "sell"]
        df = df[df["side"].astype(str).str.lower().isin(valid_sides)]

    # --- GLOBAL CURRENCY CLEANUP ---
    if "symbol" in df.columns:
        df["symbol"] = df["symbol"].str.replace(r"(USDT|USDC|BUSD)$", "", regex=True)
        df["symbol"] = df["symbol"].str.replace(r"-USD$", "", regex=True)
        
        fiat_currencies = {
            "USD", "EUR", "GBP", "JPY", "AUD", "NZD", "CAD", "CHF", 
            "CNY", "HKD", "SGD", "INR", "MXN", "PHP", "IDR", "ZAR", 
            "TRY", "BRL", "RUB", "KRW", "SEK", "NOK", "DKK", "PLN", "THB"
        }
        
        df["symbol"] = df["symbol"].str.replace("/", "", regex=False)
        
        def is_forex_pair(sym):
            sym = str(sym).strip().upper()
            if len(sym) == 6 and sym[:3] in fiat_currencies and sym[3:] in fiat_currencies:
                return True
            return False
            
        mask = ~df["symbol"].apply(is_forex_pair)
        df.loc[mask, "symbol"] = df.loc[mask, "symbol"].str.replace(r"USD$", "", regex=True)

    if broker == "tastytrade" and "symbol" in df.columns:
        df["symbol"] = df["symbol"].str.replace(r"\\s+", " ", regex=True)
            
    return df

# ====================== NORMALIZATION ======================
def normalize_trade_log(df: pd.DataFrame, broker: str, file_tz: str = "UTC") -> pd.DataFrame:
    cfg = BROKER_CONFIGS.get(broker, DEFAULT_CONFIG)
    rename_map = {}
    claimed_csv_cols = set() 
    
    for std_field, possibles in cfg.items():
        for col in df.columns:
            if col in claimed_csv_cols: continue 
            if str(col).strip().lower() in [p.lower() for p in possibles]:
                rename_map[col] = std_field
                claimed_csv_cols.add(col)
                break 

    df = df.rename(columns=rename_map)
    
    for c in list(cfg.keys()):
        if c not in df.columns: df[c] = None

    if "date" in df.columns and "time" in df.columns:
        df["date"] = df["date"].astype(str) + " " + df["time"].astype(str)
        df = df.drop(columns=["time"], errors='ignore') 

    for date_col in ["date", "date_open", "date_close"]:
        if date_col in df.columns:
            df[date_col] = pd.to_datetime(df[date_col], format='mixed', errors='coerce')
            if df[date_col].dt.tz is None:
                df[date_col] = df[date_col].dt.tz_localize(file_tz, ambiguous='NaT', nonexistent='NaT')
            df[date_col] = df[date_col].dt.tz_convert("UTC").dt.tz_localize(None)
            
    # --- DATA CLEANUP ---
    if "quantity" in df.columns: 
        df["quantity"] = df["quantity"].astype(str).str.replace(r'[$,]', '', regex=True)
        df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").abs().round(6)
        
    if "price" in df.columns: 
        df["price"] = df["price"].astype(str).str.replace(r'[$,]', '', regex=True)
        df["price"] = pd.to_numeric(df["price"], errors="coerce")
        
    if "fee" in df.columns: 
        df["fee"] = df["fee"].astype(str).str.replace(r'[$,]', '', regex=True)
        df["fee"] = pd.to_numeric(df["fee"], errors="coerce").fillna(0)
    
    if "side" in df.columns: df["side"] = df["side"].astype(str).str.upper()

    df = df.dropna(how="all").reset_index(drop=True)
    df["broker"] = broker.upper()
    
    df = scrub_broker_weirdness(df, broker)
    
    schema_map = {"date": "Date", "date_close": "Date", "symbol": "Symbol", "side": "Action", "quantity": "Quantity", "price": "Price", "price_close": "Price", "fee": "Fees", "broker": "Broker"}
    df = df.rename(columns=schema_map)
    
    # Asset classification.
    def final_classify(row):
        sym = str(row.get('Symbol', '')).upper()
        broker = str(row.get('Broker', '')).upper()
        
        # Crypto asset identification.
        crypto_coins = ['BTC', 'ETH', 'SOL', 'DOGE', 'XRP', 'PYUSD', 'FLR', 'PEPE', 'SHIB']
        if any(coin in sym for coin in crypto_coins) or broker == 'KRAKEN':
            return 'Crypto'
            
        # Options asset identification.
        if len(sym) > 10:
            return 'Options'
            
        return 'Stock'
    df['Asset_Type'] = df.apply(final_classify, axis=1)
        
    return df

# --- TRADE STITCHER (FIFO) ---
def stitch_trades(df: pd.DataFrame) -> pd.DataFrame:
    """Matches open and close trade actions using a FIFO algorithm."""
    if df.empty:
        return pd.DataFrame()

    # Sort trades chronologically.
    df = df.sort_values('Date').reset_index(drop=True)
    
    open_positions = {} 
    stitched_records = []

    for _, row in df.iterrows():
        sym = str(row['Symbol']).upper()
        action = str(row['Action']).upper()
        qty = float(row.get('Quantity', 0))
        price = float(row.get('Price', 0))
        date = row['Date']
        asset_type = str(row.get('Asset_Type', 'Stock'))
        broker = str(row.get('Broker', 'Unknown'))

        # Standardize trade actions.
        is_open = action in ['BUY', 'BUY TO OPEN', 'SELL SHORT', 'SELL TO OPEN']
        is_close = action in ['SELL', 'SELL TO CLOSE', 'BUY TO COVER', 'BUY TO CLOSE']
        
        # Determine trade direction from open action.
        direction = "Short" if action in ['SELL SHORT', 'SELL TO OPEN'] else "Long"

        if sym not in open_positions:
            open_positions[sym] = []

        if is_open:
            open_positions[sym].append({
                'entry_date': date, 'entry_price': price, 'qty': qty, 
                'direction': direction, 'asset': asset_type, 'broker': broker
            })
            
        elif is_close:
            if len(open_positions[sym]) > 0:
                open_trade = open_positions[sym].pop(0)
                
                # Apply options contract multiplier.
                multiplier = 100 if open_trade['asset'] == 'Options' else 1
                
                if open_trade['direction'] == 'Long':
                    net_pnl = (price - open_trade['entry_price']) * qty * multiplier
                else:
                    net_pnl = (open_trade['entry_price'] - price) * qty * multiplier

                stitched_records.append({
                    'Symbol': sym,
                    'Asset_Type': open_trade['asset'],
                    'Direction': open_trade['direction'],
                    'Quantity': qty,
                    'Entry_Price': open_trade['entry_price'],
                    'Exit_Price': price,
                    'Net_PNL': net_pnl,
                    'Entry_Date': open_trade['entry_date'],
                    'Exit_Date': date,
                    'Broker': open_trade['broker']
                })

    return pd.DataFrame(stitched_records)
