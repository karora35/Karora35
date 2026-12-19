import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import requests
from datetime import time as dtime

st.set_page_config(page_title="MAHAKAAL | Dynamic F&O Red Bar Scanner", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    .stApp { background-color: #0B0E14; color: #E6EDF3; }
    .rb-card {
        background-color: #131722; border: 1px solid #2A2E39; border-radius: 10px;
        padding: 14px; margin-bottom: 12px;
    }
    .badge-bull { background: rgba(0,230,118,0.15); color: #00E676; padding: 2px 8px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .badge-bear { background: rgba(255,82,82,0.15); color: #FF5252; padding: 2px 8px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .badge-mid  { background: rgba(255,183,77,0.15); color: #FFB74D; padding: 2px 8px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .range-track { width: 100%; height: 6px; background: #2A2E39; border-radius: 4px; position: relative; margin-top: 8px; }
</style>
""", unsafe_allow_html=True)

FALLBACK_FNO = [
    "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK",
    "BAJFINANCE", "LT", "SUNPHARMA", "CIPLA", "TATAMOTORS", "M&M", "MARUTI", "ASIANPAINT",
    "TITAN", "ULTRACEMCO", "WIPRO", "HCLTECH", "TECHM", "ADANIENT", "ADANIPORTS", "HINDALCO",
    "TATASTEEL", "JSWSTEEL", "NTPC", "POWERGRID", "ONGC", "COALINDIA", "BPCL", "BHARTIARTL",
    "DLF", "BANKBARODA", "PNB", "CANBK", "AUBANK", "BANDHANBNK", "FEDERALBNK", "IDFCFIRSTB",
    "BSE", "CUB", "DIXON", "TRENT", "BEL", "HAL", "BHEL", "VEDL", "INDIGO", "ZOMATO"
]

def get_dynamic_fno_movers(top_n: int = 5):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json",
        "Referer": "https://nseindia.com"
    }
    try:
        sess = requests.Session()
        sess.get("https://nseindia.com", headers=headers, timeout=5)
        resp = sess.get("https://nseindia.com", headers=headers, timeout=6)
        data = resp.json().get("data", [])
        rows = [
            {"symbol": d["symbol"], "pct": float(d["pChange"]), "ltp": float(d["lastPrice"])}
            for d in data if d.get("symbol") and d.get("symbol") != "NIFTY 50"
        ]
        if len(rows) >= top_n * 2:
            df_fno = pd.DataFrame(rows).sort_values("pct", ascending=False)
            gainers = df_fno.head(top_n)["symbol"].tolist()
            losers = df_fno.tail(top_n).sort_values("pct", ascending=True)["symbol"].tolist()
            return gainers, losers, "LIVE NSE F&O FEED"
    except Exception:
        pass

    tickers = [f"{s}.NS" for s in FALLBACK_FNO]
    raw = yf.download(tickers, period="2d", interval="1d", group_by="ticker", progress=False, threads=True)
    snap = []
    for s in FALLBACK_FNO:
        try:
            d = raw[f"{s}.NS"].dropna()
            if len(d) >= 2:
                pct = ((float(d["Close"].iloc[-1]) - float(d["Close"].iloc[-2])) / float(d["Close"].iloc[-2])) * 100
                snap.append({"symbol": s, "pct": pct})
        except Exception:
            continue
    df_fb = pd.DataFrame(snap).sort_values("pct", ascending=False)
    gainers = df_fb.head(top_n)["symbol"].tolist()
    losers = df_fb.tail(top_n).sort_values("pct", ascending=True)["symbol"].tolist()
    return gainers, losers, "YAHOO F&O SNAPSHOT"

def calc_supertrend(df: pd.DataFrame, period: int = 14, mult: float = 2.2):
    hl2 = (df['high'] + df['low']) / 2.0
    tr = np.maximum(df['high'] - df['low'], np.maximum(abs(df['high'] - df['close'].shift(1)), abs(df['low'] - df['close'].shift(1))))
    atr = tr.rolling(period).mean()
    upper = hl2 + mult * atr
    lower = hl2 - mult * atr
    st_val = np.zeros(len(df))
    direction = np.ones(len(df))
    for i in range(1, len(df)):
        if df['close'].iloc[i] > upper.iloc[i - 1]:
            direction[i] = 1
        elif df['close'].iloc[i] < lower.iloc[i - 1]:
            direction[i] = -1
        else:
            direction[i] = direction[i - 1]
            if direction[i] == 1 and lower.iloc[i] < lower.iloc[i - 1]:
                lower.iloc[i] = lower.iloc[i - 1]
            if direction[i] == -1 and upper.iloc[i] > upper.iloc[i - 1]:
                upper.iloc[i] = upper.iloc[i - 1]
        st_val[i] = lower.iloc[i] if direction[i] == 1 else upper.iloc[i]
    return round(st_val[-1], 2), int(direction[-1])



def scan_selected_symbols(symbols: list, atr_len: int = 14, atr_mult: float = 2.2):
    tickers = [f"{s}.NS" for s in symbols]
    raw = yf.download(tickers, period="5d", interval="5m", group_by="ticker", progress=False, threads=True)
    out = {}
    for sym in symbols:
        try:
            df = raw[f"{sym}.NS"].dropna().copy() if len(tickers) > 1 else raw.dropna().copy()
            if df.empty:
                continue
            if df.index.tz is None:
                df.index = df.index.tz_localize("UTC").dt.tz_convert("Asia/Kolkata")
            else:
                df.index = df.index.tz_convert("Asia/Kolkata")

            latest_date = df.index[-1].date()
            day_df = df[(df.index.date == latest_date) & (df.index.time >= dtime(9, 15))]
            if len(day_df) < 3:
                continue

            rb_high, rb_low = None, None
            for i in range(1, len(day_df)):
                if float(day_df["Close"].iloc[i]) < float(day_df["Open"].iloc[i]):
                    rb_high = float(day_df["High"].iloc[i])
                    rb_low = float(day_df["Low"].iloc[i])
                    break
            if rb_high is None:
                continue

            df_st = df.rename(columns={"High": "high", "Low": "low", "Close": "close"})
            st_lvl, st_dir = calc_supertrend(df_st, atr_len, atr_mult)
            ema5 = float(day_df["Close"].ewm(span=5, adjust=False).mean().iloc[-1])

            ltp = float(day_df["Close"].iloc[-1])
            day_open = float(day_df["Open"].iloc[0])
            pct_chg = round(((ltp - day_open) / day_open) * 100, 2)

            rb_rng = max(0.05, rb_high - rb_low)
            if ltp > rb_high:
                bucket = "ABOVE RB"
                ext_mult = round((ltp - rb_high) / rb_rng, 2)
            elif ltp < rb_low:
                bucket = "BELOW RB"
                ext_mult = round((rb_low - ltp) / rb_rng, 2)
            else:
                bucket = "WITHIN RB"
                ext_mult = 0.0

            st_aligned = (bucket == "ABOVE RB" and st_dir == 1) or (bucket == "BELOW RB" and st_dir == -1)
            day_rng = max(0.01, float(day_df["High"].max() - day_df["Low"].min()))
            pos_pct = min(96, max(4, int(((ltp - float(day_df["Low"].min())) / day_rng) * 100)))

            out[sym] = {
                "symbol": sym, "ltp": round(ltp, 2), "pct": pct_chg,
                "rb_high": round(rb_high, 2), "rb_low": round(rb_low, 2),
                "bucket": bucket, "ext": ext_mult, "st": st_lvl, "st_dir": st_dir,
                "st_aligned": st_aligned, "ema5": round(ema5, 2), "pos": pos_pct
            }
        except Exception:
            continue
    return out

st.title("⚡ MAHAKAAL | Dynamic F&O Top Momentum & Red Bar Scanner")
c1, c2, c3, c4 = st.columns([1, 1.2, 1.3, 1])
with c1:
    top_n = st.selectbox("Top Movers / Side", [5, 8, 10], index=0)
with c2:
    max_ext = st.slider("Max RB Extension (x)", 1.0, 4.0, 2.5, 0.5)
with c3:
    only_aligned = st.checkbox("Confirmed RB Breakout + ST Only", value=False)
with c4:
    if st.button("🔄 Refresh Live Scan", use_container_width=True):
        st.rerun()

with st.spinner("Scanning 200+ F&O stocks for Top Momentum Movers..."):
    gainers, losers, feed_src = get_dynamic_fno_movers(top_n=top_n)
    all_targets = list(dict.fromkeys(gainers + losers))
    metrics = scan_selected_symbols(all_targets)

st.caption(f"Feed: **{feed_src}** • Keeps gap-up/down runners as long as move beyond `5m` Red Bar is `<= {max_ext}x`.")

def render_momentum_column(title: str, sym_list: list, accent_col: str):
    st.subheader(title)
    shown = 0
    for sym in sym_list:
        item = metrics.get(sym)
        if not item:
            continue
        if item["ext"] > max_ext:
            continue
        if only_aligned and not item["st_aligned"]:
            continue
        shown += 1
        badge_cls = "badge-bull" if item["pct"] >= 0 else "badge-bear"
        rb_badge = "badge-bull" if item["bucket"] == "ABOVE RB" else ("badge-bear" if item["bucket"] == "BELOW RB" else "badge-mid")
        st_txt = f"ST {item['st']} {'↑' if item['st_dir']==1 else '↓'}"
        ext_txt = f"{item['ext']}x RB" if item["ext"] > 0 else "Inside RB"
        st.markdown(f"""
        <div class="rb-card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <strong style="font-size:17px;">{item['symbol']}</strong>
                <div>
                    <span class="{rb_badge}" style="margin-right:6px;">{item['bucket']} ({ext_txt})</span>
                    <span class="{badge_cls}">{item['pct']:+.2f}%</span>
                </div>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:baseline; margin-top:6px;">
                <span style="font-size:21px; font-weight:700;">₹{item['ltp']:,.2f}</span>
                <span style="font-size:12px; color:#8B949E;">5m RB: <b>{item['rb_low']}–{item['rb_high']}</b> | 5EMA: <b>{item['ema5']}</b> | <b>{st_txt}</b></span>
            </div>
            <div class="range-track">
                <div style="width:10px; height:10px; border-radius:50%; background:{accent_col}; position:absolute; top:-2px; left:{item['pos']}%; box-shadow:0 0 8px {accent_col};"></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    if shown == 0:
        st.info("No stocks currently match your active filter threshold.")

left_col, right_col = st.columns(2)
with left_col:
    render_momentum_column(f"🟢 Top {top_n} F&O Gainers", gainers, "#00E676")
with right_col:
    render_momentum_column(f"🔴 Top {top_n} F&O Losers", losers, "#FF5252")
