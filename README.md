# 📊 NSE Stock Price Tracker Model

This project is a high-fidelity, interactive financial model designed to fetch the latest stock prices of companies listed on the National Stock Exchange (NSE) of India and export them to Excel or CSV formats. 

It provides both an **automated background script** and a **premium interactive web dashboard** to make analyzing stock prices simple and visually stunning.

---

## Features

- **Automated Securities Directory**: Automatically fetches the official up-to-date listed company registry (`EQUITY_L.csv`) directly from the NSE archives.
- **Smart Fallback System**: If the official NSE website is offline or blocks the request, the model seamlessly falls back to a pre-defined list of top Nifty 50 companies so that the tool remains functional.
- **Fast Batch Fetching**: Uses `yfinance` to query Yahoo Finance in batches, rendering results for dozens of stocks in a few seconds.
- **Interactive Web App**: Built with Streamlit, containing:
  - Custom metrics showcasing market updates, average list changes, top gainer, and top loser.
  - Interactive search and filter capabilities to instantly search through thousands of stocks.
  - Custom stock selection modes to track only specific tickers of interest.
  - **Dynamic Price Charting**: Select any stock and time range (1 month, 6 months, 1 year, etc.) to view interactive close price trends.
  - **One-Click Downloads**: Download the live fetched list in clean, formatted CSV or Excel (.xlsx) formats instantly.

---

## Installation

Ensure you have Python 3.10+ installed. Then, follow these steps:

1. **Navigate to the project directory**:
   ```bash
   cd C:\Users\yonit\.gemini\antigravity\scratch\nse-price-tracker
   ```

2. **Install the dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

---

## How to Use the Model

### 1. Web Application (Interactive Dashboard)
To run the interactive web application, execute:
```bash
streamlit run app.py
```
This will start a local server and automatically open the dashboard in your default browser (usually at `http://localhost:8501`).

### 2. Command Line Script (Automation)
To run the automated script that fetches prices and downloads them to Excel and CSV files directly from the command line:
```bash
python nse_tracker.py --limit 10
```

#### CLI Options:
*   `--limit`: Number of companies to fetch (e.g., `--limit 50`). Default is `10`.
*   `--output-csv`: Custom output filename for CSV (default: `nse_prices.csv`).
*   `--output-xlsx`: Custom output filename for Excel (default: `nse_prices.xlsx`).

---

## Project Structure

- `app.py`: Streamlit interactive web application.
- `nse_tracker.py`: Core logic for downloading company registers, fetching live stock prices, and exporting.
- `requirements.txt`: Python dependencies list.
- `README.md`: Setup and usage instructions (this document).
- `EQUITY_L.csv`: Official security database file (auto-downloaded at run).
- `nse_prices.csv` / `nse_prices.xlsx`: Generated price sheets.
