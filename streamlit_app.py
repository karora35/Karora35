import time
import warnings
from datetime import datetime, timezone, timedelta
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf

warnings.filterwarnings("ignore")

st.set_page_config(page_title="Master v6 + Mahakaal Fib Cloud Scanner", layout="wide")

IST = timezone(timedelta(hours=5, minutes=30))
now_ist = datetime.now(IST).strftime("%d-%b-%Y %H:%M:%S IST")

st.title("Master Option Seller v6 + Mahakaal Fib [Cloud Scanner]")
st.caption(f"Last Updated: **{now_ist}** | Scanning ~90 Liquid F&O Stocks (> ₹500) + Indices")

c1, c2, c3, c4 = st.columns([1, 1.2, 1.2, 1.2])
with c1:
    tf_choice = st.selectbox("Timeframe", ["15m", "5m"], index=0)
    show_mode = st.selectbox("Display Filter", ["Actionable Only (READY & 3x Vol)", "All Trending (Include WAIT PB)"], index=0)
with c2:
    mode_filter = st.selectbox("Direction Filter", ["All Active Setups", "Bullish Only (BUY CE / SHORT PE)", "Bearish Only (BUY PE / SHORT CE)"])
with c3:
    sound_on = st.toggle("🔔 Browser Sound Alarm", value=True)
    auto_ref = st.toggle("⏱️ Auto-Refresh (60s)", value=False)
with c4:
    st.write("")
    if st.button("🔄 Refresh Now (Unlock Audio)", use_container_width=True):
        st.cache_data.clear()

def play_alarm():
    components.html(
        """
        <script>
        try {
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(880, ctx.currentTime);
            osc.frequency.setValueAtTime(1100, ctx.currentTime + 0.15);
            gain.gain.setValueAtTime(0.3, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.45);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start();
            osc.stop(ctx.currentTime + 0.45);
        } catch(e) {}
        </script>
        """,
        height=0,
    )

SECTORS = {
    "NIFTY 50": "^NSEI",
    "BANK NIFTY": "^NSEBANK",
    "SENSEX": "^BSESN",
    "NIFTY IT": "^CNXIT",
    "NIFTY PHARMA": "^CNXPHARMA",
    "NIFTY AUTO": "^CNXAUTO",
    "NIFTY METAL": "^CNXMETAL",
    "NIFTY INFRA": "^CNXINFRA"
}

SECTOR_GROUPS = {
    "INDICES (OPTION BUYING)": ["^NSEI", "^NSEBANK", "^BSESN"],
    "NIFTY PHARMA & HEALTHCARE": ["LUPIN.NS", "SUNPHARMA.NS", "CIPLA.NS", "DRREDDY.NS", "DIVISLAB.NS", "GLENMARK.NS", "APOLLOHOSP.NS", "TORNTPHARM.NS", "AUROPHARMA.NS", "ALKEM.NS"],
    "NIFTY IT": ["INFY.NS", "HCLTECH.NS", "TCS.NS", "TECHM.NS", "KPITTECH.NS", "PERSISTENT.NS", "COFORGE.NS", "LTIM.NS", "MPHASIS.NS"],
    "DEFENSE & CAPITAL GOODS": ["DATAPATTNS.NS", "MAZDOCK.NS", "COCHINSHIP.NS", "BDL.NS", "HAL.NS", "BEL.NS", "LT.NS", "SIEMENS.NS", "ABB.NS", "CUMMINSIND.NS", "POLYCAB.NS", "ASTRAL.NS"],
    "BANKING & FINANCE": ["ICICIBANK.NS", "HDFCBANK.NS", "AXISBANK.NS", "KOTAKBANK.NS", "SBIN.NS", "INDUSINDBK.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS", "CHOLAFIN.NS", "SHRIRAMFIN.NS", "MUTHOOTFIN.NS", "SBILIFE.NS", "HDFCLIFE.NS"],
    "NIFTY AUTO": ["M&M.NS", "MARUTI.NS", "BAJAJ-AUTO.NS", "TVSMOTOR.NS", "EICHERMOT.NS", "HEROMOTOCO.NS", "BHARATFORG.NS", "BALKRISIND.NS"],
    "METALS & CHEMICALS": ["JINDALSTEL.NS", "JSWSTEEL.NS", "HINDALCO.NS", "VEDL.NS", "PIDILITIND.NS", "SRF.NS", "PIIND.NS", "DEEPAKNTR.NS", "NAVINFLUOR.NS"],
    "CONSUMER & RETAIL": ["TRENT.NS", "TITAN.NS", "DIXON.NS", "KAYNES.NS", "HAVELLS.NS", "VOLTAS.NS", "HINDUNILVR.NS", "BRITANNIA.NS", "DMART.NS", "INDHOTEL.NS", "ASIANPAINT.NS"],
    "REALTY, CEMENT & HEAVYWEIGHTS": ["DLF.NS", "GODREJPROP.NS", "OBEROIRLTY.NS", "ULTRACEMCO.NS", "GRASIM.NS", "AMBUJACEM.NS", "RELIANCE.NS", "BHARTIARTL.NS", "ADANIENT.NS", "ADANIPORTS.NS"]
}

INDEX_NAMES = {"^NSEI": "NIFTY 50", "^NSEBANK": "BANK NIFTY", "^BSESN": "SENSEX"}
ALL_TICKERS = list(set(list(SECTORS.values()) + [t for grp in SECTOR_GROUPS.values() for t in grp]))


def calc_indicators(df, is_index=False):
    if df is None or len(df) < 30:
        return None
    df['Date'] = df.index.date
    df['Typical'] = (df['High'] + df['Low'] + df['Close']) / 3.0

    if is_index or df['Volume'].sum() == 0:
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

@st.cache_data(ttl=55)
def fetch_and_scan(interval):
    data = yf.download(ALL_TICKERS, period="5d", interval=interval, group_by="ticker", progress=False, threads=True)
    
    sec_cards = []
    for s_name, s_tkr in SECTORS.items():
        try:
            sdf = data[s_tkr].dropna()
            if len(sdf) >= 2:
                sdf = sdf.copy()
                sdf['Date'] = sdf.index.date
                curr_p = float(sdf.iloc[-1]['Close'])
                last_day = sdf['Date'].iloc[-1]
                prev_days = sdf[sdf['Date'] < last_day]
                prev_close = float(prev_days.iloc[-1]['Close']) if len(prev_days) > 0 else float(sdf.iloc[0]['Open'])
                chg = ((curr_p - prev_close) / prev_close) * 100
                sec_cards.append((s_name, curr_p, chg))
        except Exception:
            continue

    grouped_rows = {}
    ready_alerts = []

    for grp_name, tickers in SECTOR_GROUPS.items():
        rows = []
        for ticker in tickers:
            try:
                is_idx = ticker in INDEX_NAMES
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

                last_day = df['Date'].iloc[-1]
                prev_days = df[df['Date'] < last_day]
                prev_close = float(prev_days.iloc[-1]['Close']) if len(prev_days) > 0 else float(df.iloc[0]['Open'])
                pct_chg = ((price - prev_close) / prev_close) * 100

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

                sym = INDEX_NAMES[ticker] if is_idx else ticker.replace(".NS", "")
                vol_str = "INDEX" if is_idx else f"{vol_ratio:.1f}x"

                if bull:
                    z_top, z_bot = sw_high - (sw_rng * 0.382), sw_high - (sw_rng * 0.618)
                    tgt = sw_high + (sw_rng * 0.66)
                    ready_lbl = "BUY CE (READY)" if is_idx else "SHORT PE (READY)"
                    sig = ready_lbl if (dist_ema <= 0.65 and adx_rising) else ("BIG BUY (3x VOL)" if (not is_idx and vol_ratio >= 3.0) else "BULLISH (WAIT PB)")
                    score = 3 if "READY" in sig else (2 if "BIG" in sig else 1)
                    if score >= 2:
                        ready_alerts.append(f"{sym}:{sig}:{candle_time_str}")
                    rows.append({"Stock": sym, "Candle Time": candle_time_str, "Price": round(price, 2), "Day %": round(pct_chg, 2),
                                 "ADX": f"{adx:.1f} (BULL {'↑' if adx_rising else '↓'})", "Vol": vol_str,
                                 "Fib Pullback Zone": f"{z_bot:.1f} - {z_top:.1f}", "1.66 Target": round(tgt, 1),
                                 "Action Signal": sig, "Side": "BULL", "Score": score})
                elif bear:
                    z_bot, z_top = sw_low + (sw_rng * 0.382), sw_low + (sw_rng * 0.618)
                    tgt = sw_low - (sw_rng * 0.66)
                    ready_lbl = "BUY PE (READY)" if is_idx else "SHORT CE (READY)"
                    sig = ready_lbl if (dist_ema <= 0.65 and adx_rising) else ("BIG SELL (3x VOL)" if (not is_idx and vol_ratio >= 3.0) else "BEARISH (WAIT PB)")
                    score = 3 if "READY" in sig else (2 if "BIG" in sig else 1)
                    if score >= 2:
                        ready_alerts.append(f"{sym}:{sig}:{candle_time_str}")
                    rows.append({"Stock": sym, "Candle Time": candle_time_str, "Price": round(price, 2), "Day %": round(pct_chg, 2),
                                 "ADX": f"{adx:.1f} (BEAR {'↑' if adx_rising else '↓'})", "Vol": vol_str,
                                 "Fib Pullback Zone": f"{z_bot:.1f} - {z_top:.1f}", "1.66 Target": round(tgt, 1),
                                 "Action Signal": sig, "Side": "BEAR", "Score": score})
            except Exception:
                continue

        if rows:
            gdf = pd.DataFrame(rows).sort_values(by=["Score", "Day %"], ascending=[False, False]).reset_index(drop=True)
            grouped_rows[grp_name] = gdf

    return sec_cards, grouped_rows, sorted(ready_alerts)


with st.spinner("Scanning ~90 Liquid NSE F&O Stocks & Indices..."):
    sec_cards, grouped_rows, ready_alerts = fetch_and_scan(tf_choice)

if "last_alerts" not in st.session_state:
    st.session_state.last_alerts = []

if sound_on and ready_alerts and ready_alerts != st.session_state.last_alerts:
    play_alarm()
    st.session_state.last_alerts = ready_alerts

if sec_cards:
    st.subheader("Live Market & Sector Direction")
    row1 = st.columns(4)
    for idx, (s_name, s_price, s_chg) in enumerate(sec_cards[:4]):
        with row1[idx]:
            st.metric(label=s_name, value=f"{s_price:,.1f}", delta=f"{s_chg:+.2f}%")
    if len(sec_cards) > 4:
        row2 = st.columns(4)
        for idx, (s_name, s_price, s_chg) in enumerate(sec_cards[4:8]):
            with row2[idx]:
                st.metric(label=s_name, value=f"{s_price:,.1f}", delta=f"{s_chg:+.2f}%")

st.divider()

any_shown = False
for grp_name, gdf in grouped_rows.items():
    if "Actionable Only" in show_mode:
        gdf = gdf[gdf["Score"] >= 2]
    if "Bullish" in mode_filter:
        gdf = gdf[gdf["Side"] == "BULL"]
    elif "Bearish" in mode_filter:
        gdf = gdf[gdf["Side"] == "BEAR"]

    if not gdf.empty:
        any_shown = True
        st.subheader(f"📌 {grp_name}")
        st.dataframe(gdf.drop(columns=["Side", "Score"]), use_container_width=True, hide_index=True)

if not any_shown:
    st.info("No READY or 3x Volume setups right now. Switch 'Display Filter' to 'All Trending' to see stocks waiting for pullback.")

if auto_ref:
    time.sleep(60)
    st.rerun()
