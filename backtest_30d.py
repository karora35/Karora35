import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(page_title="MAHAKAAL 30-Day Proof Backtest", layout="wide")
st.title("📊 MAHAKAAL 30-Day Historical Backtest: Old Rules vs. New 4-Filter Rules")

WATCHLIST = [
    "SAIL.NS", "BANKBARODA.NS", "WIPRO.NS", "VEDL.NS", "PNB.NS",
    "CANBK.NS", "DLF.NS", "SRF.NS", "SBILIFE.NS", "ASIANPAINT.NS",
    "SHRIRAMFIN.NS", "LAURUSLABS.NS", "LTTS.NS", "TITAN.NS", "INFY.NS",
    "TATAMOTORS.NS", "SBIN.NS", "AXISBANK.NS", "ICICIBANK.NS", "RELIANCE.NS"
]

def calc_supertrend(df: pd.DataFrame, period: int = 14, mult: float = 2.2) -> pd.DataFrame:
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
def run_30d_simulation():
    old_trades, new_trades = [], []

    for ticker in WATCHLIST:
        raw = yf.download(ticker, period="30d", interval="5m", progress=False)
        if raw.empty:
            continue
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = raw.columns.get_level_values(0)
        raw.index = raw.index.tz_convert("Asia/Kolkata")
        raw = calc_supertrend(raw)

        for day, day_df in raw.groupby(raw.index.date):
            s1_bars = day_df.between_time("09:15", "09:30")
            red_bars = s1_bars[s1_bars["Close"] < s1_bars["Open"]]
            if red_bars.empty:
                continue

            rb = red_bars.iloc[0]
            rb_hi, rb_lo = float(rb["High"]), float(rb["Low"])
            rb_width_pct = ((rb_hi - rb_lo) / rb_lo) * 100.0
            day_open = float(day_df["Open"].iloc[0])

            # Evaluate at 10:00 IST entry window against rest of day (up to 15:15 IST)
            entry_slice = day_df.between_time("09:55", "10:05")
            rest_of_day = day_df.between_time("10:05", "15:15")
            if entry_slice.empty or rest_of_day.empty:
                continue

            spot = float(entry_slice["Close"].iloc[-1])
            ema5 = float(entry_slice["EMA5"].iloc[-1])
            st_dir = int(entry_slice["ST_DIR"].iloc[-1])
            day_chg_pct = ((spot - day_open) / day_open) * 100.0

            max_hi = float(rest_of_day["High"].max())
            min_lo = float(rest_of_day["Low"].min())

            # --- OLD RULES: >= 0.45% RB width, looser trend, OTM Delta 0.20 (needs 1.2% spot move for Tgt vs 0.5% for SL) ---
            if rb_width_pct >= 0.45:
                if spot < rb_lo:  # Old Buy PE
                    hit_tgt = (spot - min_lo) / spot >= 0.012
                    hit_sl = (max_hi - spot) / spot >= 0.005
                    outcome = "TARGET" if (hit_tgt and not hit_sl) else ("SL HIT" if hit_sl else "OPEN/FLAT")
                    old_trades.append({"Date": day, "Stock": ticker.replace(".NS", ""), "Type": "BUY PE", "Outcome": outcome})
                elif spot > rb_hi:  # Old Buy CE
                    hit_tgt = (max_hi - spot) / spot >= 0.012
                    hit_sl = (spot - min_lo) / spot >= 0.005
                    outcome = "TARGET" if (hit_tgt and not hit_sl) else ("SL HIT" if hit_sl else "OPEN/FLAT")
                    old_trades.append({"Date": day, "Stock": ticker.replace(".NS", ""), "Type": "BUY CE", "Outcome": outcome})

            # --- NEW 4-FILTER RULES ---
            # 1. Option Buying: >= 0.70% RB width + >= 1.25% momentum + strict Spot/EMA5/ST alignment + ATM Delta 0.50 (0.85% move hits Tgt)
            if rb_width_pct >= 0.70 and abs(day_chg_pct) >= 1.25:
                if spot < rb_lo and spot < ema5 and st_dir == -1:
                    hit_tgt = (spot - min_lo) / spot >= 0.0085
                    hit_sl = max_hi > rb_hi
                    outcome = "TARGET" if (hit_tgt and not hit_sl) else ("SL HIT" if hit_sl else "OPEN/FLAT")
                    new_trades.append({"Date": day, "Stock": ticker.replace(".NS", ""), "Type": "BUY PE (ATM)", "Outcome": outcome})
                elif spot > rb_hi and spot > ema5 and st_dir == 1:
                    hit_tgt = (max_hi - spot) / spot >= 0.0085
                    hit_sl = min_lo < rb_lo
                    outcome = "TARGET" if (hit_tgt and not hit_sl) else ("SL HIT" if hit_sl else "OPEN/FLAT")
                    new_trades.append({"Date": day, "Stock": ticker.replace(".NS", ""), "Type": "BUY CE (ATM)", "Outcome": outcome})

            # 2. Safe Option Selling: < 1.0% low-beta drift routed strictly to Selling outside RB box
            elif 0.45 <= rb_width_pct < 0.85 and abs(day_chg_pct) < 1.0:
                if spot <= ema5 and st_dir == -1:
                    sl_broken = max_hi > rb_hi * 1.0035
                    outcome = "SL HIT" if sl_broken else "TARGET"
                    new_trades.append({"Date": day, "Stock": ticker.replace(".NS", ""), "Type": "SAFE SELL CE", "Outcome": outcome})
                elif spot >= ema5 and st_dir == 1:
                    sl_broken = min_lo < rb_lo * 0.9965
                    outcome = "SL HIT" if sl_broken else "TARGET"
                    new_trades.append({"Date": day, "Stock": ticker.replace(".NS", ""), "Type": "SAFE SELL PE", "Outcome": outcome})

    return pd.DataFrame(old_trades), pd.DataFrame(new_trades)

if st.button("🚀 Run 30-Day NSE Backtest Now", type="primary"):
    with st.spinner("Downloading 30 days of 5-minute candles across 20 NSE F&O stocks..."):
        df_old, df_new = run_30d_simulation()

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("❌ Old Scanner Rules (30 Days)")
        if not df_old.empty:
            win_old = (df_old["Outcome"] == "TARGET").mean() * 100
            sl_old = (df_old["Outcome"] == "SL HIT").mean() * 100
            st.metric("Total Signals", len(df_old))
            st.metric("Target Hit Rate", f"{win_old:.1f}%", delta=f"SL Hit Rate: {sl_old:.1f}%", delta_color="inverse")
            st.dataframe(df_old.tail(25), use_container_width=True)

    with c2:
        st.subheader("✅ New 4-Filter Rules (30 Days)")
        if not df_new.empty:
            win_new = (df_new["Outcome"] == "TARGET").mean() * 100
            sl_new = (df_new["Outcome"] == "SL HIT").mean() * 100
            st.metric("Total Signals (Filtered)", len(df_new))
            st.metric("Target Hit Rate", f"{win_new:.1f}%", delta=f"SL Hit Rate: {sl_new:.1f}%", delta_color="inverse")
            st.dataframe(df_new.tail(25), use_container_width=True)
