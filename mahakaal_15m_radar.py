import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import requests
import re
from datetime import datetime
import pytz
from concurrent.futures import ThreadPoolExecutor, as_completed

IST = pytz.timezone("Asia/Kolkata")
st.set_page_config(page_title="MAHAKAAL 15m Radar", page_icon="⚡", layout="wide")

CORE_FNO_FALLBACK = {
    "RELIANCE": 250, "HDFCBANK": 550, "ICICIBANK": 700, "INFY": 400, "TCS": 175,
    "SBIN": 750, "AXISBANK": 625, "KOTAKBANK": 400, "LT": 150, "BHARTIARTL": 475,
    "BAJFINANCE": 125, "TATAMOTORS": 550, "TATASTEEL": 5500, "SUNPHARMA": 350,
    "PERSISTENT": 125, "DIXON": 100, "COFORGE": 150, "DMART": 150, "NYKAA": 3125,
    "BHEL": 2625, "RECLTD": 1000, "PETRONET": 3000, "CROMPTON": 1800, "DATAPATTNS": 150,
    "FORCEMOT": 100, "PATANJALI": 300, "SWIGGY": 1250, "TRENT": 100, "HAL": 150,
    "BEL": 2850, "MAZDOCK": 175, "POLYCAB": 125, "TIINDIA": 150, "INDIGO": 150,
    "M&M": 175, "MARUTI": 50, "TITAN": 175, "ASIANPAINT": 200, "ULTRACEMCO": 50,
    "JSWSTEEL": 675, "HINDALCO": 1400, "NTPC": 1500, "POWERGRID": 1800, "ONGC": 2250,
    "COALINDIA": 1350, "ADANIENT": 300, "ADANIPORTS": 400, "INDHOTEL": 1000, "CHOLAFIN": 625,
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
    return lot_map

def compute_15m_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["EMA5"] = df["Close"].ewm(span=5, adjust=False).mean()
    df["SMA200"] = df["Close"].rolling(200, min_periods=20).mean()
    df["Date"] = df.index.date
    tp = (df["High"] + df["Low"] + df["Close"]) / 3.0
    df["TPV"] = tp * df["Volume"]
    vol_cum = df.groupby("Date")["Volume"].cumsum().replace(0, np.nan)
    df["VWAP"] = df.groupby("Date")["TPV"].cumsum() / vol_cum

    tr = np.maximum(
        df["High"] - df["Low"],
        np.maximum(abs(df["High"] - df["Close"].shift(1)), abs(df["Low"] - df["Close"].shift(1))),
    )
    brick = tr.rolling(14, min_periods=5).mean().bfill() * 0.75
    renko_dir = np.ones(len(df), dtype=int)
    renko_lvl = np.zeros(len(df))
    renko_lvl[0] = float(df["Close"].iloc[0])

    for i in range(1, len(df)):
        b = max(float(brick.iloc[i]), float(df["Close"].iloc[i]) * 0.0015)
        c = float(df["Close"].iloc[i])
        pl, pd_prev = renko_lvl[i - 1], renko_dir[i - 1]
        if pd_prev == 1:
            renko_lvl[i], renko_dir[i] = (pl + b, 1) if c >= pl + b else ((pl - b, -1) if c <= pl - 2 * b else (pl, 1))
        else:
            renko_lvl[i], renko_dir[i] = (pl - b, -1) if c <= pl - b else ((pl + b, 1) if c >= pl + 2 * b else (pl, -1))

    df["RENKO_DIR"] = renko_dir
    return df



evaluate_df_15m()

@st.cache_data(ttl=60, show_spinner=False)
def fetch_web_strike_ltp(strike_label: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"}
    clean_q = strike_label.replace("(BUY)", "").replace("(SELL)", "").strip()
    try:
        resp = requests.get("https://google.com", params={"q": f"{clean_q} option price LTP NSE", "hl": "en"}, headers=headers, timeout=5)
        if resp.status_code != 200:
            return "Check Dhan ↗"
        text = re.sub(r"<[^>]+>", " ", resp.text)
        for m in re.findall(r"(?:₹|Rs\.?|LTP[:\s]*|Last Price[:\s]*)\s*(\d{1,4}(?:,\d{3})*(?:\.\d{1,2})?)", text, flags=re.IGNORECASE):
            val = float(m.replace(",", ""))
            if 2.0 <= val <= 2500.0:
                return f"~₹{val:.2f} (Web)"
    except Exception:
        pass
    return "Check Dhan ↗"



def run_two_stage_scanner(max_rows: int = 18):
    lot_map = load_fno_universe()
    symbols = list(lot_map.keys())
    tickers = [f"{s}.NS" for s in symbols]
    passing = list()

    raw = yf.download(tickers, period="5d", interval="15m", group_by="ticker", progress=False, threads=True)
    if raw is None or raw.empty:
        return pd.DataFrame(), len(symbols), 0

    fetched_count = 0
    for sym in symbols:
        tk = f"{sym}.NS"
        try:
            if isinstance(raw.columns, pd.MultiIndex) and tk in raw.columns.get_level_values(0):
                sub_df = raw[tk]
                fetched_count += 1
                res = evaluate_df_15m(sym, sub_df, lot_map[sym])
                if res:
                    passing.append(res)
        except Exception:
            continue

    if not passing:
        return pd.DataFrame(), len(symbols), fetched_count

    passing.sort(key=lambda x: x["SCORE"], reverse=True)
    top_setups = passing[:max_rows]

    with ThreadPoolExecutor(max_workers=4) as pool:
        ltp_futures = {pool.submit(fetch_web_strike_ltp, row["STRIKE"]): idx for idx, row in enumerate(top_setups)}
        for fut in as_completed(ltp_futures):
            top_setups[ltp_futures[fut]]["WEB_LTP"] = fut.result()

    dhan_base = "https://" + "dhan.co/options/"
    for row in top_setups:
        sym_slug = row["SYMBOL"].lower().replace("&", "-")
        row["DHAN_CHAIN"] = f"{dhan_base}{sym_slug}-option-chain/"
        row["ENTRY_₹"] = 0.0
        row["SL_₹"] = 0.0
        row["LOCK_BE_₹"] = 0.0
        row["T1_₹"] = 0.0

    return pd.DataFrame(top_setups), len(symbols), fetched_count

st.title("⚡ MAHAKAAL 15m Crossover & Pullback Radar")
st.caption("Dual-Engine Scanner: Routes >=0.80% Trend Breakouts to BUY (1-Step ITM) and Stalled/Rejected Setups to SHORT CE/PE (1-Step OTM).")

col1, col2, col3 = st.columns(list((1.2, 1.2, 2.6)))
with col1:
    top_n = st.slider("Max Radar Rows", min_value=10, max_value=20, value=18)
with col2:
    run_btn = st.button("🔄 Scan Now", type="primary", use_container_width=True)
with col3:
    now_ist = datetime.now(IST)
    st.info(f"**IST:** `{now_ist.strftime('%H:%M:%S')}` | 1-Lot Only · Hard SL `-₹1,500` · Lock BE `+₹1,000` · Cutoff `14:45 IST`")

if "radar_df" not in st.session_state or run_btn:
    with st.spinner("Batch-scanning NSE F&O stocks on 15m & fetching Top Strike LTPs..."):
        df_res, total_syms, fetched_syms = run_two_stage_scanner(max_rows=top_n)
        st.session_state.radar_df = df_res
        st.session_state.scan_stats = (total_syms, fetched_syms)
        st.session_state.last_scan = datetime.now(IST).strftime("%H:%M:%S")

df_radar = st.session_state.radar_df
total_s, fetched_s = st.session_state.get("scan_stats", (0, 0))

if df_radar.empty:
    st.warning(f"Scanned **{fetched_s}/{total_s}** stocks (Last scan: `{st.session_state.get('last_scan', '--')} IST`) — 0 setups matched right now.")
else:
    st.success(f"Showing **{len(df_radar)}** setups out of **{fetched_s}/{total_s}** F&O stocks (Last scan: `{st.session_state.last_scan} IST`). Enter fill in **ENTRY (₹)**:")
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

    updated_rows = list()
    for _, r in edited_df.iterrows():
        entry, lot = float(r["ENTRY_₹"] or 0.0), int(r["LOT"])
        is_short = "SHORT" in str(r["SIDE"])
        if entry > 0 and lot > 0:
            if is_short:
                r["SL_₹"] = round(entry + (1500.0 / lot), 2)
                r["LOCK_BE_₹"] = round(max(0.05, entry - (1000.0 / lot)), 2)
                r["T1_₹"] = round(max(0.05, entry - (2000.0 / lot)), 2)
            else:
                r["SL_₹"] = round(max(0.05, entry - (1500.0 / lot)), 2)
                r["LOCK_BE_₹"] = round(entry + (1000.0 / lot), 2)
                r["T1_₹"] = round(entry + (2000.0 / lot), 2)
        updated_rows.append(r)

    if any(r["ENTRY_₹"] > 0 for r in updated_rows):
        st.markdown("### 🎯 Active 1-Lot Risk Levels (Auto-Adjusted for BUY vs. SHORT)")
        active_df = pd.DataFrame([r for r in updated_rows if r["ENTRY_₹"] > 0])[list(("SIDE", "STRIKE", "LOT", "ENTRY_₹", "SL_₹", "LOCK_BE_₹", "T1_₹"))]
        st.dataframe(active_df, hide_index=True, use_container_width=True)
