import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import requests
import re
from datetime import datetime, time as dtime
import pytz
from concurrent.futures import ThreadPoolExecutor, as_completed

IST = pytz.timezone("Asia/Kolkata")

st.set_page_config(
    page_title="MAHAKAAL 15m Crossover & Pullback Radar",
    page_icon="⚡",
    layout="wide",
)

# ---------------------------------------------------------
# 1. F&O UNIVERSE & VERIFIED LOT SIZES
# ---------------------------------------------------------
CORE_FNO_FALLBACK = {
    "RELIANCE": 250, "HDFCBANK": 550, "ICICIBANK": 700, "INFY": 400, "TCS": 175,
    "SBIN": 750, "AXISBANK": 625, "KOTAKBANK": 400, "LT": 150, "BHARTIARTL": 475,
    "BAJFINANCE": 125, "TATAMOTORS": 550, "TATASTEEL": 5500, "SUNPHARMA": 350,
    "PERSISTENT": 125, "DIXON": 100, "COFORGE": 150, "DMART": 150, "NYKAA": 3125,
    "BHEL": 2625, "RECLTD": 1000, "PETRONET": 3000, "CROMPTON": 1800, "DATAPATTNS": 150,
    "FORCEMOT": 100, "PATANJALI": 300, "SWIGGY": 1250, "TRENT": 100, "HAL": 150,
    "BEL": 2850, "MAZDOCK": 175, "POLYCAB": 125, "TIINDIA": 150, "INDIGO": 150,
}

@st.cache_data(ttl=3600)
def load_fno_universe():
    lot_map = dict(CORE_FNO_FALLBACK)
    try:
        df_lots = pd.read_csv("fo_mktlots.csv")
        df_lots.columns = [c.strip().upper() for c in df_lots.columns]
        sym_col = [c for c in df_lots.columns if "SYMBOL" in c][0]
        lot_col = [c for c in df_lots.columns if "LOT" in c or "JAN" in c or "FEB" in c][-1]
        for _, r in df_lots.iterrows():
            s = str(r[sym_col]).strip().upper()
            val = pd.to_numeric(r[lot_col], errors="coerce")
            if s and pd.notna(val) and val > 0 and s not in ("SYMBOL", "UNDERLYING"):
                lot_map[s] = int(val)
    except Exception:
        pass

    try:
        tv_url = "https://tradingview.com"
        payload = {
            "filter": [
                {"left": "exchange", "operation": "equal", "right": "NSE"},
                {"left": "close", "operation": "in_range", "right": list((15, 15000))},
                {"left": "volume", "operation": "greater", "right": 100000},
            ],
            "options": {"lang": "en"},
            "symbols": {"query": {"types": list(("stock",))}, "tickers": list()},
            "columns": list(("name", "close", "change", "volume")),
            "sort": {"sortBy": "volume", "sortOrder": "desc"},
            "range": list((0, 250)),
        }
        r = requests.post(tv_url, json=payload, timeout=10).json()
        for item in r.get("data", []):
            sym = item["d"][0].upper()
            if sym not in lot_map:
                lot_map[sym] = 250
    except Exception:
        pass

    return lot_map




@st.cache_data(ttl=3600)
def load_fno_universe():
    """Loads F&O symbols + lot sizes from local fo_mktlots.csv or TradingView India F&O."""
    lot_map = {}
    try:
        df_lots = pd.read_csv("fo_mktlots.csv")
        df_lots.columns = [c.strip().upper() for c in df_lots.columns]
        sym_col = [c for c in df_lots.columns if "SYMBOL" in c][0]
        lot_col = [c for c in df_lots.columns if "LOT" in c or "JAN" in c or "FEB" in c][-1]
        for _, r in df_lots.iterrows():
            s = str(r[sym_col]).strip().upper()
            val = pd.to_numeric(r[lot_col], errors="coerce")
            if s and pd.notna(val) and val > 0 and s not in ("SYMBOL", "UNDERLYING"):
                lot_map[s] = int(val)
    except Exception:
        pass

    # Fallback / live active movers from TradingView India scanner
    try:
        tv_url = "https://tradingview.com"
        payload = {
            "filter": [
                {"left": "exchange", "operation": "equal", "right": "NSE"},
                {"left": "close", "operation": "in_range", "right": list((15, 15000))},
                {"left": "volume", "operation": "greater", "right": 100000},
            ],
            "options": {"lang": "en"},
            "symbols": {"query": {"types": list(("stock",))}, "tickers": list()},
            "columns": list(("name", "close", "change", "volume")),
            "sort": {"sortBy": "volume", "sortOrder": "desc"},
            "range": list((0, 250)),
        }


        r = requests.post(tv_url, json=payload, timeout=10).json()
        for item in r.get("data", []):
            sym = item["d"][0].upper()
            if lot_map and sym not in lot_map:
                continue
            if sym not in lot_map:
                lot_map[sym] = 250  # Safe default if CSV missing
    except Exception:
        pass

    return lot_map

# ---------------------------------------------------------
# 2. 15m INDICATORS (EMA5, VWAP, SHAKTI RENKO, BOX, SMA200)
# ---------------------------------------------------------
def compute_15m_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["EMA5"] = df["Close"].ewm(span=5, adjust=False).mean()
    df["SMA200"] = df["Close"].rolling(200, min_periods=20).mean()

    # Intraday session VWAP reset per IST date
    df["Date"] = df.index.date
    tp = (df["High"] + df["Low"] + df["Close"]) / 3.0
    df["TPV"] = tp * df["Volume"]
    df["VWAP"] = df.groupby("Date")["TPV"].cumsum() / df.groupby("Date")["Volume"].cumsum().replace(0, np.nan)

    # Shakti Renko step-line (ATR-adaptive brick size)
    tr = np.maximum(
        df["High"] - df["Low"],
        np.maximum(abs(df["High"] - df["Close"].shift(1)), abs(df["Low"] - df["Close"].shift(1))),
    )
    brick = tr.rolling(14, min_periods=5).mean().bfill() * 0.75
    renko_dir = np.ones(len(df), dtype=int)
    renko_level = np.zeros(len(df))
    renko_level[0] = df["Close"].iloc[0]

    for i in range(1, len(df)):
        b = max(brick.iloc[i], df["Close"].iloc[i] * 0.0015)
        c = df["Close"].iloc[i]
        prev_lvl = renko_level[i - 1]
        prev_d = renko_dir[i - 1]
        if prev_d == 1:
            if c >= prev_lvl + b:
                renko_level[i] = prev_lvl + b
                renko_dir[i] = 1
            elif c <= prev_lvl - 2 * b:
                renko_level[i] = prev_lvl - b
                renko_dir[i] = -1
            else:
                renko_level[i] = prev_lvl
                renko_dir[i] = 1
        else:
            if c <= prev_lvl - b:
                renko_level[i] = prev_lvl - b
                renko_dir[i] = -1
            elif c >= prev_lvl + 2 * b:
                renko_level[i] = prev_lvl + b
                renko_dir[i] = 1
            else:
                renko_level[i] = prev_lvl
                renko_dir[i] = -1

    df["RENKO_DIR"] = renko_dir  # 1 = GREEN BULLISH, -1 = RED BEARISH
    df["RENKO_LVL"] = renko_level
    return df

# ---------------------------------------------------------
# 3. EVALUATE SINGLE STOCK (MORNING BIAS + 2-MODE ENTRY)
# ---------------------------------------------------------
def evaluate_stock_15m(symbol: str, lot_size: int):
    try:
        df = yf.download(f"{symbol}.NS", period="5d", interval="15m", progress=False, auto_adjust=False)
        if df is None or len(df) < 15:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        if df.index.tz is None:
            df.index = df.index.tz_localize("UTC").tz_convert(IST)
        else:
            df.index = df.index.tz_convert(IST)

        df = compute_15m_indicators(df)
        today = df.index[-1].date()
        day_df = df[df.index.date == today]
        if len(day_df) < 3:
            return None

        orb_df = day_df.iloc[:2]
        s1_high = float(orb_df["High"].max())
        s1_low = float(orb_df["Low"].min())

        # Scan today's 15m candles (most recent first) so intraday crossovers stay visible
        for idx in range(len(day_df) - 1, 0, -1):
            bar = day_df.iloc[idx]
            prev = day_df.iloc[idx - 1]
            c_bar = float(bar["Close"])
            ema_bar, vwap_bar = float(bar["EMA5"]), float(bar["VWAP"])
            ema_prev, vwap_prev = float(prev["EMA5"]), float(prev["VWAP"])
            renko_bull = int(bar["RENKO_DIR"]) == 1
            above_200 = pd.isna(bar["SMA200"]) or (c_bar > float(bar["SMA200"]))
            bar_time = day_df.index[idx].strftime("%H:%M")

            signal_mode, side, trigger_spot, score = None, None, None, 0

            # 1. 15m EMA5 x VWAP Crossover
            if ema_prev <= vwap_prev and ema_bar > vwap_bar and renko_bull:
                signal_mode = f"⚡ 15m EMA5 ↑ VWAP ({bar_time})"
                side, trigger_spot, score = "CE", round(max(c_bar, s1_high), 2), 95
            elif ema_prev >= vwap_prev and ema_bar < vwap_bar and (not renko_bull):
                signal_mode = f"⚡ 15m EMA5 ↓ VWAP ({bar_time})"
                side, trigger_spot, score = "PE", round(min(c_bar, s1_low), 2), 95

            # 2. Morning ORB + VWAP Launch (09:15-10:00)
            elif idx <= 3 and ema_bar > vwap_bar and renko_bull and c_bar > s1_high and above_200:
                signal_mode = f"🚀 ORB + VWAP LAUNCH ({bar_time})"
                side, trigger_spot, score = "CE", round(s1_high, 2), 90
            elif idx <= 3 and ema_bar < vwap_bar and (not renko_bull) and c_bar < s1_low and (not above_200):
                signal_mode = f"🚀 ORB + VWAP DROP ({bar_time})"
                side, trigger_spot, score = "PE", round(s1_low, 2), 90

            # 3. Confirmed VWAP Pullback Bounce / Rejection
            elif (
                ema_bar > vwap_bar and renko_bull and c_bar > s1_low
                and float(prev["Low"]) <= float(prev["VWAP"]) * 1.003
                and c_bar > float(bar["Open"]) and c_bar > ema_bar
            ):
                signal_mode = f"🧲 VWAP BOUNCE ({bar_time})"
                side, trigger_spot, score = "CE", round(float(prev["High"]), 2), 85
            elif (
                ema_bar < vwap_bar and (not renko_bull) and c_bar < s1_high
                and float(prev["High"]) >= float(prev["VWAP"]) * 0.997
                and c_bar < float(bar["Open"]) and c_bar < ema_bar
            ):
                signal_mode = f"🧲 VWAP REJECT ({bar_time})"
                side, trigger_spot, score = "PE", round(float(prev["Low"]), 2), 85

            if signal_mode:
                live_close = float(day_df["Close"].iloc[-1])
                step = 50 if live_close > 3000 else (20 if live_close > 1000 else (10 if live_close > 400 else 5))
                atm_strike = int(round(live_close / step) * step)
                return {
                    "SCORE": score,
                    "SYMBOL": symbol,
                    "SIDE": side,
                    "SIGNAL": signal_mode,
                    "SPOT": round(live_close, 2),
                    "TRIGGER": trigger_spot,
                    "EMA5": round(float(day_df["EMA5"].iloc[-1]), 2),
                    "VWAP": round(float(day_df["VWAP"].iloc[-1]), 2),
                    "STRIKE": f"{symbol} {atm_strike} {side}",
                    "LOT": lot_size,
                    "MAX_SL_PTS": round(1500.0 / lot_size, 2),
                }
        return None
    except Exception:
        return None

# ---------------------------------------------------------
# 4. STAGE-2 TARGETED GOOGLE / WEB LTP LOOKUP (TOP 15-20 ONLY)
# ---------------------------------------------------------
@st.cache_data(ttl=60, show_spinner=False)
def fetch_web_strike_ltp(strike_label: str) -> str:
    """
    Queries public search snippets ONLY for the top 15-20 passing contracts
    to extract the latest indexed option price (₹), with safe fallback.
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
    }
    query = f"{strike_label} option price LTP NSE"
    try:
        resp = requests.get(
            "https://google.com",
            params={"q": query, "hl": "en"},
            headers=headers,
            timeout=5,
        )
        if resp.status_code != 200:
            return "Check Dhan ↗"

        text = re.sub(r"<[^>]+>", " ", resp.text)
        # Match rupee/price patterns near LTP / Last Price / ₹
        matches = re.findall(
            r"(?:₹|Rs\.?|LTP[:\s]*|Last Price[:\s]*)\s*(\d{1,4}(?:,\d{3})*(?:\.\d{1,2})?)",
            text,
            flags=re.IGNORECASE,
        )
        for m in matches:
            val = float(m.replace(",", ""))
            if 2.0 <= val <= 2500.0:
                return f"~₹{val:.2f} (Web)"
    except Exception:
        pass
    return "Check Dhan ↗"


def run_two_stage_scanner(max_rows: int = 18):
    lot_map = load_fno_universe()
    symbols = list(lot_map.keys())
    passing = []

    # STAGE 1: Fast parallel 15m scan across ~224 F&O stocks
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = {pool.submit(evaluate_stock_15m, sym, lot_map[sym]): sym for sym in symbols}
        for fut in as_completed(futures):
            res = fut.result()
            if res:
                passing.append(res)

    if not passing:
        return pd.DataFrame()

    # Keep only the top 15-20 highest-conviction setups
    passing.sort(key=lambda x: x["SCORE"], reverse=True)
    top_setups = passing[:max_rows]

    # STAGE 2: Run targeted Web LTP lookup ONLY on those 15-20 contracts
    with ThreadPoolExecutor(max_workers=4) as pool:
        ltp_futures = {
            pool.submit(fetch_web_strike_ltp, row["STRIKE"]): idx
            for idx, row in enumerate(top_setups)
        }
        for fut in as_completed(ltp_futures):
            idx = ltp_futures[fut]
            top_setups[idx]["WEB_LTP"] = fut.result()

    for row in top_setups:
        sym_slug = row["SYMBOL"].lower().replace("&", "-")
        row["DHAN_CHAIN"] = f"https://dhan.co{sym_slug}-option-chain/"
        row["ENTRY_₹"] = 0.0
        row["SL_₹"] = 0.0
        row["LOCK_BE_₹"] = 0.0
        row["T1_₹"] = 0.0

    return pd.DataFrame(top_setups)


# ---------------------------------------------------------
# 5. STREAMLIT DASHBOARD UI & RISK CALCULATOR
# ---------------------------------------------------------
st.title("⚡ MAHAKAAL 15m Crossover & Pullback Radar")
st.caption(
    "Stage 1: Scans ~224 NSE F&O stocks (Morning Bias + Live 15m EMA5×VWAP + Confirmed Bounce) "
    "→ Stage 2: Fetches Web LTP & Dhan Chain ONLY for the Top 15–20 setups."
)

col_ctrl1, col_ctrl2, col_ctrl3 = st.columns([1.2, 1.2, 2.6])
with col_ctrl1:
    top_n = st.slider("Max Radar Rows", min_value=10, max_value=20, value=18)
with col_ctrl2:
    run_btn = st.button("🔄 Scan Now (224 → Top 18)", type="primary", use_container_width=True)
with col_ctrl3:
    now_ist = datetime.now(IST)
    st.info(
        f"**IST Time:** `{now_ist.strftime('%H:%M:%S')}` | **Hard Rules:** 1-Lot Only · "
        f"Hard SL `-₹1,500` · Lock BE at `+₹1,000` · No New Entries After `14:45 IST`"
    )

if "radar_df" not in st.session_state or run_btn:
    with st.spinner("Stage 1: Filtering ~224 F&O stocks on 15m chart → Stage 2: Fetching LTPs for Top setups..."):
        st.session_state.radar_df = run_two_stage_scanner(max_rows=top_n)
        st.session_state.last_scan = datetime.now(IST).strftime("%H:%M:%S")

df_radar = st.session_state.radar_df

if df_radar.empty:
    st.warning("No high-conviction 15m setups passed all filters right now (or market is closed). Click **Scan Now** during market hours.")
else:
    st.success(f"Showing **{len(df_radar)}** high-conviction setups (Last scan: `{st.session_state.last_scan} IST`). Type your actual fill in **ENTRY_₹** to compute exact SL & Lock BE:")

    edited_df = st.data_editor(
        df_radar,
        column_config={
            "SCORE": st.column_config.NumberColumn("SCORE", format="%d"),
            "SYMBOL": st.column_config.TextColumn("SYMBOL"),
            "SIDE": st.column_config.TextColumn("SIDE"),
            "SIGNAL": st.column_config.TextColumn("15m SETUP"),
            "SPOT": st.column_config.NumberColumn("SPOT (₹)", format="₹%.2f"),
            "TRIGGER": st.column_config.NumberColumn("TRIGGER (₹)", format="₹%.2f"),
            "EMA5": st.column_config.NumberColumn("15m EMA5", format="%.2f"),
            "VWAP": st.column_config.NumberColumn("15m VWAP", format="%.2f"),
            "STRIKE": st.column_config.TextColumn("STRIKE"),
            "LOT": st.column_config.NumberColumn("LOT", format="%d"),
            "MAX_SL_PTS": st.column_config.NumberColumn("MAX SL (Pts)", format="%.2f"),
            "WEB_LTP": st.column_config.TextColumn("WEB LTP"),
            "DHAN_CHAIN": st.column_config.LinkColumn("LIVE CHAIN", display_text="Open Dhan ↗"),
            "ENTRY_₹": st.column_config.NumberColumn("ENTRY (₹)", min_value=0.0, step=0.5, format="%.2f"),
            "SL_₹": st.column_config.NumberColumn("SL (-₹1.5k)", format="%.2f", disabled=True),
            "LOCK_BE_₹": st.column_config.NumberColumn("LOCK BE (+₹1k)", format="%.2f", disabled=True),
            "T1_₹": st.column_config.NumberColumn("T1 (+₹2k)", format="%.2f", disabled=True),
        },
        hide_index=True,
        use_container_width=True,
        key="radar_editor",
    )

    # Recalculate exact rupee SL, Lock BE, and T1 whenever ENTRY_₹ is typed
    updated_rows = []
    for _, r in edited_df.iterrows():
        entry = float(r["ENTRY_₹"] or 0.0)
        lot = int(r["LOT"])
        if entry > 0 and lot > 0:
            r["SL_₹"] = round(max(0.05, entry - (1500.0 / lot)), 2)
            r["LOCK_BE_₹"] = round(entry + (1000.0 / lot), 2)
            r["T1_₹"] = round(entry + (2000.0 / lot), 2)
        updated_rows.append(r)

    if any(r["ENTRY_₹"] > 0 for r in updated_rows):
        st.markdown("### 🎯 Active 1-Lot Risk Levels (Calculated from Your Exact Fill)")
        active_df = pd.DataFrame([r for r in updated_rows if r["ENTRY_₹"] > 0])[
            ["STRIKE", "LOT", "ENTRY_₹", "SL_₹", "LOCK_BE_₹", "T1_₹"]
        ]
        st.dataframe(active_df, hide_index=True, use_container_width=True)
