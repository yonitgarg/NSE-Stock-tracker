import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime
import io

# Import local helper functions
from nse_tracker import download_equity_list, fetch_live_prices, NIFTY_50_FALLBACK

# Page config
st.set_page_config(
    page_title="NSE Stock Price Tracker Model",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for premium styling
st.markdown("""
<style>
    /* Main app styles */
    .main {
        background-color: #0e1117;
        color: #ffffff;
    }
    
    /* Headers styling */
    h1 {
        font-family: 'Outfit', 'Inter', sans-serif;
        font-weight: 800;
        background: linear-gradient(90deg, #3b82f6 0%, #10b981 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 20px;
    }
    
    /* Metrics panel */
    .metric-card {
        background-color: #1e293b;
        border-radius: 10px;
        padding: 15px;
        border: 1px solid #334155;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }
    
    /* Footer */
    .footer {
        position: fixed;
        left: 0;
        bottom: 0;
        width: 100%;
        background-color: #0f172a;
        color: #94a3b8;
        text-align: center;
        padding: 10px 0;
        font-size: 12px;
        border-top: 1px solid #1e293b;
        z-index: 100;
    }
    
    /* Button micro-animations */
    div.stButton > button:first-child {
        background-color: #2563eb;
        color: white;
        border-radius: 8px;
        border: none;
        padding: 8px 20px;
        font-weight: 600;
        transition: all 0.3s ease;
        box-shadow: 0 4px 6px -1px rgba(37, 99, 235, 0.2);
    }
    div.stButton > button:first-child:hover {
        background-color: #1d4ed8;
        transform: translateY(-2px);
        box-shadow: 0 10px 15px -3px rgba(37, 99, 235, 0.3);
    }
    div.stButton > button:first-child:active {
        transform: translateY(0);
    }
</style>
""", unsafe_allow_html=True)

# App Header
st.title("📊 NSE Live Stock Price Tracker")
st.markdown("An automated financial model to fetch, analyze, and download live stock prices of NSE-listed companies.")

# Sidebar Configuration
st.sidebar.header("⚙️ Configuration")

# Selection between Nifty 50 and Full list
list_type = st.sidebar.radio(
    "Choose Company Database Source:",
    ["Nifty 50 (Fast/Top Companies)", "Full NSE Securities List (1900+ Companies)"]
)

st.sidebar.markdown("---")

# Fetch data options
if list_type == "Nifty 50 (Fast/Top Companies)":
    # Load fallback nifty 50
    df_base = pd.DataFrame(NIFTY_50_FALLBACK)
    st.sidebar.info("Using pre-loaded Nifty 50 companies directory.")
else:
    with st.spinner("Downloading full NSE listed securities list (EQUITY_L.csv)..."):
        df_base = download_equity_list("EQUITY_L.csv")
    st.sidebar.success(f"Loaded {len(df_base)} companies from NSE.")

# Check columns
if "SYMBOL" not in df_base.columns:
    # Just in case column names are different
    df_base = pd.DataFrame(NIFTY_50_FALLBACK)

# User search / filter list
all_symbols = df_base["SYMBOL"].tolist()

# Search filter inside sidebar
st.sidebar.subheader("🔍 Stock Selection")
select_mode = st.sidebar.selectbox("Selection Mode:", ["Fetch All in Database", "Select Custom Stocks"])

selected_symbols = []
if select_mode == "Select Custom Stocks":
    selected_symbols = st.sidebar.multiselect(
        "Search & Select Stocks:",
        options=all_symbols,
        default=all_symbols[:5] if len(all_symbols) >= 5 else all_symbols
    )
else:
    max_limit = st.sidebar.number_input(
        "Limit fetch to top N companies:",
        min_value=1,
        max_value=len(all_symbols),
        value=min(50, len(all_symbols)),
        help="Fetching all 1900+ companies might take a while. We recommend a limit for quick loading."
    )
    selected_symbols = all_symbols[:int(max_limit)]

# Button to fetch prices
fetch_button = st.sidebar.button("🔄 Fetch Live Prices", use_container_width=True)

# Main logic
# If data is not yet fetched, fetch top 10 on start
if 'fetched_data' not in st.session_state or fetch_button:
    with st.spinner("Fetching live stock prices from Yahoo Finance..."):
        # Subset df_base for selected symbols
        df_subset = df_base[df_base["SYMBOL"].isin(selected_symbols)].copy()
        
        # If selection list is empty, default to top 10
        if df_subset.empty:
            df_subset = df_base.head(10).copy()
            
        df_prices = fetch_live_prices(df_subset)
        
        # Save to session state
        st.session_state.fetched_data = df_prices
        st.session_state.last_updated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

df_prices = st.session_state.fetched_data
last_updated = st.session_state.last_updated

# Top Metrics Panel
st.markdown("### 📈 Market Insights")
m_col1, m_col2, m_col3, m_col4 = st.columns(4)

# Calculate stats
valid_prices = df_prices[df_prices["Current Price (INR)"].notna() & (df_prices["Current Price (INR)"] != "N/A")]
if not valid_prices.empty:
    # Convert types for math
    valid_prices = valid_prices.copy()
    valid_prices["Current Price (INR)"] = pd.to_numeric(valid_prices["Current Price (INR)"])
    valid_prices["Change (%)"] = pd.to_numeric(valid_prices["Change (%)"], errors='coerce')
    valid_prices["Change (INR)"] = pd.to_numeric(valid_prices["Change (INR)"], errors='coerce')
    
    top_gainer_row = valid_prices.loc[valid_prices["Change (%)"].idxmax()] if not valid_prices["Change (%)"].isna().all() else None
    top_loser_row = valid_prices.loc[valid_prices["Change (%)"].idxmin()] if not valid_prices["Change (%)"].isna().all() else None
    avg_change = valid_prices["Change (%)"].mean()
else:
    top_gainer_row, top_loser_row, avg_change = None, None, 0.0

with m_col1:
    st.markdown(
        f'<div class="metric-card">'
        f'<div style="color: #94a3b8; font-size: 14px;">Total Tracked Stocks</div>'
        f'<div style="font-size: 24px; font-weight: 700; color: #3b82f6;">{len(df_prices)}</div>'
        f'<div style="color: #64748b; font-size: 12px;">Last update: {last_updated}</div>'
        f'</div>',
        unsafe_allow_html=True
    )

with m_col2:
    color = "#10b981" if avg_change >= 0 else "#ef4444"
    sign = "+" if avg_change >= 0 else ""
    st.markdown(
        f'<div class="metric-card">'
        f'<div style="color: #94a3b8; font-size: 14px;">Average List Change</div>'
        f'<div style="font-size: 24px; font-weight: 700; color: {color};">{sign}{avg_change:.2f}%</div>'
        f'<div style="color: #64748b; font-size: 12px;">Equally weighted</div>'
        f'</div>',
        unsafe_allow_html=True
    )

with m_col3:
    if top_gainer_row is not None:
        g_name = top_gainer_row["Symbol"]
        g_val = top_gainer_row["Change (%)"]
        st.markdown(
            f'<div class="metric-card">'
            f'<div style="color: #94a3b8; font-size: 14px;">Top Gainer</div>'
            f'<div style="font-size: 24px; font-weight: 700; color: #10b981;">{g_name} (+{g_val:.2f}%)</div>'
            f'<div style="color: #64748b; font-size: 12px;">Price: ₹{top_gainer_row["Current Price (INR)"]:.2f}</div>'
            f'</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="metric-card">'
            '<div style="color: #94a3b8; font-size: 14px;">Top Gainer</div>'
            '<div style="font-size: 24px; font-weight: 700; color: #10b981;">N/A</div>'
            '<div style="color: #64748b; font-size: 12px;">No price data</div>'
            '</div>',
            unsafe_allow_html=True
        )

with m_col4:
    if top_loser_row is not None:
        l_name = top_loser_row["Symbol"]
        l_val = top_loser_row["Change (%)"]
        st.markdown(
            f'<div class="metric-card">'
            f'<div style="color: #94a3b8; font-size: 14px;">Top Loser</div>'
            f'<div style="font-size: 24px; font-weight: 700; color: #ef4444;">{l_name} ({l_val:.2f}%)</div>'
            f'<div style="color: #64748b; font-size: 12px;">Price: ₹{top_loser_row["Current Price (INR)"]:.2f}</div>'
            f'</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="metric-card">'
            '<div style="color: #94a3b8; font-size: 14px;">Top Loser</div>'
            '<div style="font-size: 24px; font-weight: 700; color: #ef4444;">N/A</div>'
            '<div style="color: #64748b; font-size: 12px;">No price data</div>'
            '</div>',
            unsafe_allow_html=True
        )

st.markdown("<br>", unsafe_allow_html=True)

# Main layout split into two columns
col_left, col_right = st.columns([3, 2])

with col_left:
    st.markdown("### 📋 Stock Price Table")
    
    # Live Search / Filter in Table
    search_query = st.text_input("🔍 Filter results table by symbol or company name:")
    
    df_filtered = df_prices.copy()
    if search_query:
        df_filtered = df_filtered[
            df_filtered["Symbol"].str.contains(search_query, case=False, na=False) |
            df_filtered["Company Name"].str.contains(search_query, case=False, na=False)
        ]
        
    # Render table nicely
    st.dataframe(
        df_filtered,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Symbol": st.column_config.TextColumn("Symbol", help="NSE stock ticker symbol"),
            "Company Name": st.column_config.TextColumn("Company Name"),
            "Series": st.column_config.TextColumn("Series"),
            "Current Price (INR)": st.column_config.NumberColumn("Current Price (INR)", format="₹%.2f"),
            "Prev Close (INR)": st.column_config.NumberColumn("Prev Close (INR)", format="₹%.2f"),
            "Change (INR)": st.column_config.NumberColumn("Change (INR)", format="₹%.2f"),
            "Change (%)": st.column_config.NumberColumn("Change (%)", format="%.2f%%"),
            "Day High (INR)": st.column_config.NumberColumn("Day High (INR)", format="₹%.2f"),
            "Day Low (INR)": st.column_config.NumberColumn("Day Low (INR)", format="₹%.2f"),
            "Volume": st.column_config.NumberColumn("Volume", format="%d")
        }
    )
    
    # Download actions
    st.markdown("#### 📥 Download Price Sheet")
    dl_col1, dl_col2, _ = st.columns([1, 1, 2])
    
    # Prepare CSV
    csv_data = df_prices.to_csv(index=False).encode('utf-8')
    with dl_col1:
        st.download_button(
            label="Download CSV",
            data=csv_data,
            file_name=f"nse_prices_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )
        
    # Prepare Excel
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
        df_prices.to_excel(writer, index=False, sheet_name="NSE Prices")
    excel_data = excel_buffer.getvalue()
    with dl_col2:
        st.download_button(
            label="Download Excel (XLSX)",
            data=excel_data,
            file_name=f"nse_prices_{datetime.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

with col_right:
    st.markdown("### 📊 Historical Price Chart")
    
    # Ticker for visualization
    valid_symbols = df_prices["Symbol"].tolist()
    if valid_symbols:
        selected_chart_sym = st.selectbox(
            "Select stock to view historical trend:",
            options=valid_symbols,
            index=0
        )
        
        period_choice = st.selectbox(
            "Choose Time Period:",
            options=["1mo", "3mo", "6mo", "1y", "5y", "5d"],
            index=0
        )
        
        with st.spinner(f"Loading chart for {selected_chart_sym}..."):
            yf_sym = f"{selected_chart_sym}.NS"
            try:
                hist_data = yf.Ticker(yf_sym).history(period=period_choice)
                if not hist_data.empty:
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=hist_data.index,
                        y=hist_data['Close'],
                        mode='lines',
                        name='Close Price',
                        line=dict(color='#3b82f6', width=2.5)
                    ))
                    
                    fig.update_layout(
                        title=f"{selected_chart_sym} - Close Price (INR) over {period_choice}",
                        xaxis_title="Date",
                        yaxis_title="Close Price (INR)",
                        template="plotly_dark",
                        paper_bgcolor="#1e293b",
                        plot_bgcolor="#1e293b",
                        margin=dict(l=40, r=40, t=50, b=40),
                        hovermode="x unified"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.warning(f"No historical data found for {selected_chart_sym} over this period.")
            except Exception as e:
                st.error(f"Error loading historical chart: {e}")
    else:
        st.info("No stocks available for charting. Please fetch data.")

# Footer info
st.markdown("""
<div class="footer">
    Model developed for Simple Project 1 • NSE Price Tracker Model • © 2026
</div>
""", unsafe_allow_html=True)
