import yfinance as yf
def get_live_price(ticker, asset_class="Stock"):
    try:
        # Format crypto tickers for Yahoo Finance (e.g., BTC to BTC-USD).
        if asset_class.lower() == 'crypto' and "-USD" not in ticker.upper():
            query_ticker = f"{ticker.upper()}-USD"
        else:
            query_ticker = ticker.upper()

        ticker_obj = yf.Ticker(query_ticker)
        
        # Fetch current price.
        todays_data = ticker_obj.history(period='1d')
        if not todays_data.empty:
            return float(todays_data['Close'].iloc[-1])
            
        return 0.0
    except Exception as e:
        print(f"Error fetching live price for {ticker}: {e}")
        return 0.0

def calculate_crypto_wallet_fiat(wallet_text):
    if not wallet_text or not str(wallet_text).strip():
        return {}
    
    fiat_balances = {}
    lines = str(wallet_text).strip().split("\n")
    
    for line in lines:
        if ":" not in line:
            continue
            
        parts = line.split(":")
        ticker = parts[0].strip().upper()
        
        try:
            amount = float(parts[1].strip())
            if amount > 0:
                live_price = get_live_price(ticker, asset_class="crypto")
                fiat_balances[ticker] = amount * live_price
        except ValueError:
            continue
            
    return fiat_balances