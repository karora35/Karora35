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
try:
    from streamlit_paste_button import paste_image_button
    HAS_PASTE_BTN = True
except Exception:
    HAS_PASTE_BTN = False

from journal_engine import load_journal, parse_icici_any, save_to_journal

st.set_page_config(page_title="MAHAKAAL | Shakti Pro Terminal", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #06090d; color: #f8fafc; font-family: 'Inter', sans-serif; }
    header[data-testid="stHeader"] { display: none; }
    .block-container { padding: 0.35rem 0.75rem 1rem 0.75rem; max-width: 100%; }
    [data-testid="stVerticalBlock"] { gap: 0.35rem !important; }
    div[data-baseweb="input"], div[data-baseweb="select"] > div, .stTextInput input, .stNumberInput input, .stDateInput input {
        background-color: #0b1016 !important; color: #f8fafc !important; border: 1px solid #1e2d3a !important;
        font-size: 11.5px !important; min-height: 29px !important; height: 29px !important; padding-top: 2px !important; padding-bottom: 2px !important;
    }
    div[data-baseweb="select"] ul, div[data-baseweb="popover"] { background-color: #0b1016 !important; color: #f8fafc !important; font-size: 11.5px !important; }
    label, .stWidgetLabel p { color: #94a3b8 !important; font-size: 9px !important; text-transform: uppercase; letter-spacing: 0.4px; margin-bottom: 1px !important; }
    [data-testid="stFileUploader"] section { background-color: #0b1016 !important; border: 1px dashed #233642 !important; color: #f8fafc !important; padding: 6px !important; }
    .mk-header { display: flex; justify-content: space-between; align-items: center; background: linear-gradient(90deg, #091815 0%, #0c1219 55%, #1a0d12 100%); border: 1px solid #1b2e2a; border-radius: 6px; padding: 5px 10px; }
    .mk-title { font-size: 14px; font-weight: 800; color: #f8fafc; letter-spacing: 0.3px; }
    .mk-sub-tag { font-size: 10px; color: #34d399; font-weight: 600; }
    .mk-sec-bar { font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.6px; padding: 3px 8px; border-radius: 4px; margin: 3px 0; }
    .sec-green { background: rgba(16,185,129,0.12); color: #34d399; border-left: 3px solid #10b981; }
    .sec-amber { background: rgba(245,158,11,0.12); color: #fbbf24; border-left: 3px solid #f59e0b; }
    .sec-red { background: rgba(239,68,68,0.14); color: #f87171; border-left: 3px solid #ef4444; }
    .sec-blue { background: rgba(56,189,248,0.12); color: #7dd3fc; border-left: 3px solid #38bdf8; }
    .mk-strip { background: #090d12; border: 1px solid #1b2934; border-radius: 6px; padding: 4px 7px; margin-bottom: 2px; }
    .mk-strip-bull { border-top: 2px solid #10b981; background: linear-gradient(180deg, #0b1c17, #090d12); }
    .mk-strip-bear { border-top: 2px solid #ef4444; background: linear-gradient(180deg, #1d0e12, #090d12); }
    .mk-pill { display: inline-block; padding: 0px 5px; border-radius: 3px; font-size: 9px; font-weight: 700; }
    .p-green { background: rgba(16,185,129,0.2); color: #34d399; }
    .p-red { background: rgba(239,68,68,0.2); color: #f87171; }
    .p-amber { background: rgba(245,158,11,0.2); color: #fbbf24; }
    .p-blue { background: rgba(56,189,248,0.2); color: #7dd3fc; }
    .mk-meta { font-size: 10px; color: #cbd5e1; }
    .mk-tbl-wrap { width: 100%; overflow-x: auto; background: #06090d; border: 1px solid #1e2d3a; border-radius: 6px; }
    .mk-tbl { width: 100%; border-collapse: collapse; font-size: 11px; color: #ffffff; background: #06090d; }
    .mk-tbl th { background: #0d141c; color: #94a3b8; text-align: left; padding: 5px 6px; border-bottom: 1px solid #1e2d3a; font-size: 9.5px; text-transform: uppercase; }
    .mk-tbl td { padding: 4px 6px; border-bottom: 1px solid #131c24; color: #ffffff; white-space: nowrap; }
    .mk-tbl tr:hover { background: #0f1720; }
    .stButton > button { background-color: #10b981 !important; color: #06090d !important; font-weight: 800 !important; border: none !important; min-height: 29px !important; height: 29px !important; padding: 0 10px !important; font-size: 11px !important; }
    .stButton > button:hover { background-color: #34d399 !important; color: #06090d !important; }
    div[data-baseweb="select"] > div { min-height: 26px !important; height: 26px !important; padding: 0 6px !important; font-size: 11px !important; }
    div[data-baseweb="input"] > div, .stTextInput input, .stNumberInput input, .stDateInput input { min-height: 26px !important; height: 26px !important; padding: 0 6px !important; font-size: 11px !important; }
    .stNumberInput button { height: 26px !important; width: 22px !important; }
</style>
""", unsafe_allow_html=True)


IST = pytz.timezone("Asia/Kolkata")





NSE_UNIVERSE = [
    "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK",
    "BANKBARODA", "PNB", "CANBK", "FEDERALBNK", "IDFCFIRSTB", "INDUSINDBK", "AUBANK",
    "TATAMOTORS", "M&M", "MARUTI", "BAJAJ-AUTO", "EICHERMOT", "HEROMOTOCO", "TVSMOTOR",
    "BAJFINANCE", "BAJAJFINSV", "SHRIRAMFIN", "CHOLAFIN", "MUTHOOTFIN", "JIOFIN", "LICHSGFIN",
    "SBILIFE", "HDFCLIFE", "ICICIPRULI", "HDFCAMC", "BSE", "CDSL", "MCX",
    "LT", "LTTS", "WIPRO", "TECHM", "HCLTECH", "PERSISTENT", "COFORGE", "MPHASIS",
    "SUNPHARMA", "LAURUSLABS", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN", "AUROPHARMA", "ZYDUSLIFE", "APOLLOHOSP", "MAXHEALTH",
    "ASIANPAINT", "TITAN", "TRENT", "DIXON", "HAVELLS", "POLYCAB", "VOLTAS", "BLUESTARCO",
    "DLF", "LODHA", "GODREJPROP", "OBEROIRLTY",
    "ADANIENT", "ADANIPORTS", "ADANIGREEN", "ADANIENSOL", "TATASTEEL", "JSWSTEEL", "HINDALCO", "VEDL", "SAIL", "NATIONALUM",
    "NTPC", "POWERGRID", "TATAPOWER", "COALINDIA", "ONGC", "BPCL", "IOC", "HINDPETRO", "GAIL",
    "PFC", "RECLTD", "HAL", "BEL", "BHEL", "SIEMENS", "ABB", "CUMMINSIND", "INDIGO"
]
EST_LOT_SIZE = {
    "RELIANCE": 250, "TCS": 175, "INFY": 400, "HDFCBANK": 550, "ICICIBANK": 700, "SBIN": 750,
    "AXISBANK": 625, "KOTAKBANK": 400, "BANKBARODA": 2925, "PNB": 8000, "CANBK": 6750, "TATAMOTORS": 550,
    "M&M": 175, "MARUTI": 50, "BAJFINANCE": 125, "SHRIRAMFIN": 825, "SBILIFE": 375, "HDFCLIFE": 1100,
    "LT": 150, "LTTS": 100, "WIPRO": 3000, "TECHM": 600, "HCLTECH": 350, "SUNPHARMA": 350,
    "LAURUSLABS": 1700, "CIPLA": 325, "DRREDDY": 625, "ASIANPAINT": 250, "TITAN": 175, "TRENT": 100,
    "DLF": 825, "LODHA": 450, "ADANIENT": 300, "ADANIPORTS": 400, "ADANIENSOL": 500, "TATASTEEL": 5500,
    "JSWSTEEL": 675, "HINDALCO": 1400, "VEDL": 2300, "SAIL": 4000, "NTPC": 1500, "POWERGRID": 1800,
    "COALINDIA": 1050, "ONGC": 1925, "BPCL": 1800, "SRF": 250, "PIIND": 125, "BLUESTARCO": 325,
    "VOLTAS": 375, "INDIGO": 150, "HAL": 150, "BEL": 2850, "BHEL": 2625, "BSE": 375, "CDSL": 475,
    "MCX": 200, "DIXON": 50, "PFC": 1300, "RECLTD": 1275, "TATAPOWER": 1350, "IOC": 4875, "GAIL": 2250,
    "FEDERALBNK": 5000, "LICHSGFIN": 1000, "NIFTY": 75, "BANKNIFTY": 30, "SENSEX": 20, "COFORGE": 375, "OBEROIRLTY": 350,
}
NSE_FNO_EXTRA = {
    "ABCAPITAL", "ABFRL", "ACC", "ALKEM", "AMBUJACEM", "ANGELONE", "APLAPOLLO", "ASHOKLEY",
    "ASTRAL", "ATGL", "BANDHANBNK", "BERGEPAINT", "BHARATFORG", "BHARTIARTL", "BIOCON",
    "BOSCHLTD", "BRITANNIA", "CAMS", "CHAMBLFERT", "COLPAL", "CONCOR", "CROMPTON", "CUB",
    "CYIENT", "DABUR", "DALBHARAT", "DEEPAKNTR", "DELHIVERY", "DMART", "ESCORTS", "EXIDEIND",
    "FORTIS", "GLENMARK", "GMRAIRPORT", "GNFC", "GODREJCP", "GRANULES", "GRASIM", "GUJGASLTD",
    "HFCL", "HINDUNILVR", "HINDZINC", "HUDCO", "ICICIGI", "IDEA", "IDFC", "IEX", "IGL",
    "IIFL", "INDHOTEL", "INDUSTOWER", "IRB", "IRCTC", "IRFC", "ITC", "JINDALSTEL", "JKCEMENT",
    "JSL", "JSWENERGY", "JUBLFOOD", "KALYANKJIL", "KEI", "KPITTECH", "LTF", "LTIM", "MANAPPURAM",
    "MANKIND", "MARICO", "MAXHEALTH", "MFSL", "MGL", "MOTHERSON", "MRF", "NAUKRI", "NAVINFLUOR",
    "NCC", "NESTLEIND", "NHPC", "NMDC", "NYKAA", "OIL", "PAGEIND", "PATANJALI", "PAYTM",
    "PEL", "PETRONET", "PIDILITIND", "PNBHOUSING", "POLICYBZR", "POONAWALLA", "PRESTIGE",
    "PVRINOX", "RAMCOCEM", "RBLBANK", "SBICARD", "SHREECEM", "SJVN", "SOLARINDS", "SONACOMS",
    "STARHEALTH", "SUPREMEIND", "SYNGENE", "TATACHEM", "TATACOMM", "TATACONSUM", "TATAELXSI",
    "TATATECH", "TIINDIA", "TORNTPOWER", "TORNTPHARM", "UBL", "ULTRACEMCO", "UNIONBANK",
    "UNITDSPR", "UPL", "VBL", "YESBANK", "ZOMATO"
}
FNO_ALLOWED = set(NSE_UNIVERSE) | set(EST_LOT_SIZE.keys()) | NSE_FNO_EXTRA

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
def fetch_live_fno_symbols() -> set:
    try:
        url = "".join(["https://nsearchives.", "nseindia", ".com/content/fo/fo_mktlots.csv"])
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=5)
        if r.status_code == 200:
            syms = {ln.split(",")[1].strip().upper() for ln in r.text.splitlines()[1:] if len(ln.split(",")) > 1}
            clean = {s for s in syms if s.isalpha() and s not in ("SYMBOL", "NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY")}
            if len(clean) > 150:
                return clean | FNO_ALLOWED
    except Exception:
        pass
    return FNO_ALLOWED



@st.cache_data(ttl=90, show_spinner=False)
def fetch_top_gainers_losers_10() -> tuple[list[str], set[str], set[str]]:
    url = "".join(["https://scanner.", "tradingview", ".com/india/scan"])
    live_fno = fetch_live_fno_symbols()

    base_filters = [
        {"left": "exchange", "operation": "equal", "right": "NSE"},
        {"left": "type", "operation": "equal", "right": "stock"},
        {"left": "close", "operation": "in_range", "right": list((15, 15000))},
        {"left": "volume", "operation": "greater", "right": 1000000},
        {"left": "market_cap_basic", "operation": "greater", "right": 150000000000},
        {"left": "change", "operation": "in_range", "right": list((-20, 20))},
    ]


    gainers, losers = [], []
    try:
        for sort_dir, bucket in [("desc", gainers), ("asc", losers)]:
            payload = {"filter": base_filters, "options": {"lang": "en"}, "columns": ["name", "close", "change"], "sort": {"sortBy": "change", "sortOrder": sort_dir}, "range": list((0, 30))}
            r = requests.post(url, json=payload, headers={"User-Agent": "Mozilla/5.0"}, timeout=5)
            if r.status_code == 200:
                for item in r.json().get("data", []):
                    sym = str(item.get("d", [""])[0]).strip().upper()
                    if sym and sym in live_fno and sym not in NSE_UNIVERSE and sym not in bucket:
                        bucket.append(sym)
                    if len(bucket) >= 7:
                        break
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
    df["SMA200_H"], df["SMA200_L"] = df["High"].rolling(80, min_periods=20).mean(), df["Low"].rolling(80, min_periods=20).mean()
    tp = (df["High"] + df["Low"] + df["Close"]) / 3.0
    vol = df["Volume"].fillna(0) if "Volume" in df.columns else pd.Series(0, index=df.index)
    df["VWAP"] = ((tp * vol).groupby(df.index.date).cumsum() / vol.groupby(df.index.date).cumsum().replace(0, np.nan)).fillna(df["Close"])
    return df

def classify_stock_trend(spot: float, sma30: float, st_dir: int, s200_h: float, s200_l: float, vwap: float, chg: float) -> str:
    if spot > sma30 and st_dir == 1 and spot > s200_h and spot > vwap and chg >= 1.0:
        return "⬆️ STRONG UP"
    if spot > sma30 and st_dir == 1 and spot > vwap:
        return "↗️ UP"
    if spot < sma30 and st_dir == -1 and spot < s200_l and spot < vwap and chg <= -1.0:
        return "⬇️ STRONG DOWN"
    if spot < sma30 and st_dir == -1 and spot < vwap:
        return "↘️ DOWN"
    return "➡️ SIDEWAYS"

@st.cache_data(ttl=25, show_spinner=False)
def fetch_nse_batch(symbols: tuple, period: str = "5d") -> dict:
    raw = yf.download([f"{s}.NS" for s in symbols], period=period, interval="5m", group_by="ticker", threads=True, progress=False)
    out = {}
    if raw is None or raw.empty:
        return out
    is_multi = isinstance(raw.columns, pd.MultiIndex)
    for sym in symbols:
        try:
            sub = raw[f"{sym}.NS"].dropna(subset=["Open", "High", "Low", "Close"]).copy() if is_multi else raw.dropna().copy()
            if not sub.empty:
                sub.index = sub.index.tz_localize("UTC").tz_convert(IST) if sub.index.tz is None else sub.index.tz_convert(IST)
                out[sym] = sub
        except Exception:
            continue
    return out

@st.cache_data(ttl=30, show_spinner=False)
def fetch_real_option_ltp(sym: str, strike: float, opt_type: str) -> float | None:
    clean = sym.replace(".NS", "").upper().strip()
    idx_map = {"NIFTY": "nifty", "BANKNIFTY": "bank-nifty", "SENSEX": "sensex"}
    slug = idx_map.get(clean, clean.lower().replace("&", "-"))
    api_path = "/v1/api/option_chain_service/v1/option_chain"
    gw_url = f"https://groww.in{api_path}/indices/{slug}" if clean in idx_map else f"https://groww.in{api_path}/derivatives/{slug}"
    hdrs = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json",
        "Referer": "https://groww.in",
        "Origin": "https://groww.in",
    }
    try:
        r = requests.get(gw_url, headers=hdrs, timeout=4)
        if r.status_code == 200:
            data = r.json()
            exps = data.get("optionChain", {}).get("expiryDetailsDto", {}).get("expiryDates", [])
            min_s = (dt.datetime.now(IST).date() + dt.timedelta(days=2)).strftime("%Y-%m-%d")
            valid_exps = [e for e in exps if e > min_s]
            if valid_exps:
                r2 = requests.get(f"{gw_url}?expiry={valid_exps[0]}", headers=hdrs, timeout=4)
                if r2.status_code == 200:
                    data = r2.json()
            chains = data.get("optionChain", {}).get("optionChains", []) or data.get("optionChains", [])
            for row in chains:
                sp = float(row.get("strikePrice", 0))
                if sp >= 10000:
                    sp = sp / 100.0
                if abs(sp - float(strike)) < 0.05:
                    leg = row.get("callOption" if opt_type == "CE" else "putOption") or {}
                    ltp = float(leg.get("ltp") or 0)
                    bid, ask = float(leg.get("bestBidPrice") or 0), float(leg.get("bestAskPrice") or 0)
                    px = ltp if ltp > 0 else ((bid + ask) / 2.0 if (bid > 0 and ask > 0) else 0)
                    if px > 0:
                        return round(px, 2)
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

def eval_replay_outcome(rest_df: pd.DataFrame, spot_sl: float, spot_t1: float, spot_t2: float, is_bull: bool) -> str:
    if rest_df.empty:
        return "OPEN"
    hi_a, lo_a = float(rest_df["High"].max()), float(rest_df["Low"].min())
    hit_sl = (lo_a <= spot_sl) if is_bull else (hi_a >= spot_sl)
    hit_t2 = (hi_a >= spot_t2) if is_bull else (lo_a <= spot_t2)
    hit_t1 = (hi_a >= spot_t1) if is_bull else (lo_a <= spot_t1)
    return "T2 HIT" if (hit_t2 and not hit_sl) else ("T1 HIT" if (hit_t1 and not hit_sl) else ("SL HIT" if hit_sl else "OPEN"))

def scan_nse_terminal(batch_map: dict, replay_date: dt.date | None = None, low_margin_only: bool = False, use_vwap: bool = True, top_g: set = set(), top_l: set = set()):
    ban_set = fetch_nse_ban_list()
    now_ist = dt.datetime.now(IST)
    is_replay = replay_date is not None and replay_date != now_ist.date()
    t_fmt = "%Y-%m-%d %H:%M" if is_replay else "%H:%M"
    latest_rows, movers = {}, []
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
        if len(day_df) < 4 or day_30m.empty:
            continue
        day_open, last_bar = float(day_df["Open"].iloc[0]), day_df.iloc[-1]
        last_spot, last_ema5, last_st = float(last_bar["Close"]), float(last_bar["EMA5"]), int(last_bar["ST_DIR"])
        last_s200_h, last_s200_l, last_vwap = float(last_bar["SMA200_H"]), float(last_bar["SMA200_L"]), float(last_bar["VWAP"])
        last_sma30 = float(day_30m["SMA5_30"].iloc[-1])
        final_chg = ((last_spot - day_open) / day_open) * 100.0
        movers.append({"Symbol": sym, "Spot": round(last_spot, 2), "Chg%": round(final_chg, 2)})
        if low_margin_only and est_sell_margin_lakhs(sym, last_spot) > 1.10:
            continue
        gl_tag = " 🔥G" if sym in top_g else (" ❄️L" if sym in top_l else "")
        stk_trend = classify_stock_trend(last_spot, last_sma30, last_st, last_s200_h, last_s200_l, last_vwap, final_chg)
        end_idx = len(day_df) if is_replay else max(4, len(day_df) - 1)
        for idx in range(3, end_idx):
            curr_bar = day_df.iloc[idx]
            bar_time = curr_bar.name.time()
            if bar_time < dt.time(9, 25) or bar_time > dt.time(15, 5):
                continue
            spot, ema5, st_dir, vwap = float(curr_bar["Close"]), float(curr_bar["EMA5"]), int(curr_bar["ST_DIR"]), float(curr_bar["VWAP"])
            s200_h, s200_l = float(curr_bar["SMA200_H"]), float(curr_bar["SMA200_L"])
            sub_30 = day_30m[day_30m.index <= curr_bar.name]
            if sub_30.empty:
                continue
            sma30 = float(sub_30["SMA5_30"].iloc[-1])
            use_s2 = bar_time >= dt.time(12, 50)
            sess = "S2" if use_s2 else "S1"
            rb_win = day_df.iloc[:idx + 1].between_time("12:50", "13:25") if use_s2 else day_df.iloc[:idx + 1].between_time("09:20", "09:50")
            red_bars = rb_win[rb_win["Close"] < rb_win["Open"]]
            w7 = day_df.between_time("09:15", "09:45")
            is_7b_sell = False
            if not red_bars.empty and curr_bar.name > red_bars.iloc[0].name:
                rb = red_bars.iloc[0]
                rb_hi, rb_lo = round(float(rb["High"]), 2), round(float(rb["Low"]), 2)
            elif dt.time(9, 45) <= bar_time <= dt.time(10, 30) and len(w7) >= 7:
                g7, r7 = int((w7["Close"] > w7["Open"]).sum()), int((w7["Close"] < w7["Open"]).sum())
                rb_hi, rb_lo = round(float(w7["High"].max()), 2), round(float(w7["Low"].min()), 2)
                is_7b_sell = (g7 >= 5 and spot >= rb_hi * 0.998) or (r7 >= 5 and spot <= rb_lo * 1.002)
                if not is_7b_sell:
                    continue
            else:
                continue

            rng1 = round(rb_hi - rb_lo, 2)
            rb_pct = (rng1 / rb_lo) * 100.0
            day_chg = ((spot - day_open) / day_open) * 100.0





            is_scalp = bar_time >= dt.time(14, 30)
            vol_avg = float(day_df["Volume"].iloc[max(0, idx - 20):idx].mean()) if "Volume" in day_df.columns else 0.0
            vol_ok = (vol_avg == 0) or (float(curr_bar["Volume"]) >= 1.4 * vol_avg)
            if rb_pct < 0.40 or abs(day_chg) < (1.75 if is_scalp else 0.30) or (is_scalp and not vol_ok):
                continue
            vw_b = (spot > vwap * 1.0005) if use_vwap else True
            vw_s = (spot < vwap * 0.9995) if use_vwap else True
            bull = bool(spot > rb_hi and spot > ema5 and st_dir == 1 and spot > s200_h and spot > sma30 and vw_b)
            bear = bool(spot < rb_lo and spot < ema5 and st_dir == -1 and spot < s200_l and spot < sma30 and vw_s)
            if (not bull and not bear) or (sym in latest_rows):
                continue
            step, atm = get_strike_step(spot), round(spot / get_strike_step(spot)) * get_strike_step(spot)
            iv_est, f50 = max(23.0, min(42.0, rb_pct * 32.0)), round(rb_lo + rng1 * 0.50, 2)
            rest_df = day_df.iloc[idx + 1:]
            age_min = int((last_bar.name - curr_bar.name).total_seconds() // 60)
            if rest_df.empty:
                max_fav_pct = 0.0
            else:
                fav_px = float(rest_df["High"].max()) if bull else float(rest_df["Low"].min())
                max_fav_pct = round((((fav_px - spot) / spot) * 100.0) if bull else (((spot - fav_px) / spot) * 100.0), 2)

            orb_30 = day_df.between_time("09:15", "09:44")
            orb_hi = float(orb_30["High"].max()) if not orb_30.empty else rb_hi
            orb_lo = float(orb_30["Low"].min()) if not orb_30.empty else rb_lo
            last6 = day_df.iloc[max(0, len(day_df) - 6):]
            b6 = int((last6["Close"] > last6["Open"]).sum())
            s6 = int((last6["Close"] < last6["Open"]).sum())
            is_6b_conf = len(day_df) >= 7 and ((bull and last_spot > orb_hi and b6 >= 4) or (bear and last_spot < orb_lo and s6 >= 4))
            conf_pill = "<span class='mk-pill p-green'>✅ 6B+ORB</span>" if is_6b_conf else "<span class='mk-pill p-amber'>⚡ EARLY</span>"


            today_d = dt.datetime.now(IST).date()
            exp_dt = dt.date(2026, 12, 29) if today_d < dt.date(2026, 12, 29) else dt.date(2027, 1, 25)
            dte_real = float(max(1.2, (exp_dt - today_d).days))


            n_df = st.session_state.get("nifty_5m_df")
            rs_tag = ""
            if n_df is not None and not n_df.empty and len(day_df) >= 5:
                common_ts = day_df.index.intersection(n_df.index)[-6:]
                if len(common_ts) >= 4:
                    s_sub, n_sub = day_df.loc[common_ts], n_df.loc[common_ts]
                    s_ret = (s_sub["Close"] - s_sub["Open"]) / s_sub["Open"]
                    n_ret = (n_sub["Close"] - n_sub["Open"]) / n_sub["Open"]
                    if int((s_ret > n_ret).sum()) >= 4 and final_chg > 0.5:
                        rs_tag = " 🔥RS+"
                    elif int((s_ret < n_ret).sum()) >= 4 and final_chg < -0.5:
                        rs_tag = " ❄️RS-"


            if not is_7b_sell and rb_pct >= 0.45 and abs(day_chg) >= 1.05 and iv_est <= 34.0:
                opt_t = "CE" if bull else "PE"
                prem = est_option_prem(spot, atm, opt_t, iv_est, dte_days=dte_real)
                t1_s = round(rb_hi + rng1, 2) if bull else round(rb_lo - rng1, 2)
                t2_s = round(rb_hi + 2 * rng1, 2) if bull else round(rb_lo - 2 * rng1, 2)
                d1 = max(1.0, round(abs(t1_s - spot) * 0.5, 1))
                d2 = max(d1 + 1.5, round(abs(t2_s - spot) * 0.55, 1))
                sl_d = max(1.0, round(abs(spot - f50) * 0.5, 1))
                latest_rows[sym] = {"TS": curr_bar.name, "Time": curr_bar.name.strftime(t_fmt), "AgeMin": age_min, "Sess": sess, "Symbol": sym + gl_tag, "RawSym": sym, "Trend": stk_trend + rs_tag, "Mode": "OPT BUY " + conf_pill, "Side": f"BUY {int(atm) if atm.is_integer() else atm} {opt_t}", "Strike": atm, "OptType": opt_t, "Entry": prem, "OptT1": round(prem + d1, 1), "OptT2": round(prem + d2, 1), "OptSL": round(max(1.0, prem - sl_d), 1), "Spot": round(last_spot, 2), "Chg%": round(final_chg, 2), "SpotT1": t1_s, "SpotT2": t2_s, "SpotSL": f50, "RB": f"{rb_lo}-{rb_hi}","RB": f"{rb_lo}-{rb_hi}", "Max%": max_fav_pct, "Outcome": eval_replay_outcome(rest_df, f50, t1_s, t2_s, bull)} 
            elif not is_scalp:
                opt_t = "PE" if bull else "CE"
                strike = math.floor((rb_lo - rng1) / step) * step if bull else math.ceil((rb_hi + rng1) / step) * step
                prem = max(1.0, est_option_prem(spot, strike, opt_t, iv_est, dte_days=dte_real))
                t1_s = round(rb_hi + rng1, 2) if bull else round(rb_lo - rng1, 2)
                t2_s = round(rb_hi + 2 * rng1, 2) if bull else round(rb_lo - 2 * rng1, 2)
                d1 = max(1.0, round(abs(t1_s - spot) * 0.28, 1))
                d2 = max(d1 + 1.0, round(abs(t2_s - spot) * 0.28, 1))
                sl_d = max(1.5, round(abs(spot - (rb_lo if bull else rb_hi)) * 0.3, 1))
                latest_rows[sym] = {"TS": curr_bar.name, "Time": curr_bar.name.strftime(t_fmt), "AgeMin": age_min, "Sess": sess, "Symbol": sym + gl_tag, "RawSym": sym, "Trend": stk_trend + rs_tag,, "Mode": ("7B SELL " if is_7b_sell else "SAFE SELL ") + conf_pill, "Side": f"SELL {int(strike) if strike.is_integer() else strike} {opt_t}", "Strike": strike, "OptType": opt_t, "Entry": prem, "OptT1": round(max(0.2, min(prem * 0.55, prem - d1)), 1), "OptT2": round(max(0.05, min(prem * 0.25, prem * 0.55 - 0.3)), 1), "OptSL": round(prem + sl_d, 1), "Spot": round(last_spot, 2), "Chg%": round(final_chg, 2), "SpotT1": t1_s, "SpotT2": t2_s, "SpotSL": rb_lo if bull else rb_hi, "RB": f"{rb_lo}-{rb_hi}", "RB": f"{rb_lo}-{rb_hi}", "Max%": max_fav_pct, "Outcome": eval_replay_outcome(rest_df, rb_lo if bull else rb_hi, t1_s, t2_s, bull)}

    rows = sorted(latest_rows.values(), key=lambda x: x["TS"], reverse=True)
    for r in rows[:8]:
        live_p = fetch_real_option_ltp(r["RawSym"], r["Strike"], r["OptType"]) if not is_replay else None
        if live_p:
            diff = live_p - r["Entry"]
            r["Entry"] = live_p
            r["OptT1"] = round(max(0.5, r["OptT1"] + diff), 1)
            r["OptT2"] = round(max(0.5, r["OptT2"] + diff), 1)
            r["OptSL"] = round(max(0.5, r["OptSL"] + diff), 1)
    return rows, pd.DataFrame(movers)





@st.cache_data(ttl=25, show_spinner=False)
def scan_indices_slim(replay_date: dt.date | None = None, use_vwap: bool = True) -> list[dict]:
    now_ist = dt.datetime.now(IST)
    is_replay = replay_date is not None and replay_date != now_ist.date()
    t_fmt = "%Y-%m-%d %H:%M" if is_replay else "%H:%M"
    raw_all = yf.download([v["ticker"] for v in INDEX_UNIVERSE.values()], period="30d" if is_replay else "5d", interval="5m", group_by="ticker", threads=True, progress=False)
    out = []
    if raw_all is None or raw_all.empty:
        return out
    is_m = isinstance(raw_all.columns, pd.MultiIndex)
    for name, meta in INDEX_UNIVERSE.items():
        try:
            raw = raw_all[meta["ticker"]].dropna(subset=["Open", "High", "Low", "Close"]).copy() if is_m else raw_all.dropna().copy()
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
        if len(day_df) < 4 or day_30m.empty:
            continue
        eval_df = day_df if is_replay else day_df.iloc[:-1]
        day_open, last_b = float(day_df["Open"].iloc[0]), eval_df.iloc[-1]
        last_spot, last_ema5, last_st = float(last_b["Close"]), float(last_b["EMA5"]), int(last_b["ST_DIR"])
        last_s200_h, last_s200_l, last_vwap = float(last_b["SMA200_H"]), float(last_b["SMA200_L"]), float(last_b["VWAP"])
        last_sma30 = float(day_30m["SMA5_30"].iloc[-1])
        idx_chg = ((last_spot - day_open) / day_open) * 100.0
        idx_trend = classify_stock_trend(last_spot, last_sma30, last_st, last_s200_h, last_s200_l, last_vwap, idx_chg)
        if name == "NIFTY":
                st.session_state["nifty_5m_df"] = eval_df[["Open", "Close"]].copy()
        triggered = None
        for idx in range(3, len(eval_df)):
            cb = eval_df.iloc[idx]
            bt = cb.name.time()
            if bt < dt.time(9, 25) or bt > dt.time(15, 5):
                continue
            use_s2 = bt >= dt.time(12, 50)
            sess = "S2" if use_s2 else "S1"
            rb_win = eval_df.iloc[:idx + 1].between_time("12:50", "13:25") if use_s2 else eval_df.iloc[:idx + 1].between_time("09:20", "09:50")
            reds = rb_win[rb_win["Close"] < rb_win["Open"]]
            if reds.empty or cb.name <= reds.iloc[0].name:
                continue
            rb = reds.iloc[0]
            rb_hi, rb_lo = round(float(rb["High"]), 2), round(float(rb["Low"]), 2)
            rng1 = round(max(rb_hi - rb_lo, 5.0), 2)
            f50, step = round(rb_lo + rng1 * 0.50, 2), meta["step"]
            spot, ema5, st_dir, vwap = float(cb["Close"]), float(cb["EMA5"]), int(cb["ST_DIR"]), float(cb["VWAP"])
            s200_h, s200_l = float(cb["SMA200_H"]), float(cb["SMA200_L"])
            sub_30 = day_30m[day_30m.index <= cb.name]
            sma30 = float(sub_30["SMA5_30"].iloc[-1]) if not sub_30.empty else spot
            bull = spot > rb_hi and spot > ema5 and st_dir == 1 and spot > s200_h and spot > sma30 and ((spot > vwap) if use_vwap else True)
            bear = spot < rb_lo and spot < ema5 and st_dir == -1 and spot < s200_l and spot < sma30 and ((spot < vwap) if use_vwap else True)
            if not is_replay:
                bull = bull and (last_spot > rb_hi and last_spot > last_ema5 and last_st == 1 and last_spot > last_s200_h and last_spot > last_sma30)
                bear = bear and (last_spot < rb_lo and last_spot < last_ema5 and last_st == -1 and last_spot < last_s200_l and last_spot < last_sma30)
            if bull or bear:
                opt_t = "CE" if bull else "PE"
                atm = int(round(spot / step) * step)
                prem = est_option_prem(spot, atm, opt_t, 15.0, 4.0)
                t1_s = round(rb_hi + rng1, 2) if bull else round(rb_lo - rng1, 2)
                t2_s = round(rb_hi + 2 * rng1, 2) if bull else round(rb_lo - 2 * rng1, 2)
                d1_i = round(abs(t1_s - spot) * 0.5, 1)
                d2_i = max(d1_i + 2.0, round(abs(t2_s - spot) * 0.55, 1))
                sl_i = round(max(5.0, prem - abs(spot - f50) * 0.5), 1)
                age_m = int((last_b.name - cb.name).total_seconds() // 60)
                r_idx_df = day_df.iloc[idx + 1:]
                f_idx_px = float(r_idx_df["High"].max()) if bull else (float(r_idx_df["Low"].min()) if not r_idx_df.empty else spot)
                idx_max_pct = round(((((f_idx_px - spot) / spot) * 100.0) if bull else (((spot - f_idx_px) / spot) * 100.0)) if not r_idx_df.empty else 0.0, 2)
                out_lbl = eval_replay_outcome(day_df.iloc[idx + 1:], f50, t1_s, t2_s, bull) if is_replay else ("FRESH" if age_m <= 25 else f"{age_m}m ago")
                triggered = {"TS": cb.name, "Time": cb.name.strftime(t_fmt), "AgeMin": age_m, "Sess": sess, "Symbol": name, "RawSym": name, "Trend": idx_trend, "Mode": "IDX BUY", "Side": f"BUY {atm} {opt_t}", "Strike": float(atm), "OptType": opt_t, "Entry": prem, "OptT1": round(prem + d1_i, 1), "OptT2": round(prem + d2_i, 1), "OptSL": sl_i, "Spot": round(last_spot, 2), "Chg%": round(idx_chg, 2), "SpotT1": t1_s, "SpotT2": t2_s, "SpotSL": f50, "RB": f"{rb_lo}-{rb_hi}", "Outcome": out_lbl, "Active": True}
                break
        if triggered:
            out.append(triggered)
        else:
            rb_w = eval_df.between_time("09:20", "09:50")
            rds = rb_w[rb_w["Close"] < rb_w["Open"]]
            rb_lo = round(float(rds.iloc[0]["Low"]), 1) if not rds.empty else round(last_spot - 20, 1)
            rb_hi = round(float(rds.iloc[0]["High"]), 1) if not rds.empty else round(last_spot + 20, 1)
            rng1 = max(rb_hi - rb_lo, 5.0)
            f50 = round(rb_lo + rng1 * 0.5, 1)
            t1_w = round(rb_hi + rng1, 1) if last_spot >= f50 else round(rb_lo - rng1, 1)
            out.append({"Symbol": name, "Spot": round(last_spot, 2), "Chg%": round(idx_chg, 2), "Side": f"WAIT ({rb_lo}-{rb_hi})", "SpotT1": t1_w, "SpotSL": f50, "Time": last_b.name.strftime(t_fmt), "Active": False})
    return out






@st.cache_data(ttl=45, show_spinner=False)
def scan_mcx_slim() -> list[dict]:
    out = []
    now_t = dt.datetime.now(IST).time()
    sess, w_s, w_e = ("S3-US", "17:30", "19:30") if now_t >= dt.time(17, 0) else (("S2-EU", "14:00", "16:30") if now_t >= dt.time(13, 30) else ("S1-ASIA", "09:30", "12:30"))
    for name, info in MCX_COMMODITIES.items():
        raw = yf.download(info["ticker"], period="5d", interval="30m", progress=False)
        if raw.empty:
            continue
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = raw.columns.get_level_values(0)
        raw.index = raw.index.tz_localize("UTC").tz_convert(IST) if raw.index.tz is None else raw.index.tz_convert(IST)
        raw = compute_indicators(raw, 14, 2.2)
        mcx_bars = raw.between_time("09:00", "23:30")
        if mcx_bars.empty:
            continue
        today_df = mcx_bars[mcx_bars.index.date == mcx_bars.index[-1].date()]
        rb_win = today_df.between_time(w_s, w_e)
        reds = rb_win[rb_win["Close"] < rb_win["Open"]]
        act_s = sess
        if reds.empty:
            s1_w = today_df.between_time("09:30", "13:29")
            reds, act_s = s1_w[s1_w["Close"] < s1_w["Open"]], "S1-ASIA"
        if reds.empty:
            reds = today_df.iloc[:1]
        rb = reds.iloc[0]
        rb_hi, rb_lo = round(float(rb["High"]), 2), round(float(rb["Low"]), 2)
        rng1 = round(max(rb_hi - rb_lo, 0.05), 2)
        trig_t, bull, bear = "", False, False
        for ts_b, r_b in today_df[today_df.index > rb.name].iterrows():
            c_b, e_b, d_b = float(r_b["Close"]), float(r_b["EMA5"]), int(r_b["ST_DIR"])
            if c_b > rb_hi and c_b > e_b and d_b == 1:
                bull, trig_t = True, ts_b.strftime("%H:%M")
                break
            elif c_b < rb_lo and c_b < e_b and d_b == -1:
                bear, trig_t = True, ts_b.strftime("%H:%M")
                break
        curr = today_df.iloc[-1]
        spot = float(curr["Close"])
        side = f"{act_s} PE @{trig_t}" if bear else (f"{act_s} CE @{trig_t}" if bull else f"{act_s} WAIT")
        out.append({"Symbol": name, "Spot": round(spot, 2), "Side": side, "T1": round(rb_hi + rng1, 2) if bull else round(rb_lo - rng1, 2), "SL": round(rb_lo + rng1 * 0.5, 2), "Active": bull or bear})
    return out

def play_radar_voice(alerts: list[str]):
    if not alerts or st.session_state.get("mute_voice", False):
        return
    spoken_line = ". Next: ".join([a.replace("'", "").replace('"', "") for a in alerts[:6]])
    components.html(f"""<script>(function(){{try{{const s=window.parent.speechSynthesis||window.speechSynthesis;if(s){{s.cancel();}}const c=new(window.AudioContext||window.webkitAudioContext)(),o=c.createOscillator(),g=c.createGain();o.type='triangle';o.frequency.value=880;g.gain.value=0.16;o.connect(g);g.connect(c.destination);o.start();o.stop(c.currentTime+0.18);setTimeout(function(){{if(s){{const u=new SpeechSynthesisUtterance("Mahakaal Alert. {spoken_line}");u.rate=0.96;s.speak(u);}}}},260);}}catch(e){{}}}})();</script>""", height=0)

h1, h2, h3, h4, h5, h6 = st.columns([2.9, 0.75, 0.85, 0.9, 0.9, 0.9])
with h1:
    st.markdown(f"<div class='mk-header'><div><div class='mk-title'>⚡ MAHAKAAL · SHAKTI PRO v5 (92+14)</div><div class='mk-sub-tag'>1-Bar 3/3 Breakout · SAHI 5-Tier Trend · Toggleable VWAP</div></div><div style='font-size:10px;color:#34d399;font-weight:700;'>● {dt.datetime.now(IST).strftime('%H:%M:%S')} IST</div></div>", unsafe_allow_html=True)
with h2:
    if st.button("🔄 Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
with h3:
    auto_ref = st.toggle("⏱️ 45s", value=True)
with h4:
    use_vwap = st.toggle("📊 VWAP", value=True)
with h5:
    low_margin_only = st.toggle("💰 Low Mgn", value=False)
with h6:
    mute_voice = st.toggle("🔇 Mute", value=False, key="mute_voice")
    if mute_voice:
        components.html("<script>try{window.speechSynthesis.cancel();window.parent.speechSynthesis.cancel();}catch(e){}</script>", height=0)

c1, c2, c3, c4, c5, c6, c7 = st.columns([0.85, 0.95, 1.35, 0.75, 1.05, 0.80, 2.25])

with c1:
    replay_on = st.toggle("⏪ Replay", value=False)
with c2:
    replay_dt = st.date_input("Date", value=dt.date.today() - dt.timedelta(days=1), disabled=not replay_on)
with c3:
    custom_syms = st.multiselect("Extra Symbols", options=sorted(list(EST_LOT_SIZE.keys())), placeholder="+ Add stock...")
with c4:
    lot_sz = st.number_input("Lot Size", min_value=1, value=st.session_state.get("calc_lot", 325), step=25)
with c5:
    calc_side = st.selectbox("Side", ["Option Buy", "Option Sell"], index=0 if st.session_state.get("calc_mode", "Option Buy") == "Option Buy" else 1)
with c6:
    actual_entry = st.number_input("Entry (₹)", min_value=0.5, value=float(st.session_state.get("calc_entry", 10.0)), step=0.25)
with c7:
    pts_be, pts_tgt, pts_sl = round(1000.0 / lot_sz, 2), round(2500.0 / lot_sz, 2), round(1500.0 / lot_sz, 2)
    t1_v, t2_v, sl_v = st.session_state.get("calc_t1"), st.session_state.get("calc_t2"), st.session_state.get("calc_sl")
    if t1_v and sl_v:
        orig_e = float(st.session_state.get("calc_orig_entry", actual_entry))
        if calc_side == "Option Buy":
            t1_px = round(actual_entry + max(0.5, t1_v - orig_e), 2)
            t2_px = round(actual_entry + max(1.0, t2_v - orig_e), 2)
            sl_px = round(max(0.05, actual_entry - min(pts_sl, max(0.5, orig_e - sl_v))), 2)
        else:
            t1_px = round(max(0.05, actual_entry * 0.50), 2)
            t2_px = round(max(0.05, actual_entry * 0.20), 2)
            sl_px = round(actual_entry + min(pts_sl, max(0.5, sl_v - orig_e)), 2)
        be_px, tag_c = round((actual_entry + t1_px) / 2.0, 2), st.session_state.get("calc_label", "Loaded")

    elif calc_side == "Option Buy":
        be_px, t1_px, t2_px, sl_px, tag_c = round(actual_entry + pts_be, 2), round(actual_entry + pts_tgt, 2), round(actual_entry + pts_tgt * 1.5, 2), round(max(0.05, actual_entry - pts_sl), 2), "₹-Rule"
    else:
        be_px, t1_px, t2_px, sl_px, tag_c = round(max(0.05, actual_entry - pts_be), 2), round(max(0.05, actual_entry - pts_tgt), 2), round(max(0.05, actual_entry - pts_tgt * 1.5), 2), round(actual_entry + pts_sl, 2), "₹-Rule"
    risk_rs = round(abs(actual_entry - sl_px) * lot_sz, 0)
    st.markdown(f"<div class='mk-strip' style='margin-top:13px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:4px;'><span class='mk-meta'>[{tag_c}] <b>₹{actual_entry:.1f}</b></span><span class='mk-meta'>BE:<b style='color:#7dd3fc;'>₹{be_px:.1f}</b></span><span class='mk-meta'>T1:<b style='color:#34d399;'>₹{t1_px:.1f}</b></span><span class='mk-meta'>T2:<b style='color:#a7f3d0;'>₹{t2_px:.1f}</b></span><span class='mk-meta'>SL(-₹{int(risk_rs)}):<b style='color:#f87171;'>₹{sl_px:.1f}</b></span></div>", unsafe_allow_html=True)


@st.fragment(run_every=45 if (auto_ref and not replay_on) else None)
def render_terminal_radar():
    now_ist = dt.datetime.now(IST)
    gl_14, top_g, top_l = fetch_top_gainers_losers_10()
    all_syms = tuple(dict.fromkeys(custom_syms + NSE_UNIVERSE + gl_14))
    active_dt = replay_dt if replay_on else None
    batch_map = fetch_nse_batch(all_syms, period="30d" if replay_on else "5d")
    if "announced_signals" not in st.session_state:
        st.session_state["announced_signals"] = set()
    idx_list = scan_indices_slim(replay_date=active_dt, use_vwap=use_vwap)
    mcx_list = scan_mcx_slim()
    nse_rows, movers_df = scan_nse_terminal(batch_map, replay_date=active_dt, low_margin_only=low_margin_only, use_vwap=use_vwap, top_g=top_g, top_l=top_l)
    adv_pct = round((movers_df["Chg%"] > 0).mean() * 100) if not movers_df.empty else 50
    n_chg = next((x["Chg%"] for x in idx_list if x["Symbol"] == "NIFTY"), 0.0)
    b_chg = next((x["Chg%"] for x in idx_list if x["Symbol"] == "BANKNIFTY"), 0.0)
    if n_chg > 0.30 and b_chg > 0.30 and adv_pct >= 62:
        mkt_lbl, mkt_cls = "⬆️ MARKET TREND: STRONG UPTREND (Favor CE)", "sec-green"
    elif n_chg < -0.30 and b_chg < -0.30 and adv_pct <= 38:
        mkt_lbl, mkt_cls = "⬇️ MARKET TREND: STRONG DOWNTREND (Favor PE)", "sec-red"
    elif n_chg > 0 and adv_pct >= 52:
        mkt_lbl, mkt_cls = "↗️ MARKET TREND: UPTREND", "sec-green"
    elif n_chg < 0 and adv_pct <= 48:
        mkt_lbl, mkt_cls = "↘️ MARKET TREND: DOWNTREND", "sec-red"
    else:
        mkt_lbl, mkt_cls = "➡️ MARKET TREND: SIDEWAYS (Prefer Safe Sell)", "sec-amber"
    st.markdown(f"<div class='mk-sec-bar {mkt_cls}'>{mkt_lbl} · NIFTY {n_chg:+.2f}% · BANKNIFTY {b_chg:+.2f}% · BREADTH {adv_pct}% ADV</div>", unsafe_allow_html=True)

    active_idx = [x for x in idx_list if x.get("Active")]
    all_table_rows = sorted(active_idx + nse_rows, key=lambda x: x["TS"], reverse=True)
    strip_items = idx_list + mcx_list
    if strip_items:
        s_cols = st.columns(len(strip_items))
        for col, it in zip(s_cols, strip_items):
            act = it.get("Active", False)
            cls = "mk-strip-bull" if ("CE" in it["Side"] and act) else ("mk-strip-bear" if ("PE" in it["Side"] and act) else "")
            p_cls = "p-green" if ("CE" in it["Side"] and act) else ("p-red" if ("PE" in it["Side"] and act) else "p-blue")
            sub = f"T1: {it['SpotT1']} · SL: {it['SpotSL']}" if "SpotT1" in it else f"T1: {it.get('T1', '')} · SL: {it.get('SL', '')}"
            col.markdown(f"<div class='mk-strip {cls}'><div style='display:flex;justify-content:space-between;'><b style='font-size:12px;color:#f8fafc;'>{it['Symbol']}</b><span class='mk-pill {p_cls}'>{it['Side']}</span></div><div style='font-size:14px;font-weight:800;color:#fff;'>{it['Spot']:,.2f}</div><div class='mk-meta'>{sub}</div></div>", unsafe_allow_html=True)

    nse_spoken = []
    for r in all_table_rows:
        sig_id = f"{now_ist.date()}_{r['RawSym']}_{r['Time']}_{r['Side']}"
        if sig_id not in st.session_state["announced_signals"]:
            st.session_state["announced_signals"].add(sig_id)
            if not replay_on:
                nse_spoken.append(f"{r['RawSym']} {r['Side']} at {r['Entry']}")
    if nse_spoken and not replay_on and dt.time(9, 15) <= now_ist.time() <= dt.time(15, 30):
        play_radar_voice(nse_spoken)

    vw_lbl = "VWAP ON" if use_vwap else "VWAP OFF"
    dt_badge = f" · REPLAY: {replay_dt}" if replay_on else f" · LIVE {now_ist.strftime('%H:%M:%S')} IST"
    st.markdown(f"<div class='mk-sec-bar sec-green'>📊 RADAR TABLE ({vw_lbl} · {len(all_table_rows)}/{len(all_syms)} SCANNED{dt_badge})</div>", unsafe_allow_html=True)
    mkt_up = "STRONG UPTREND" in mkt_lbl
    mkt_dn = "STRONG DOWNTREND" in mkt_lbl
    for r in all_table_rows:
        is_bull_trade = ("BUY" in r["Side"] and "CE" in r["Side"]) or ("SELL" in r["Side"] and "PE" in r["Side"])
        c1_orb = "✅ 6B+ORB" in str(r.get("Mode", ""))
        c2_trd = ("UP" in r.get("Trend", "")) if is_bull_trade else ("DOWN" in r.get("Trend", ""))
        c3_mkt = (not mkt_dn) if is_bull_trade else (not mkt_up)
        out_s = str(r.get("Outcome", ""))
        if c1_orb and c2_trd and c3_mkt and ("T1 HIT" in out_s or "T2 HIT" in out_s):
            r["Gate"] = "<span class='mk-pill p-blue'>🎯 DONE</span>"
        elif c1_orb and c2_trd and c3_mkt and ("OPEN" in out_s or "FRESH" in out_s or "m ago" in out_s):
            r["Gate"] = "<span class='mk-pill p-green'>✅ GO</span>"
        else:
            r["Gate"] = "<span class='mk-pill p-red'>⛔ SKIP</span>"


    
    
    
    if all_table_rows:
        pick_opts = ["— Select Signal to Auto-Fill Calculator —"] + [f"{r['Time']} · {r['RawSym']} · {r['Side']} @ ₹{r['Entry']}" for r in all_table_rows]
        ld1, ld2, _ = st.columns([2.2, 0.9, 2.9])

        with ld1:
            picked = st.selectbox("One-Click Load Into Calculator", options=pick_opts, label_visibility="collapsed")
        with ld2:
            if st.button("⚡ Load T1/T2/SL", use_container_width=True) and picked != pick_opts[0]:
                sel_r = all_table_rows[pick_opts.index(picked) - 1]
                st.session_state["calc_lot"] = EST_LOT_SIZE.get(sel_r["RawSym"], 325)
                st.session_state["calc_mode"] = "Option Sell" if "SELL" in sel_r["Side"] else "Option Buy"
                st.session_state["calc_entry"], st.session_state["calc_t1"], st.session_state["calc_t2"], st.session_state["calc_sl"] = float(sel_r["Entry"]), float(sel_r["OptT1"]), float(sel_r["OptT2"]), float(sel_r["OptSL"])
                st.session_state["calc_orig_entry"] = float(sel_r["Entry"])
                st.session_state["calc_label"] = f"{sel_r['RawSym']} {sel_r['Time']}"
                st.rerun()
        disp_cols = ["Time", "Outcome", "Max%", "Sess", "Symbol", "Gate", "Trend", "Mode", "Side", "Entry", "OptT1", "OptT2", "OptSL", "Spot", "Chg%", "SpotT1", "SpotT2", "SpotSL", "RB"]
        for r in all_table_rows:
            r.setdefault("Max%", 0.0)
        df_disp = pd.DataFrame(all_table_rows)[disp_cols].copy()
        df_disp["Entry"] = df_disp["Entry"].map(lambda v: f"~EST ₹{v:.1f}")
        for col_n in ["OptT1", "OptT2", "OptSL"]:
            df_disp[col_n] = df_disp[col_n].map(lambda v: f"₹{v:.1f}")
        df_disp["Chg%"] = df_disp["Chg%"].map(lambda v: f"{v:+.2f}%")
        df_disp["Max%"] = df_disp["Max%"].map(lambda v: f"{v:+.2f}%")

        tbl_html = df_disp.to_html(classes="mk-tbl", index=False, escape=False)
        rows_html = tbl_html.split("<tr>")
        tbl_html = rows_html[0] + "".join(
            ("<tr style='background:rgba(16,185,129,0.16);'>" + r) if "✅ GO" in r else ("<tr>" + r)
            for r in rows_html[1:]
        )
        st.markdown(f"<div class='mk-tbl-wrap'>{tbl_html}</div>", unsafe_allow_html=True)


    else:
        st.caption(f"Waiting for 3/3 breakout · Scanned {len(all_syms)} stocks{dt_badge}")

render_terminal_radar()





with st.expander("📸 AUTO-OCR TRADE JOURNAL · SINGLE GOOGLE DRIVE MASTER SHEET (Click to Open)", expanded=False):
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
        paste_res = paste_image_button("📋 Paste Tradebook (Ctrl+V)", key="paste_tb") if HAS_PASTE_BTN else None
    with j2:
        up_file = st.file_uploader("Upload Tradebook Screenshot / ICICI CSV / Excel", type=["png", "jpg", "jpeg", "csv", "xlsx"])
    with j3:
        if st.button("🗑️ Clear Paste", use_container_width=True):
            st.session_state.pop("journal_img", None)
            st.rerun()

    if paste_res is not None and getattr(paste_res, "image_data", None) is not None:
        st.session_state["journal_img"] = paste_res.image_data
    if up_file is not None and up_file.name.lower().endswith((".png", ".jpg", ".jpeg")):
        st.session_state["journal_img"] = Image.open(up_file)
        up_file = None

    saved_img = st.session_state.get("journal_img")
    if saved_img is not None:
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

