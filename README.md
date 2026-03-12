# 📈 Local Trading Journal & Analytics Terminal

A privacy-first, fully local trading journal and analytics dashboard built with Python and Plotly Dash. Designed for institutional-grade trade tracking, this terminal ingests raw broker exports, enriches trade data with psychological metrics, and visualizes statistical edge without ever sending personal financial data to the cloud.

## 🚀 Key Features

* **Multi-Broker Ingestion Engine:** Automatically normalizes complex, unstructured CSV exports from Schwab (options/equities) and Kraken (cryptocurrency) into a standardized SQLite ledger.
* **Live Market Data Integration:** Fetches real-time pricing via Yahoo Finance with intelligent auto-formatting for crypto pairs to calculate dynamic open PnL.
* **Advanced Options Handling:** Supports multi-leg options structures (e.g., Iron Condors) via a Net Premium method, safely bypassing live-pricing skew to maintain accurate win-rate metrics.
* **Psychological Trade Lab:** Cross-references profitability against self-reported pre-trade emotions and playbook setups to visually identify behavioral leaks and true edge.
* **Dynamic Command Center:** Calculates real-time margin utilization and free cash flow across multiple brokerages in a single consolidated view.

## 🛠️ Architecture & Tech Stack

* **Frontend:** Plotly Dash, Dash Mantine Components (Modern, responsive UI with custom theming)
* **Backend:** Python, Pandas (Heavy data pipeline processing and sanitization)
* **Database:** SQLite3 (Fully local, air-gapped financial ledger)
* **APIs Integration:** `yfinance` 

## 🔒 Privacy-First Design
This application was intentionally designed as an offline-first tool. All financial ledgers (`*.db`) and API credentials are aggressively explicitly ignored via `.gitignore` to ensure zero leakage of personal trading history or wallet balances to public repositories.