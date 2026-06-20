import os
import requests
import pandas as pd
import yfinance as yf
from typing import List, Dict, Optional
import argparse

NSE_EQUITY_LIST_URL = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"

# Fallback list of top Nifty 50 companies in case the network download fails
NIFTY_50_FALLBACK = [
    {"SYMBOL": "RELIANCE", "NAME OF COMPANY": "Reliance Industries Limited"},
    {"SYMBOL": "TCS", "NAME OF COMPANY": "Tata Consultancy Services Limited"},
    {"SYMBOL": "HDFCBANK", "NAME OF COMPANY": "HDFC Bank Limited"},
    {"SYMBOL": "ICICIBANK", "NAME OF COMPANY": "ICICI Bank Limited"},
    {"SYMBOL": "INFY", "NAME OF COMPANY": "Infosys Limited"},
    {"SYMBOL": "BHARTIARTL", "NAME OF COMPANY": "Bharti Airtel Limited"},
    {"SYMBOL": "SBIN", "NAME OF COMPANY": "State Bank of India"},
    {"SYMBOL": "LICI", "NAME OF COMPANY": "Life Insurance Corporation of India"},
    {"SYMBOL": "ITC", "NAME OF COMPANY": "ITC Limited"},
    {"SYMBOL": "HINDUNILVR", "NAME OF COMPANY": "Hindustan Unilever Limited"},
    {"SYMBOL": "LT", "NAME OF COMPANY": "Larsen & Toubro Limited"},
    {"SYMBOL": "BAJFINANCE", "NAME OF COMPANY": "Bajaj Finance Limited"},
    {"SYMBOL": "HCLTECH", "NAME OF COMPANY": "HCL Technologies Limited"},
    {"SYMBOL": "MARUTI", "NAME OF COMPANY": "Maruti Suzuki India Limited"},
    {"SYMBOL": "SUNPHARMA", "NAME OF COMPANY": "Sun Pharmaceutical Industries Limited"},
    {"SYMBOL": "ADANIENT", "NAME OF COMPANY": "Adani Enterprises Limited"},
    {"SYMBOL": "KOTAKBANK", "NAME OF COMPANY": "Kotak Mahindra Bank Limited"},
    {"SYMBOL": "TITAN", "NAME OF COMPANY": "Titan Company Limited"},
    {"SYMBOL": "ONGC", "NAME OF COMPANY": "Oil & Natural Gas Corporation Limited"},
    {"SYMBOL": "NTPC", "NAME OF COMPANY": "NTPC Limited"},
]

def download_equity_list(save_path: str = "EQUITY_L.csv") -> pd.DataFrame:
    """
    Downloads the official EQUITY_L.csv file from the NSE website.
    If it fails, returns a fallback DataFrame containing top companies.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.nseindia.com/"
    }
    
    print(f"Attempting to download NSE equity list from: {NSE_EQUITY_LIST_URL}")
    
    try:
        session = requests.Session()
        # Visit main page first to set cookies, in case they block direct downloads
        session.get("https://www.nseindia.com/", headers=headers, timeout=10)
        
        response = session.get(NSE_EQUITY_LIST_URL, headers=headers, timeout=15)
        if response.status_code == 200:
            with open(save_path, "wb") as f:
                f.write(response.content)
            df = pd.read_csv(save_path)
            # Standardize columns by stripping whitespace
            df.columns = df.columns.str.strip()
            print(f"Successfully downloaded equity list. Found {len(df)} companies.")
            return df
        else:
            print(f"Failed to download. Status code: {response.status_code}")
    except Exception as e:
        print(f"Error downloading NSE equity list: {e}")
        
    # Check if we already have a local copy
    if os.path.exists(save_path):
        try:
            print(f"Reading existing local file: {save_path}")
            df = pd.read_csv(save_path)
            df.columns = df.columns.str.strip()
            return df
        except Exception as e:
            print(f"Failed to read local file: {e}")
            
    print("Using pre-configured Nifty 50 fallback list.")
    return pd.DataFrame(NIFTY_50_FALLBACK)

def fetch_live_prices(df_companies: pd.DataFrame, limit: Optional[int] = None) -> pd.DataFrame:
    """
    Fetches the live (latest) price and daily stats for the given companies.
    Appends the '.NS' suffix for Yahoo Finance.
    """
    if limit is not None:
        df_subset = df_companies.head(limit).copy()
    else:
        df_subset = df_companies.copy()
        
    symbols = df_subset["SYMBOL"].tolist()
    # Construct yahoo symbols with .NS
    yf_symbols = [f"{sym}.NS" for sym in symbols]
    
    print(f"Fetching data for {len(yf_symbols)} tickers from Yahoo Finance...")
    
    try:
        # Download historical data for last 5 days to ensure we get at least 2 trading days
        # (helpful over weekends/holidays)
        data = yf.download(yf_symbols, period="5d", group_by="ticker", progress=False)
    except Exception as e:
        print(f"Error fetching data from Yahoo Finance: {e}")
        return pd.DataFrame()
        
    results = []
    
    for idx, row in df_subset.iterrows():
        symbol = row["SYMBOL"]
        company_name = row.get("NAME OF COMPANY", row.get("NAME", "Unknown"))
        series = row.get("SERIES", "EQ")
        yf_symbol = f"{symbol}.NS"
        
        # Initialize default values
        current_price = None
        prev_close = None
        change = None
        change_pct = None
        high = None
        low = None
        volume = None
        
        try:
            if len(yf_symbols) == 1:
                # If only one symbol was downloaded, pandas returns a flat DataFrame
                ticker_df = data
            else:
                ticker_df = data[yf_symbol]
                
            # Drop rows with all NaN
            ticker_df = ticker_df.dropna(how='all')
            
            if not ticker_df.empty and len(ticker_df) >= 1:
                # Latest row
                latest_row = ticker_df.iloc[-1]
                current_price = float(latest_row["Close"])
                high = float(latest_row["High"])
                low = float(latest_row["Low"])
                volume = int(latest_row["Volume"])
                
                # Get previous close for change calculation
                if len(ticker_df) >= 2:
                    prev_close = float(ticker_df.iloc[-2]["Close"])
                else:
                    # Fallback to Open if we only have one row
                    prev_close = float(latest_row["Open"])
                    
                change = current_price - prev_close
                change_pct = (change / prev_close) * 100 if prev_close else 0.0
                
        except Exception as e:
            # Ticker might not exist or failed to download
            pass
            
        results.append({
            "Symbol": symbol,
            "Company Name": company_name,
            "Series": series,
            "Current Price (INR)": round(current_price, 2) if current_price is not None else None,
            "Prev Close (INR)": round(prev_close, 2) if prev_close is not None else None,
            "Change (INR)": round(change, 2) if change is not None else None,
            "Change (%)": round(change_pct, 2) if change_pct is not None else None,
            "Day High (INR)": round(high, 2) if high is not None else None,
            "Day Low (INR)": round(low, 2) if low is not None else None,
            "Volume": volume if volume is not None else None,
        })
        
    return pd.DataFrame(results)

def main():
    parser = argparse.ArgumentParser(description="Fetch live prices of NSE listed companies.")
    parser.add_argument("--limit", type=int, default=10, help="Limit the number of companies to fetch (default: 10)")
    parser.add_argument("--output-csv", type=str, default="nse_prices.csv", help="Path to save CSV output")
    parser.add_argument("--output-xlsx", type=str, default="nse_prices.xlsx", help="Path to save Excel output")
    args = parser.parse_args()
    
    # 1. Download/load equity list
    df_companies = download_equity_list()
    
    # 2. Fetch prices
    df_prices = fetch_live_prices(df_companies, limit=args.limit)
    
    if not df_prices.empty:
        # 3. Export data
        df_prices.to_csv(args.output_csv, index=False)
        print(f"Saved CSV file to {args.output_csv}")
        
        try:
            df_prices.to_excel(args.output_xlsx, index=False)
            print(f"Saved Excel file to {args.output_xlsx}")
        except Exception as e:
            print(f"Error saving to Excel (make sure openpyxl is installed): {e}")
            
        # Display sample output
        print("\nSample Output:")
        print(df_prices.head(10).to_string())
    else:
        print("No stock data fetched.")

if __name__ == "__main__":
    main()
