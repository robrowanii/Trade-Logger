import os
import time
import requests
import urllib.parse
import hashlib
import hmac
import base64
from dotenv import load_dotenv

# Load API keys from .env file.
load_dotenv()
API_KEY = os.getenv("KRAKEN_API_KEY")
API_SECRET = os.getenv("KRAKEN_SECRET")

def get_kraken_signature(urlpath, data, secret):
    """Generates Kraken API cryptographic signature."""
    postdata = urllib.parse.urlencode(data)
    encoded = (str(data["nonce"]) + postdata).encode()
    message = urlpath.encode() + hashlib.sha256(encoded).digest()

    mac = hmac.new(base64.b64decode(secret), message, hashlib.sha512)
    sigdigest = base64.b64encode(mac.digest())
    return sigdigest.decode()

def fetch_live_balances():
    """Fetches live Kraken account balances."""
    if not API_KEY or not API_SECRET:
        print("ERROR: Kraken API keys not found in .env file.")
        return None

    # Generate strictly increasing nonce.
    nonce = str(int(time.time() * 1000))
    
    # Kraken API balance endpoint.

    api_endpoint = '/0/private/Balance'
    url = f"https://api.kraken.com{api_endpoint}"
    
    data = {
        "nonce": nonce
    }
    
    # Generate cryptographic signature.
    signature = get_kraken_signature(api_endpoint, data, API_SECRET)
    
    # Set API key and signature headers.
    headers = {
        "API-Key": API_KEY,
        "API-Sign": signature
    }

    try:
        response = requests.post(url, headers=headers, data=data)
        response_json = response.json()
        
        # Check for Kraken API errors.
        if response_json.get("error"):
            print(f"Kraken Error: {response_json["error"]}")
            return None
            
        return response_json.get("result", {})
        
    except Exception as e:
        print(f"Network Error: {e}")
        return None

# --- CONNECTION TEST ---
if __name__ == "__main__":
    balances = fetch_live_balances()
    
    if balances:
        for asset, amount in balances.items():
            # Convert Kraken string amounts to float.
            amount_float = float(amount)
            # Filter assets with non-zero balance.
            if amount_float > 0:
                print(f"{asset}: {amount_float}")