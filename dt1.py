import streamlit as st
import yfinance as yf
import pandas as pd

st.set_page_config(page_title="Pro Trading Screener", layout="wide")
st.title("🎯 Nifty 50 Confluence Momentum Screener")

nifty_tickers = [
    "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS", "AXISBANK.NS",
    "BAJAJ-AUTO.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS", "BEL.NS", "BHARTIARTL.NS",
    "BPCL.NS", "BRITANNIA.NS", "CIPLA.NS", "COALINDIA.NS", "DIVISLAB.NS",
    "DRREDDY.NS", "EICHERMOT.NS", "GRASIM.NS", "HCLTECH.NS", "HDFCBANK.NS",
    "HDFCLIFE.NS", "HEROMOTOCO.NS", "HINDALCO.NS", "HINDUNILVR.NS", "ICICIBANK.NS",
    "ITC.NS", "INFY.NS", "INDIGO.NS", "JSWSTEEL.NS", "KOTAKBANK.NS",
    "LT.NS", "M&M.NS", "MARUTI.NS", "NTPC.NS", "NESTLEIND.NS",
    "ONGC.NS", "POWERGRID.NS", "RELIANCE.NS", "SBILIFE.NS", "SHRIRAMFIN.NS",
    "SBIN.NS", "SUNPHARMA.NS", "TCS.NS", "TATACONSUM.NS", "TATAMOTORS.NS",
    "TATASTEEL.NS", "TECHM.NS", "TITAN.NS", "ULTRACEMCO.NS", "WIPRO.NS"
]

def calculate_metrics(df):
    if isinstance(df.columns, pd.MultiIndex): 
        df.columns = df.columns.get_level_values(0)
    df.columns = [col.capitalize() for col in df.columns]
    
    # Trends
    df['Ema_20'] = df['Close'].ewm(span=20, adjust=False).mean()
    df['Ema_100'] = df['Close'].ewm(span=100, adjust=False).mean()
    df['Vol_Avg'] = df['Volume'].rolling(window=20).mean()
    
    # Momentum
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    df['Rsi'] = 100 - (100 / (1 + (gain / loss)))
    
    # Pivot Points
    h, l, c = df['High'].iloc[-2], df['Low'].iloc[-2], df['Close'].iloc[-2]
    pp = (h + l + c) / 3
    r = h - l
    
    df['S3'], df['S2'], df['S1'] = pp-(2*r), pp-r, (2*pp)-h
    df['R1'], df['R2'], df['R3'] = (2*pp)-l, pp+r, pp+(2*r)
    return df

# Reverted back to a manual execution button trigger
if st.button("Generate Decisions"):
    results = []
    with st.spinner('Scanning Nifty 50 market trends...'):
        for ticker in nifty_tickers:
            try:
                df = yf.download(ticker, period="1y", interval="1d", progress=False)
                if df.empty or len(df) < 100: continue
                df = calculate_metrics(df)
                c = df.iloc[-1]
                
                # Logic variables
                is_uptrend = c['Ema_20'] > c['Ema_100']
                is_high_volume = c['Volume'] > (c['Vol_Avg'] * 1.1)
                rsi = float(c['Rsi'])
                price = float(c['Close'])
                
                decision, reason = "WAIT", "Neutral"
                sl, tp, r2r = None, None, None
                
                # Pivot targets
                s1, r1 = float(c['S1']), float(c['R1'])
                
                # Trigger Scenarios
                if is_uptrend and rsi < 30 and is_high_volume:
                    decision, reason = "BUY", "Uptrend + Oversold RSI + High Vol"
                    sl = s1
                    tp = r1
                    risk = price - sl
                    reward = tp - price
                    r2r = round(reward / risk, 2) if risk > 0 else "N/A (Price below SL)"
                    
                elif rsi > 70:
                    decision, reason = "SELL", "Overbought RSI"
                    sl = r1
                    tp = s1
                    risk = sl - price
                    reward = price - tp
                    r2r = round(reward / risk, 2) if risk > 0 else "N/A (Price above SL)"
                
                # Value formatting for the table
                sl_val = round(sl, 2) if sl is not None else "-"
                tp_val = round(tp, 2) if tp is not None else "-"
                r2r_val = r2r if r2r is not None else "-"
                
                results.append({
                    "Ticker": ticker, 
                    "Decision": decision, 
                    "Price": round(price, 2), 
                    "Risk:Reward": r2r_val,
                    "Target (TP)": tp_val,
                    "Stop Loss (SL)": sl_val,
                    "Reason": reason, 
                    "RSI": round(rsi, 2),
                    "EMA_20": round(float(c['Ema_20']), 2), 
                    "EMA_100": round(float(c['Ema_100']), 2),
                    "S3": round(float(c['S3']), 2), "S2": round(float(c['S2']), 2), "S1": round(s1, 2),
                    "R1": round(r1, 2), "R2": round(float(c['R2']), 2), "R3": round(float(c['R3']), 2)
                })
            except Exception: 
                continue
    
    if results:
        df_results = pd.DataFrame(results)
        
        # Clean column execution layout
        cols = ["Ticker", "Decision", "Price", "Risk:Reward", "Target (TP)", "Stop Loss (SL)", "Reason", "RSI"]
        remaining_cols = [col for col in df_results.columns if col not in cols]
        df_results = df_results[cols + remaining_cols]
        
        st.dataframe(df_results, use_container_width=True)
