import datetime as dt
import math
import numpy as np
import pandas as pd
import pytz
import requests
import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf
from PIL import Image
from streamlit_paste_button import paste_image_button
from journal_engine import load_journal, parse_icici_any, save_to_journal

st.set_page_config(page_title="MAHAKAAL | NSE & MCX 1-Lot Option Radar", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #0b0f17; color: #e2e8f0; }
    header[data-testid="stHeader"] { display: none; }
    .block-container { padding-top: 1rem; padding-bottom: 2rem; max-width: 100%; }
    .mk-card {
        background: linear-gradient(145deg, #131b2b, #0f1623);
        border: 1px solid #1e293b; border-radius: 10px;
        padding: 12px 14px; margin-bottom: 10px;
    }
    .mk-card-buy { border-left: 4px solid #10b981; }
    .mk-card-sell { border-left: 4px solid #f59e0b; }
    .mk-card-mcx { border-left: 4px solid #38bdf8; }
    .mk-badge {
        display: inline-block; padding: 2px 8px; border-radius: 5px;
        font-size: 11px; font-weight: 700; margin-right: 4px;
    }
    .b-green { background: rgba(16,185,129,0.18); color: #34d399; }
    .b-red { background: rgba(239,68,68,0.18); color: #f87171; }
    .b-amber { background: rgba(245,158,11,0.18); color: #fbbf24; }
    .b-blue { background: rgba(56,189,248,0.18); color: #7dd3fc; }
    .mk-sub { font-size: 12px; color: #94a3b8; margin: 3px 0; }
    .mk-trade {
        background: #1a2436; padding: 6px 10px; border-radius: 6px;
        font-weight: 700; font-size: 13px; color: #f8fafc; margin-top: 6px;
    }
</style>
""", unsafe_allow_html=True)

IST = pytz.timezone("Asia/Kolkata")

NSE_UNIVERSE = [
    "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK",
    "KOTAKBANK", "BANKBARODA", "PNB", "CANBK", "TATAMOTORS", "M&M", "MARUTI",
    "BAJFINANCE", "SHRIRAMFIN", "SBILIFE", "HDFCLIFE", "LT", "LTTS", "WIPRO",
    "TECHM", "HCLTECH", "SUNPHARMA", "LAURUSLABS", "CIPLA", "DRREDDY",
    "ASIANPAINT", "TITAN", "TRENT", "DLF", "LODHA", "ADANIENT", "ADANIPORTS",
    "TATASTEEL", "JSWSTEEL", "HINDALCO", "VEDL", "SAIL", "NTPC", "POWERGRID",
    "COALINDIA", "ONGC", "BPCL", "SRF", "PIIND", "BLUESTARCO", "VOLTAS", "INDIGO"
]

MCX_COMMODITIES = {
    "CRUDEOIL": {"ticker": "CL=F", "lot": 100, "step": 50},
    "NATURALGAS": {"ticker": "NG=F", "lot": 1250, "step": 5},
    "GOLD": {"ticker": "GC=F", "lot": 100, "step": 100},
    "SILVER": {"ticker": "SI=F", "lot": 30, "step": 250},
}

@st.cache_data(ttl=1800)
def fetch_nse_ban_list() -> set:
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get("https://nseindia.com", headers=headers, timeout=6)
        if r.status_code == 200:
            lines = [ln.split(",")[-1].strip().upper() for ln in r.text.splitlines() if ln.strip()]
            return {sym for sym in lines if sym.isalpha()}
    except Exception:
        pass
    return set()

def compute_indicators(df: pd.DataFrame, st_period: int = 14, st_mult: float = 2.2) -> pd.DataFrame:
    df = df.copy()
    hl2 = (df["High"] + df["Low"]) / 2.0
    tr = pd.concat([
        df["High"] - df["Low"],
        (df["High"] - df["Close"].shift(1)).abs(),
        (df["Low"] - df["Close"].shift(1)).abs(),
    ], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / st_period, adjust=False).mean()
    upper = hl2 + st_mult * atr
    lower = hl2 - st_mult * atr
    st_dir = np.ones(len(df), dtype=int)
    st_val = np.zeros(len(df), dtype=float)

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
        st_val[i] = lower.iloc[i] if st_dir[i] == 1 else upper.iloc[i]

    df["EMA5"] = df["Close"].ewm(span=5, adjust=False).mean()
    df["ST_DIR"] = st_dir
    df["ST_VAL"] = st_val
    return df

def get_strike_step(spot: float) -> float:
    if spot < 150: return 2.5
    if spot < 300: return 5.0
    if spot < 1000: return 10.0
    if spot < 2500: return 20.0
    return 50.0

def est_option_prem(spot: float, strike: float, opt_type: str, iv_pct: float = 24.0, dte_days: float = 7.0) -> float:
    t = max(dte_days, 1.0) / 365.0
    sigma = max(iv_pct, 12.0) / 100.0
    d1 = (math.log(spot / strike) + 0.5 * sigma * sigma * t) / (sigma * math.sqrt(t))
    d2 = d1 - sigma * math.sqrt(t)
    nd1 = 0.5 * (1.0 + math.erf(d1 / math.sqrt(2.0)))
    nd2 = 0.5 * (1.0 + math.erf(d2 / math.sqrt(2.0)))
    if opt_type == "CE":
        prem = spot * nd1 - strike * nd2
    else:
        prem = strike * (1.0 - nd2) - spot * (1.0 - nd1)
    return round(max(prem, 0.5), 1)




@st.cache_data(ttl=120)
def scan_nse_mtf(replay_date: dt.date | None = None, custom_symbols: list[str] | None = None):
    ban_set = fetch_nse_ban_list()
    symbols = list(dict.fromkeys((custom_symbols or []) + NSE_UNIVERSE))
    now_ist = dt.datetime.now(IST)
    is_replay = replay_date is not None and replay_date != now_ist.date()

    buy_setups, sell_setups, movers = [], [], []

    for sym in symbols:
        if sym in ban_set:
            continue
        raw = yf.download(f"{sym}.NS", period="7d", interval="5m", progress=False)
        if raw.empty:
            continue
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = raw.columns.get_level_values(0)
        raw.index = raw.index.tz_convert(IST)
        raw = compute_indicators(raw, 14, 2.2)

        df_15m = raw.resample("15min", offset="15min").agg({
            "Open": "first", "High": "max", "Low": "min", "Close": "last"
        }).dropna()
        if len(df_15m) < 15:
            continue
        df_15m = compute_indicators(df_15m, 14, 2.2)

        target_day = replay_date if is_replay else raw.index[-1].date()
        day_df = raw[raw.index.date == target_day]
        day_15m = df_15m[df_15m.index.date == target_day]
        if len(day_df) < 4 or day_15m.empty:
            continue

        day_open = float(day_df["Open"].iloc[0])
        curr_bar = day_df.iloc[-1]
        spot = float(curr_bar["Close"])
        ema5 = float(curr_bar["EMA5"])
        st_dir = int(curr_bar["ST_DIR"])
        st_val = float(curr_bar["ST_VAL"])
        day_chg = ((spot - day_open) / day_open) * 100.0
        movers.append({"Symbol": sym, "Spot": round(spot, 2), "Chg%": round(day_chg, 2)})

        # Latest completed/active 15m trend alignment
        c15 = float(day_15m["Close"].iloc[-1])
        ema15 = float(day_15m["EMA5"].iloc[-1])
        st15_dir = int(day_15m["ST_DIR"].iloc[-1])

        # Determine active session (Session 1: 09:15, Session 2: 12:45)
        bar_time = curr_bar.name.time()
        use_s2 = bar_time >= dt.time(13, 0)
        sess_tag = "S2" if use_s2 else "S1"
        rb_window = day_df.between_time("12:45", "13:15") if use_s2 else day_df.between_time("09:15", "09:35")
        red_bars = rb_window[rb_window["Close"] < rb_window["Open"]]
        if red_bars.empty:
            continue

        rb = red_bars.iloc[0]
        rb_hi, rb_lo = float(rb["High"]), float(rb["Low"])
        rb_mid = (rb_hi + rb_lo) / 2.0
        rb_width_pct = ((rb_hi - rb_lo) / rb_lo) * 100.0
        if rb_width_pct < 0.45:
            continue

        step = get_strike_step(spot)
        atm = round(spot / step) * step
        iv_est = max(18.0, min(42.0, rb_width_pct * 24.0))
        sig_time = curr_bar.name.strftime("%H:%M")

        # 2-bar breakout confirmation check
        prev_close = float(day_df["Close"].iloc[-2])
        two_bar_up = spot > rb_hi and prev_close > rb_hi
        two_bar_dn = spot < rb_lo and prev_close < rb_lo
        ext_ratio = abs(spot - rb_mid) / max(rb_hi - rb_lo, 0.01)

        # --- ROUTE A: HIGH-CONVICTION 5m+15m OPTION BUYING (Day Move >= 1.25% & RB >= 0.70%) ---
        if (is_replay or bar_time >= dt.time(9, 35)) and rb_width_pct >= 0.70 and abs(day_chg) >= 1.25:
            if two_bar_up and spot > ema5 and st_dir == 1 and c15 > ema15 and st15_dir == 1:
                if ext_ratio <= 1.0 and iv_est <= 32.0:
                    strike = atm  # ATM strike for Delta ~0.50
                    prem = max(10.0, est_option_prem(spot, strike, "CE", iv_est))
                    buy_setups.append({
                        "Symbol": sym, "Spot": spot, "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi,
                        "EMA5": ema5, "ST": st_val, "ST_Dir": "↑", "Tag": f"{sess_tag} BUY CE @{sig_time} (5m+15m)",
                        "Action": f"BUY {int(strike) if strike.is_integer() else strike} CE @ ~₹{prem}",
                        "Tgt": round(prem * 1.45, 1), "SL": round(prem * 0.65, 1), "SpotSL": round(rb_lo, 2),
                        "Score": abs(day_chg) + rb_width_pct
                    })
            elif two_bar_dn and spot < ema5 and st_dir == -1 and c15 < ema15 and st15_dir == -1:
                if ext_ratio <= 1.0 and iv_est <= 32.0:
                    strike = atm  # ATM strike for Delta ~0.50
                    prem = max(10.0, est_option_prem(spot, strike, "PE", iv_est))
                    buy_setups.append({
                        "Symbol": sym, "Spot": spot, "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi,
                        "EMA5": ema5, "ST": st_val, "ST_Dir": "↓", "Tag": f"{sess_tag} BUY PE @{sig_time} (5m+15m)",
                        "Action": f"BUY {int(strike) if strike.is_integer() else strike} PE @ ~₹{prem}",
                        "Tgt": round(prem * 1.45, 1), "SL": round(prem * 0.65, 1), "SpotSL": round(rb_hi, 2),
                        "Score": abs(day_chg) + rb_width_pct
                    })

        # --- ROUTE B: SAFE OPTION SELLING & TRAPS (Low-Beta < 1.0% or Extended/High-IV) ---
        if sym in {b["Symbol"] for b in buy_setups}:
            continue  # Strictly 1 direction per stock

        # Extended breakout or IV > 32% routed to Safe Sell
        if (is_replay or bar_time >= dt.time(9, 35)) and (ext_ratio > 1.0 or iv_est > 32.0):
            if two_bar_up and spot > ema5 and st_dir == 1 and c15 > ema15 and st15_dir == 1:
                strike = math.floor((rb_lo * 0.9965) / step) * step
                prem = max(7.0, est_option_prem(spot, strike, "PE", iv_est))
                sell_setups.append({
                    "Symbol": sym, "Spot": spot, "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi,
                    "EMA5": ema5, "ST": st_val, "ST_Dir": "↑", "Tag": f"{sess_tag} SAFE SELL PE @{sig_time}",
                    "Action": f"SELL {int(strike) if strike.is_integer() else strike} PE @ ~₹{prem}",
                    "Tgt": round(prem * 0.45, 1), "SL": round(prem * 1.65, 1), "SpotSL": round(rb_lo * 0.9965, 2),
                    "Score": rb_width_pct
                })
            elif two_bar_dn and spot < ema5 and st_dir == -1 and c15 < ema15 and st15_dir == -1:
                strike = math.ceil((rb_hi * 1.0035) / step) * step
                prem = max(7.0, est_option_prem(spot, strike, "CE", iv_est))
                sell_setups.append({
                    "Symbol": sym, "Spot": spot, "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi,
                    "EMA5": ema5, "ST": st_val, "ST_Dir": "↓", "Tag": f"{sess_tag} SAFE SELL CE @{sig_time}",
                    "Action": f"SELL {int(strike) if strike.is_integer() else strike} CE @ ~₹{prem}",
                    "Tgt": round(prem * 0.45, 1), "SL": round(prem * 1.65, 1), "SpotSL": round(rb_hi * 1.0035, 2),
                    "Score": rb_width_pct
                })

        # Low-beta consolidation (< 1.0% move, >= 10:00 IST, reclaimed RB midpoint, 5m+15m aligned)
        elif (is_replay or bar_time >= dt.time(10, 0)) and abs(day_chg) < 1.0 and rb_lo <= spot <= rb_hi:
            if spot <= ema5 and spot <= rb_mid and st_dir == -1 and c15 <= ema15 and st15_dir == -1:
                strike = math.ceil((rb_hi * 1.0035) / step) * step
                prem = max(7.0, est_option_prem(spot, strike, "CE", iv_est))
                sell_setups.append({
                    "Symbol": sym, "Spot": spot, "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi,
                    "EMA5": ema5, "ST": st_val, "ST_Dir": "↓", "Tag": f"{sess_tag} SAFE SELL CE @{sig_time} (MTF)",
                    "Action": f"SELL {int(strike) if strike.is_integer() else strike} CE @ ~₹{prem}",
                    "Tgt": round(prem * 0.45, 1), "SL": round(prem * 1.65, 1), "SpotSL": round(rb_hi * 1.0035, 2),
                    "Score": 1.0 - abs(day_chg)
                })
            elif spot >= ema5 and spot >= rb_mid and st_dir == 1 and c15 >= ema15 and st15_dir == 1:
                strike = math.floor((rb_lo * 0.9965) / step) * step
                prem = max(7.0, est_option_prem(spot, strike, "PE", iv_est))
                sell_setups.append({
                    "Symbol": sym, "Spot": spot, "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi,
                    "EMA5": ema5, "ST": st_val, "ST_Dir": "↑", "Tag": f"{sess_tag} SAFE SELL PE @{sig_time} (MTF)",
                    "Action": f"SELL {int(strike) if strike.is_integer() else strike} PE @ ~₹{prem}",
                    "Tgt": round(prem * 0.45, 1), "SL": round(prem * 1.65, 1), "SpotSL": round(rb_lo * 0.9965, 2),
                    "Score": 1.0 - abs(day_chg)
                })

    buy_setups.sort(key=lambda x: x["Score"], reverse=True)
    sell_setups.sort(key=lambda x: x["Score"], reverse=True)
    movers_df = pd.DataFrame(movers)
    return buy_setups[:5], sell_setups[:5], movers_df

@st.cache_data(ttl=180)
def scan_mcx_30m():
    mcx_cards = []
    for name, info in MCX_COMMODITIES.items():
        raw = yf.download(info["ticker"], period="5d", interval="30m", progress=False)
        if raw.empty:
            continue
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = raw.columns.get_level_values(0)
        raw.index = raw.index.tz_convert(IST)
        raw = compute_indicators(raw, 14, 2.2)

        today_df = raw[raw.index.date == raw.index[-1].date()]
        if today_df.empty:
            continue
        red_bars = today_df[today_df["Close"] < today_df["Open"]]
        if red_bars.empty:
            continue
        rb = red_bars.iloc[0]
        curr = today_df.iloc[-1]
        spot = float(curr["Close"])
        rb_hi, rb_lo = float(rb["High"]), float(rb["Low"])
        direction = (
            "BULLISH (CE / SELL PE)" if spot > rb_hi and curr["ST_DIR"] == 1
            else "BEARISH (PE / SELL CE)" if spot < rb_lo and curr["ST_DIR"] == -1
            else "INSIDE 30m RB (WAIT)"
        )
        mcx_cards.append({
            "Name": name,
            "Spot": round(spot, 2),
            "RB_Lo": round(rb_lo, 2),
            "RB_Hi": round(rb_hi, 2),
            "EMA5": round(float(curr["EMA5"]), 2),
            "ST": round(float(curr["ST_VAL"]), 2),
            "ST_Dir": "↑" if curr["ST_DIR"] == 1 else "↓",
            "Signal": direction,
            "PinSL": round(rb_lo if curr["ST_DIR"] == 1 else rb_hi, 2),
        })
    return mcx_cards





st.markdown("### ⚡ MAHAKAAL | NSE & MCX 1-Lot Option Radar (`5m + 15m MTF`)")

top1, top2, top3, top4 = st.columns([1.2, 1.3, 1.5, 1.2])
with top1:
    replay_on = st.toggle("⏪ Day Replay Mode", value=False)
with top2:
    replay_dt = st.date_input("Replay Date", value=dt.date.today() - dt.timedelta(days=1), disabled=not replay_on)
with top3:
    custom_raw = st.text_input("Custom Movers (comma separated)", placeholder="e.g. DIXON, TRENT, HAL")
with top4:
    lot_sz = st.number_input("1-Lot Size (Discipline Calc)", min_value=1, value=325, step=25)

pts_be = round(1000.0 / lot_sz, 2)
pts_tgt = round(2500.0 / lot_sz, 2)
pts_sl = round(1500.0 / lot_sz, 2)
st.info(
    f"🛡️ **1-Lot Discipline (Lot {lot_sz}):** "
    f"Lock BE at **+₹1,000 ({pts_be} pts)** | Target **+₹2,500 ({pts_tgt} pts)** | "
    f"Max SL **-₹1,500 ({pts_sl} pts)** | **Max 2 Trades/Day**"
)

custom_list = [s.strip().upper() for s in custom_raw.split(",") if s.strip()]
active_date = replay_dt if replay_on else None
buy_list, sell_list, movers_df = scan_nse_mtf(replay_date=active_date, custom_symbols=custom_list)

if not movers_df.empty:
    m_col1, m_col2 = st.columns(2)
    with m_col1:
        st.caption("📈 Live Top 5 Gainers")
        st.dataframe(movers_df.sort_values("Chg%", ascending=False).head(5), hide_index=True, use_container_width=True)
    with m_col2:
        st.caption("📉 Live Top 5 Losers")
        st.dataframe(movers_df.sort_values("Chg%", ascending=True).head(5), hide_index=True, use_container_width=True)

st.markdown("#### 🛡️ Top 5 NSE Option Selling & Trap Setups (`5m + 15m MTF`)")
if not sell_list:
    st.caption("No MTF-aligned Option Selling setups active yet (unlocks >= 09:35 / 10:00 IST).")
else:
    s_cols = st.columns(len(sell_list))
    for col, item in zip(s_cols, sell_list):
        with col:
            chg_cls = "b-green" if item["Chg"] >= 0 else "b-red"
            st.markdown(
                f"<div class='mk-card mk-card-sell'>"
                f"<b>{item['Symbol']}</b> <span class='mk-badge {chg_cls}'>{item['Chg']:+.2f}%</span>"
                f"<div style='font-size:18px;font-weight:700;'>₹{item['Spot']:,.2f}</div>"
                f"<div class='mk-sub'>RB: {item['RB_Lo']}–{item['RB_Hi']} | 5EMA: {item['EMA5']:.2f} | ST: {item['ST']:.2f}{item['ST_Dir']}</div>"
                f"<span class='mk-badge b-amber'>{item['Tag']}</span>"
                f"<div class='mk-trade'>{item['Action']}</div>"
                f"<div class='mk-sub'>Opt Tgt: ₹{item['Tgt']} | Opt SL: ₹{item['SL']} (Spot SL: {item['SpotSL']})</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

st.markdown("#### 🚀 Top 5 NSE High-Conviction Option Buying Setups (`>=1.25% Move + 5m+15m MTF`)")
if not buy_list:
    st.caption("No 1.25%+ MTF-aligned Option Buying setups active yet (unlocks >= 09:35 IST).")
else:
    b_cols = st.columns(len(buy_list))
    for col, item in zip(b_cols, buy_list):
        with col:
            chg_cls = "b-green" if item["Chg"] >= 0 else "b-red"
            st.markdown(
                f"<div class='mk-card mk-card-buy'>"
                f"<b>{item['Symbol']}</b> <span class='mk-badge {chg_cls}'>{item['Chg']:+.2f}%</span>"
                f"<div style='font-size:18px;font-weight:700;'>₹{item['Spot']:,.2f}</div>"
                f"<div class='mk-sub'>RB: {item['RB_Lo']}–{item['RB_Hi']} | 5EMA: {item['EMA5']:.2f} | ST: {item['ST']:.2f}{item['ST_Dir']}</div>"
                f"<span class='mk-badge b-green'>{item['Tag']}</span>"
                f"<div class='mk-trade'>{item['Action']}</div>"
                f"<div class='mk-sub'>Opt Tgt: ₹{item['Tgt']} | Opt SL: ₹{item['SL']} (Spot SL: {item['SpotSL']})</div>"
                f"</div>",
                unsafe_allow_html=True,
            )





st.divider()
st.markdown("#### 🛢️ MCX Commodity Live Radar (30m Red Bar + Pinned SL Guard)")
mcx_list = scan_mcx_30m()
if mcx_list:
    m_cols = st.columns(len(mcx_list))
    for col, m in zip(m_cols, mcx_list):
        with col:
            st.markdown(
                f"<div class='mk-card mk-card-mcx'>"
                f"<b>{m['Name']}</b> <span class='mk-badge b-blue'>{m['Signal']}</span>"
                f"<div style='font-size:18px;font-weight:700;'>{m['Spot']:,.2f}</div>"
                f"<div class='mk-sub'>30m RB: {m['RB_Lo']}–{m['RB_Hi']} | 5EMA: {m['EMA5']} | ST: {m['ST']}{m['ST_Dir']}</div>"
                f"<div class='mk-sub'>Suggested Pin SL: <b>{m['PinSL']}</b></div>"
                f"</div>",
                unsafe_allow_html=True,
            )

g1, g2, g3 = st.columns([1.2, 1.2, 1.2])
with g1:
    pin_sym = st.text_input("Pin SL Guard Symbol", placeholder="e.g. CRUDEOIL or SBIN")
with g2:
    pin_sl_price = st.number_input("Pinned Spot SL Level", min_value=0.0, value=0.0, step=0.5)
with g3:
    pin_dir = st.selectbox("Alert When Spot Breaks", ["Below SL (Long Exit)", "Above SL (Short Exit)"])

if pin_sym.strip() and pin_sl_price > 0:
    sym_u = pin_sym.strip().upper()
    live_px = None
    for m in mcx_list:
        if m["Name"] == sym_u:
            live_px = m["Spot"]
    if live_px is None and not movers_df.empty:
        hit = movers_df[movers_df["Symbol"] == sym_u]
        if not hit.empty:
            live_px = float(hit["Spot"].iloc[0])

    if live_px is not None:
        breached = (pin_dir.startswith("Below") and live_px <= pin_sl_price) or (
            pin_dir.startswith("Above") and live_px >= pin_sl_price
        )
        if breached:
            st.error(f"🚨 PIN SL BREACHED on {sym_u}! Live: {live_px} | Pin SL: {pin_sl_price}")
            components.html(
                f"<script>window.speechSynthesis.speak(new SpeechSynthesisUtterance('Alert! Pin stop loss hit on {sym_u}'));</script>",
                height=0,
            )
        else:
            st.success(f"✅ {sym_u} Safe | Live: {live_px} vs Pin SL: {pin_sl_price}")

st.divider()
st.subheader("📸 Auto-OCR Trade Journal (Single Master Sheet)")

j_col1, j_col2 = st.columns([1, 1])
with j_col1:
    paste_res = paste_image_button("📋 Paste Tradebook Screenshot (Ctrl+V)", key="paste_tb")
with j_col2:
    up_file = st.file_uploader("Or Upload Screenshot / CSV / Excel", type=["png", "jpg", "jpeg", "csv", "xlsx"])

pasted_img = paste_res.image_data if paste_res.image_data is not None else None
if pasted_img is None and up_file is not None and up_file.name.lower().endswith((".png", ".jpg", ".jpeg")):
    pasted_img = Image.open(up_file)
    up_file = None

if pasted_img is not None or up_file is not None:
    if pasted_img is not None:
        st.image(pasted_img, caption="Pasted Trade Book", use_container_width=True)
    with st.spinner("Reading trades & calculating P&L..."):
        parsed_df = parse_icici_any(pil_image=pasted_img, uploaded_file=up_file)

    if parsed_df.empty:
        st.warning("No completed Buy/Sell pairs found. Ensure Contract, Buy/Sell, Qty, and Trade Price are visible.")
    else:
        edited_df = st.data_editor(parsed_df, num_rows="dynamic", use_container_width=True)
        edited_df["Points"] = (edited_df["Sell Price"] - edited_df["Buy Price"]).round(2)
        edited_df["Gross P&L"] = (edited_df["Points"] * edited_df["Qty"]).round(2)
        edited_df["Net P&L"] = (edited_df["Gross P&L"] - edited_df["Brokerage"]).round(2)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Gross P&L", f"₹{edited_df['Gross P&L'].sum():,.2f}")
        m2.metric("Net P&L (After Brok)", f"₹{edited_df['Net P&L'].sum():,.2f}")
        m3.metric(
            "Legs Closed",
            f"{len(edited_df)}",
            delta="Over Max 2 Rule!" if len(edited_df) > 2 else "Within Limit",
            delta_color="inverse" if len(edited_df) > 2 else "normal",
        )
        m4.metric("Win Rate", f"{(edited_df['Net P&L'] > 0).mean() * 100:.0f}%")

        if st.button("💾 Append Date-Wise to Master Sheet", type="primary"):
            save_to_journal(edited_df)
            st.toast("Master sheet updated date-wise!")

hist_df = load_journal()
if not hist_df.empty:
    st.dataframe(hist_df, use_container_width=True)





            
