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

st.set_page_config(page_title="MAHAKAAL | Shakti Pro Radar", layout="wide")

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
INDEX_UNIVERSE = {
    "NIFTY": {"ticker": "^NSEI", "step": 50.0, "lot": 75},
    "BANKNIFTY": {"ticker": "^NSEBANK", "step": 100.0, "lot": 30},
    "SENSEX": {"ticker": "^BSESN", "step": 100.0, "lot": 20},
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

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_all_live_fo_symbols() -> list[str]:
    try:
        arch = "https://nseindia.com"
        r = requests.get(arch + "/content/fo/fo_mktlots.csv", headers={"User-Agent": "Mozilla/5.0"}, timeout=6)
        if r.status_code == 200:
            syms = []
            for ln in r.text.splitlines():
                parts = [p.strip().upper() for p in ln.split(",")]
                if len(parts) >= 2 and parts[1].isalpha() and parts[1] not in ("SYMBOL", "UNDERLYING", "NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50"):
                    syms.append(parts[1])
            return list(dict.fromkeys(syms))
    except Exception:
        pass
    return []


@st.cache_data(ttl=120, show_spinner=False)
def fetch_top_gainers_losers_10() -> tuple[list[str], set[str], set[str]]:
    live_fo = fetch_all_live_fo_symbols()
    pool = [s for s in live_fo if s not in NSE_UNIVERSE]
    if not pool:
        return [], set(), set()
    try:
        raw = yf.download([f"{s}.NS" for s in pool], period="2d", interval="1d", group_by="ticker", threads=True, progress=False)
        ranked = []
        is_m = isinstance(raw.columns, pd.MultiIndex)
        for s in pool:
            sub = raw[f"{s}.NS"].dropna(subset=["Close"]) if is_m else raw.dropna(subset=["Close"])
            if len(sub) >= 2:
                prev_c, last_c = float(sub["Close"].iloc[-2]), float(sub["Close"].iloc[-1])
                pct = ((last_c - prev_c) / prev_c) * 100.0
                if abs(pct) <= 25.0:
                    ranked.append((s, pct))
        ranked.sort(key=lambda x: x[1], reverse=True)
        gainers = [x[0] for x in ranked[:5]]
        losers = [x[0] for x in ranked[-5:]]
        return list(dict.fromkeys(gainers + losers)), set(gainers), set(losers)
    except Exception:
        return [], set(), set()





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
    df["SMA200_H"] = df["High"].rolling(80, min_periods=20).mean()
    df["SMA200_L"] = df["Low"].rolling(80, min_periods=20).mean()
    tp = (df["High"] + df["Low"] + df["Close"]) / 3.0
    day_grp = df.index.date
    vol = df["Volume"].fillna(0) if "Volume" in df.columns else pd.Series(0, index=df.index)
    if vol.sum() > 0:
        df["VWAP"] = (tp * vol).groupby(day_grp).cumsum() / vol.groupby(day_grp).cumsum().replace(0, np.nan)
    else:
        df["VWAP"] = tp.groupby(day_grp).expanding().mean().reset_index(level=0, drop=True)
    df["VWAP"] = df["VWAP"].fillna(df["Close"])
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

@st.cache_data(ttl=45, show_spinner=False)
def fetch_real_option_ltp(sym: str, strike: float, opt_type: str) -> float | None:
    try:
        s = requests.Session()
        s.headers.update({"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        base = "https://nseindia.com"
        s.get(base, timeout=3)
        r = s.get(f"{base}/api/option-chain-equities?symbol={sym}", timeout=4)
        if r.status_code == 200:
            for row in r.json().get("records", {}).get("data", []):
                if float(row.get("strikePrice", -1)) == float(strike):
                    leg = row.get(opt_type)
                    if leg and float(leg.get("lastPrice", 0)) > 0:
                        return round(float(leg["lastPrice"]), 2)
    except Exception:
        pass
    return None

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
    df_30m = raw.resample("30min", offset="15min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    df_30m["SMA5_30"] = df_30m["Close"].rolling(5, min_periods=1).mean()
    target_day = replay_date if replay_date is not None else raw.index[-1].date()
    day_df, day_30m = raw[raw.index.date == target_day], df_30m[df_30m.index.date == target_day]
    if day_df.empty:
        return None
    day_open, curr = float(day_df["Open"].iloc[0]), day_df.iloc[-1]
    spot, ema5, st_val = float(curr["Close"]), float(curr["EMA5"]), float(curr["ST_VAL"])
    st_dir = "↑" if int(curr["ST_DIR"]) == 1 else "↓"
    chg = ((spot - day_open) / day_open) * 100.0
    sma30 = float(day_30m["SMA5_30"].iloc[-1]) if not day_30m.empty else spot
    st30_dir = "↑" if spot > sma30 else "↓"
    rb_win = day_df.between_time("09:20", "09:45")
    reds = rb_win[rb_win["Close"] < rb_win["Open"]]
    rb_lo = round(float(reds.iloc[0]["Low"]), 2) if not reds.empty else round(float(day_df["Low"].iloc[0]), 2)
    rb_hi = round(float(reds.iloc[0]["High"]), 2) if not reds.empty else round(float(day_df["High"].iloc[0]), 2)
    rng1 = round(max(rb_hi - rb_lo, 0.05), 2)
    step = get_strike_step(spot)
    atm = round(spot / step) * step
    bias = "STRONG BULL (3/3)" if (spot > ema5 and st_dir == "↑" and spot > sma30) else (
        "STRONG BEAR (3/3)" if (spot < ema5 and st_dir == "↓" and spot < sma30) else "MIXED / WAIT"
    )
    return {
        "Symbol": sym, "Spot": round(spot, 2), "Chg": round(chg, 2), "Lot": EST_LOT_SIZE.get(sym, 325),
        "MarginL": est_sell_margin_lakhs(sym, spot), "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": round(ema5, 2),
        "ST": round(st_val, 2), "ST_Dir": st_dir, "ST15_Dir": st30_dir, "Bias": bias,
        "SpotT1": round(rb_hi + rng1, 2) if chg >= 0 else round(rb_lo - rng1, 2),
        "SpotT2": round(rb_hi + 2 * rng1, 2) if chg >= 0 else round(rb_lo - 2 * rng1, 2),
        "BuyStrike": f"{int(atm) if atm.is_integer() else atm} {'CE' if chg >= 0 else 'PE'}",
        "SellStrike": f"{int(math.floor((rb_lo - rng1) / step) * step)} PE" if chg >= 0 else f"{int(math.ceil((rb_hi + rng1) / step) * step)} CE",
    }

def eval_replay_outcome(rest_df: pd.DataFrame, spot: float, spot_sl: float, spot_t1: float, spot_t2: float, is_bull: bool) -> str:
    if rest_df.empty:
        return "OPEN"
    hi_after, lo_after = float(rest_df["High"].max()), float(rest_df["Low"].min())
    hit_sl = (lo_after <= spot_sl) if is_bull else (hi_after >= spot_sl)
    hit_t2 = (hi_after >= spot_t2) if is_bull else (lo_after <= spot_t2)
    hit_t1 = (hi_after >= spot_t1) if is_bull else (lo_after <= spot_t1)
    if hit_t2 and not hit_sl:
        return "T2 HIT"
    if hit_t1 and not hit_sl:
        return "T1 HIT"
    return "SL HIT" if hit_sl else "OPEN"

def scan_nse_mtf(batch_map: dict, replay_date: dt.date | None = None, low_margin_only: bool = False, top_g: set = set(), top_l: set = set()):
    ban_set = fetch_nse_ban_list()
    now_ist = dt.datetime.now(IST)
    is_replay = replay_date is not None and replay_date != now_ist.date()
    buy_setups, sell_setups, movers = [], [], []
    for sym, raw in batch_map.items():
        if sym in ban_set or raw.empty:
            continue
        raw_ind = compute_indicators(raw, 14, 2.2)
        df_30m = raw_ind.resample("30min", offset="15min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
        if len(df_30m) < 5:
            continue
        df_30m["SMA5_30"] = df_30m["Close"].rolling(5, min_periods=1).mean()
        target_day = replay_date if is_replay else raw_ind.index[-1].date()
        day_df, day_30m = raw_ind[raw_ind.index.date == target_day], df_30m[df_30m.index.date == target_day]
        if len(day_df) < 5 or day_30m.empty:
            continue
        day_open, last_bar = float(day_df["Open"].iloc[0]), day_df.iloc[-1]
        last_spot, last_ema5, last_st = float(last_bar["Close"]), float(last_bar["EMA5"]), int(last_bar["ST_DIR"])
        last_s200_h, last_s200_l, last_vwap = float(last_bar["SMA200_H"]), float(last_bar["SMA200_L"]), float(last_bar["VWAP"])
        last_sma30 = float(day_30m["SMA5_30"].iloc[-1])
        final_chg = ((last_spot - day_open) / day_open) * 100.0
        movers.append({"Symbol": sym, "Spot": round(last_spot, 2), "Chg%": round(final_chg, 2)})
        if low_margin_only and est_sell_margin_lakhs(sym, last_spot) > 1.10:
            continue
        gl_badge = " · 🔥TOP-G" if sym in top_g else (" · ❄️TOP-L" if sym in top_l else "")
        end_idx = len(day_df) if is_replay else max(5, len(day_df) - 1)
        for idx in range(4, end_idx):
            curr_bar = day_df.iloc[idx]
            bar_time = curr_bar.name.time()
            if bar_time < dt.time(9, 35) or bar_time > dt.time(15, 5):
                continue
            spot, lo_b, hi_b = float(curr_bar["Close"]), float(curr_bar["Low"]), float(curr_bar["High"])
            ema5, st_dir, st_val = float(curr_bar["EMA5"]), int(curr_bar["ST_DIR"]), float(curr_bar["ST_VAL"])
            s200_h, s200_l, vwap = float(curr_bar["SMA200_H"]), float(curr_bar["SMA200_L"]), float(curr_bar["VWAP"])
            if lo_b > ema5 or hi_b < ema5:
                continue
            sub_30 = day_30m[day_30m.index <= curr_bar.name]
            if sub_30.empty:
                continue
            sma30 = float(sub_30["SMA5_30"].iloc[-1])
            use_s2 = bar_time >= dt.time(13, 0)
            sess_tag = "S2" if use_s2 else "S1"
            rb_win = day_df.iloc[:idx + 1].between_time("12:50", "13:25") if use_s2 else day_df.iloc[:idx + 1].between_time("09:20", "09:50")
            red_bars = rb_win[rb_win["Close"] < rb_win["Open"]]
            if red_bars.empty:
                continue
            rb = red_bars.iloc[0]
            rb_hi, rb_lo = round(float(rb["High"]), 2), round(float(rb["Low"]), 2)
            rng1 = round(rb_hi - rb_lo, 2)
            rb_width_pct = (rng1 / rb_lo) * 100.0
            day_chg = ((spot - day_open) / day_open) * 100.0
            is_late_scalp = bar_time >= dt.time(14, 30)
            vol_avg = float(day_df["Volume"].iloc[max(0, idx - 20):idx].mean()) if "Volume" in day_df.columns else 0.0
            vol_ok = (vol_avg == 0) or (float(curr_bar["Volume"]) >= 1.4 * vol_avg)
            if rb_width_pct < 0.45 or abs(day_chg) < (1.75 if is_late_scalp else 0.65) or (is_late_scalp and not vol_ok):
                continue



            bull_3of3 = (spot > rb_hi and float(day_df["Close"].iloc[idx - 1]) > rb_hi and spot > ema5 and st_dir == 1 and spot > s200_h and spot > sma30 and spot > vwap * 1.0015)
            bear_3of3 = (spot < rb_lo and float(day_df["Close"].iloc[idx - 1]) < rb_lo and spot < ema5 and st_dir == -1 and spot < s200_l and spot < sma30 and spot < vwap * 0.9985)
            if not is_replay:
                bull_3of3 = bull_3of3 and (last_spot > rb_hi and last_spot > last_ema5 and last_st == 1 and last_spot > last_s200_h and last_spot > last_sma30 and last_spot > last_vwap * 1.0015)
                bear_3of3 = bear_3of3 and (last_spot < rb_lo and last_spot < last_ema5 and last_st == -1 and last_spot < last_s200_l and last_spot < last_sma30 and last_spot < last_vwap * 0.9985)
            if not (bull_3of3 or bear_3of3):
                continue
            step, atm = get_strike_step(spot), round(spot / get_strike_step(spot)) * get_strike_step(spot)
            iv_est = max(18.0, min(42.0, rb_width_pct * 24.0))
            sig_time, f50 = curr_bar.name.strftime("%H:%M"), round(rb_lo + rng1 * 0.50, 2)
            rest_df = day_df.iloc[idx + 1:] if is_replay else pd.DataFrame()
            if rb_width_pct >= 0.50 and abs(day_chg) >= 1.15 and iv_est <= 32.0:
                if bull_3of3:
                    prem = est_option_prem(spot, atm, "CE", iv_est)
                    t1_s, t2_s = round(rb_hi + rng1, 2), round(rb_hi + 2 * rng1, 2)
                    buy_setups.append({"Symbol": sym, "Strike": atm, "OptType": "CE", "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↑", "Tag": f"{sess_tag} 3/3 BUY CE @{sig_time}{gl_badge}", "Action": f"BUY {int(atm) if atm.is_integer() else atm} CE @ ~₹{prem}", "T1": round(prem + max(1.0, (t1_s - spot) * 0.5), 1), "T2": round(prem + max(2.0, (t2_s - spot) * 0.55), 1), "SL": round(max(1.0, prem - max(1.0, (spot - f50) * 0.5)), 1), "SpotT1": t1_s, "SpotT2": t2_s, "SpotSL": f50, "Outcome": eval_replay_outcome(rest_df, spot, f50, t1_s, t2_s, True) if is_replay else "", "Score": abs(final_chg) + rb_width_pct})
                elif bear_3of3:
                    prem = est_option_prem(spot, atm, "PE", iv_est)
                    t1_s, t2_s = round(rb_lo - rng1, 2), round(rb_lo - 2 * rng1, 2)
                    buy_setups.append({"Symbol": sym, "Strike": atm, "OptType": "PE", "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↓", "Tag": f"{sess_tag} 3/3 BUY PE @{sig_time}{gl_badge}", "Action": f"BUY {int(atm) if atm.is_integer() else atm} PE @ ~₹{prem}", "T1": round(prem + max(1.0, (spot - t1_s) * 0.5), 1), "T2": round(prem + max(2.0, (spot - t2_s) * 0.55), 1), "SL": round(max(1.0, prem - max(1.0, (f50 - spot) * 0.5)), 1), "SpotT1": t1_s, "SpotT2": t2_s, "SpotSL": f50, "Outcome": eval_replay_outcome(rest_df, spot, f50, t1_s, t2_s, False) if is_replay else "", "Score": abs(final_chg) + rb_width_pct})
            elif not is_late_scalp:
                if bull_3of3:
                    strike = math.floor((rb_lo - rng1) / step) * step
                    prem = max(7.0, est_option_prem(spot, strike, "PE", iv_est))
                    t1_s, t2_s = round(rb_hi + rng1, 2), round(rb_hi + 2 * rng1, 2)
                    sell_setups.append({"Symbol": sym, "Strike": strike, "OptType": "PE", "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↑", "Tag": f"{sess_tag} 3/3 SELL PE @{sig_time}{gl_badge}", "Action": f"SELL {int(strike) if strike.is_integer() else strike} PE @ ~₹{prem}", "T1": round(max(1.5, prem - max(1.0, (t1_s - spot) * 0.28)), 1), "T2": round(max(0.5, prem - max(1.5, (t2_s - spot) * 0.28)), 1), "SL": round(prem + max(1.5, (spot - rb_lo) * 0.3), 1), "SpotT1": t1_s, "SpotT2": t2_s, "SpotSL": rb_lo, "Outcome": eval_replay_outcome(rest_df, spot, rb_lo, t1_s, t2_s, True) if is_replay else "", "Score": abs(final_chg) + rb_width_pct})
                elif bear_3of3:
                    strike = math.ceil((rb_hi + rng1) / step) * step
                    prem = max(7.0, est_option_prem(spot, strike, "CE", iv_est))
                    t1_s, t2_s = round(rb_lo - rng1, 2), round(rb_lo - 2 * rng1, 2)
                    sell_setups.append({"Symbol": sym, "Strike": strike, "OptType": "CE", "Spot": round(spot, 2), "Chg": day_chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↓", "Tag": f"{sess_tag} 3/3 SELL CE @{sig_time}{gl_badge}", "Action": f"SELL {int(strike) if strike.is_integer() else strike} CE @ ~₹{prem}", "T1": round(max(1.5, prem - max(1.0, (spot - t1_s) * 0.28)), 1), "T2": round(max(0.5, prem - max(1.5, (spot - t2_s) * 0.28)), 1), "SL": round(prem + max(1.5, (rb_hi - spot) * 0.3), 1), "SpotT1": t1_s, "SpotT2": t2_s, "SpotSL": rb_hi, "Outcome": eval_replay_outcome(rest_df, spot, rb_hi, t1_s, t2_s, False) if is_replay else "", "Score": abs(final_chg) + rb_width_pct})
            pass
    
    buy_setups = list({x["Symbol"]: x for x in buy_setups}.values())
    sell_setups = list({x["Symbol"]: x for x in sell_setups}.values())
    
    buy_setups.sort(key=lambda x: x["Score"], reverse=True)
    sell_setups.sort(key=lambda x: x["Score"], reverse=True)
    for item in (buy_setups[:5] + sell_setups[:5]):
        live_opt = fetch_real_option_ltp(item["Symbol"], item["Strike"], item["OptType"]) if not is_replay else None
        if live_opt:
            diff = round(live_opt - float(item["Action"].split("₹")[-1]), 1)
            item["Action"] = f"{item['Action'].split('@')[0]}@ ₹{live_opt} (LIVE)"
            item["T1"], item["T2"], item["SL"] = round(max(0.5, item["T1"] + diff), 1), round(max(0.5, item["T2"] + diff), 1), round(max(0.5, item["SL"] + diff), 1)
    return buy_setups[:5], sell_setups[:5], pd.DataFrame(movers)
@st.cache_data(ttl=45, show_spinner=False)
def scan_indices_buy_only(replay_date: dt.date | None = None) -> list[dict]:
    now_ist = dt.datetime.now(IST)
    is_replay = replay_date is not None and replay_date != now_ist.date()
    yf_syms = [v["ticker"] for v in INDEX_UNIVERSE.values()]
    raw_all = yf.download(yf_syms, period="30d" if is_replay else "5d", interval="5m", group_by="ticker", threads=True, progress=False)
    cards = []
    if raw_all is None or raw_all.empty:
        return cards
    is_multi = isinstance(raw_all.columns, pd.MultiIndex)
    for name, meta in INDEX_UNIVERSE.items():
        tk = meta["ticker"]
        try:
            raw = raw_all[tk].dropna(subset=["Open", "High", "Low", "Close"]).copy() if is_multi else raw_all.dropna().copy()
        except Exception:
            continue
        if raw.empty:
            continue
        raw.index = raw.index.tz_localize("UTC").tz_convert(IST) if raw.index.tz is None else raw.index.tz_convert(IST)
        raw_ind = compute_indicators(raw, 14, 2.2)
        df_30m = raw_ind.resample("30min", offset="15min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
        df_30m["SMA5_30"] = df_30m["Close"].rolling(5, min_periods=1).mean()
        target_day = replay_date if is_replay else raw_ind.index[-1].date()
        day_df, day_30m = raw_ind[raw_ind.index.date == target_day], df_30m[df_30m.index.date == target_day]
        if len(day_df) < 6 or day_30m.empty:
            continue
        eval_df = day_df if is_replay else day_df.iloc[:-1]
        day_open, curr, prev_b = float(day_df["Open"].iloc[0]), eval_df.iloc[-1], eval_df.iloc[-2]
        spot, prev_c, vwap = float(curr["Close"]), float(prev_b["Close"]), float(curr["VWAP"])
        ema5, st_val, st_dir = float(curr["EMA5"]), float(curr["ST_VAL"]), int(curr["ST_DIR"])
        s200_h, s200_l, sma30 = float(curr["SMA200_H"]), float(curr["SMA200_L"]), float(day_30m["SMA5_30"].iloc[-1])
        chg = ((spot - day_open) / day_open) * 100.0
        use_s2 = curr.name.time() >= dt.time(13, 0)
        sess_tag = "S2" if use_s2 else "S1"
        rb_win = eval_df.between_time("12:50", "13:25") if use_s2 else eval_df.between_time("09:20", "09:50")
        reds = rb_win[rb_win["Close"] < rb_win["Open"]]
        if reds.empty:
            continue
        rb = reds.iloc[0]
        rb_hi, rb_lo = round(float(rb["High"]), 2), round(float(rb["Low"]), 2)
        rng1 = round(max(rb_hi - rb_lo, 5.0), 2)
        f50 = round(rb_lo + rng1 * 0.50, 2)
        step = meta["step"]
        atm = int(round(spot / step) * step)
        body_ok = (abs(spot - float(curr["Open"])) / max(float(curr["High"]) - float(curr["Low"]), 0.01)) >= 0.55
        bull_ok = (spot > rb_hi and prev_c > rb_hi and body_ok and spot > ema5 and st_dir == 1 and spot > s200_h and spot > sma30 and spot > vwap * 1.0008)
        bear_ok = (spot < rb_lo and prev_c < rb_lo and body_ok and spot < ema5 and st_dir == -1 and spot < s200_l and spot < sma30 and spot < vwap * 0.9992)
        trig_t = f" @{curr.name.strftime('%H:%M')}"
        if bull_ok:
            prem = est_option_prem(spot, atm, "CE", 15.0, 4.0)
            t1_s, t2_s = round(rb_hi + rng1, 2), round(rb_hi + 2 * rng1, 2)
            cards.append({"Symbol": name, "Spot": round(spot, 2), "Chg": chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↑", "Tag": f"{sess_tag} 3/3+VWAP CE{trig_t}", "Action": f"BUY {atm} CE @ ~₹{prem}", "T1": round(prem + (t1_s - spot) * 0.50, 1), "T2": round(prem + (t2_s - spot) * 0.55, 1), "SL": round(max(5.0, prem - (spot - f50) * 0.50), 1), "SpotT1": t1_s, "SpotT2": t2_s, "SpotSL": f50, "Active": True})
        elif bear_ok:
            prem = est_option_prem(spot, atm, "PE", 15.0, 4.0)
            t1_s, t2_s = round(rb_lo - rng1, 2), round(rb_lo - 2 * rng1, 2)
            cards.append({"Symbol": name, "Spot": round(spot, 2), "Chg": chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↓", "Tag": f"{sess_tag} 3/3+VWAP PE{trig_t}", "Action": f"BUY {atm} PE @ ~₹{prem}", "T1": round(prem + (spot - t1_s) * 0.50, 1), "T2": round(prem + (spot - t2_s) * 0.55, 1), "SL": round(max(5.0, prem - (f50 - spot) * 0.50), 1), "SpotT1": t1_s, "SpotT2": t2_s, "SpotSL": f50, "Active": True})
        else:
            cards.append({"Symbol": name, "Spot": round(spot, 2), "Chg": chg, "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": ema5, "ST": st_val, "ST_Dir": "↑" if st_dir == 1 else "↓", "Tag": f"{sess_tag} WAIT (VWAP {round(vwap, 1)})", "Action": f"WAIT VWAP+3/3 ({rb_lo}–{rb_hi})", "T1": 0.0, "T2": 0.0, "SL": 0.0, "SpotT1": round(rb_hi + rng1, 2), "SpotT2": round(rb_lo - rng1, 2), "SpotSL": f50, "Active": False})
    return cards




@st.cache_data(ttl=60, show_spinner=False)
def scan_mcx_30m():
    mcx_cards = []
    now_t = dt.datetime.now(IST).time()
    if now_t >= dt.time(17, 0):
        sess_tag, win_start, win_end = "S3-US", "17:30", "19:30"
    elif now_t >= dt.time(13, 30):
        sess_tag, win_start, win_end = "S2-EU", "14:00", "16:30"
    else:
        sess_tag, win_start, win_end = "S1-ASIA", "09:30", "12:30"
    for name, info in MCX_COMMODITIES.items():
        raw = yf.download(info["ticker"], period="5d", interval="30m", progress=False)
        if raw.empty:
            continue
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = raw.columns.get_level_values(0)
        raw.index = raw.index.tz_localize("UTC").tz_convert(IST) if raw.index.tz is None else raw.index.tz_convert(IST)
        raw = compute_indicators(raw, 14, 2.2)
        today_df = raw[raw.index.date == raw.index[-1].date()]
        if today_df.empty:
            continue
        rb_win = today_df.between_time(win_start, win_end)
        red_bars = rb_win[rb_win["Close"] < rb_win["Open"]]
        if red_bars.empty:
            red_bars = today_df[today_df["Close"] < today_df["Open"]]
        if red_bars.empty:
            continue
        rb = red_bars.iloc[0]
        rb_hi, rb_lo = round(float(rb["High"]), 2), round(float(rb["Low"]), 2)
        rng1 = round(max(rb_hi - rb_lo, 0.05), 2)
        f50 = round(rb_lo + rng1 * 0.50, 2)
        trig_time, bull, bear = "", False, False
        for ts_b, r_b in today_df[today_df.index > rb.name].iterrows():
            c_b, e_b, d_b = float(r_b["Close"]), float(r_b["EMA5"]), int(r_b["ST_DIR"])
            if c_b > rb_hi and c_b > e_b and d_b == 1:
                bull, trig_time = True, f" @{ts_b.strftime('%H:%M')}"
                break
            elif c_b < rb_lo and c_b < e_b and d_b == -1:
                bear, trig_time = True, f" @{ts_b.strftime('%H:%M')}"
                break
        curr = today_df.iloc[-1]
        spot, ema5 = float(curr["Close"]), float(curr["EMA5"])
        direction = f"{sess_tag} BEARISH (BUY PE){trig_time}" if bear else (f"{sess_tag} BULLISH (BUY CE){trig_time}" if bull else f"{sess_tag} INSIDE 30m RB")
        mcx_cards.append({"Name": name, "Spot": round(spot, 2), "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": round(ema5, 2), "ST": round(float(curr["ST_VAL"]), 2), "ST_Dir": "↑" if curr["ST_DIR"] == 1 else "↓", "Signal": direction, "T1": round(rb_hi + rng1, 2) if bull else round(rb_lo - rng1, 2), "T2": round(rb_hi + 2 * rng1, 2) if bull else round(rb_lo - 2 * rng1, 2), "PinSL": f50, "Active": bull or bear})
    return mcx_cards

def play_radar_voice(alerts: list[str]):
    if not alerts or st.session_state.get("mute_voice", False):
        return
    clean_items = [a.replace("'", "").replace('"', "") for a in alerts[:6]]
    spoken_line = ". Next: ".join(clean_items)
    components.html(f"""
    <script>
    (function() {{
        try {{
            const synth = window.parent.speechSynthesis || window.speechSynthesis;
            if (synth) {{ synth.cancel(); }}
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator(), g = ctx.createGain();
            osc.type = 'triangle'; osc.frequency.value = 880; g.gain.value = 0.16;
            osc.connect(g); g.connect(ctx.destination);
            osc.start(); osc.stop(ctx.currentTime + 0.18);
            setTimeout(function() {{
                if (synth) {{
                    const u = new SpeechSynthesisUtterance("Mahakaal Alert. {spoken_line}");
                    u.rate = 0.96; u.pitch = 1.0;
                    synth.speak(u);
                }}
            }}, 260);
        }} catch(e) {{}}
    }})();
    </script>
    """, height=0)

def render_radar_card(item: dict, lane_cls: str, pill_cls: str) -> str:
    chg_cls = "p-green" if item["Chg"] >= 0 else "p-red"
    span = max(item["RB_Hi"] - item["RB_Lo"], 0.01)
    pos_pct = max(4, min(94, int(30 + ((item["Spot"] - item["RB_Lo"]) / span) * 40)))
    out_html = ""
    if item.get("Outcome"):
        o_cls = "p-green" if "HIT" in item["Outcome"] else ("p-red" if item["Outcome"] == "SL HIT" else "p-blue")
        out_html = f" <span class='mk-pill {o_cls}'>{item['Outcome']}</span>"
    return (
        f"<div class='mk-card {lane_cls}'><div style='display:flex;justify-content:space-between;align-items:center;'>"
        f"<b style='font-size:14px;color:#f8fafc;'>{item['Symbol']}</b><div><span class='mk-pill {chg_cls}'>{item['Chg']:+.2f}%</span>{out_html}</div></div>"
        f"<div style='font-size:17px;font-weight:800;color:#ffffff;margin:2px 0;'>₹{item['Spot']:,.2f}</div>"
        f"<div class='rb-track'><div class='rb-zone'></div><div class='rb-dot' style='left:{pos_pct}%;'></div></div>"
        f"<div class='mk-meta'>RB: {item['RB_Lo']}–{item['RB_Hi']} · 5EMA: {item['EMA5']:.1f} · Shakti: {item['ST']:.1f}{item['ST_Dir']}</div>"
        f"<span class='mk-pill {pill_cls}'>{item['Tag']}</span><div class='mk-act'>{item['Action']}</div>"
        f"<div class='mk-meta'>Opt T1: <b style='color:#34d399;'>₹{item['T1']}</b> · T2: <b style='color:#7dd3fc;'>₹{item['T2']}</b> · SL: <b style='color:#f87171;'>₹{item['SL']}</b></div>"
        f"<div class='mk-meta'>Spot T1: {item['SpotT1']} · T2: {item['SpotT2']} · SL: {item['SpotSL']}</div></div>"
    )




hdr1, hdr2, hdr3, hdr4, hdr5 = st.columns([3.0, 0.85, 0.95, 1.05, 1.05])
with hdr1:
    st.markdown(
        "<div class='mk-header' style='margin-bottom:0;'><div><div class='mk-title'>⚡ MAHAKAAL · SHAKTI PRO v5 + VWAP RADAR (92+10)</div>"
        "<div class='mk-sub-tag'>3/3 Alignment + Intraday VWAP Clearance · 1×rng1 T1 & 2×rng1 T2 · MCX 3-Session</div></div>"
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
with hdr5:
    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    mute_voice = st.toggle("🔇 Mute Voice", value=False, key="mute_voice")
    if mute_voice:
        components.html("<script>try{window.speechSynthesis.cancel();window.parent.speechSynthesis.cancel();}catch(e){}</script>", height=0)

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
st.markdown(f"<div class='mk-sec-bar sec-blue'>🛡️ 1-LOT DISCIPLINE & SHAKTI 1×RNG1 CALCULATOR (LOT {lot_sz} · MAX RISK -₹1,500 / {pts_sl} PTS)</div>", unsafe_allow_html=True)

calc1, calc2, calc3 = st.columns([1.1, 1.2, 2.7])
with calc1:
    calc_side = st.selectbox("Trade Side", ["Option Buy", "Option Sell"], key="calc_side")
with calc2:
    actual_entry = st.number_input("Actual Entry Price (₹)", min_value=0.5, value=8.0, step=0.25, key="act_ent")
with calc3:
    delta = 0.50 if calc_side == "Option Buy" else 0.28
    t1_pts, t2_pts, rb_sl_pts = pts_be, pts_tgt, pts_sl
    lbl_src = "Rupee Rule"
    if selected_stocks:
        sel_sym = selected_stocks[0].split("·")[0].strip()
        quick_map = fetch_nse_batch((sel_sym,), period="30d" if replay_on else "5d")
        q_info = inspect_single_stock(sel_sym, quick_map, replay_date=replay_dt if replay_on else None)
        if q_info:
            rng_move = abs(q_info["SpotT1"] - q_info["Spot"])
            t1_pts = max(1.0, round(rng_move * delta, 2))
            t2_pts = max(t1_pts + 1.0, round(abs(q_info["SpotT2"] - q_info["Spot"]) * delta, 2))
            rb_edge = q_info["RB_Lo"] if calc_side == "Option Buy" else q_info["RB_Hi"]
            rb_sl_pts = min(pts_sl, max(1.0, round(abs(q_info["Spot"] - rb_edge) * delta, 2)))
            lbl_src = f"{sel_sym} 1×rng1"
    if calc_side == "Option Buy":
        be_px, t1_px, t2_px = round(actual_entry + min(pts_be, t1_pts * 0.4), 2), round(actual_entry + t1_pts, 2), round(actual_entry + t2_pts, 2)
        sl_px = round(max(0.05, actual_entry - rb_sl_pts), 2)
    else:
        be_px, t1_px, t2_px = round(max(0.05, actual_entry - min(pts_be, t1_pts * 0.4)), 2), round(max(0.05, actual_entry - t1_pts), 2), round(max(0.05, actual_entry - t2_pts), 2)
        sl_px = round(actual_entry + rb_sl_pts, 2)
    risk_rs = round(abs(actual_entry - sl_px) * lot_sz, 0)
    st.markdown(
        f"<div class='mk-card' style='margin-top:16px;padding:7px 12px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;'>"
        f"<span class='mk-meta'>[{lbl_src}] ENTRY: <b style='color:#f8fafc;'>₹{actual_entry:.2f}</b></span>"
        f"<span class='mk-meta'>LOCK BE: <b style='color:#7dd3fc;'>₹{be_px:.2f}</b></span>"
        f"<span class='mk-meta'>T1 (1×RB): <b style='color:#34d399;'>₹{t1_px:.2f}</b></span>"
        f"<span class='mk-meta'>T2 (2×RB): <b style='color:#a7f3d0;'>₹{t2_px:.2f}</b></span>"
        f"<span class='mk-meta'>SL (-₹{int(risk_rs)}): <b style='color:#f87171;'>₹{sl_px:.2f}</b></span></div>",
        unsafe_allow_html=True,
    )




@st.fragment(run_every=60 if (auto_ref and not replay_on) else None)
def render_live_radar_section():
    now_ist = dt.datetime.now(IST)
    if not replay_on and dt.time(14, 30) <= now_ist.time() <= dt.time(15, 5):
        st.markdown("<div class='mk-sec-bar sec-amber'>⚡ 14:30–15:05 LATE SCALP MODE — NSE OPTION BUY ONLY (≥1.75% MOVE + 1.4× VOL) · NO NEW SELLS</div>", unsafe_allow_html=True)
    elif not replay_on and dt.time(15, 30) < now_ist.time() <= dt.time(23, 30):
        st.markdown("<div class='mk-sec-bar sec-blue'>🌙 NSE CLOSED (VOICE MUTED) · MCX LIVE SESSION ACTIVE UNTIL 23:30 IST</div>", unsafe_allow_html=True)

    custom_list = [item.split("·")[0].strip() for item in selected_stocks]
    gl_10, top_g_set, top_l_set = fetch_top_gainers_losers_10()
    all_syms = tuple(dict.fromkeys(custom_list + NSE_UNIVERSE + gl_10))
    active_dt = replay_dt if replay_on else None
    batch_map = fetch_nse_batch(all_syms, period="30d" if replay_on else "5d")

    if "announced_signals" not in st.session_state:
        st.session_state["announced_signals"] = set()
    nse_spoken = []

    idx_cards = scan_indices_buy_only(replay_date=active_dt)
    st.markdown("<div class='mk-sec-bar sec-blue'>📈 INDEX OPTION BUYING RADAR (VWAP + 3/3 · BUY CE / PE ONLY · NIFTY · BANKNIFTY · SENSEX)</div>", unsafe_allow_html=True)
    if idx_cards:
        ic_cols = st.columns(3)
        for col, ic in zip(ic_cols, idx_cards):
            if ic["Active"] and not replay_on:
                sig_id = f"{now_ist.date()}_{ic['Symbol']}_{ic['Tag']}"
                if sig_id not in st.session_state["announced_signals"]:
                    st.session_state["announced_signals"].add(sig_id)
                    nse_spoken.append(f"{ic['Symbol']} {ic['Action']}")
            c_cls = "mk-card-above" if "CE" in ic["Action"] else ("mk-card-below" if "PE" in ic["Action"] else "mk-card-within")
            p_cls = "p-green" if "CE" in ic["Action"] else ("p-red" if "PE" in ic["Action"] else "p-blue")
            with col:
                st.markdown(render_radar_card(ic, c_cls, p_cls), unsafe_allow_html=True)

    if custom_list:
        insp_cols = st.columns(min(len(custom_list), 4))
        for col, sym_q in zip(insp_cols, custom_list[:4]):
            info = inspect_single_stock(sym_q, batch_map, replay_date=active_dt)
            if info:
                b_cls = "p-green" if "BULL" in info["Bias"] else ("p-red" if "BEAR" in info["Bias"] else "p-amber")
                col.markdown(
                    f"<div class='mk-card mk-card-within'><div style='display:flex;justify-content:space-between;align-items:center;'>"
                    f"<b style='font-size:14px;color:#f8fafc;'>🔍 {info['Symbol']}</b><span class='mk-pill {b_cls}'>{info['Bias']}</span></div>"
                    f"<div style='font-size:17px;font-weight:800;color:#ffffff;margin:2px 0;'>₹{info['Spot']:,.2f} <span style='font-size:12px;color:#94a3b8;'>({info['Chg']:+.2f}%)</span></div>"
                    f"<div class='mk-meta'>RB: {info['RB_Lo']}–{info['RB_Hi']} · Spot T1: {info['SpotT1']} · T2: {info['SpotT2']}</div>"
                    f"<div class='mk-meta'>Est Lot: <b>{info['Lot']}</b> · 1-Lot Sell Margin: <b style='color:#fbbf24;'>₹{info['MarginL']}L</b></div>"
                    f"<div class='mk-act'>Buy: {info['BuyStrike']} · Safe Sell: {info['SellStrike']}</div></div>",
                    unsafe_allow_html=True,
                )

    buy_list, sell_list, movers_df = scan_nse_mtf(batch_map, replay_date=active_dt, low_margin_only=low_margin_only, top_g=top_g_set, top_l=top_l_set)
    for item in (buy_list + sell_list):
        sig_id = f"{now_ist.date()}_{item['Symbol']}_{item['Tag']}"
        if sig_id not in st.session_state["announced_signals"]:
            st.session_state["announced_signals"].add(sig_id)
            if not replay_on:
                nse_spoken.append(f"{item['Symbol']} {item['Action']}")

    if nse_spoken and not replay_on and dt.time(9, 15) <= now_ist.time() <= dt.time(15, 30):
        play_radar_voice(nse_spoken)
        for sig_msg in nse_spoken:
            st.toast(f"🚨 {sig_msg}", icon="🔥")

    st.markdown(f"<div class='mk-sec-bar sec-amber'>🛡️ TOP 5 NSE OPTION SELLING & TRAP SETUPS · VWAP + 3/3 ({len(sell_list)}/{len(all_syms)})</div>", unsafe_allow_html=True)
    if not sell_list:
        st.caption(f"No VWAP + 3/3 Option Selling setups active · Scanned {len(all_syms)} stocks at {now_ist.strftime('%H:%M:%S')} IST")
    else:
        s_cols = st.columns(5)
        for idx, item in enumerate(sell_list[:5]):
            with s_cols[idx]:
                st.markdown(render_radar_card(item, "mk-card-within", "p-amber"), unsafe_allow_html=True)

    st.markdown(f"<div class='mk-sec-bar sec-green'>🚀 TOP 5 NSE HIGH-CONVICTION OPTION BUYING SETUPS · VWAP + 3/3 ({len(buy_list)}/{len(all_syms)})</div>", unsafe_allow_html=True)
    if not buy_list:
        st.caption("No 1.15%+ VWAP + 3/3 Option Buying setups active yet.")
    else:
        b_cols = st.columns(5)
        for idx, item in enumerate(buy_list[:5]):
            with b_cols[idx]:
                st.markdown(render_radar_card(item, "mk-card-above" if "CE" in item["Action"] else "mk-card-below", "p-green" if "CE" in item["Action"] else "p-red"), unsafe_allow_html=True)




    st.markdown("<div class='mk-sec-bar sec-blue'>🛢️ MCX COMMODITY LIVE RADAR · 30M 3-SESSION (09:00 / 13:30 / 17:00) & PIN SL</div>", unsafe_allow_html=True)
    mcx_list = scan_mcx_30m()
    if mcx_list:
        mcx_spoken = []
        m_cols = st.columns(len(mcx_list))
        for col, m in zip(m_cols, mcx_list):
            if m.get("Active") and not replay_on and now_ist.time() <= dt.time(23, 30):
                mcx_id = f"{now_ist.date()}_{m['Name']}_{m['Signal']}"
                if mcx_id not in st.session_state["announced_signals"]:
                    st.session_state["announced_signals"].add(mcx_id)
                    mcx_spoken.append(f"MCX {m['Name']} {m['Signal']} at {m['Spot']}")
            sig_cls = "p-green" if "BULLISH" in m["Signal"] else ("p-red" if "BEARISH" in m["Signal"] else "p-blue")
            col.markdown(f"<div class='mk-card {'mk-card-above' if 'BULLISH' in m['Signal'] else ('mk-card-below' if 'BEARISH' in m['Signal'] else '')}'><div style='display:flex;justify-content:space-between;align-items:center;'><b style='font-size:13px;color:#f8fafc;'>{m['Name']}</b><span class='mk-pill {sig_cls}'>{m['Signal']}</span></div><div style='font-size:16px;font-weight:800;color:#ffffff;margin:2px 0;'>{m['Spot']:,.2f}</div><div class='mk-meta'>30m RB: {m['RB_Lo']}–{m['RB_Hi']} · 5EMA: {m['EMA5']} · ST: {m['ST']}{m['ST_Dir']}</div><div class='mk-meta'>T1: <b style='color:#34d399;'>{m['T1']}</b> · T2: <b style='color:#7dd3fc;'>{m['T2']}</b> · Mid SL: <b style='color:#fbbf24;'>{m['PinSL']}</b></div></div>", unsafe_allow_html=True)
        if mcx_spoken:
            play_radar_voice(mcx_spoken)
            for m_msg in mcx_spoken:
                st.toast(f"🛢️ {m_msg}", icon="🔔")

    g1, g2, g3 = st.columns([1.2, 1.2, 1.2])
    with g1:
        pin_sym = st.text_input("Pin SL Guard Symbol", placeholder="CRUDEOIL or INDIGO")
    with g2:
        pin_sl_price = st.number_input("Pinned Spot SL Level", min_value=0.0, value=0.0, step=0.5)
    with g3:
        pin_dir = st.selectbox("Alert When Spot Breaks", ["Below SL (Long Exit)", "Above SL (Short Exit)"])
    if pin_sym.strip() and pin_sl_price > 0:
        sym_u = pin_sym.strip().upper()
        live_px = next((m["Spot"] for m in mcx_list if m["Name"] == sym_u), float(movers_df[movers_df["Symbol"] == sym_u]["Spot"].iloc[0]) if (not movers_df.empty and not movers_df[movers_df["Symbol"] == sym_u].empty) else None)
        if live_px is not None:
            breached = (pin_dir.startswith("Below") and live_px <= pin_sl_price) or (pin_dir.startswith("Above") and live_px >= pin_sl_price)
            st.markdown(f"<div class='mk-sec-bar {'sec-red' if breached else 'sec-green'}'>{'🚨 PIN SL BREACHED' if breached else '✅ SAFE'} ON {sym_u} · LIVE: {live_px} | PIN SL: {pin_sl_price}</div>", unsafe_allow_html=True)
            if breached:
                play_radar_voice([f"Pin stop loss breached on {sym_u}"])

render_live_radar_section()

st.markdown("<div class='mk-sec-bar sec-green'>📸 AUTO-OCR TRADE JOURNAL · SINGLE GOOGLE DRIVE MASTER SHEET</div>", unsafe_allow_html=True)
hist_df = load_journal()
today_d = dt.datetime.now(IST).strftime("%d-%b-%Y")
if not hist_df.empty and "Date" in hist_df.columns:
    today_rows = hist_df[hist_df["Date"].astype(str).str.contains(today_d)]
    if len(today_rows) >= 2:
        day_net = pd.to_numeric(today_rows.get("Net P&L", 0), errors="coerce").sum()
        if day_net > 0:
            st.markdown(f"<div class='mk-sec-bar sec-green'>✅ 2 TRADES LOGGED (+₹{day_net:,.0f} NET) — 3RD SETUP UNLOCKED UNTIL 14:30 IST</div>", unsafe_allow_html=True)
        else:
            st.markdown(f"<div class='mk-sec-bar sec-red'>⛔ 2 TRADES LOGGED (₹{day_net:,.0f} NET) — DAILY LOSS LOCKOUT ACTIVE</div>", unsafe_allow_html=True)

j1, j2, j3 = st.columns([1.1, 1.4, 0.5])
with j1:
    paste_res = paste_image_button("📋 Paste Tradebook (Ctrl+V)", key="paste_tb")
with j2:
    up_file = st.file_uploader("Upload Tradebook Screenshot / ICICI CSV / Excel", type=["png", "jpg", "jpeg", "csv", "xlsx"])
with j3:
    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)
    if st.button("🗑️ Clear Paste", use_container_width=True):
        st.session_state.pop("journal_img", None)
        st.rerun()

if paste_res is not None and paste_res.image_data is not None:
    st.session_state["journal_img"] = paste_res.image_data
if up_file is not None and up_file.name.lower().endswith((".png", ".jpg", ".jpeg")):
    st.session_state["journal_img"] = Image.open(up_file)
    up_file = None

saved_img = st.session_state.get("journal_img")
if saved_img is not None:
    with st.expander("🖼️ Pasted Tradebook Preview (Click to Collapse)", expanded=True):
        st.image(saved_img, use_container_width=True)

parsed_df = pd.DataFrame()
if saved_img is not None or up_file is not None:
    with st.spinner("Reading trades & calculating P&L..."):
        parsed_df = parse_icici_any(pil_image=saved_img, uploaded_file=up_file)

if parsed_df.empty:
    st.info("👇 Paste/Upload ICICI Tradebook above for auto-fill, or enter/edit rows directly below and click Save:")
    parsed_df = pd.DataFrame([{"Date": today_d, "Symbol": "", "Contract": "", "Qty": 0, "Buy Price": 0.0, "Sell Price": 0.0, "Brokerage": 40.0}])

edited_df = st.data_editor(parsed_df, num_rows="dynamic", use_container_width=True, key="journal_editor")
edited_df["Points"] = (edited_df["Sell Price"] - edited_df["Buy Price"]).round(2)
edited_df["Gross P&L"] = (edited_df["Points"] * edited_df["Qty"]).round(2)
edited_df["Net P&L"] = (edited_df["Gross P&L"] - edited_df["Brokerage"]).round(2)
edited_df["Status"] = np.where(edited_df["Net P&L"] > 0, "WIN", "LOSS")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Gross P&L", f"₹{edited_df['Gross P&L'].sum():,.2f}")
m2.metric("Net P&L (After Brok)", f"₹{edited_df['Net P&L'].sum():,.2f}")
m3.metric("Legs Closed", f"{len(edited_df)}")
m4.metric("Win Rate", f"{(edited_df['Net P&L'] > 0).mean() * 100:.0f}%")

if st.button("💾 Append Date-Wise to Master Sheet", type="primary", use_container_width=True):
    valid_rows = edited_df[(edited_df["Qty"] > 0) & ((edited_df["Buy Price"] > 0) | (edited_df["Sell Price"] > 0))]
    if valid_rows.empty:
        st.error("Enter valid Qty and Buy/Sell Price before saving.")
    else:
        save_to_journal(valid_rows)
        st.session_state.pop("journal_img", None)
        st.success("✅ Saved to MAHAKAAL_Trade_Journal!")
        st.rerun()

if not hist_df.empty:
    st.dataframe(hist_df, use_container_width=True)


st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_all_live_fo_symbols() -> list[str]:
    try:
        arch = "https://nseindia.com"
        r = requests.get(arch + "/content/fo/fo_mktlots.csv", headers={"User-Agent": "Mozilla/5.0"}, timeout=6)
        if r.status_code == 200:
            syms = [ln.split(",")[1].strip().upper() for ln in r.text.splitlines() if len(ln.split(",")) >= 2 and ln.split(",")[1].strip().isalpha()]
            return list(dict.fromkeys([s for s in syms if s not in ("SYMBOL", "UNDERLYING", "NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50")]))
    except Exception:
        pass
    return []

@st.cache_data(ttl=120, show_spinner=False)
def fetch_top_gainers_losers_10() -> tuple[list[str], set[str], set[str]]:
    pool = [s for s in fetch_all_live_fo_symbols() if s not in NSE_UNIVERSE]
    if not pool:
        return [], set(), set()
    try:
        raw = yf.download([f"{s}.NS" for s in pool], period="2d", interval="1d", group_by="ticker", threads=True, progress=False)
        ranked, is_m = [], isinstance(raw.columns, pd.MultiIndex)
        for s in pool:
            sub = raw[f"{s}.NS"].dropna(subset=["Close"]) if is_m else raw.dropna(subset=["Close"])
            if len(sub) >= 2:
                pct = ((float(sub["Close"].iloc[-1]) - float(sub["Close"].iloc[-2])) / float(sub["Close"].iloc[-2])) * 100.0
                if abs(pct) <= 25.0:
                    ranked.append((s, pct))
        ranked.sort(key=lambda x: x[1], reverse=True)
        gainers, losers = [x[0] for x in ranked[:5]], [x[0] for x in ranked[-5:]]
        return list(dict.fromkeys(gainers + losers)), set(gainers), set(losers)
    except Exception:
        return [], set(), set()


st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)

@st.cache_data(ttl=60, show_spinner=False)
def scan_mcx_30m():
    mcx_cards = []
    now_t = dt.datetime.now(IST).time()
    if now_t >= dt.time(17, 0):
        sess_tag, win_start, win_end = "S3-US", "17:30", "19:30"
    elif now_t >= dt.time(13, 30):
        sess_tag, win_start, win_end = "S2-EU", "14:00", "16:30"
    else:
        sess_tag, win_start, win_end = "S1-ASIA", "09:30", "12:30"
    for name, info in MCX_COMMODITIES.items():
        raw = yf.download(info["ticker"], period="5d", interval="30m", progress=False)
        if raw.empty:
            continue
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = raw.columns.get_level_values(0)
        raw.index = raw.index.tz_localize("UTC").tz_convert(IST) if raw.index.tz is None else raw.index.tz_convert(IST)
        raw = compute_indicators(raw, 14, 2.2)
        today_df = raw[raw.index.date == raw.index[-1].date()].between_time("09:00", "23:30")
        if today_df.empty:
            continue
        rb_win = today_df.between_time(win_start, win_end)
        red_bars = rb_win[rb_win["Close"] < rb_win["Open"]]
        active_sess = sess_tag
        if red_bars.empty:
            s1_win = today_df.between_time("09:30", "13:29")
            red_bars = s1_win[s1_win["Close"] < s1_win["Open"]]
            active_sess = "S1-ASIA"
        if red_bars.empty:
            continue
        rb = red_bars.iloc[0]
        rb_hi, rb_lo = round(float(rb["High"]), 2), round(float(rb["Low"]), 2)
        rng1 = round(max(rb_hi - rb_lo, 0.05), 2)
        f50 = round(rb_lo + rng1 * 0.50, 2)
        trig_time, bull, bear = "", False, False
        for ts_b, r_b in today_df[today_df.index > rb.name].iterrows():
            c_b, e_b, d_b = float(r_b["Close"]), float(r_b["EMA5"]), int(r_b["ST_DIR"])
            if c_b > rb_hi and c_b > e_b and d_b == 1:
                bull, trig_time = True, f" @{ts_b.strftime('%H:%M')} IST"
                break
            elif c_b < rb_lo and c_b < e_b and d_b == -1:
                bear, trig_time = True, f" @{ts_b.strftime('%H:%M')} IST"
                break
        curr = today_df.iloc[-1]
        spot, ema5 = float(curr["Close"]), float(curr["EMA5"])
        direction = f"{active_sess} BEARISH (BUY PE){trig_time}" if bear else (f"{active_sess} BULLISH (BUY CE){trig_time}" if bull else f"{active_sess} INSIDE 30m RB")
        mcx_cards.append({"Name": name, "Spot": round(spot, 2), "RB_Lo": rb_lo, "RB_Hi": rb_hi, "EMA5": round(ema5, 2), "ST": round(float(curr["ST_VAL"]), 2), "ST_Dir": "↑" if curr["ST_DIR"] == 1 else "↓", "Signal": direction, "T1": round(rb_hi + rng1, 2) if bull else round(rb_lo - rng1, 2), "T2": round(rb_hi + 2 * rng1, 2) if bull else round(rb_lo - 2 * rng1, 2), "PinSL": f50, "Active": bull or bear})
    return mcx_cards






