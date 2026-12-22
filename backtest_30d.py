import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(page_title="MAHAKAAL 30-Day MTF Proof Backtest", layout="wide")
st.title("📊 MAHAKAAL 30-Day Backtest: 5m Only vs. 5m + 15m Multi-Timeframe")

WATCHLIST = [
    "SAIL.NS", "BANKBARODA.NS", "WIPRO.NS", "VEDL.NS", "PNB.NS",
    "CANBK.NS", "DLF.NS", "SRF.NS", "SBILIFE.NS", "ASIANPAINT.NS",
    "SHRIRAMFIN.NS", "LAURUSLABS.NS", "LTTS.NS", "TITAN.NS", "INFY.NS",
    "TATAMOTORS.NS", "SBIN.NS", "AXISBANK.NS", "ICICIBANK.NS", "RELIANCE.NS"
]

def calc_supertrend(df: pd.DataFrame, period: int = 14, mult: float = 2.2) -> pd.DataFrame:
    df = df.copy()
    hl2 = (df["High"] + df["Low"]) / 2.0
    tr = pd.concat([
        df["High"] - df["Low"],
        (df["High"] - df["Close"].shift(1)).abs(),
        (df["Low"] - df["Close"].shift(1)).abs()
    ], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / period, adjust=False).mean()

    upper = hl2 + mult * atr
    lower = hl2 - mult * atr
    st_dir = np.ones(len(df), dtype=int)

    for i in range(1, len(df)):
        if df["Close"].iloc[i] > upper.iloc[i - 1]:
            st_dir[i] = 1
        elif df["Close"].iloc[i] < lower.iloc[i - 1]:
            st_dir[i] = -1
        else:
            st_dir[i] = st_dir[i - 1]
            if st_dir[i] == 1 and lower.iloc[i] < lower.iloc[i - 1]:
                lower.iloc[i] = lower.iloc[i - 1]
            if st_dir[i] == -1 and upper.iloc[i] > upper.iloc[i - 1]:
                upper.iloc[i] = upper.iloc[i - 1]

    df["EMA5"] = df["Close"].ewm(span=5, adjust=False).mean()
    df["ST_DIR"] = st_dir
    return df

@st.cache_data(ttl=3600)
def run_30d_mtf_simulation():
    old_trades, new_5m_trades, new_mtf_trades = [], [], []

    for ticker in WATCHLIST:
        raw = yf.download(ticker, period="30d", interval="5m", progress=False)
        if raw.empty:
            continue
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = raw.columns.get_level_values(0)
        raw.index = raw.index.tz_convert("Asia/Kolkata")
        raw = calc_supertrend(raw)

        # Build 15m candles directly from 5m bars (aligned to 09:15 IST NSE open)
        df_15m = raw.resample("15min", offset="15min").agg({
            "Open": "first",
            "High": "max",
            "Low": "min",
            "Close": "last",
        }).dropna()
        df_15m = calc_supertrend(df_15m)

        for day, day_df in raw.groupby(raw.index.date):
            s1_bars = day_df.between_time("09:15", "09:30")
            red_bars = s1_bars[s1_bars["Close"] < s1_bars["Open"]]
            if red_bars.empty:
                continue

            rb = red_bars.iloc[0]
            rb_hi, rb_lo = float(rb["High"]), float(rb["Low"])
            rb_width_pct = ((rb_hi - rb_lo) / rb_lo) * 100.0
            day_open = float(day_df["Open"].iloc[0])

            entry_slice = day_df.between_time("09:55", "10:05")
            rest_of_day = day_df.between_time("10:05", "15:15")
            if entry_slice.empty or rest_of_day.empty:
                continue

            spot = float(entry_slice["Close"].iloc[-1])
            ema5 = float(entry_slice["EMA5"].iloc[-1])
            st_dir = int(entry_slice["ST_DIR"].iloc[-1])
            day_chg_pct = ((spot - day_open) / day_open) * 100.0

            # Lookup completed 15m bar at or before 10:00 IST (09:45-10:00 candle)
            day_15m = df_15m[df_15m.index.date == day].between_time("09:15", "09:45")
            if day_15m.empty:
                continue
            c15 = float(day_15m["Close"].iloc[-1])
            ema15 = float(day_15m["EMA5"].iloc[-1])
            st15_dir = int(day_15m["ST_DIR"].iloc[-1])

            max_hi = float(rest_of_day["High"].max())
            min_lo = float(rest_of_day["Low"].min())
            stock_name = ticker.replace(".NS", "")

            # 1. OLD 5m RULES
            if rb_width_pct >= 0.45:
                if spot < rb_lo:
                    hit_tgt = (spot - min_lo) / spot >= 0.012
                    hit_sl = (max_hi - spot) / spot >= 0.005
                    outcome = "TARGET" if (hit_tgt and not hit_sl) else ("SL HIT" if hit_sl else "OPEN/FLAT")
                    old_trades.append({"Date": day, "Stock": stock_name, "Type": "BUY PE", "Outcome": outcome})
                elif spot > rb_hi:
                    hit_tgt = (max_hi - spot) / spot >= 0.012
                    hit_sl = (spot - min_lo) / spot >= 0.005
                    outcome = "TARGET" if (hit_tgt and not hit_sl) else ("SL HIT" if hit_sl else "OPEN/FLAT")
                    old_trades.append({"Date": day, "Stock": stock_name, "Type": "BUY CE", "Outcome": outcome})

            # 2. NEW 4-FILTER 5m RULES
            if rb_width_pct >= 0.70 and abs(day_chg_pct) >= 1.25:
                if spot < rb_lo and spot < ema5 and st_dir == -1:
                    hit_tgt = (spot - min_lo) / spot >= 0.0085
                    hit_sl = max_hi > rb_hi
                    outcome = "TARGET" if (hit_tgt and not hit_sl) else ("SL HIT" if hit_sl else "OPEN/FLAT")
                    row = {"Date": day, "Stock": stock_name, "Type": "BUY PE (ATM)", "Outcome": outcome}
                    new_5m_trades.append(row)
                    if c15 < ema15 and st15_dir == -1:
                        new_mtf_trades.append(row)
                elif spot > rb_hi and spot > ema5 and st_dir == 1:
                    hit_tgt = (max_hi - spot) / spot >= 0.0085
                    hit_sl = min_lo < rb_lo
                    outcome = "TARGET" if (hit_tgt and not hit_sl) else ("SL HIT" if hit_sl else "OPEN/FLAT")
                    row = {"Date": day, "Stock": stock_name, "Type": "BUY CE (ATM)", "Outcome": outcome}
                    new_5m_trades.append(row)
                    if c15 > ema15 and st15_dir == 1:
                        new_mtf_trades.append(row)

            elif 0.45 <= rb_width_pct < 0.85 and abs(day_chg_pct) < 1.0:
                if spot <= ema5 and st_dir == -1:
                    sl_broken = max_hi > rb_hi * 1.0035
                    row = {"Date": day, "Stock": stock_name, "Type": "SAFE SELL CE", "Outcome": "SL HIT" if sl_broken else "TARGET"}
                    new_5m_trades.append(row)
                    if c15 <= ema15 and st15_dir == -1:
                        new_mtf_trades.append(row)
                elif spot >= ema5 and st_dir == 1:
                    sl_broken = min_lo < rb_lo * 0.9965
                    row = {"Date": day, "Stock": stock_name, "Type": "SAFE SELL PE", "Outcome": "SL HIT" if sl_broken else "TARGET"}
                    new_5m_trades.append(row)
                    if c15 >= ema15 and st15_dir == 1:
                        new_mtf_trades.append(row)

    return pd.DataFrame(old_trades), pd.DataFrame(new_5m_trades), pd.DataFrame(new_mtf_trades)

if st.button("🚀 Run 30-Day 5m vs. 5m+15m Backtest", type="primary"):
    with st.spinner("Comparing 5m-only vs. 5m+15m Multi-Timeframe across 30 days..."):
        df_old, df_5m, df_mtf = run_30d_mtf_simulation()

    c1, c2, c3 = st.columns(3)
    for col, title, df in [
        (c1, "❌ Old 5m Rules", df_old),
        (c2, "✅ 4-Filter 5m Only", df_5m),
        (c3, "🔥 4-Filter 5m + 15m MTF", df_mtf),
    ]:
        with col:
            st.subheader(title)
            if not df.empty:
                win_rate = (df["Outcome"] == "TARGET").mean() * 100
                sl_rate = (df["Outcome"] == "SL HIT").mean() * 100
                st.metric("Total Signals (30d)", len(df))
                st.metric("Target Hit Rate", f"{win_rate:.1f}%", delta=f"SL Hit Rate: {sl_rate:.1f}%", delta_color="inverse")
                st.dataframe(df.tail(20), use_container_width=True)
