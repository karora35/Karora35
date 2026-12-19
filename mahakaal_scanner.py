import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import time as dtime

st.set_page_config(page_title="MAHAKAAL | Red Bar & 5 EMA Scanner", layout="wide", initial_sidebar_state="collapsed")

# Ultra-compact CSS so 5 Bullish + 5 Bearish cards fit on a single screen without scrolling
st.markdown("""
<style>
    .block-container { padding-top: 0.75rem !important; padding-bottom: 0.5rem !important; padding-left: 1.5rem !important; padding-right: 1.5rem !important; }
    header[data-testid="stHeader"] { display: none; }
    .stApp { background: radial-gradient(circle at top right, #131B2E 0%, #090C12 65%); color: #E6EDF3; }
    .sec-hdr-bull { font-size: 15px; font-weight: 700; color: #00E676; margin: 4px 0 8px 0; letter-spacing: 0.4px; }
    .sec-hdr-bear { font-size: 15px; font-weight: 700; color: #FF5252; margin: 10px 0 8px 0; letter-spacing: 0.4px; }
    .mk-card {
        background: linear-gradient(145deg, #141926 0%, #0F131D 100%);
        border: 1px solid #232A3B; border-radius: 10px;
        padding: 10px 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.35);
    }
    .mk-sym { font-size: 14px; font-weight: 800; color: #FFFFFF; letter-spacing: 0.3px; }
    .mk-ltp { font-size: 17px; font-weight: 700; color: #F8FAFC; margin: 2px 0; }
    .mk-meta { font-size: 10.5px; color: #94A3B8; line-height: 1.35; }
    .pill-bull { background: rgba(0,230,118,0.14); color: #00E676; padding: 1px 6px; border-radius: 5px; font-weight: 700; font-size: 10.5px; }
    .pill-bear { background: rgba(255,82,82,0.14); color: #FF5252; padding: 1px 6px; border-radius: 5px; font-weight: 700; font-size: 10.5px; }
    .pill-blue { background: rgba(41,182,246,0.15); color: #29B6F6; padding: 1px 6px; border-radius: 5px; font-weight: 700; font-size: 10px; }
    .pill-warn { background: rgba(255,183,77,0.15); color: #FFB74D; padding: 1px 6px; border-radius: 5px; font-weight: 700; font-size: 10px; }
    .track-bar { width: 100%; height: 4px; background: #1E2536; border-radius: 3px; position: relative; margin: 7px 0 5px 0; }
</style>
""", unsafe_allow_html=True)

FNO_UNIVERSE = [
    "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK",
    "BAJFINANCE", "BAJAJFINSV", "LT", "SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN",
    "TATAMOTORS", "M&M", "MARUTI", "BAJAJ-AUTO", "EICHERMOT", "HEROMOTOCO", "TVSMOTOR",
    "ASIANPAINT", "TITAN", "ULTRACEMCO", "GRASIM", "AMBUJACEM", "WIPRO", "HCLTECH", "TECHM",
    "LTIM", "PERSISTENT", "COFORGE", "ADANIENT", "ADANIPORTS", "HINDALCO", "TATASTEEL",
    "JSWSTEEL", "VEDL", "NMDC", "NATIONALUM", "NTPC", "POWERGRID", "ONGC", "COALINDIA",
    "BPCL", "IOC", "GAIL", "BHARTIARTL", "DLF", "GODREJPROP", "OBEROIRLTY", "LODHA",
    "BANKBARODA", "PNB", "CANBK", "AUBANK", "BANDHANBNK", "FEDERALBNK", "IDFCFIRSTB",
    "INDUSINDBK", "RBLBANK", "BSE", "CDSL", "MCX", "ANGELONE", "CUB", "DIXON", "TRENT",
    "BEL", "HAL", "BHEL", "MAZDOCK", "INDIGO", "ZOMATO", "POLICYBZR", "PAYTM", "JIOFIN",
    "CHOLAFIN", "SHRIRAMFIN", "MUTHOOTFIN", "PFC", "RECLTD", "IRCTC", "RVNL", "POLYCAB",
    "HAVELLS", "VOLTAS", "BLUESTARCO", "SIEMENS", "ABB", "CUMMINSIND", "BHARATFORG"
]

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



def scan_all_fno(symbols: list, atr_len: int = 14, atr_mult: float = 2.2):
    tickers = [f"{s}.NS" for s in symbols]
    raw = yf.download(tickers, period="5d", interval="5m", group_by="ticker", progress=False, threads=True)
    all_items = []

    for sym in symbols:
        try:
            df = raw[f"{sym}.NS"].dropna().copy()
            if df.empty:
                continue
            if df.index.tz is None:
                df.index = df.index.tz_localize("UTC").dt.tz_convert("Asia/Kolkata")
            else:
                df.index = df.index.tz_convert("Asia/Kolkata")

            unique_dates = sorted(list(set(df.index.date)))
            if len(unique_dates) < 2:
                continue
            latest_date = unique_dates[-1]
            prev_date = unique_dates[-2]

            prev_close = float(df[df.index.date == prev_date]["Close"].iloc[-1])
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
            pct_chg = round(((ltp - prev_close) / prev_close) * 100, 2)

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
            near_ema5 = (abs(ltp - ema5) / ltp * 100) <= 0.35

            if st_aligned and 0.0 <= ext_mult <= 1.5 and near_ema5:
                setup_tag = "🎯 RB + 5EMA RETEST"
                pill_cls = "pill-bull" if bucket == "ABOVE RB" else "pill-bear"
                is_actionable = True
            elif st_aligned and 0.0 <= ext_mult <= 1.2:
                setup_tag = "🚀 EARLY BREAKOUT" if bucket == "ABOVE RB" else "🔻 EARLY BREAKDOWN"
                pill_cls = "pill-bull" if bucket == "ABOVE RB" else "pill-bear"
                is_actionable = True
            elif (pct_chg <= -1.0 and bucket == "ABOVE RB") or (pct_chg >= 1.0 and bucket == "BELOW RB"):
                setup_tag = "🔄 GAP REVERSAL"
                pill_cls = "pill-blue"
                is_actionable = True
            elif ext_mult > 2.2:
                setup_tag = "⚠️ EXTENDED (>2.2x)"
                pill_cls = "pill-warn"
                is_actionable = False
            else:
                setup_tag = "⏳ INSIDE / WATCH"
                pill_cls = "pill-warn"
                is_actionable = False

            day_rng = max(0.01, float(day_df["High"].max() - day_df["Low"].min()))
            pos_pct = min(94, max(4, int(((ltp - float(day_df["Low"].min())) / day_rng) * 100)))

            all_items.append({
                "symbol": sym, "ltp": round(ltp, 2), "pct": pct_chg,
                "rb_high": round(rb_high, 2), "rb_low": round(rb_low, 2),
                "bucket": bucket, "ext": ext_mult, "st": st_lvl, "st_dir": st_dir,
                "ema5": round(ema5, 2), "pos": pos_pct,
                "setup_tag": setup_tag, "pill_cls": pill_cls, "is_actionable": is_actionable
            })
        except Exception:
            continue
    return all_items

# Slim Single-Row Header Bar
h1, h2, h3, h4 = st.columns([2.4, 1.2, 1.3, 0.8])
with h1:
    st.markdown("<div style='font-size:19px; font-weight:800; color:#F8FAFC; padding-top:4px;'>⚡ MAHAKAAL | Red Bar Radar</div>", unsafe_allow_html=True)
with h2:
    max_ext = st.slider("Max RB Ext (x)", 1.0, 5.0, 3.5, 0.5, label_visibility="collapsed")
with h3:
    actionable_only = st.checkbox("🎯 Actionable Entries Only", value=True)
with h4:
    if st.button("🔄 Refresh", use_container_width=True):
        st.rerun()

with st.spinner("Scanning F&O setups..."):
    scanned = scan_all_fno(FNO_UNIVERSE)

filtered = [x for x in scanned if x["ext"] <= max_ext and (not actionable_only or x["is_actionable"])]
bull_5 = sorted([x for x in filtered if x["bucket"] == "ABOVE RB" or (x["bucket"] == "WITHIN RB" and x["pct"] > 0)], key=lambda k: (k["is_actionable"], abs(k["pct"])), reverse=True)[:5]
bear_5 = sorted([x for x in filtered if x["bucket"] == "BELOW RB" or (x["bucket"] == "WITHIN RB" and x["pct"] < 0)], key=lambda k: (k["is_actionable"], abs(k["pct"])), reverse=True)[:5]

def render_5_card_row(header_html: str, items: list, dot_col: str, border_accent: str):
    st.markdown(header_html, unsafe_allow_html=True)
    if not items:
        st.info("No setups match right now — uncheck 'Actionable Entries Only' above to view all movers.")
        return
    cols = st.columns(5)
    for idx in range(5):
        with cols[idx]:
            if idx >= len(items):
                continue
            item = items[idx]
            pct_cls = "pill-bull" if item["pct"] >= 0 else "pill-bear"
            st_arrow = "↑" if item["st_dir"] == 1 else "↓"
            st.markdown(f"""
            <div class="mk-card" style="border-top: 2px solid {border_accent};">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span class="mk-sym">{item['symbol']}</span>
                    <span class="{pct_cls}">{item['pct']:+.2f}%</span>
                </div>
                <div class="mk-ltp">₹{item['ltp']:,.2f}</div>
                <div class="mk-meta">RB: <b>{item['rb_low']}–{item['rb_high']}</b> ({item['ext']}x)</div>
                <div class="mk-meta">5EMA: <b>{item['ema5']}</b> | ST: <b>{item['st']}{st_arrow}</b></div>
                <div class="track-bar">
                    <div style="width:8px; height:8px; border-radius:50%; background:{dot_col}; position:absolute; top:-2px; left:{item['pos']}%; box-shadow:0 0 7px {dot_col};"></div>
                </div>
                <div style="margin-top:4px;"><span class="{item['pill_cls']}">{item['setup_tag']}</span></div>
            </div>
            """, unsafe_allow_html=True)

render_5_card_row("<div class='sec-hdr-bull'>🟢 Bullish Entry Setups (Top 5 Above 5m Red Bar)</div>", bull_5, "#00E676", "#00E676")
render_5_card_row("<div class='sec-hdr-bear'>🔴 Bearish Entry Setups (Top 5 Below 5m Red Bar)</div>", bear_5, "#FF5252", "#FF5252")
