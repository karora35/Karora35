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

st.set_page_config(page_title="MAHAKAAL | Red Bar Radar", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #070b0e; color: #e2e8f0; font-family: 'Inter', sans-serif; }
    header[data-testid="stHeader"] { display: none; }
    .block-container { padding: 0.75rem 1.2rem 2rem 1.2rem; max-width: 100%; }
    div[data-baseweb="input"], div[data-baseweb="select"] > div, .stTextInput input, .stNumberInput input, .stDateInput input {
        background-color: #0e151b !important; color: #e2e8f0 !important; border: 1px solid #1e2d38 !important; font-size: 13px !important;
        div[data-baseweb="select"] ul, div[data-baseweb="popover"] { background-color: #0e151b !important; color: #e2e8f0 !important; }

    }
    label, .stWidgetLabel p { color: #8fa3b0 !important; font-size: 11px !important; text-transform: uppercase; letter-spacing: 0.5px; }
    [data-testid="stFileUploader"] section { background-color: #0e151b !important; border: 1px dashed #233642 !important; color: #94a3b8 !important; }
    [data-testid="stDataFrame"], [data-testid="stDataEditor"] { background-color: #0e151b !important; border: 1px solid #1c2a35; border-radius: 8px; }
    .mk-header {
        display: flex; justify-content: space-between; align-items: center;
        background: linear-gradient(90deg, #0b1917 0%, #0d131a 55%, #1c0f13 100%);
        border: 1px solid #1c2e2b; border-radius: 10px; padding: 10px 16px; margin-bottom: 10px;
    }
    .mk-title { font-size: 18px; font-weight: 800; color: #f8fafc; letter-spacing: 0.4px; }
    .mk-sub-tag { font-size: 11px; color: #34d399; font-weight: 600; }
    .mk-sec-bar {
        font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.8px;
        padding: 6px 12px; border-radius: 6px; margin: 10px 0 8px 0;
    }
    .sec-green { background: rgba(16,185,129,0.12); color: #34d399; border-left: 3px solid #10b981; }
    .sec-amber { background: rgba(245,158,11,0.12); color: #fbbf24; border-left: 3px solid #f59e0b; }
    .sec-red { background: rgba(239,68,68,0.12); color: #f87171; border-left: 3px solid #ef4444; }
    .sec-blue { background: rgba(56,189,248,0.12); color: #7dd3fc; border-left: 3px solid #38bdf8; }
    .mk-card { background: #0d141a; border: 1px solid #1b2832; border-radius: 8px; padding: 10px 12px; margin-bottom: 8px; }
    .mk-card-above { background: linear-gradient(160deg, #0b1d19, #0c1318); border-color: #163b32; }
    .mk-card-within { background: linear-gradient(160deg, #1d180c, #0c1318); border-color: #3d3014; }
    .mk-card-below { background: linear-gradient(160deg, #1f0e12, #0c1318); border-color: #421922; }
    .mk-pill { display: inline-block; padding: 1px 6px; border-radius: 4px; font-size: 10px; font-weight: 700; }
    .p-green { background: rgba(16,185,129,0.2); color: #34d399; }
    .p-red { background: rgba(239,68,68,0.2); color: #f87171; }
    .p-amber { background: rgba(245,158,11,0.2); color: #fbbf24; }
    .p-blue { background: rgba(56,189,248,0.2); color: #7dd3fc; }
    .mk-meta { font-size: 11px; color: #8fa3b0; margin: 3px 0; }
    .mk-act {
        background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.07);
        padding: 5px 8px; border-radius: 5px; font-size: 12px; font-weight: 700; color: #f1f5f9; margin-top: 5px;
    }
    .rb-track { height: 5px; background: #1e293b; border-radius: 3px; position: relative; margin: 6px 0; }
    .rb-zone { height: 5px; background: #e11d48; border-radius: 3px; width: 40%; margin-left: 30%; }
    .rb-dot { width: 9px; height: 9px; border-radius: 50%; background: #facc15; position: absolute; top: -2px; }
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

NAME_TO_TICKER = {
    "INFOSYS": "INFY", "TATA MOTORS": "TATAMOTORS", "TATAMOTOR": "TATAMOTORS",
    "HDFC": "HDFCBANK", "HDFC BANK": "HDFCBANK", "ICICI": "ICICIBANK", "ICICI BANK": "ICICIBANK",
    "SBI": "SBIN", "STATE BANK": "SBIN", "AXIS": "AXISBANK", "AXIS BANK": "AXISBANK",
    "KOTAK": "KOTAKBANK", "KOTAK BANK": "KOTAKBANK", "BOB": "BANKBARODA", "BANK OF BARODA": "BANKBARODA",
    "CANARA": "CANBK", "CANARA BANK": "CANBK", "MAHINDRA": "M&M", "BAJAJ": "BAJFINANCE",
    "SHRIRAM": "SHRIRAMFIN", "SBI LIFE": "SBILIFE", "HDFC LIFE": "HDFCLIFE",
    "LARSEN": "LT", "L&T": "LT", "L&T TECH": "LTTS", "HCL": "HCLTECH",
    "SUN PHARMA": "SUNPHARMA", "LAURUS": "LAURUSLABS", "DR REDDY": "DRREDDY",
    "ASIAN PAINTS": "ASIANPAINT", "ASIAN PAINT": "ASIANPAINT", "ADANI ENT": "ADANIENT",
    "ADANI PORTS": "ADANIPORTS", "TATA STEEL": "TATASTEEL", "JSW": "JSWSTEEL",
    "VEDANTA": "VEDL", "COAL INDIA": "COALINDIA", "BLUE STAR": "BLUESTARCO",
    "BLUESTAR": "BLUESTARCO", "INDIGO": "INDIGO", "INTERGLOBE": "INDIGO",
}

EST_LOT_SIZE = {
    "RELIANCE": 250, "TCS": 175, "INFY": 400, "HDFCBANK": 550, "ICICIBANK": 700,
    "SBIN": 750, "AXISBANK": 625, "KOTAKBANK": 400, "BANKBARODA": 2925, "PNB": 8000,
    "CANBK": 6750, "TATAMOTORS": 550, "M&M": 175, "MARUTI": 50, "BAJFINANCE": 125,
    "SHRIRAMFIN": 825, "SBILIFE": 375, "HDFCLIFE": 1100, "LT": 150, "LTTS": 100,
    "WIPRO": 3000, "TECHM": 600, "HCLTECH": 350, "SUNPHARMA": 350, "LAURUSLABS": 1700,
    "CIPLA": 325, "DRREDDY": 625, "ASIANPAINT": 250, "TITAN": 175, "TRENT": 100,
    "DLF": 825, "LODHA": 450, "ADANIENT": 300, "ADANIPORTS": 400, "TATASTEEL": 5500,
    "JSWSTEEL": 675, "HINDALCO": 1400, "VEDL": 2300, "SAIL": 4000, "NTPC": 1500,
    "POWERGRID": 1800, "COALINDIA": 1050, "ONGC": 1925, "BPCL": 1800, "SRF": 250,
    "PIIND": 125, "BLUESTARCO": 325, "VOLTAS": 375, "INDIGO": 150,
}

def resolve_symbol(raw_name: str) -> str:
    cleaned = raw_name.strip().upper()
    if cleaned in NAME_TO_TICKER:
        return NAME_TO_TICKER[cleaned]
    for k, v in NAME_TO_TICKER.items():
        if k in cleaned:
            return v
    return cleaned.replace(" ", "")

def est_sell_margin_lakhs(sym: str, spot: float) -> float:
    lot = EST_LOT_SIZE.get(sym, max(100, int(round(550000 / max(spot, 50) / 25) * 25)))
    # Approximate NSE SPAN + Exposure (~16% of contract value) in Lakhs
    return round((spot * lot * 0.16) / 100000.0, 2)

@st.cache_data(ttl=120)
def inspect_single_stock(raw_query: str, replay_date: dt.date | None = None) -> dict | None:
    sym = resolve_symbol(raw_query)
    if not sym:
        return None
        raw = yf.download(f"{sym}.NS", period="30d", interval="5m", progress=False)

    if raw.empty:
        return None
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    raw.index = raw.index.tz_convert(IST)
    raw = compute_indicators(raw, 14, 2.2)

    df_15m = raw.resample("15min", offset="15min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    df_15m = compute_indicators(df_15m, 14, 2.2) if len(df_15m) >= 15 else df_15m

    target_day = replay_date if replay_date is not None else raw.index[-1].date()
    day_df = raw[raw.index.date == target_day]
    day_15m = df_15m[df_15m.index.date == target_day]
    if day_df.empty:
        return None

    day_open = float(day_df["Open"].iloc[0])
    curr = day_df.iloc[-1]
    spot = float(curr["Close"])
    ema5 = float(curr["EMA5"])
    st_val = float(curr["ST_VAL"])
    st_dir = "↑" if int(curr["ST_DIR"]) == 1 else "↓"
    chg = ((spot - day_open) / day_open) * 100.0

    c15 = float(day_15m["Close"].iloc[-1]) if not day_15m.empty else spot
    ema15 = float(day_15m["EMA5"].iloc[-1]) if not day_15m.empty else ema5
    st15_dir = ("↑" if int(day_15m["ST_DIR"].iloc[-1]) == 1 else "↓") if not day_15m.empty else st_dir

    rb_win = day_df.between_time("09:15", "09:35")
    reds = rb_win[rb_win["Close"] < rb_win["Open"]]
    rb_lo = round(float(reds.iloc[0]["Low"]), 2) if not reds.empty else round(float(day_df["Low"].iloc[0]), 2)
    rb_hi = round(float(reds.iloc[0]["High"]), 2) if not reds.empty else round(float(day_df["High"].iloc[0]), 2)

    step = get_strike_step(spot)
    atm = round(spot / step) * step
    lot = EST_LOT_SIZE.get(sym, 325)
    margin_l = est_sell_margin_lakhs(sym, spot)
    bias = "BULLISH (5m+15m)" if (spot > ema5 and st_dir == "↑" and c15 > ema15 and st15_dir == "↑") else (
        "BEARISH (5m+15m)" if (spot < ema5 and st_dir == "↓" and c15 < ema15 and st15_dir == "↓") else "MIXED / WAIT"
    )
    return {
        "Symbol": sym, "Spot": round(spot, 2), "Chg": round(chg, 2), "Lot": lot, "MarginL": margin_l,
        "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": round(ema5, 2), "ST": round(st_val, 2), "ST_Dir": st_dir,
        "ST15_Dir": st15_dir, "Bias": bias,
        "BuyStrike": f"{int(atm) if atm.is_integer() else atm} {'CE' if chg >= 0 else 'PE'}",
        "SellStrike": f"{int(math.floor(rb_lo * 0.9965 / step) * step)} PE" if chg >= 0 else f"{int(math.ceil(rb_hi * 1.0035 / step) * step)} CE",
    }



MCX_COMMODITIES = {
    "CRUDEOIL": {"ticker": "CL=F"}, "NATURALGAS": {"ticker": "NG=F"},
    "GOLD": {"ticker": "GC=F"}, "SILVER": {"ticker": "SI=F"},
}

@st.cache_data(ttl=1800)
def fetch_nse_ban_list() -> set:
    try:
        r = requests.get("https://nseindia.com", headers={"User-Agent": "Mozilla/5.0"}, timeout=6)
        if r.status_code == 200:
            return {ln.split(",")[-1].strip().upper() for ln in r.text.splitlines() if ln.strip().split(",")[-1].strip().isalpha()}
    except Exception:
        pass
    return set()

def compute_indicators(df: pd.DataFrame, st_period: int = 14, st_mult: float = 2.2) -> pd.DataFrame:
    df = df.copy()
    hl2 = (df["High"] + df["Low"]) / 2.0
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - df["Close"].shift(1)).abs(), (df["Low"] - df["Close"].shift(1)).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / st_period, adjust=False).mean()
    upper, lower = hl2 + st_mult * atr, hl2 - st_mult * atr
    st_dir, st_val = np.ones(len(df), dtype=int), np.zeros(len(df), dtype=float)
    for i in range(1, len(df)):
        if df["Close"].iloc[i] > upper.iloc[i - 1]: st_dir[i] = 1
        elif df["Close"].iloc[i] < lower.iloc[i - 1]: st_dir[i] = -1
        else:
            st_dir[i] = st_dir[i - 1]
            if st_dir[i] == 1 and lower.iloc[i] < lower.iloc[i - 1]: lower.iloc[i] = lower.iloc[i - 1]
            if st_dir[i] == -1 and upper.iloc[i] > upper.iloc[i - 1]: upper.iloc[i] = upper.iloc[i - 1]
        st_val[i] = lower.iloc[i] if st_dir[i] == 1 else upper.iloc[i]
    df["EMA5"], df["ST_DIR"], df["ST_VAL"] = df["Close"].ewm(span=5, adjust=False).mean(), st_dir, st_val
    return df

def get_strike_step(spot: float) -> float:
    return 2.5 if spot < 150 else (5.0 if spot < 300 else (10.0 if spot < 1000 else (20.0 if spot < 2500 else 50.0)))

def est_option_prem(spot: float, strike: float, opt_type: str, iv_pct: float = 24.0, dte_days: float = 7.0) -> float:
    t, sigma = max(dte_days, 1.0) / 365.0, max(iv_pct, 12.0) / 100.0
    d1 = (math.log(spot / strike) + 0.5 * sigma * sigma * t) / (sigma * math.sqrt(t))
    d2 = d1 - sigma * math.sqrt(t)
    nd1, nd2 = 0.5 * (1.0 + math.erf(d1 / math.sqrt(2.0))), 0.5 * (1.0 + math.erf(d2 / math.sqrt(2.0)))
    prem = (spot * nd1 - strike * nd2) if opt_type == "CE" else (strike * (1.0 - nd2) - spot * (1.0 - nd1))
    return round(max(prem, 0.5), 1)






def eval_replay_outcome(rest_df: pd.DataFrame, spot: float, spot_sl: float, is_buy: bool, is_bull: bool) -> str:
    if rest_df.empty:
        return "OPEN"
    hi_after = float(rest_df["High"].max())
    lo_after = float(rest_df["Low"].min())
    if is_buy:
        if is_bull:
            hit_sl = lo_after <= spot_sl
            hit_tgt = (hi_after - spot) / spot >= 0.0085
        else:
            hit_sl = hi_after >= spot_sl
            hit_tgt = (spot - lo_after) / spot >= 0.0085
        return "TARGET" if (hit_tgt and not hit_sl) else ("SL HIT" if hit_sl else "OPEN")
    else:
        hit_sl = (lo_after <= spot_sl) if is_bull else (hi_after >= spot_sl)
        return "SL HIT" if hit_sl else "TARGET"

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
        if len(day_df) < 5 or day_15m.empty:
            continue

        day_open = float(day_df["Open"].iloc[0])
        last_spot = float(day_df["Close"].iloc[-1])
        final_chg = ((last_spot - day_open) / day_open) * 100.0
        movers.append({"Symbol": sym, "Spot": round(last_spot, 2), "Chg%": round(final_chg, 2)})

        eval_indices = range(4, len(day_df) - 1) if is_replay else [len(day_df) - 1]
        matched_sym = False

        for idx in eval_indices:
            if matched_sym:
                break
            curr_bar = day_df.iloc[idx]
            bar_time = curr_bar.name.time()
            if bar_time < dt.time(9, 35) or bar_time > dt.time(15, 5):
                continue

            spot = float(curr_bar["Close"])
            ema5 = float(curr_bar["EMA5"])
            st_dir = int(curr_bar["ST_DIR"])
            st_val = float(curr_bar["ST_VAL"])
            day_chg = ((spot - day_open) / day_open) * 100.0

            sub_15m = day_15m[day_15m.index <= curr_bar.name]
            if sub_15m.empty:
                continue
            c15 = float(sub_15m["Close"].iloc[-1])
            ema15 = float(sub_15m["EMA5"].iloc[-1])
            st15_dir = int(sub_15m["ST_DIR"].iloc[-1])

            use_s2 = bar_time >= dt.time(13, 0)
            sess_tag = "S2" if use_s2 else "S1"
            rb_window = day_df.iloc[:idx + 1].between_time("12:45", "13:15") if use_s2 else day_df.iloc[:idx + 1].between_time("09:15", "09:35")
            red_bars = rb_window[rb_window["Close"] < rb_window["Open"]]
            if red_bars.empty:
                continue

            rb = red_bars.iloc[0]
            rb_hi, rb_lo = round(float(rb["High"]), 2), round(float(rb["Low"]), 2)
            rb_mid = (rb_hi + rb_lo) / 2.0
            rb_width_pct = ((rb_hi - rb_lo) / rb_lo) * 100.0
            if rb_width_pct < 0.45:
                continue

            step = get_strike_step(spot)
            atm = round(spot / step) * step
            iv_est = max(18.0, min(42.0, rb_width_pct * 24.0))
            sig_time = curr_bar.name.strftime("%H:%M")

            prev_close = float(day_df["Close"].iloc[idx - 1])
            two_bar_up = spot > rb_hi and prev_close > rb_hi
            two_bar_dn = spot < rb_lo and prev_close < rb_lo
            ext_ratio = abs(spot - rb_mid) / max(rb_hi - rb_lo, 0.01)
            rest_df = day_df.iloc[idx + 1:] if is_replay else pd.DataFrame()

            # ROUTE A: 5m + 15m MTF Option Buying (Momentum >= 1.15% & RB >= 0.50%)
            if rb_width_pct >= 0.50 and abs(day_chg) >= 1.15:
                if two_bar_up and spot > ema5 and st_dir == 1 and c15 > ema15 and st15_dir == 1 and ext_ratio <= 1.25 and iv_est <= 32.0:
                    prem = max(10.0, est_option_prem(spot, atm, "CE", iv_est))
                    out = eval_replay_outcome(rest_df, spot, rb_lo, True, True) if is_replay else ""
                    buy_setups.append({
                        "Symbol": sym, "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi,
                        "EMA5": ema5, "ST": st_val, "ST_Dir": "↑", "Tag": f"{sess_tag} BUY CE @{sig_time}",
                        "Action": f"BUY {int(atm) if atm.is_integer() else atm} CE @ ~₹{prem}",
                        "Tgt": round(prem * 1.45, 1), "SL": round(prem * 0.65, 1), "SpotSL": round(rb_lo, 2),
                        "Outcome": out, "Score": abs(final_chg) + rb_width_pct
                    })
                    matched_sym = True
                elif two_bar_dn and spot < ema5 and st_dir == -1 and c15 < ema15 and st15_dir == -1 and ext_ratio <= 1.25 and iv_est <= 32.0:
                    prem = max(10.0, est_option_prem(spot, atm, "PE", iv_est))
                    out = eval_replay_outcome(rest_df, spot, rb_hi, True, False) if is_replay else ""
                    buy_setups.append({
                        "Symbol": sym, "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi,
                        "EMA5": ema5, "ST": st_val, "ST_Dir": "↓", "Tag": f"{sess_tag} BUY PE @{sig_time}",
                        "Action": f"BUY {int(atm) if atm.is_integer() else atm} PE @ ~₹{prem}",
                        "Tgt": round(prem * 1.45, 1), "SL": round(prem * 0.65, 1), "SpotSL": round(rb_hi, 2),
                        "Outcome": out, "Score": abs(final_chg) + rb_width_pct
                    })
                    matched_sym = True

            # ROUTE B: Extended / High-IV Safe Option Selling
            if not matched_sym and (ext_ratio > 1.25 or iv_est > 32.0):
                if two_bar_up and spot > ema5 and st_dir == 1 and c15 > ema15 and st15_dir == 1:
                    strike = math.floor((rb_lo * 0.9965) / step) * step
                    prem = max(7.0, est_option_prem(spot, strike, "PE", iv_est))
                    spot_sl = round(rb_lo * 0.9965, 2)
                    out = eval_replay_outcome(rest_df, spot, spot_sl, False, True) if is_replay else ""
                    sell_setups.append({
                        "Symbol": sym, "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi,
                        "EMA5": ema5, "ST": st_val, "ST_Dir": "↑", "Tag": f"{sess_tag} SAFE SELL PE @{sig_time}",
                        "Action": f"SELL {int(strike) if strike.is_integer() else strike} PE @ ~₹{prem}",
                        "Tgt": round(prem * 0.45, 1), "SL": round(prem * 1.65, 1), "SpotSL": spot_sl,
                        "Outcome": out, "Score": rb_width_pct
                    })
                    matched_sym = True
                elif two_bar_dn and spot < ema5 and st_dir == -1 and c15 < ema15 and st15_dir == -1:
                    strike = math.ceil((rb_hi * 1.0035) / step) * step
                    prem = max(7.0, est_option_prem(spot, strike, "CE", iv_est))
                    spot_sl = round(rb_hi * 1.0035, 2)
                    out = eval_replay_outcome(rest_df, spot, spot_sl, False, False) if is_replay else ""
                    sell_setups.append({
                        "Symbol": sym, "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi,
                        "EMA5": ema5, "ST": st_val, "ST_Dir": "↓", "Tag": f"{sess_tag} SAFE SELL CE @{sig_time}",
                        "Action": f"SELL {int(strike) if strike.is_integer() else strike} CE @ ~₹{prem}",
                        "Tgt": round(prem * 0.45, 1), "SL": round(prem * 1.65, 1), "SpotSL": spot_sl,
                        "Outcome": out, "Score": rb_width_pct
                    })
                    matched_sym = True

            # ROUTE C: Within-Range MTF Safe Selling (>= 10:00 IST, < 1.0% drift)
            if not matched_sym and bar_time >= dt.time(10, 0) and abs(day_chg) < 1.0 and rb_lo <= spot <= rb_hi:
                if spot <= ema5 and spot <= rb_mid and st_dir == -1 and c15 <= ema15 and st15_dir == -1:
                    strike = math.ceil((rb_hi * 1.0035) / step) * step
                    prem = max(7.0, est_option_prem(spot, strike, "CE", iv_est))
                    spot_sl = round(rb_hi * 1.0035, 2)
                    out = eval_replay_outcome(rest_df, spot, spot_sl, False, False) if is_replay else ""
                    sell_setups.append({
                        "Symbol": sym, "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi,
                        "EMA5": ema5, "ST": st_val, "ST_Dir": "↓", "Tag": f"{sess_tag} SAFE SELL CE @{sig_time}",
                        "Action": f"SELL {int(strike) if strike.is_integer() else strike} CE @ ~₹{prem}",
                        "Tgt": round(prem * 0.45, 1), "SL": round(prem * 1.65, 1), "SpotSL": spot_sl,
                        "Outcome": out, "Score": 1.0 - abs(day_chg)
                    })
                    matched_sym = True
                elif spot >= ema5 and spot >= rb_mid and st_dir == 1 and c15 >= ema15 and st15_dir == 1:
                    strike = math.floor((rb_lo * 0.9965) / step) * step
                    prem = max(7.0, est_option_prem(spot, strike, "PE", iv_est))
                    spot_sl = round(rb_lo * 0.9965, 2)
                    out = eval_replay_outcome(rest_df, spot, spot_sl, False, True) if is_replay else ""
                    sell_setups.append({
                        "Symbol": sym, "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi,
                        "EMA5": ema5, "ST": st_val, "ST_Dir": "↑", "Tag": f"{sess_tag} SAFE SELL PE @{sig_time}",
                        "Action": f"SELL {int(strike) if strike.is_integer() else strike} PE @ ~₹{prem}",
                        "Tgt": round(prem * 0.45, 1), "SL": round(prem * 1.65, 1), "SpotSL": spot_sl,
                        "Outcome": out, "Score": 1.0 - abs(day_chg)
                    })
                    matched_sym = True

    buy_setups.sort(key=lambda x: x["Score"], reverse=True)
    sell_setups.sort(key=lambda x: x["Score"], reverse=True)
    return buy_setups[:5], sell_setups[:5], pd.DataFrame(movers)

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
        rb, curr = red_bars.iloc[0], today_df.iloc[-1]
        spot, rb_hi, rb_lo = float(curr["Close"]), round(float(rb["High"]), 2), round(float(rb["Low"]), 2)
        direction = (
            "BULLISH (CE / SELL PE)" if spot > rb_hi and curr["ST_DIR"] == 1
            else "BEARISH (PE / SELL CE)" if spot < rb_lo and curr["ST_DIR"] == -1
            else "INSIDE 30m RB (WAIT)"
        )
        mcx_cards.append({
            "Name": name, "Spot": round(spot, 2), "RB_Lo": rb_lo, "RB_Hi": rb_hi,
            "EMA5": round(float(curr["EMA5"]), 2), "ST": round(float(curr["ST_VAL"]), 2),
            "ST_Dir": "↑" if curr["ST_DIR"] == 1 else "↓", "Signal": direction,
            "PinSL": rb_lo if curr["ST_DIR"] == 1 else rb_hi,
        })
    return mcx_cards





hdr1, hdr2 = st.columns([4.2, 1.3])
with hdr1:
    st.markdown(
        "<div class='mk-header' style='margin-bottom:0;'>"
        "<div><div class='mk-title'>⚡ MAHAKAAL · NSE & MCX 1-LOT OPTION RADAR</div>"
        "<div class='mk-sub-tag'>5m + 15m Multi-Timeframe Intelligence · Session 1 (09:15) & Session 2 (12:45)</div></div>"
        "<div style='text-align:right;font-size:11px;color:#34d399;font-weight:700;'>● LIVE MTF ENGINE</div>"
        "</div>",
        unsafe_allow_html=True,
    )
with hdr2:
    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    low_margin_only = st.toggle("💰 Low Margin (≤₹1.1L)", value=False)

# Build searchable "TICKER · Full Name" dropdown options for instant autocomplete
SEARCH_OPTIONS = [f"{sym} · {name.title()}" for name, sym in sorted(NAME_TO_TICKER.items(), key=lambda x: x[1])] + [
    f"{sym} · NSE F&O" for sym in sorted(NSE_UNIVERSE) if sym not in NAME_TO_TICKER.values()
]
SEARCH_OPTIONS = sorted(list(dict.fromkeys(SEARCH_OPTIONS)))

top1, top2, top3, top4 = st.columns([1.0, 1.1, 2.2, 1.0])
with top1:
    replay_on = st.toggle("⏪ Day Replay", value=False)
with top2:
    replay_dt = st.date_input("Replay Date", value=dt.date.today() - dt.timedelta(days=1), disabled=not replay_on)
with top3:
    selected_stocks = st.multiselect(
        "Search & Pick Specific Stocks (Type 'Inf', 'Tata', 'Blue'...)",
        options=SEARCH_OPTIONS,
        placeholder="Type stock name or symbol...",
    )
with top4:
    lot_sz = st.number_input("1-Lot Size", min_value=1, value=325, step=25)

pts_be, pts_tgt, pts_sl = round(1000.0 / lot_sz, 2), round(2500.0 / lot_sz, 2), round(1500.0 / lot_sz, 2)
st.markdown(
    f"<div class='mk-sec-bar sec-blue'>🛡️ 1-LOT DISCIPLINE (LOT {lot_sz}): "
    f"BE +₹1,000 ({pts_be} PTS) · TGT +₹2,500 ({pts_tgt} PTS) · MAX SL -₹1,500 ({pts_sl} PTS) · MAX 2 TRADES/DAY</div>",
    unsafe_allow_html=True,
)

custom_list = [item.split("·")[0].strip() for item in selected_stocks]
active_dt = replay_dt if replay_on else None

if custom_list:
    insp_cols = st.columns(min(len(custom_list), 4))
    for col, sym_q in zip(insp_cols, custom_list[:4]):
        info = inspect_single_stock(sym_q, replay_date=active_dt)
        if info:
            b_cls = "p-green" if "BULLISH" in info["Bias"] else ("p-red" if "BEARISH" in info["Bias"] else "p-amber")
            col.markdown(
                f"<div class='mk-card mk-card-within'>"
                f"<div style='display:flex;justify-content:space-between;align-items:center;'>"
                f"<b style='font-size:14px;color:#f8fafc;'>🔍 {info['Symbol']}</b>"
                f"<span class='mk-pill {b_cls}'>{info['Bias']}</span></div>"
                f"<div style='font-size:17px;font-weight:800;color:#ffffff;margin:2px 0;'>₹{info['Spot']:,.2f} <span style='font-size:12px;color:#94a3b8;'>({info['Chg']:+.2f}%)</span></div>"
                f"<div class='mk-meta'>RB: {info['RB_Lo']}–{info['RB_Hi']} · 5EMA: {info['EMA5']} · 5m ST: {info['ST']}{info['ST_Dir']} · 15m ST: {info['ST15_Dir']}</div>"
                f"<div class='mk-meta'>Est Lot: <b>{info['Lot']}</b> · 1-Lot Sell Margin: <b style='color:#fbbf24;'>₹{info['MarginL']}L</b></div>"
                f"<div class='mk-act'>Buy: {info['BuyStrike']} · Safe Sell: {info['SellStrike']}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
        else:
            col.caption(f"Could not fetch NSE data for '{sym_q}'.")

buy_list, sell_list, movers_df = scan_nse_mtf(replay_date=active_dt, custom_symbols=custom_list)

if low_margin_only:
    sell_list = [x for x in sell_list if est_sell_margin_lakhs(x["Symbol"], x["Spot"]) <= 1.15]
    buy_list = [x for x in buy_list if est_sell_margin_lakhs(x["Symbol"], x["Spot"]) <= 1.15]


if low_margin_only:
    sell_list = [x for x in sell_list if est_sell_margin_lakhs(x["Symbol"], x["Spot"]) <= 1.15]
    buy_list = [x for x in buy_list if est_sell_margin_lakhs(x["Symbol"], x["Spot"]) <= 1.15]

def render_radar_card(item: dict, lane_cls: str, pill_cls: str) -> str:
    rb_span = max(item["RB_Hi"] - item["RB_Lo"], 0.01)
    pos_pct = max(5, min(92, int(50 + ((item["Spot"] - (item["RB_Lo"] + item["RB_Hi"]) / 2.0) / rb_span) * 35)))
    chg_cls = "p-green" if item["Chg"] >= 0 else "p-red"
    out_html = ""
    if item.get("Outcome"):
        o_cls = "p-green" if item["Outcome"] == "TARGET" else ("p-red" if item["Outcome"] == "SL HIT" else "p-blue")
        out_html = f" <span class='mk-pill {o_cls}'>{item['Outcome']}</span>"
    return (
        f"<div class='mk-card {lane_cls}'>"
        f"<div style='display:flex;justify-content:space-between;align-items:center;'>"
        f"<b style='font-size:14px;color:#f8fafc;'>{item['Symbol']}</b>"
        f"<div><span class='mk-pill {chg_cls}'>{item['Chg']:+.2f}%</span>{out_html}</div></div>"
        f"<div style='font-size:17px;font-weight:800;color:#ffffff;margin:2px 0;'>₹{item['Spot']:,.2f}</div>"
        f"<div class='rb-track'><div class='rb-zone'></div><div class='rb-dot' style='left:{pos_pct}%;'></div></div>"
        f"<div class='mk-meta'>RB: {item['RB_Lo']}–{item['RB_Hi']} · 5EMA: {item['EMA5']:.1f} · ST: {item['ST']:.1f}{item['ST_Dir']}</div>"
        f"<span class='mk-pill {pill_cls}'>{item['Tag']}</span>"
        f"<div class='mk-act'>{item['Action']}</div>"
        f"<div class='mk-meta'>Opt Tgt: ₹{item['Tgt']} · Opt SL: ₹{item['SL']} (Spot SL: {item['SpotSL']})</div>"
        f"</div>"
    )
    calc1, calc2, calc3 = st.columns([1.1, 1.2, 2.7])

st.markdown(f"<div class='mk-sec-bar sec-amber'>🛡️ TOP 5 NSE OPTION SELLING & TRAP SETUPS · 5M + 15M MTF ({len(sell_list)})</div>", unsafe_allow_html=True)


calc1, calc2, calc3 = st.columns([1.1, 1.2, 2.7])
with calc1:
    calc_side = st.selectbox("Trade Side", ["Option Buy", "Option Sell"], key="calc_side")
with calc2:
    actual_entry = st.number_input("Actual Entry Price (₹)", min_value=0.5, value=8.0, step=0.25, key="act_ent")
with calc3:
    if calc_side == "Option Buy":
        be_px = round(actual_entry + pts_be, 2)
        tgt_px = round(actual_entry + pts_tgt, 2)
        sl_px = round(max(0.05, actual_entry - pts_sl), 2)
        risk_rs = round((actual_entry - sl_px) * lot_sz, 0)
    else:
        be_px = round(max(0.05, actual_entry - pts_be), 2)
        tgt_px = round(max(0.05, actual_entry - pts_tgt), 2)
        sl_px = round(actual_entry + pts_sl, 2)
        risk_rs = round(pts_sl * lot_sz, 0)
    st.markdown(
        f"<div class='mk-card' style='margin-top:16px;padding:7px 12px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;'>"
        f"<span class='mk-meta'>ENTRY: <b style='color:#f8fafc;'>₹{actual_entry:.2f}</b></span>"
        f"<span class='mk-meta'>LOCK BE (+₹1k): <b style='color:#7dd3fc;'>₹{be_px:.2f}</b></span>"
        f"<span class='mk-meta'>TARGET (+₹2.5k): <b style='color:#34d399;'>₹{tgt_px:.2f}</b></span>"
        f"<span class='mk-meta'>MAX SL (-₹{int(risk_rs)}): <b style='color:#f87171;'>₹{sl_px:.2f}</b></span>"
        f"</div>",
        unsafe_allow_html=True,
    )



if not sell_list:
    st.caption("No MTF-aligned Option Selling setups active yet (unlocks >= 09:35 / 10:00 IST).")
else:
    s_cols = st.columns(5)
    for idx, item in enumerate(sell_list[:5]):
        with s_cols[idx]:
            st.markdown(render_radar_card(item, "mk-card-within", "p-amber"), unsafe_allow_html=True)

st.markdown(f"<div class='mk-sec-bar sec-green'>🚀 TOP 5 NSE HIGH-CONVICTION OPTION BUYING SETUPS · 5M + 15M MTF ({len(buy_list)})</div>", unsafe_allow_html=True)
if not buy_list:
    st.caption("No 1.15%+ MTF-aligned Option Buying setups active yet (unlocks >= 09:35 IST).")
else:
    b_cols = st.columns(5)
    for idx, item in enumerate(buy_list[:5]):
        with b_cols[idx]:
            card_cls = "mk-card-above" if "CE" in item["Action"] else "mk-card-below"
            pill_cls = "p-green" if "CE" in item["Action"] else "p-red"
            st.markdown(render_radar_card(item, card_cls, pill_cls), unsafe_allow_html=True)




st.markdown("<div class='mk-sec-bar sec-blue'>🛢️ MCX COMMODITY LIVE RADAR · 30M RED BAR & PINNED SL GUARD</div>", unsafe_allow_html=True)
mcx_list = scan_mcx_30m()
if mcx_list:
    m_cols = st.columns(len(mcx_list))
    for col, m in zip(m_cols, mcx_list):
        sig_cls = "p-green" if "BULLISH" in m["Signal"] else ("p-red" if "BEARISH" in m["Signal"] else "p-blue")
        card_cls = "mk-card-above" if "BULLISH" in m["Signal"] else ("mk-card-below" if "BEARISH" in m["Signal"] else "")
        col.markdown(
            f"<div class='mk-card {card_cls}'>"
            f"<div style='display:flex;justify-content:space-between;align-items:center;'>"
            f"<b style='font-size:13px;color:#f8fafc;'>{m['Name']}</b>"
            f"<span class='mk-pill {sig_cls}'>{m['Signal']}</span></div>"
            f"<div style='font-size:16px;font-weight:800;color:#ffffff;margin:2px 0;'>{m['Spot']:,.2f}</div>"
            f"<div class='mk-meta'>30m RB: {m['RB_Lo']}–{m['RB_Hi']} · 5EMA: {m['EMA5']} · ST: {m['ST']}{m['ST_Dir']}</div>"
            f"<div class='mk-meta'>Suggested Pin SL: <b style='color:#fbbf24;'>{m['PinSL']}</b></div>"
            f"</div>",
            unsafe_allow_html=True,
        )

g1, g2, g3 = st.columns([1.2, 1.2, 1.2])
with g1:
    pin_sym = st.text_input("Pin SL Guard Symbol", placeholder="CRUDEOIL or SBIN")
with g2:
    pin_sl_price = st.number_input("Pinned Spot SL Level", min_value=0.0, value=0.0, step=0.5)
with g3:
    pin_dir = st.selectbox("Alert When Spot Breaks", ["Below SL (Long Exit)", "Above SL (Short Exit)"])

if pin_sym.strip() and pin_sl_price > 0:
    sym_u = pin_sym.strip().upper()
    live_px = next((m["Spot"] for m in mcx_list if m["Name"] == sym_u), None)
    if live_px is None and not movers_df.empty:
        hit = movers_df[movers_df["Symbol"] == sym_u]
        if not hit.empty:
            live_px = float(hit["Spot"].iloc[0])

    if live_px is not None:
        breached = (pin_dir.startswith("Below") and live_px <= pin_sl_price) or (
            pin_dir.startswith("Above") and live_px >= pin_sl_price
        )
        if breached:
            st.markdown(
                f"<div class='mk-sec-bar sec-red'>🚨 PIN SL BREACHED ON {sym_u} · LIVE: {live_px} | PIN SL: {pin_sl_price}</div>",
                unsafe_allow_html=True,
            )
            components.html(
                f"<script>window.speechSynthesis.speak(new SpeechSynthesisUtterance('Alert! Pin stop loss hit on {sym_u}'));</script>",
                height=0,
            )
        else:
            st.markdown(
                f"<div class='mk-sec-bar sec-green'>✅ {sym_u} SAFE · LIVE: {live_px} VS PIN SL: {pin_sl_price}</div>",
                unsafe_allow_html=True,
            )

st.markdown("<div class='mk-sec-bar sec-green'>📸 AUTO-OCR TRADE JOURNAL · SINGLE GOOGLE DRIVE MASTER SHEET</div>", unsafe_allow_html=True)

j_col1, j_col2 = st.columns([1, 1])
with j_col1:
    paste_res = paste_image_button("📋 Paste Tradebook Screenshot (Ctrl+V)", key="paste_tb")
with j_col2:
    up_file = st.file_uploader("Upload Screenshot / CSV / Excel", type=["png", "jpg", "jpeg", "csv", "xlsx"])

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
        st.caption("No completed Buy/Sell pairs found. Ensure Contract, Buy/Sell, Qty, and Trade Price are visible.")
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






