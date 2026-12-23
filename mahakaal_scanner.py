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
    }
    div[data-baseweb="select"] ul, div[data-baseweb="popover"] { background-color: #0e151b !important; color: #e2e8f0 !important; }
    label, .stWidgetLabel p { color: #8fa3b0 !important; font-size: 11px !important; text-transform: uppercase; letter-spacing: 0.5px; }
    [data-testid="stFileUploader"] section { background-color: #0e151b !important; border: 1px dashed #233642 !important; color: #94a3b8 !important; }
    [data-testid="stDataFrame"], [data-testid="stDataEditor"] { background-color: #0e151b !important; border: 1px solid #1c2a35; border-radius: 8px; }
    .mk-header { display: flex; justify-content: space-between; align-items: center; background: linear-gradient(90deg, #0b1917 0%, #0d131a 55%, #1c0f13 100%); border: 1px solid #1c2e2b; border-radius: 10px; padding: 10px 16px; }
    .mk-title { font-size: 18px; font-weight: 800; color: #f8fafc; letter-spacing: 0.4px; }
    .mk-sub-tag { font-size: 11px; color: #34d399; font-weight: 600; }
    .mk-sec-bar { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.8px; padding: 6px 12px; border-radius: 6px; margin: 10px 0 8px 0; }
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
    .mk-act { background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.07); padding: 5px 8px; border-radius: 5px; font-size: 12px; font-weight: 700; color: #f1f5f9; margin-top: 5px; }
    .rb-track { height: 5px; background: #1e293b; border-radius: 3px; position: relative; margin: 6px 0; }
    .rb-zone { height: 5px; background: #e11d48; border-radius: 3px; width: 40%; margin-left: 30%; }
    .rb-dot { width: 9px; height: 9px; border-radius: 50%; background: #facc15; position: absolute; top: -2px; }
</style>
""", unsafe_allow_html=True)

IST = pytz.timezone("Asia/Kolkata")




NSE_UNIVERSE = [
    "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK",
    "BANKBARODA", "PNB", "CANBK", "FEDERALBNK", "IDFCFIRSTB", "INDUSINDBK", "AUBANK",
    "TATAMOTORS", "M&M", "MARUTI", "BAJAJ-AUTO", "EICHERMOT", "HEROMOTOCO", "TVSMOTOR",
    "BAJFINANCE", "BAJAJFINSV", "SHRIRAMFIN", "CHOLAFIN", "MUTHOOTFIN", "JIOFIN",
    "SBILIFE", "HDFCLIFE", "ICICIPRULI", "HDFCAMC", "BSE", "CDSL", "MCX",
    "LT", "LTTS", "WIPRO", "TECHM", "HCLTECH", "PERSISTENT", "COFORGE", "MPHASIS",
    "SUNPHARMA", "LAURUSLABS", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN", "AUROPHARMA", "ZYDUSLIFE", "APOLLOHOSP", "MAXHEALTH",
    "ASIANPAINT", "TITAN", "TRENT", "DIXON", "HAVELLS", "POLYCAB", "VOLTAS", "BLUESTARCO",
    "DLF", "LODHA", "GODREJPROP", "OBEROIRLTY",
    "ADANIENT", "ADANIPORTS", "ADANIGREEN", "TATASTEEL", "JSWSTEEL", "HINDALCO", "VEDL", "SAIL", "NATIONALUM",
    "NTPC", "POWERGRID", "TATAPOWER", "COALINDIA", "ONGC", "BPCL", "IOC", "HINDPETRO", "GAIL",
    "PFC", "RECLTD", "HAL", "BEL", "BHEL", "SIEMENS", "ABB", "CUMMINSIND", "INDIGO"
]
NAME_TO_TICKER = {
    "INFOSYS": "INFY", "TATA MOTORS": "TATAMOTORS", "HDFC BANK": "HDFCBANK", "ICICI BANK": "ICICIBANK",
    "STATE BANK": "SBIN", "AXIS BANK": "AXISBANK", "KOTAK BANK": "KOTAKBANK", "BANK OF BARODA": "BANKBARODA",
    "CANARA BANK": "CANBK", "MAHINDRA": "M&M", "BAJAJ FINANCE": "BAJFINANCE", "SHRIRAM FINANCE": "SHRIRAMFIN",
    "SBI LIFE": "SBILIFE", "HDFC LIFE": "HDFCLIFE", "LARSEN": "LT", "L&T TECH": "LTTS",
    "HCL TECH": "HCLTECH", "SUN PHARMA": "SUNPHARMA", "LAURUS LABS": "LAURUSLABS", "DR REDDY": "DRREDDY",
    "ASIAN PAINTS": "ASIANPAINT", "ADANI ENT": "ADANIENT", "ADANI PORTS": "ADANIPORTS",
    "TATA STEEL": "TATASTEEL", "JSW STEEL": "JSWSTEEL", "VEDANTA": "VEDL", "COAL INDIA": "COALINDIA",
    "BLUE STAR": "BLUESTARCO", "INTERGLOBE": "INDIGO", "HINDUSTAN AERO": "HAL", "BHARAT ELEC": "BEL",
}
EST_LOT_SIZE = {
    "RELIANCE": 250, "TCS": 175, "INFY": 400, "HDFCBANK": 550, "ICICIBANK": 700, "SBIN": 750,
    "AXISBANK": 625, "KOTAKBANK": 400, "BANKBARODA": 2925, "PNB": 8000, "CANBK": 6750, "TATAMOTORS": 550,
    "M&M": 175, "MARUTI": 50, "BAJFINANCE": 125, "SHRIRAMFIN": 825, "SBILIFE": 375, "HDFCLIFE": 1100,
    "LT": 150, "LTTS": 100, "WIPRO": 3000, "TECHM": 600, "HCLTECH": 350, "SUNPHARMA": 350,
    "LAURUSLABS": 1700, "CIPLA": 325, "DRREDDY": 625, "ASIANPAINT": 250, "TITAN": 175, "TRENT": 100,
    "DLF": 825, "LODHA": 450, "ADANIENT": 300, "ADANIPORTS": 400, "TATASTEEL": 5500, "JSWSTEEL": 675,
    "HINDALCO": 1400, "VEDL": 2300, "SAIL": 4000, "NTPC": 1500, "POWERGRID": 1800, "COALINDIA": 1050,
    "ONGC": 1925, "BPCL": 1800, "SRF": 250, "PIIND": 125, "BLUESTARCO": 325, "VOLTAS": 375, "INDIGO": 150,
    "HAL": 150, "BEL": 2850, "BHEL": 2625, "BSE": 375, "CDSL": 475, "MCX": 200, "DIXON": 50,
    "PFC": 1300, "RECLTD": 1275, "TATAPOWER": 1350, "IOC": 4875, "GAIL": 2250, "FEDERALBNK": 5000,
}
MCX_COMMODITIES = {"CRUDEOIL": {"ticker": "CL=F"}, "NATURALGAS": {"ticker": "NG=F"}, "GOLD": {"ticker": "GC=F"}, "SILVER": {"ticker": "SI=F"}}

@st.cache_data(ttl=1800)
def fetch_nse_ban_list() -> set:
    try:
        r = requests.get("https://nseindia.com", headers={"User-Agent": "Mozilla/5.0"}, timeout=5)
        if r.status_code == 200:
            return {ln.split(",")[-1].strip().upper() for ln in r.text.splitlines() if ln.strip().split(",")[-1].strip().isalpha()}
    except Exception:
        pass
    return set()

@st.cache_data(ttl=120, show_spinner=False)
def fetch_top_gainers_losers_10() -> tuple[list[str], set[str], set[str]]:
    extra_pool = [
        "ITC", "HINDUNILVR", "BRITANNIA", "TATACONSUM", "NESTLEIND", "GODREJCP", "MARICO", "DABUR",
        "ULTRACEMCO", "GRASIM", "AMBUJACEM", "SHREECEM", "PIDILITIND", "ASTRAL", "SRF", "PIIND",
        "IRCTC", "CONCOR", "GMRAIRPORT", "RVNL", "IRFC", "MAZDOCK", "COCHINSHIP", "HUDCO",
        "OFSS", "KPITTECH", "TATAELXSI", "LTIM", "PAYTM", "ETERNAL", "POLICYBZR", "JUBLFOOD",
    ]
    try:
        s = requests.Session()
        s.headers.update({"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        s.get("https://nseindia.com", timeout=4)
        r = s.get("https://nseindia.com", timeout=5)
        if r.status_code == 200:
            rows = [x for x in r.json().get("data", []) if x.get("symbol") and x.get("pChange") is not None]
            rows.sort(key=lambda x: float(x["pChange"]), reverse=True)
            gainers = [x["symbol"].upper() for x in rows[:5]]
            losers = [x["symbol"].upper() for x in rows[-5:]]
            return list(dict.fromkeys(gainers + losers)), set(gainers), set(losers)
    except Exception:
        pass
    return extra_pool[:10], set(), set()




def compute_indicators(df: pd.DataFrame, st_period: int = 14, st_mult: float = 2.2) -> pd.DataFrame:
    df = df.copy()
    hl2 = (df["High"] + df["Low"]) / 2.0
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - df["Close"].shift(1)).abs(), (df["Low"] - df["Close"].shift(1)).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / st_period, adjust=False).mean()
    upper, lower = hl2 + st_mult * atr, hl2 - st_mult * atr
    st_dir, st_val = np.ones(len(df), dtype=int), np.zeros(len(df), dtype=float)
    up_arr, lo_arr, cls_arr = upper.to_numpy().copy(), lower.to_numpy().copy(), df["Close"].to_numpy()
    for i in range(1, len(df)):
        if cls_arr[i] > up_arr[i - 1]:
            st_dir[i] = 1
        elif cls_arr[i] < lo_arr[i - 1]:
            st_dir[i] = -1
        else:
            st_dir[i] = st_dir[i - 1]
            if st_dir[i] == 1 and lo_arr[i] < lo_arr[i - 1]:
                lo_arr[i] = lo_arr[i - 1]
            if st_dir[i] == -1 and up_arr[i] > up_arr[i - 1]:
                up_arr[i] = up_arr[i - 1]
        st_val[i] = lo_arr[i] if st_dir[i] == 1 else up_arr[i]
    df["EMA5"], df["ST_DIR"], df["ST_VAL"] = df["Close"].ewm(span=5, adjust=False).mean(), st_dir, st_val
    return df

@st.cache_data(ttl=45, show_spinner=False)
def fetch_nse_batch(symbols: tuple, period: str = "5d") -> dict:
    yf_syms = [f"{s}.NS" for s in symbols]
    raw = yf.download(yf_syms, period=period, interval="5m", group_by="ticker", threads=True, progress=False)
    out = {}
    if raw is None or raw.empty:
        return out
    is_multi = isinstance(raw.columns, pd.MultiIndex)
    for sym in symbols:
        key = f"{sym}.NS"
        try:
            sub = raw[key].dropna(subset=["Open", "High", "Low", "Close"]).copy() if is_multi else raw.dropna().copy()
            if sub.empty:
                continue
            sub.index = sub.index.tz_localize("UTC").tz_convert(IST) if sub.index.tz is None else sub.index.tz_convert(IST)
            out[sym] = sub
        except Exception:
            continue
    return out

def get_strike_step(spot: float) -> float:
    return 2.5 if spot < 150 else (5.0 if spot < 300 else (10.0 if spot < 1000 else (20.0 if spot < 2500 else 50.0)))

def est_option_prem(spot: float, strike: float, opt_type: str, iv_pct: float = 24.0, dte_days: float = 7.0) -> float:
    t, sigma = max(dte_days, 1.0) / 365.0, max(iv_pct, 12.0) / 100.0
    d1 = (math.log(spot / strike) + 0.5 * sigma * sigma * t) / (sigma * math.sqrt(t))
    d2 = d1 - sigma * math.sqrt(t)
    nd1, nd2 = 0.5 * (1.0 + math.erf(d1 / math.sqrt(2.0))), 0.5 * (1.0 + math.erf(d2 / math.sqrt(2.0)))
    prem = (spot * nd1 - strike * nd2) if opt_type == "CE" else (strike * (1.0 - nd2) - spot * (1.0 - nd1))
    return round(max(prem, 0.5), 1)

def est_sell_margin_lakhs(sym: str, spot: float) -> float:
    lot = EST_LOT_SIZE.get(sym, max(100, int(round(550000 / max(spot, 50) / 25) * 25)))
    return round((spot * lot * 0.16) / 100000.0, 2)




def inspect_single_stock(sym: str, batch_map: dict, replay_date: dt.date | None = None) -> dict | None:
    raw = batch_map.get(sym)
    if raw is None or raw.empty:
        return None
    raw = compute_indicators(raw, 14, 2.2)
    df_15m = raw.resample("15min", offset="15min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    df_15m = compute_indicators(df_15m, 14, 2.2) if len(df_15m) >= 15 else df_15m
    target_day = replay_date if replay_date is not None else raw.index[-1].date()
    day_df, day_15m = raw[raw.index.date == target_day], df_15m[df_15m.index.date == target_day]
    if day_df.empty:
        return None
    day_open, curr = float(day_df["Open"].iloc[0]), day_df.iloc[-1]
    spot, ema5, st_val = float(curr["Close"]), float(curr["EMA5"]), float(curr["ST_VAL"])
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
    bias = "BULLISH (5m+15m)" if (spot > ema5 and st_dir == "↑" and c15 > ema15 and st15_dir == "↑") else (
        "BEARISH (5m+15m)" if (spot < ema5 and st_dir == "↓" and c15 < ema15 and st15_dir == "↓") else "MIXED / WAIT"
    )
    return {
        "Symbol": sym, "Spot": round(spot, 2), "Chg": round(chg, 2), "Lot": EST_LOT_SIZE.get(sym, 325),
        "MarginL": est_sell_margin_lakhs(sym, spot), "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": round(ema5, 2),
        "ST": round(st_val, 2), "ST_Dir": st_dir, "ST15_Dir": st15_dir, "Bias": bias,
        "BuyStrike": f"{int(atm) if atm.is_integer() else atm} {'CE' if chg >= 0 else 'PE'}",
        "SellStrike": f"{int(math.floor(rb_lo * 0.9965 / step) * step)} PE" if chg >= 0 else f"{int(math.ceil(rb_hi * 1.0035 / step) * step)} CE",
    }

def eval_replay_outcome(rest_df: pd.DataFrame, spot: float, spot_sl: float, is_buy: bool, is_bull: bool) -> str:
    if rest_df.empty:
        return "OPEN"
    hi_after, lo_after = float(rest_df["High"].max()), float(rest_df["Low"].min())
    if is_buy:
        hit_sl = (lo_after <= spot_sl) if is_bull else (hi_after >= spot_sl)
        hit_tgt = ((hi_after - spot) / spot >= 0.0085) if is_bull else ((spot - lo_after) / spot >= 0.0085)
        return "TARGET" if (hit_tgt and not hit_sl) else ("SL HIT" if hit_sl else "OPEN")
    return "SL HIT" if ((lo_after <= spot_sl) if is_bull else (hi_after >= spot_sl)) else "TARGET"

def scan_nse_mtf(batch_map: dict, replay_date: dt.date | None = None, low_margin_only: bool = False, top_g: set = set(), top_l: set = set()):
    ban_set = fetch_nse_ban_list()
    now_ist = dt.datetime.now(IST)
    is_replay = replay_date is not None and replay_date != now_ist.date()
    buy_setups, sell_setups, movers = [], [], []
    for sym, raw in batch_map.items():
        if sym in ban_set or raw.empty:
            continue
        raw_ind = compute_indicators(raw, 14, 2.2)
        df_15m = raw_ind.resample("15min", offset="15min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
        if len(df_15m) < 15:
            continue
        df_15m = compute_indicators(df_15m, 14, 2.2)
        target_day = replay_date if is_replay else raw_ind.index[-1].date()
        day_df, day_15m = raw_ind[raw_ind.index.date == target_day], df_15m[df_15m.index.date == target_day]
        if len(day_df) < 5 or day_15m.empty:
            continue
        day_open, last_spot = float(day_df["Open"].iloc[0]), float(day_df["Close"].iloc[-1])
        final_chg = ((last_spot - day_open) / day_open) * 100.0
        movers.append({"Symbol": sym, "Spot": round(last_spot, 2), "Chg%": round(final_chg, 2)})
        if low_margin_only and est_sell_margin_lakhs(sym, last_spot) > 1.10:
            continue
        gl_badge = " · 🔥TOP-G" if sym in top_g else (" · ❄️TOP-L" if sym in top_l else "")
        for idx in range(4, len(day_df)):
            curr_bar = day_df.iloc[idx]
            bar_time = curr_bar.name.time()
            if bar_time < dt.time(9, 35) or bar_time > dt.time(14, 30):
                continue
            spot, ema5 = float(curr_bar["Close"]), float(curr_bar["EMA5"])
            st_dir, st_val = int(curr_bar["ST_DIR"]), float(curr_bar["ST_VAL"])
            day_chg = ((spot - day_open) / day_open) * 100.0
            sub_15m = day_15m[day_15m.index <= curr_bar.name]
            if sub_15m.empty:
                continue
            c15, ema15, st15_dir = float(sub_15m["Close"].iloc[-1]), float(sub_15m["EMA5"].iloc[-1]), int(sub_15m["ST_DIR"].iloc[-1])
            use_s2 = bar_time >= dt.time(13, 0)
            sess_tag = "S2" if use_s2 else "S1"
            rb_win = day_df.iloc[:idx + 1].between_time("12:45", "13:15") if use_s2 else day_df.iloc[:idx + 1].between_time("09:15", "09:35")
            red_bars = rb_win[rb_win["Close"] < rb_win["Open"]]
            if red_bars.empty:
                continue
            rb = red_bars.iloc[0]
            rb_hi, rb_lo = round(float(rb["High"]), 2), round(float(rb["Low"]), 2)
            rb_width_pct = ((rb_hi - rb_lo) / rb_lo) * 100.0
            if rb_width_pct < 0.45:
                continue
            step, atm = get_strike_step(spot), round(spot / get_strike_step(spot)) * get_strike_step(spot)
            iv_est = max(18.0, min(42.0, rb_width_pct * 24.0))
            sig_time, prev_close = curr_bar.name.strftime("%H:%M"), float(day_df["Close"].iloc[idx - 1])
            two_bar_up, two_bar_dn = spot > rb_hi and prev_close > rb_hi, spot < rb_lo and prev_close < rb_lo
            ext_ratio = abs(spot - ((rb_hi + rb_lo) / 2.0)) / max(rb_hi - rb_lo, 0.01)
            rest_df = day_df.iloc[idx + 1:] if is_replay else pd.DataFrame()
            matched = False




            if rb_width_pct >= 0.50 and abs(day_chg) >= 1.15 and ext_ratio <= 1.25 and iv_est <= 32.0:
                if two_bar_up and spot > ema5 and st_dir == 1 and c15 > ema15 and st15_dir == 1:
                    prem = max(10.0, est_option_prem(spot, atm, "CE", iv_est))
                    buy_setups.append({"Symbol": sym, "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↑", "Tag": f"{sess_tag} BUY CE @{sig_time}{gl_badge}", "Action": f"BUY {int(atm) if atm.is_integer() else atm} CE @ ~₹{prem}", "Tgt": round(prem * 1.45, 1), "SL": round(prem * 0.65, 1), "SpotSL": round(rb_lo, 2), "Outcome": eval_replay_outcome(rest_df, spot, rb_lo, True, True) if is_replay else "", "Score": abs(final_chg) + rb_width_pct})
                    matched = True
                elif two_bar_dn and spot < ema5 and st_dir == -1 and c15 < ema15 and st15_dir == -1:
                    prem = max(10.0, est_option_prem(spot, atm, "PE", iv_est))
                    buy_setups.append({"Symbol": sym, "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↓", "Tag": f"{sess_tag} BUY PE @{sig_time}{gl_badge}", "Action": f"BUY {int(atm) if atm.is_integer() else atm} PE @ ~₹{prem}", "Tgt": round(prem * 1.45, 1), "SL": round(prem * 0.65, 1), "SpotSL": round(rb_hi, 2), "Outcome": eval_replay_outcome(rest_df, spot, rb_hi, True, False) if is_replay else "", "Score": abs(final_chg) + rb_width_pct})
                    matched = True
            if not matched and (ext_ratio > 1.25 or iv_est > 32.0):
                if two_bar_up and spot > ema5 and st_dir == 1 and c15 > ema15 and st15_dir == 1:
                    strike = math.floor((rb_lo * 0.9965) / step) * step
                    prem, spot_sl = max(7.0, est_option_prem(spot, strike, "PE", iv_est)), round(rb_lo * 0.9965, 2)
                    sell_setups.append({"Symbol": sym, "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↑", "Tag": f"{sess_tag} SAFE SELL PE @{sig_time}{gl_badge}", "Action": f"SELL {int(strike) if strike.is_integer() else strike} PE @ ~₹{prem}", "Tgt": round(prem * 0.45, 1), "SL": round(prem * 1.65, 1), "SpotSL": spot_sl, "Outcome": eval_replay_outcome(rest_df, spot, spot_sl, False, True) if is_replay else "", "Score": rb_width_pct})
                    matched = True
                elif two_bar_dn and spot < ema5 and st_dir == -1 and c15 < ema15 and st15_dir == -1:
                    strike = math.ceil((rb_hi * 1.0035) / step) * step
                    prem, spot_sl = max(7.0, est_option_prem(spot, strike, "CE", iv_est)), round(rb_hi * 1.0035, 2)
                    sell_setups.append({"Symbol": sym, "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↓", "Tag": f"{sess_tag} SAFE SELL CE @{sig_time}{gl_badge}", "Action": f"SELL {int(strike) if strike.is_integer() else strike} CE @ ~₹{prem}", "Tgt": round(prem * 0.45, 1), "SL": round(prem * 1.65, 1), "SpotSL": spot_sl, "Outcome": eval_replay_outcome(rest_df, spot, spot_sl, False, False) if is_replay else "", "Score": rb_width_pct})
                    matched = True
            if not matched and bar_time >= dt.time(10, 0) and abs(day_chg) < 1.0 and rb_lo <= spot <= rb_hi:
                if spot <= ema5 and spot <= ((rb_hi + rb_lo) / 2.0) and st_dir == -1 and c15 <= ema15 and st15_dir == -1:
                    strike = math.ceil((rb_hi * 1.0035) / step) * step
                    prem, spot_sl = max(7.0, est_option_prem(spot, strike, "CE", iv_est)), round(rb_hi * 1.0035, 2)
                    sell_setups.append({"Symbol": sym, "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↓", "Tag": f"{sess_tag} SAFE SELL CE @{sig_time}{gl_badge}", "Action": f"SELL {int(strike) if strike.is_integer() else strike} CE @ ~₹{prem}", "Tgt": round(prem * 0.45, 1), "SL": round(prem * 1.65, 1), "SpotSL": spot_sl, "Outcome": eval_replay_outcome(rest_df, spot, spot_sl, False, False) if is_replay else "", "Score": 1.0 - abs(day_chg)})
                    matched = True
                elif spot >= ema5 and spot >= ((rb_hi + rb_lo) / 2.0) and st_dir == 1 and c15 >= ema15 and st15_dir == 1:
                    strike = math.floor((rb_lo * 0.9965) / step) * step
                    prem, spot_sl = max(7.0, est_option_prem(spot, strike, "PE", iv_est)), round(rb_lo * 0.9965, 2)
                    sell_setups.append({"Symbol": sym, "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↑", "Tag": f"{sess_tag} SAFE SELL PE @{sig_time}{gl_badge}", "Action": f"SELL {int(strike) if strike.is_integer() else strike} PE @ ~₹{prem}", "Tgt": round(prem * 0.45, 1), "SL": round(prem * 1.65, 1), "SpotSL": spot_sl, "Outcome": eval_replay_outcome(rest_df, spot, spot_sl, False, True) if is_replay else "", "Score": 1.0 - abs(day_chg)})
                    matched = True
            if matched:
                break
    buy_setups.sort(key=lambda x: x["Score"], reverse=True)
    sell_setups.sort(key=lambda x: x["Score"], reverse=True)
    return buy_setups[:5], sell_setups[:5], pd.DataFrame(movers)

@st.cache_data(ttl=180, show_spinner=False)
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
        direction = "BULLISH (CE / SELL PE)" if spot > rb_hi and curr["ST_DIR"] == 1 else ("BEARISH (PE / SELL CE)" if spot < rb_lo and curr["ST_DIR"] == -1 else "INSIDE 30m RB (WAIT)")
        mcx_cards.append({"Name": name, "Spot": round(spot, 2), "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": round(float(curr["EMA5"]), 2), "ST": round(float(curr["ST_VAL"]), 2), "ST_Dir": "↑" if curr["ST_DIR"] == 1 else "↓", "Signal": direction, "PinSL": rb_lo if curr["ST_DIR"] == 1 else rb_hi})
    return mcx_cards

def play_radar_voice(alerts: list[str]):
    if not alerts:
        return
    msg = "; ".join(alerts[:3]).replace("'", "")
    components.html(f"""<script>(function(){{try{{const c=new(window.AudioContext||window.webkitAudioContext)(),o=c.createOscillator(),g=c.createGain();o.type='triangle';o.frequency.value=880;g.gain.value=0.18;o.connect(g);g.connect(c.destination);o.start();o.stop(c.currentTime+0.22);if('speechSynthesis'in window){{window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance("Mahakaal Radar Alert: {msg}");u.rate=1.05;window.speechSynthesis.speak(u);}}}}catch(e){{}}}})();</script>""", height=0)




def render_radar_card(item: dict, lane_cls: str, pill_cls: str) -> str:
    chg_cls = "p-green" if item["Chg"] >= 0 else "p-red"
    span = max(item["RB_Hi"] - item["RB_Lo"], 0.01)
    pos_pct = max(4, min(94, int(30 + ((item["Spot"] - item["RB_Lo"]) / span) * 40)))
    out_html = ""
    if item.get("Outcome"):
        o_cls = "p-green" if item["Outcome"] == "TARGET" else ("p-red" if item["Outcome"] == "SL HIT" else "p-blue")
        out_html = f" <span class='mk-pill {o_cls}'>{item['Outcome']}</span>"
    return (
        f"<div class='mk-card {lane_cls}'><div style='display:flex;justify-content:space-between;align-items:center;'>"
        f"<b style='font-size:14px;color:#f8fafc;'>{item['Symbol']}</b><div><span class='mk-pill {chg_cls}'>{item['Chg']:+.2f}%</span>{out_html}</div></div>"
        f"<div style='font-size:17px;font-weight:800;color:#ffffff;margin:2px 0;'>₹{item['Spot']:,.2f}</div>"
        f"<div class='rb-track'><div class='rb-zone'></div><div class='rb-dot' style='left:{pos_pct}%;'></div></div>"
        f"<div class='mk-meta'>RB: {item['RB_Lo']}–{item['RB_Hi']} · 5EMA: {item['EMA5']:.1f} · ST: {item['ST']:.1f}{item['ST_Dir']}</div>"
        f"<span class='mk-pill {pill_cls}'>{item['Tag']}</span><div class='mk-act'>{item['Action']}</div>"
        f"<div class='mk-meta'>Opt Tgt: ₹{item['Tgt']} · Opt SL: ₹{item['SL']} (Spot SL: {item['SpotSL']})</div></div>"
    )

hdr1, hdr2, hdr3, hdr4 = st.columns([3.4, 0.9, 1.0, 1.2])
with hdr1:
    st.markdown(
        "<div class='mk-header' style='margin-bottom:0;'><div><div class='mk-title'>⚡ MAHAKAAL · NSE & MCX 1-LOT OPTION RADAR (91+10)</div>"
        "<div class='mk-sub-tag'>5m + 15m Multi-Timeframe Intelligence · Session 1 (09:15) & Session 2 (12:45)</div></div>"
        f"<div style='text-align:right;font-size:11px;color:#34d399;font-weight:700;'>● {dt.datetime.now(IST).strftime('%H:%M:%S')} IST</div></div>",
        unsafe_allow_html=True,
    )
with hdr2:
    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    if st.button("🔄 Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
with hdr3:
    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    auto_ref = st.toggle("⏱️ Auto 60s", value=True)
with hdr4:
    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    low_margin_only = st.toggle("💰 Low Margin", value=False)

SEARCH_OPTIONS = sorted(list(dict.fromkeys([f"{sym} · {name.title()}" for name, sym in NAME_TO_TICKER.items()] + [f"{sym} · NSE F&O" for sym in NSE_UNIVERSE if sym not in NAME_TO_TICKER.values()])))
top1, top2, top3, top4 = st.columns([1.0, 1.1, 2.2, 1.0])
with top1:
    replay_on = st.toggle("⏪ Day Replay", value=False)
with top2:
    replay_dt = st.date_input("Replay Date", value=dt.date.today() - dt.timedelta(days=1), disabled=not replay_on)
with top3:
    selected_stocks = st.multiselect("Search & Pick Specific Stocks (Type 'Inf', 'Tata', 'Blue'...)", options=SEARCH_OPTIONS, placeholder="Type stock name or symbol...")
with top4:
    lot_sz = st.number_input("1-Lot Size", min_value=1, value=325, step=25)

pts_be, pts_tgt, pts_sl = round(1000.0 / lot_sz, 2), round(2500.0 / lot_sz, 2), round(1500.0 / lot_sz, 2)
st.markdown(f"<div class='mk-sec-bar sec-blue'>🛡️ 1-LOT DISCIPLINE (LOT {lot_sz}): BE +₹1,000 ({pts_be} PTS) · TGT +₹2,500 ({pts_tgt} PTS) · MAX SL -₹1,500 ({pts_sl} PTS) · MAX 2 TRADES/DAY · 14:30 CUTOFF</div>", unsafe_allow_html=True)

calc1, calc2, calc3 = st.columns([1.1, 1.2, 2.7])
with calc1:
    calc_side = st.selectbox("Trade Side", ["Option Buy", "Option Sell"], key="calc_side")
with calc2:
    actual_entry = st.number_input("Actual Entry Price (₹)", min_value=0.5, value=8.0, step=0.25, key="act_ent")
with calc3:
    if calc_side == "Option Buy":
        be_px, tgt_px, sl_px = round(actual_entry + pts_be, 2), round(actual_entry + pts_tgt, 2), round(max(0.05, actual_entry - pts_sl), 2)
        risk_rs = round((actual_entry - sl_px) * lot_sz, 0)
    else:
        be_px, tgt_px, sl_px = round(max(0.05, actual_entry - pts_be), 2), round(max(0.05, actual_entry - pts_tgt), 2), round(actual_entry + pts_sl, 2)
        risk_rs = round(pts_sl * lot_sz, 0)
    st.markdown(
        f"<div class='mk-card' style='margin-top:16px;padding:7px 12px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;'>"
        f"<span class='mk-meta'>ENTRY: <b style='color:#f8fafc;'>₹{actual_entry:.2f}</b></span>"
        f"<span class='mk-meta'>LOCK BE (+₹1k): <b style='color:#7dd3fc;'>₹{be_px:.2f}</b></span>"
        f"<span class='mk-meta'>TARGET (+₹2.5k): <b style='color:#34d399;'>₹{tgt_px:.2f}</b></span>"
        f"<span class='mk-meta'>MAX SL (-₹{int(risk_rs)}): <b style='color:#f87171;'>₹{sl_px:.2f}</b></span></div>",
        unsafe_allow_html=True,
    )




import io
import re
import pandas as pd
import pytesseract
import gspread
import streamlit as st
from google.oauth2.service_account import Credentials

SCOPES = ["https://googleapis.com", "https://googleapis.com"]
COLS = ["Date", "Symbol", "Contract", "Qty", "Sell Price", "Buy Price", "Points", "Gross P&L", "Brokerage", "Net P&L", "Status"]

def _get_sheet():
    creds = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=SCOPES)
    gc = gspread.authorize(creds)
    sh = gc.open("MAHAKAAL_Trade_Journal")
    return sh.sheet1

def load_journal() -> pd.DataFrame:
    try:
        rows = _get_sheet().get_all_records()
        return pd.DataFrame(rows) if rows else pd.DataFrame(columns=COLS)
    except Exception:
        return pd.DataFrame(columns=COLS)

def save_to_journal(df: pd.DataFrame):
    ws = _get_sheet()
    if not ws.get_all_values():
        ws.append_row(COLS)
    out = df.reindex(columns=COLS, fill_value="")
    ws.append_rows(out.astype(str).values.tolist(), value_input_option="USER_ENTERED")

def _pair_legs(legs: list[dict]) -> pd.DataFrame:
    buys, sells, paired = [], [], []
    for lg in legs:
        (buys if lg["side"] == "BUY" else sells).append(lg)
    for b, s in zip(buys, sells):
        qty = min(b["qty"], s["qty"])
        pts = round(s["price"] - b["price"], 2)
        gross = round(pts * qty, 2)
        brok = round(b["brok"] + s["brok"] if (b["brok"] + s["brok"]) > 0 else 40.0, 2)
        net = round(gross - brok, 2)
        sym = b["contract"].split("-")[1] if "-" in b["contract"] else b["contract"].split()[0]
        paired.append({
            "Date": b["date"], "Symbol": sym, "Contract": b["contract"], "Qty": qty,
            "Buy Price": b["price"], "Sell Price": s["price"], "Points": pts,
            "Gross P&L": gross, "Brokerage": brok, "Net P&L": net, "Status": "WIN" if net > 0 else "LOSS"
        })
    return pd.DataFrame(paired)

def parse_icici_any(pil_image=None, uploaded_file=None) -> pd.DataFrame:
    legs = []
    if uploaded_file is not None:
        raw_df = pd.read_csv(uploaded_file) if uploaded_file.name.lower().endswith(".csv") else pd.read_excel(uploaded_file)
        raw_df.columns = [str(c).strip().lower() for c in raw_df.columns]
        for _, r in raw_df.iterrows():
            txt = " ".join(str(v) for v in r.values)
            side = "BUY" if re.search(r"\bBUY\b", txt, re.I) else ("SELL" if re.search(r"\bSELL\b", txt, re.I) else "")
            if not side:
                continue
            contract = next((str(r[c]) for c in raw_df.columns if "contract" in c or "scrip" in c or "descriptor" in c), "OPT")
            date_s = next((str(r[c]) for c in raw_df.columns if "date" in c), "")
            qty = int(float(next((r[c] for c in raw_df.columns if "qty" in c or "quantity" in c), 0)))
            price = float(next((r[c] for c in raw_df.columns if "price" in c or "rate" in c), 0))
            brok = float(next((r[c] for c in raw_df.columns if "brok" in c), 0) or 0)
            if qty > 0 and price > 0:
                legs.append({"date": date_s, "contract": contract.strip(), "side": side, "qty": qty, "price": price, "brok": brok})
        return _pair_legs(legs)

    if pil_image is not None:
        text = pytesseract.image_to_string(pil_image, config="--psm 6")
        pat = re.compile(r"(OPT-[A-Z0-9-]+).*?(\d{1,2}-[A-Za-z]{3}-\d{4}).*?(Buy|Sell)\s+(\d+)\s+[\d,.]+\s+([\d,.]+)", re.I)
        for m in pat.finditer(text):
            legs.append({
                "contract": m.group(1).upper(), "date": m.group(2), "side": m.group(3).upper(),
                "qty": int(m.group(4)), "price": float(m.group(5).replace(",", "")), "brok": 0.0
            })
    return _pair_legs(legs)
