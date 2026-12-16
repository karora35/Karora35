import warnings
from datetime import datetime, timezone, timedelta
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

warnings.filterwarnings("ignore")

st.set_page_config(page_title="Master v6 + Mahakaal Fib Cloud Scanner", layout="wide")

IST = timezone(timedelta(hours=5, minutes=30))
now_ist = datetime.now(IST).strftime("%d-%b-%Y %H:%M:%S IST")

st.title("Master Option Seller v6 + Mahakaal Fib [Cloud Scanner]")
st.caption(f"Last Updated: **{now_ist}** | Indices + Liquid NSE F&O Stocks (> ₹500)")

col1, col2, col3 = st.columns([1, 1, 2])
with col1:
    tf_choice = st.selectbox("Timeframe", ["15m", "5m"], index=0)
with col2:
    mode_filter = st.selectbox("Filter Signal", ["All Active Setups", "Bullish Only (SHORT PE)", "Bearish Only (SHORT CE)"])
with col3:
    st.write("")
    if st.button("🔄 Refresh Live Market Data", use_container_width=True):
        st.cache_data.clear()

INDEX_MAP = {
    "^NSEI": "NIFTY 50",
    "^NSEBANK": "BANK NIFTY",
    "^BSESN": "SENSEX"
}

FNO_WATCHLIST = [
    "^NSEI", "^NSEBANK","^BSESN",
    "DATAPATTNS.NS", "MAZDOCK.NS", "COCHINSHIP.NS", "BDL.NS", "KAYNES.NS",
    "LUPIN.NS", "SUNPHARMA.NS", "CIPLA.NS", "DRREDDY.NS", "DIVISLAB.NS",
    "INFY.NS", "HCLTECH.NS", "TCS.NS", "TECHM.NS", "KPITTECH.NS", "PERSISTENT.NS",
    "LT.NS", "SIEMENS.NS", "ABB.NS", "HAL.NS", "BEL.NS", "CUMMINSIND.NS",
    "ICICIBANK.NS", "HDFCBANK.NS", "AXISBANK.NS", "KOTAKBANK.NS", "SBIN.NS",
    "BAJFINANCE.NS", "BAJAJFINSV.NS", "CHOLAFIN.NS", "SHRIRAMFIN.NS",
    "M&M.NS", "MARUTI.NS", "BAJAJ-AUTO.NS", "TVSMOTOR.NS", "EICHERMOT.NS",
    "TRENT.NS", "TITAN.NS", "DIXON.NS", "HAVELLS.NS", "VOLTAS.NS",
    "RELIANCE.NS", "BHARTIARTL.NS", "ADANIENT.NS", "ADANIPORTS.NS", "JINDALSTEL.NS"
]

def calc_indicators(df, is_index=False):
    if df is None or len(df) < 30:
        return None
    df['Date'] = df.index.date
    df['Typical'] = (df['High'] + df['Low'] + df['Close']) / 3.0

    if is_index or df['Volume'].sum() == 0:
        # Index spot has 0 volume on Yahoo; use Typical Price as VWAP proxy
        df['VWAP'] = df['Typical']
        df['Vol_Ratio'] = 0.0
    else:
        df['VP'] = df['Typical'] * df['Volume']
        df['VWAP'] = df.groupby('Date')['VP'].cumsum() / df.groupby('Date')['Volume'].cumsum()
        df['Turnover'] = df['Close'] * df['Volume']
        df['Vol_Ratio'] = df['Turnover'] / df['Turnover'].rolling(20).mean()

    df['EMA20'] = df['Close'].ewm(span=20, adjust=False).mean()
    df['EMA20_Up'] = df['EMA20'] > df['EMA20'].shift(3)
    df['EMA20_Dn'] = df['EMA20'] < df['EMA20'].shift(3)

    high, low, close = df['High'], df['Low'], df['Close']
    plus_dm = np.where((high.diff() > -low.diff()) & (high.diff() > 0), high.diff(), 0.0)
    minus_dm = np.where((-low.diff() > high.diff()) & (-low.diff() > 0), -low.diff(), 0.0)
    tr = pd.concat([high - low, (high - close.shift(1)).abs(), (low - close.shift(1)).abs()], axis=1).max(axis=1)

    atr14 = tr.ewm(alpha=1/14, adjust=False).mean()
    plus_di = 100 * (pd.Series(plus_dm, index=df.index).ewm(alpha=1/14, adjust=False).mean() / atr14)
    minus_di = 100 * (pd.Series(minus_dm, index=df.index).ewm(alpha=1/14, adjust=False).mean() / atr14)
    dx = (abs(plus_di - minus_di) / (plus_di + minus_di).replace(0, np.nan)) * 100
    df['ADX'] = dx.ewm(alpha=1/14, adjust=False).mean()
    df['Plus_DI'] = plus_di
    df['Minus_DI'] = minus_di
    return df

@st.cache_data(ttl=60)
def run_cloud_scan(interval):
    rows = []
    data = yf.download(FNO_WATCHLIST, period="5d", interval=interval, group_by="ticker", progress=False, threads=True)

    for ticker in FNO_WATCHLIST:
        try:
            is_idx = ticker in INDEX_MAP
            df = calc_indicators(data[ticker].dropna().copy(), is_index=is_idx)
            if df is None or len(df) < 5:
                continue

            curr, prev = df.iloc[-1], df.iloc[-2]
            price = float(curr['Close'])
            if not is_idx and price < 500:
                continue

            bar_ts = df.index[-1]
            bar_ts_ist = bar_ts.astimezone(IST) if bar_ts.tzinfo is not None else bar_ts
            candle_time_str = bar_ts_ist.strftime("%d-%b %H:%M")

            today_df = df[df['Date'] == curr['Date']]
            day_open = float(today_df.iloc[0]['Open']) if len(today_df) > 0 else price
            pct_chg = ((price - day_open) / day_open) * 100

            adx = float(curr['ADX'])
            adx_rising = adx > float(prev['ADX'])
            vol_ratio = float(curr['Vol_Ratio'])

            vwap_ok_bull = True if is_idx else (price > curr['VWAP'])
            vwap_ok_bear = True if is_idx else (price < curr['VWAP'])

            bull = vwap_ok_bull and (price > curr['EMA20']) and curr['EMA20_Up'] and (adx >= 20) and (curr['Plus_DI'] > curr['Minus_DI'])
            bear = vwap_ok_bear and (price < curr['EMA20']) and curr['EMA20_Dn'] and (adx >= 20) and (curr['Minus_DI'] > curr['Plus_DI'])

            dist_ema = abs(price - curr['EMA20']) / curr['EMA20'] * 100
            recent = df.tail(25)
            sw_high, sw_low = float(recent['High'].max()), float(recent['Low'].min())
            sw_rng = sw_high - sw_low

            sym = INDEX_MAP[ticker] if is_idx else ticker.replace(".NS", "")
            vol_str = "INDEX" if is_idx else f"{vol_ratio:.1f}x"

            if bull:
                z_top, z_bot = sw_high - (sw_rng * 0.382), sw_high - (sw_rng * 0.618)
                tgt = sw_high + (sw_rng * 0.66)
                sig = "SHORT PE (READY)" if (dist_ema <= 0.65 and adx_rising) else ("BIG BUY (3x VOL)" if (not is_idx and vol_ratio >= 3.0) else "BULLISH (WAIT PB)")
                score = 4 if (is_idx and "READY" in sig) else (3 if "READY" in sig else (2 if "BIG" in sig else 1))
                rows.append({"Stock": sym, "Candle Time": candle_time_str, "Price": round(price, 2), "Day %": round(pct_chg, 2),
                             "ADX": f"{adx:.1f} (BULL {'↑' if adx_rising else '↓'})", "Vol": vol_str,
                             "Fib Pullback Zone": f"{z_bot:.1f} - {z_top:.1f}", "1.66 Target": round(tgt, 1),
                             "Action Signal": sig, "Side": "BULL", "Score": score})
            elif bear:
                z_bot, z_top = sw_low + (sw_rng * 0.382), sw_low + (sw_rng * 0.618)
                tgt = sw_low - (sw_rng * 0.66)
                sig = "SHORT CE (READY)" if (dist_ema <= 0.65 and adx_rising) else ("BIG SELL (3x VOL)" if (not is_idx and vol_ratio >= 3.0) else "BEARISH (WAIT PB)")
                score = 4 if (is_idx and "READY" in sig) else (3 if "READY" in sig else (2 if "BIG" in sig else 1))
                rows.append({"Stock": sym, "Candle Time": candle_time_str, "Price": round(price, 2), "Day %": round(pct_chg, 2),
                             "ADX": f"{adx:.1f} (BEAR {'↑' if adx_rising else '↓'})", "Vol": vol_str,
                             "Fib Pullback Zone": f"{z_bot:.1f} - {z_top:.1f}", "1.66 Target": round(tgt, 1),
                             "Action Signal": sig, "Side": "BEAR", "Score": score})
        except Exception:
            continue

    res_df = pd.DataFrame(rows)
    if not res_df.empty:
        res_df = res_df.sort_values(by=["Score", "Day %"], ascending=[False, False]).reset_index(drop=True)
    return res_df

with st.spinner("Scanning Indices & NSE F&O stocks on cloud..."):
    df_res = run_cloud_scan(tf_choice)

if df_res.empty:
    st.warning("No indices or stocks currently meet the ADX 20+ trend criteria (Market may be sideways).")
else:
    if mode_filter == "Bullish Only (SHORT PE)":
        df_res = df_res[df_res["Side"] == "BULL"]
    elif mode_filter == "Bearish Only (SHORT CE)":
        df_res = df_res[df_res["Side"] == "BEAR"]

    st.dataframe(df_res.drop(columns=["Side", "Score"]), use_container_width=True, hide_index=True)
