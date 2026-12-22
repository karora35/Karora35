import math
import requests
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, time as dtime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
st.set_page_config(page_title="MAHAKAAL | NSE & MCX 1-Lot Seller Radar", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    .block-container { padding-top: 0.55rem !important; padding-bottom: 0.4rem !important; padding-left: 1.2rem !important; padding-right: 1.2rem !important; }
    header[data-testid="stHeader"] { display: none; }
    .stApp { background: radial-gradient(circle at top right, #131B2E 0%, #090C12 65%); color: #E6EDF3; }
    .sec-hdr-sell { font-size: 13.5px; font-weight: 800; color: #FFB74D; margin: 4px 0 6px 0; letter-spacing: 0.4px; }
    .sec-hdr-buy  { font-size: 13.5px; font-weight: 800; color: #00E676; margin: 8px 0 6px 0; letter-spacing: 0.4px; }
    .sec-hdr-mcx  { font-size: 13.5px; font-weight: 800; color: #38BDF8; margin: 8px 0 6px 0; letter-spacing: 0.4px; }
    .calc-bar { background: linear-gradient(90deg, #161E31 0%, #111827 100%); border: 1px solid #2D3748; border-left: 4px solid #38BDF8; border-radius: 8px; padding: 6px 12px; margin: 4px 0 8px 0; display: flex; justify-content: space-between; align-items: center; font-size: 12px; }
    .mk-card { background: linear-gradient(145deg, #141926 0%, #0F131D 100%); border: 1px solid #232A3B; border-radius: 10px; padding: 9px 11px; box-shadow: 0 4px 12px rgba(0,0,0,0.35); }
    .mk-sym { font-size: 13.5px; font-weight: 800; color: #FFFFFF; }
    .mk-ltp { font-size: 15.5px; font-weight: 700; color: #F8FAFC; margin: 1px 0; }
    .mk-meta { font-size: 10.5px; color: #94A3B8; line-height: 1.35; }
    .mk-strike { font-size: 10.5px; font-weight: 800; color: #F8FAFC; background: #1E293B; border: 1px solid #334155; padding: 3px 6px; border-radius: 5px; margin-top: 4px; display: block; }
    .mk-optpx { font-size: 10px; font-weight: 700; color: #38BDF8; margin-top: 3px; }
    .pill-bull { background: rgba(0,230,118,0.14); color: #00E676; padding: 1px 6px; border-radius: 5px; font-weight: 700; font-size: 10px; }
    .pill-bear { background: rgba(255,82,82,0.14); color: #FF5252; padding: 1px 6px; border-radius: 5px; font-weight: 700; font-size: 10px; }
    .pill-trap { background: rgba(255,183,77,0.16); color: #FFB74D; padding: 1px 6px; border-radius: 5px; font-weight: 700; font-size: 10px; }
    .pill-blue { background: rgba(41,182,246,0.15); color: #29B6F6; padding: 1px 6px; border-radius: 5px; font-weight: 700; font-size: 10px; }
    .pill-sl-warn { background: rgba(255,152,0,0.25); color: #FFA726; padding: 1px 6px; border-radius: 5px; font-weight: 800; font-size: 10px; border: 1px solid #FFA726; }
    .pill-sl-hit  { background: rgba(255,23,68,0.28); color: #FF1744; padding: 1px 6px; border-radius: 5px; font-weight: 800; font-size: 10px; border: 1px solid #FF1744; }
    .track-bar { width: 100%; height: 4px; background: #1E2536; border-radius: 3px; position: relative; margin: 6px 0 4px 0; }
</style>
""", unsafe_allow_html=True)

LOW_MARGIN_FNO = {"AXISBANK", "SBIN", "ICICIBANK", "HINDALCO", "VEDL", "TATAMOTORS", "DLF", "TECHM", "WIPRO", "BPCL", "BEL", "IRCTC", "RVNL", "ITC", "NTPC", "POWERGRID", "COALINDIA", "NATIONALUM", "BANKBARODA", "CANBK", "PNB", "SAIL", "IDFCFIRSTB"}
FNO_UNIVERSE = sorted(list(LOW_MARGIN_FNO | {"RELIANCE", "TCS", "INFY", "HDFCBANK", "KOTAKBANK", "BAJFINANCE", "BAJAJFINSV", "LT", "SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN", "M&M", "MARUTI", "BAJAJ-AUTO", "EICHERMOT", "HEROMOTOCO", "TVSMOTOR", "ASIANPAINT", "TITAN", "ULTRACEMCO", "GRASIM", "AMBUJACEM", "HCLTECH", "LTIM", "PERSISTENT", "COFORGE", "ADANIENT", "ADANIPORTS", "JSWSTEEL", "BHARTIARTL", "GODREJPROP", "OBEROIRLTY", "LODHA", "AUBANK", "INDUSINDBK", "BSE", "CDSL", "MCX", "ANGELONE", "DIXON", "TRENT", "HAL", "MAZDOCK", "INDIGO", "POLICYBZR", "PAYTM", "CHOLAFIN", "SHRIRAMFIN", "MUTHOOTFIN", "PFC", "RECLTD", "POLYCAB", "HAVELLS", "VOLTAS", "BLUESTARCO", "SIEMENS", "ABB", "CUMMINSIND", "BHARATFORG"}))
FULL_FNO_EXTRA = ["AARTIIND", "ABCAPITAL", "ABFRL", "ACC", "ALKEM", "ALOKINDS", "AMARAJABAT", "APOLLOHOSP", "APOLLOTYRE", "ASHOKLEY", "ASTRAL", "ATUL", "AUROPHARMA", "BALKRISIND", "BALRAMCHIN", "BANDHANBNK", "BANKINDIA", "BATAINDIA", "BERGEPAINT", "BHARATFORG", "BHEL", "BIOCON", "BOSCHLTD", "BRITANNIA", "CAMS", "CANFINHOME", "CHAMBLFERT", "CHOLAFIN", "COLPAL", "CONCOR", "COROMANDEL", "CROMPTON", "CUB", "DABUR", "DALBHARAT", "DEEPAKNTR", "DELHIVERY", "DIVISLAB", "DIXON", "DLF", "DRREDDY", "ESCORTS", "EXIDEIND", "FEDERALBNK", "GAIL", "GLENMARK", "GMRINFRA", "GNFC", "GODREJCP", "GRANULES", "GUJGASLTD", "HAL", "HDFCAMC", "HDFCLIFE", "HINDCOPPER", "HINDPETRO", "HINDUNILVR", "HONAUT", "HUDCO", "ICICIGI", "ICICIPRULI", "IDEA", "IDFCFIRSTB", "IEX", "IGL", "IIFL", "INDHOTEL", "INDIACEM", "INDIAMART", "INDIANB", "INDUSTOWER", "INTELLECT", "IOC", "IPCALAB", "IRCTC", "IRFC", "JINDALSTEL", "JKCEMENT", "JUBLFOOD", "KALYANKJIL", "KEI", "KFINTECH", "KPITTECH", "L&TFH", "LALPATHLAB", "LAURUSLABS", "LICHSGFIN", "LICI", "LTTS", "M&MFIN", "MANAPPURAM", "MARICO", "MAXHEALTH", "METROPOLIS", "MFSL", "MGL", "MOTHERSON", "MPHASIS", "MRF", "NAUKRI", "NAVINFLUOR", "NBCC", "NESTLEIND", "NHPC", "NMDC", "NYKAA", "OBEROIRLTY", "OFSS", "ONGC", "PAGEIND", "PATANJALI", "PEL", "PETRONET", "PIDILITIND", "PIIND", "PNB", "POLYCAB", "POONAWALLA", "PVRINOX", "RAMCOCEM", "RBLBANK", "SAIL", "SBICARD", "SBILIFE", "SHREECEM", "SJVN", "SONACOMS", "SRF", "STARHEALTH", "SUPREMEIND", "SYNGENE", "TATACHEM", "TATACOMM", "TATACONSUM", "TATAELXSI", "TATAPOWER", "TATASTEEL", "TITAGARH", "TORNTPHARM", "TORNTPOWER", "TRENT", "UBL", "UNIONBANK", "UNITDSPR", "UPL", "VBL", "YESBANK", "ZEEL", "ZOMATO", "ZYDUSLIFE"]
MCX_COMMODITIES = [{"name": "GOLD MINI", "yf": "GC=F", "tv": "MCX%3AGOLDM1%21", "unit": "$"}, {"name": "CRUDE OIL", "yf": "CL=F", "tv": "MCX%3ACRUDEOIL1%21", "unit": "$"}, {"name": "NATURAL GAS", "yf": "NG=F", "tv": "MCX%3ANATURALGAS1%21", "unit": "$"}]
PIN_OPTIONS = sorted(list({"GOLD MINI", "CRUDE OIL", "NATURAL GAS"} | set(FNO_UNIVERSE) | set(FULL_FNO_EXTRA)))





def get_nse_strike_step(spot: float) -> float:
    if spot < 200: return 1.0
    elif spot < 400: return 2.5
    elif spot < 750: return 5.0
    elif spot < 1500: return 10.0
    elif spot < 3000: return 20.0
    elif spot < 6000: return 50.0
    return 100.0

def bs_option_price(spot: float, strike: float, opt_type: str, iv: float, days_to_exp: float = 10.0) -> float:
    t, sigma, r = max(0.5, days_to_exp) / 365.0, max(0.16, min(0.55, iv)), 0.065
    d1 = (math.log(spot / strike) + (r + 0.5 * sigma * sigma) * t) / (sigma * math.sqrt(t))
    d2 = d1 - sigma * math.sqrt(t)
    nd1, nd2 = 0.5 * (1.0 + math.erf(d1 / math.sqrt(2.0))), 0.5 * (1.0 + math.erf(d2 / math.sqrt(2.0)))
    px = (spot * nd1 - strike * math.exp(-r * t) * nd2) if opt_type == "CE" else (strike * math.exp(-r * t) * (1.0 - nd2) - spot * (1.0 - nd1))
    return max(0.50, round(px, 2))

def build_option_plan(spot: float, rb_high: float, rb_low: float, rb_rng: float, trade_action: str, ann_iv: float):
    step, now = get_nse_strike_step(spot), datetime.now(IST)
    days_left = max(2.0, float(29 - now.day) if now.day < 28 else 25.0)
    if trade_action == "SELL_CE":
        strike = math.ceil(max(rb_high + (rb_rng * 2.0), spot * 1.015) / step) * step
        e, t, s = bs_option_price(spot, strike, "CE", ann_iv, days_left), bs_option_price(rb_low - rb_rng, strike, "CE", ann_iv, max(1.0, days_left - 0.5)), bs_option_price(rb_high, strike, "CE", ann_iv, days_left)
        return f"SELL {int(strike) if strike.is_integer() else strike} CE @ ~₹{e:.1f}", f"Opt Tgt: ₹{t:.1f} | Opt SL: ₹{s:.1f} (Spot SL > {rb_high:.2f})"
    elif trade_action == "SELL_PE":
        strike = math.floor(min(rb_low - (rb_rng * 2.0), spot * 0.985) / step) * step
        e, t, s = bs_option_price(spot, strike, "PE", ann_iv, days_left), bs_option_price(rb_high + rb_rng, strike, "PE", ann_iv, max(1.0, days_left - 0.5)), bs_option_price(rb_low, strike, "PE", ann_iv, days_left)
        return f"SELL {int(strike) if strike.is_integer() else strike} PE @ ~₹{e:.1f}", f"Opt Tgt: ₹{t:.1f} | Opt SL: ₹{s:.1f} (Spot SL < {rb_low:.2f})"
    elif trade_action == "BUY_CE":
        strike = math.floor(spot / step) * step
        e, t, s = bs_option_price(spot, strike, "CE", ann_iv, days_left), bs_option_price(rb_high + (rb_rng * 2.0), strike, "CE", ann_iv, days_left), bs_option_price(rb_low, strike, "CE", ann_iv, days_left)
        return f"BUY {int(strike) if strike.is_integer() else strike} CE @ ~₹{e:.1f}", f"Opt Tgt: ₹{t:.1f} | Opt SL: ₹{s:.1f} (Spot SL < {rb_low:.2f})"
    elif trade_action == "BUY_PE":
        strike = math.ceil(spot / step) * step
        e, t, s = bs_option_price(spot, strike, "PE", ann_iv, days_left), bs_option_price(rb_low - (rb_rng * 2.0), strike, "PE", ann_iv, days_left), bs_option_price(rb_high, strike, "PE", ann_iv, days_left)
        return f"BUY {int(strike) if strike.is_integer() else strike} PE @ ~₹{e:.1f}", f"Opt Tgt: ₹{t:.1f} | Opt SL: ₹{s:.1f} (Spot SL > {rb_high:.2f})"
    ce_k, pe_k = math.ceil(max(rb_high + rb_rng * 2.0, spot * 1.018) / step) * step, math.floor(min(rb_low - rb_rng * 2.0, spot * 0.982) / step) * step
    ce_px, pe_px = bs_option_price(spot, ce_k, "CE", ann_iv, days_left), bs_option_price(spot, pe_k, "PE", ann_iv, days_left)
    return f"SELL {int(ce_k)} CE (~₹{ce_px:.1f}) / {int(pe_k)} PE (~₹{pe_px:.1f})", f"Total Credit: ~₹{ce_px + pe_px:.1f} | Exit if RB breaks"

def play_voice_alert(spoken_text: str, is_sl_alarm: bool = False):
    safe_msg = spoken_text.replace('"', '').replace("'", "")
    pitch_val = 1.15 if is_sl_alarm else 1.0
    tones = "playTone(920,0,0.12);playTone(680,0.14,0.12);playTone(480,0.28,0.18);" if is_sl_alarm else "playTone(660,0,0.14);playTone(880,0.15,0.18);"
    components.html("<scr" + "ipt>try{const ctx=new(window.AudioContext||window.webkitAudioContext)();const playTone=(f,s,d)=>{const o=ctx.createOscillator(),g=ctx.createGain();o.type='sine';o.frequency.setValueAtTime(f,ctx.currentTime+s);g.gain.setValueAtTime(0.18,ctx.currentTime+s);g.gain.exponentialRampToValueAtTime(0.001,ctx.currentTime+s+d);o.connect(g);g.connect(ctx.destination);o.start(ctx.currentTime+s);o.stop(ctx.currentTime+s+d);};" + tones + "if('speechSynthesis' in window){window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance('" + safe_msg + "');u.rate=1.05;u.pitch=" + str(pitch_val) + ";setTimeout(()=>window.speechSynthesis.speak(u),350);}}catch(e){}</scr" + "ipt>", height=0, width=0)

def enable_auto_refresh(seconds: int = 60):
    components.html("<scr" + "ipt>setTimeout(function(){window.parent.document.querySelectorAll('button').forEach(b=>{if(b.innerText.includes('🔄')){b.click();}});}," + str(seconds * 1000) + ");</scr" + "ipt>", height=0, width=0)

def calc_supertrend(df: pd.DataFrame, period: int = 14, mult: float = 2.2):
    hl2 = (df['high'] + df['low']) / 2.0
    tr = np.maximum(df['high'] - df['low'], np.maximum(abs(df['high'] - df['close'].shift(1)), abs(df['low'] - df['close'].shift(1))))
    atr = tr.ewm(alpha=1.0 / period, adjust=False).mean()
    upper, lower, close = (hl2 + mult * atr).to_numpy().copy(), (hl2 - mult * atr).to_numpy().copy(), df['close'].to_numpy()
    st_val, direction = np.zeros(len(df)), np.ones(len(df), dtype=int)
    for i in range(1, len(df)):
        if close[i] > upper[i - 1]: direction[i] = 1
        elif close[i] < lower[i - 1]: direction[i] = -1
        else:
            direction[i] = direction[i - 1]
            if direction[i] == 1 and lower[i] < lower[i - 1]: lower[i] = lower[i - 1]
            if direction[i] == -1 and upper[i] > upper[i - 1]: upper[i] = upper[i - 1]
        st_val[i] = lower[i] if direction[i] == 1 else upper[i]
    dir_series = pd.Series(direction, index=df.index)
    return round(float(st_val[-1]), 2), int(direction[-1]), float((atr.iloc[-1] / close[-1]) * math.sqrt(75 * 252)), dir_series

def get_session_rb(sub_df: pd.DataFrame):
    if len(sub_df) < 2: return None, None, -1
    for i in range(1, len(sub_df)):
        if float(sub_df["Close"].iloc[i]) < float(sub_df["Open"].iloc[i]):
            return round(float(sub_df["High"].iloc[i]), 2), round(float(sub_df["Low"].iloc[i]), 2), i
    return None, None, -1

def evaluate_sl_status(ltp: float, sl_price: float, side: str, buffer_pct: float = 0.20):
    if side == "UPPER_SL":
        if ltp >= sl_price: return "🚨 SL HIT — EXIT", "pill-sl-hit", True
        elif ((sl_price - ltp) / ltp * 100) <= buffer_pct: return "⚠️ NEAR SL", "pill-sl-warn", True
    elif side == "LOWER_SL":
        if ltp <= sl_price: return "🚨 SL HIT — EXIT", "pill-sl-hit", True
        elif ((ltp - sl_price) / ltp * 100) <= buffer_pct: return "⚠️ NEAR SL", "pill-sl-warn", True
    return None, None, False

@st.cache_data(ttl=60, show_spinner=False)
def get_live_fno_movers():
    try:
        base_url = "https://nseindia.com"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Accept": "application/json", "Referer": base_url + "/market-data/live-equity-market"}
        sess = requests.Session()
        sess.get(base_url, headers=headers, timeout=4)
        data = sess.get(base_url + "/api/equity-stockIndices?index=SECURITIES%20IN%20F%26O", headers=headers, timeout=5).json().get("data", [])
        stocks = [{"sym": i["symbol"], "pct": round(float(i.get("pChange", 0.0)), 2)} for i in data if i.get("symbol") and i.get("symbol") != "SECURITIES IN F&O"]
        if len(stocks) >= 10:
            stocks.sort(key=lambda x: x["pct"], reverse=True)
            return [s for s in stocks[:5] if s["pct"] > 0], [s for s in reversed(stocks[-5:]) if s["pct"] < 0]
    except Exception: pass
    try:
        all_218 = sorted(list(set(FNO_UNIVERSE) | set(FULL_FNO_EXTRA)))
        df_1d = yf.download([f"{s}.NS" for s in all_218], period="2d", interval="1d", group_by="ticker", progress=False, threads=True)
        movers = []
        for s in all_218:
            try:
                sub = df_1d[f"{s}.NS"].dropna()
                if len(sub) >= 2 and float(sub["Close"].iloc[-2]) > 0:
                    movers.append({"sym": s, "pct": round(((float(sub["Close"].iloc[-1]) - float(sub["Close"].iloc[-2])) / float(sub["Close"].iloc[-2])) * 100, 2)})
            except Exception: continue
        movers.sort(key=lambda x: x["pct"], reverse=True)
        return [m for m in movers[:5] if m["pct"] > 0], [m for m in reversed(movers[-5:]) if m["pct"] < 0]
    except Exception: return [], []





def scan_mcx_commodities(session_mode: str = "Auto (Full Day)", sl_buf: float = 0.20, active_watchlist: list = None):
    mcx_cards, active_watchlist, now_ist = [], active_watchlist or [], datetime.now(IST)
    for comm in MCX_COMMODITIES:
        try:
            df = yf.download(comm["yf"], period="5d", interval="30m", progress=False)
            if df is None or df.empty: continue
            if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
            df = df.dropna().copy()
            if len(df) < 10: continue
            df.index = df.index.tz_localize("UTC").tz_convert("Asia/Kolkata") if df.index.tz is None else df.index.tz_convert("Asia/Kolkata")
            unique_dates = sorted(list(set(df.index.date)))
            prev_close = float(df[df.index.date == unique_dates[-2]]["Close"].iloc[-1]) if len(unique_dates) >= 2 else float(df["Open"].iloc[0])
            day_df = df[(df.index.date == unique_dates[-1]) & (df.index.time >= dtime(9, 0))]
            if len(day_df) < 2: day_df = df.tail(16)
            s1_df, s2_df, s3_df = day_df[day_df.index.time < dtime(13, 30)], day_df[(day_df.index.time >= dtime(13, 30)) & (day_df.index.time < dtime(17, 0))], day_df[day_df.index.time >= dtime(17, 0)]
            s1_h, s1_l, s1_idx = get_session_rb(s1_df)
            s2_h, s2_l, s2_idx = get_session_rb(s2_df)
            s3_h, s3_l, s3_idx = get_session_rb(s3_df)
            if session_mode == "Session 1 (Morning)" and s1_h is not None: active_df, rb_high, rb_low, rb_idx, rb_tag = s1_df, s1_h, s1_l, s1_idx, "S1 Asia"
            elif session_mode == "Session 2 (Afternoon)" and s2_h is not None: active_df, rb_high, rb_low, rb_idx, rb_tag = s2_df, s2_h, s2_l, s2_idx, "S2 Europe"
            elif s3_h is not None: active_df, rb_high, rb_low, rb_idx, rb_tag = s3_df, s3_h, s3_l, s3_idx, "S3 US"
            elif s2_h is not None: active_df, rb_high, rb_low, rb_idx, rb_tag = s2_df, s2_h, s2_l, s2_idx, "S2 Europe"
            elif s1_h is not None: active_df, rb_high, rb_low, rb_idx, rb_tag = s1_df, s1_h, s1_l, s1_idx, "S1 Asia"
            else:
                rb_high, rb_low, rb_idx = get_session_rb(day_df)
                active_df, rb_tag = day_df, "MCX (30m)"
            if rb_high is None: continue
            st_lvl, st_dir, _, _ = calc_supertrend(df.rename(columns={"High": "high", "Low": "low", "Close": "close"}), 14, 2.2)
            ema5 = round(float(day_df["Close"].ewm(span=5, adjust=False).mean().iloc[-1]), 2)
            ltp, pct_chg = round(float(day_df["Close"].iloc[-1]), 2), round(((float(day_df["Close"].iloc[-1]) - prev_close) / prev_close) * 100, 2)
            rb_rng = max(0.01, round(rb_high - rb_low, 2))
            rb_mid = round(rb_low + (rb_rng * 0.5), 2)
            post_rb = active_df.iloc[rb_idx + 1:] if rb_idx + 1 < len(active_df) else active_df.iloc[-1:]
            bull_bars, bear_bars = post_rb[post_rb["High"] > rb_high], post_rb[post_rb["Low"] < rb_low]
            day_rng = max(0.01, float(day_df["High"].max() - day_df["Low"].min()))
            pos_pct = min(94, max(4, int(((ltp - float(day_df["Low"].min())) / day_rng) * 100)))
            is_pinned, sl_alert = comm["name"] in active_watchlist, False

            if not bull_bars.empty and ltp <= rb_mid and ltp < ema5 and st_dir == -1:
                after_poke = post_rb[post_rb.index >= bull_bars.index[-1]]
                conf_bars = after_poke[after_poke["Close"] <= rb_mid]
                trig_ts = conf_bars.index[0] if not conf_bars.empty else bull_bars.index[-1]
                age_m = max(0, int((now_ist - trig_ts).total_seconds() // 60))
                t_lbl = f"@{trig_ts.strftime('%H:%M')} ({age_m}m ago)"
                if age_m > 60 and not is_pinned: badge, pill_cls, act, px_plan = f"⏰ STALE TRAP {t_lbl}", "pill-blue", "SKIP LATE ENTRY — WAIT NEXT", f"Orig SL > ${rb_high:.2f}"
                else:
                    badge, pill_cls, act, px_plan = f"{'📌 ' if is_pinned else '🪤 '}{rb_tag} BULL TRAP {t_lbl}", "pill-bear", "🔻 BUY ATM PE (TRAP REVERSAL)", f"Tgt: ${rb_low - rb_rng:.2f} | SL > ${rb_high:.2f}"
                    sl_lbl, sl_cls, sl_alert = evaluate_sl_status(ltp, rb_high, "UPPER_SL", sl_buf)
            elif not bear_bars.empty and ltp >= rb_mid and ltp > ema5 and st_dir == 1:
                after_poke = post_rb[post_rb.index >= bear_bars.index[-1]]
                conf_bars = after_poke[after_poke["Close"] >= rb_mid]
                trig_ts = conf_bars.index[0] if not conf_bars.empty else bear_bars.index[-1]
                age_m = max(0, int((now_ist - trig_ts).total_seconds() // 60))
                t_lbl = f"@{trig_ts.strftime('%H:%M')} ({age_m}m ago)"
                if age_m > 60 and not is_pinned: badge, pill_cls, act, px_plan = f"⏰ STALE TRAP {t_lbl}", "pill-blue", "SKIP LATE ENTRY — WAIT NEXT", f"Orig SL < ${rb_low:.2f}"
                else:
                    badge, pill_cls, act, px_plan = f"{'📌 ' if is_pinned else '🪤 '}{rb_tag} BEAR TRAP {t_lbl}", "pill-bull", "🚀 BUY ATM CE (TRAP REVERSAL)", f"Tgt: ${rb_high + rb_rng:.2f} | SL < ${rb_low:.2f}"
                    sl_lbl, sl_cls, sl_alert = evaluate_sl_status(ltp, rb_low, "LOWER_SL", sl_buf)
            elif ltp > rb_high and ltp > ema5 and st_dir == 1 and not bull_bars.empty:
                trig_ts = bull_bars.index[0]
                age_m = max(0, int((now_ist - trig_ts).total_seconds() // 60))
                t_lbl = f"@{trig_ts.strftime('%H:%M')} ({age_m}m ago)"
                if age_m > 60 and not is_pinned: badge, pill_cls, act, px_plan = f"⏰ STALE BO {t_lbl}", "pill-blue", "SKIP LATE ENTRY — EXTENDED", f"Orig SL < ${rb_low:.2f}"
                else:
                    badge, pill_cls, act, px_plan = f"{'📌 ' if is_pinned else '🚀 '}{rb_tag} BREAKOUT {t_lbl}", "pill-bull", "🚀 BUY ATM CE", f"Tgt: ${rb_high + rb_rng*2:.2f} | SL < ${rb_low:.2f}"
                    sl_lbl, sl_cls, sl_alert = evaluate_sl_status(ltp, rb_low, "LOWER_SL", sl_buf)
            elif ltp < rb_low and ltp < ema5 and st_dir == -1 and not bear_bars.empty:
                trig_ts = bear_bars.index[0]
                age_m = max(0, int((now_ist - trig_ts).total_seconds() // 60))
                t_lbl = f"@{trig_ts.strftime('%H:%M')} ({age_m}m ago)"
                if age_m > 60 and not is_pinned: badge, pill_cls, act, px_plan = f"⏰ STALE BD {t_lbl}", "pill-blue", "SKIP LATE ENTRY — EXTENDED", f"Orig SL > ${rb_high:.2f}"
                else:
                    badge, pill_cls, act, px_plan = f"{'📌 ' if is_pinned else '🔻 '}{rb_tag} BREAKDOWN {t_lbl}", "pill-bear", "🔻 BUY ATM PE", f"Tgt: ${rb_low - rb_rng*2:.2f} | SL > ${rb_high:.2f}"
                    sl_lbl, sl_cls, sl_alert = evaluate_sl_status(ltp, rb_high, "UPPER_SL", sl_buf)
            else:
                badge, pill_cls, act, px_plan, sl_lbl, sl_cls = f"{'📌 PINNED — ' if is_pinned else '⏳ '}{rb_tag} INSIDE RANGE", "pill-blue", "WAIT — DO NOT BUY IN CHOP", f"Breakout > ${rb_high:.2f} / < ${rb_low:.2f}", None, None

            if sl_alert and sl_lbl: badge, pill_cls = sl_lbl, sl_cls
            mcx_cards.append({"symbol": comm["name"], "tv": comm["tv"], "unit": comm["unit"], "ltp": ltp, "pct": pct_chg, "rb_high": rb_high, "rb_low": rb_low, "rb_tag": rb_tag, "st": round(st_lvl, 2), "st_dir": st_dir, "ema5": ema5, "pos": pos_pct, "badge": badge, "pill_cls": pill_cls, "action": act, "px_plan": px_plan, "sl_alert": (is_pinned and sl_alert)})
        except Exception: continue
    return mcx_cards





def scan_option_setups(symbols: list, session_mode: str = "Auto (Full Day)", sl_buf: float = 0.20, active_watchlist: list = None, replay_today: bool = False, custom_list: list = None):
    raw = yf.download([f"{s}.NS" for s in symbols], period="5d", interval="5m", group_by="ticker", progress=False, threads=True)
    sell_traps, buy_breakouts, active_watchlist, custom_list, now_ist = [], [], active_watchlist or [], custom_list or [], datetime.now(IST)

    for sym in symbols:
        try:
            df = raw[f"{sym}.NS"].dropna().copy()
            if df.empty: continue
            df.index = df.index.tz_localize("UTC").tz_convert("Asia/Kolkata") if df.index.tz is None else df.index.tz_convert("Asia/Kolkata")
            unique_dates = sorted(list(set(df.index.date)))
            if len(unique_dates) < 2: continue
            prev_close = float(df[df.index.date == unique_dates[-2]]["Close"].iloc[-1])
            day_df = df[(df.index.date == unique_dates[-1]) & (df.index.time >= dtime(9, 15))]
            if len(day_df) < 4: continue
            s1_df, s2_df = day_df[day_df.index.time < dtime(12, 45)], day_df[day_df.index.time >= dtime(12, 45)]
            s1_h, s1_l, s1_idx = get_session_rb(s1_df)
            s2_h, s2_l, s2_idx = get_session_rb(s2_df)
            use_s2 = (session_mode == "Session 2 (Afternoon)" and s2_h is not None) or (session_mode == "Auto (Full Day)" and s2_h is not None and not replay_today)
            active_df = s2_df if use_s2 else s1_df
            rb_high, rb_low, rb_idx = (s2_h, s2_l, s2_idx) if use_s2 else (s1_h, s1_l, s1_idx)
            rb_tag = "S2" if use_s2 else "S1"
            if rb_high is None: continue

            ltp, last_ts = round(float(day_df["Close"].iloc[-1]), 2), day_df.index[-1]
            rb_rng, is_pinned, is_custom = max(0.05, round(rb_high - rb_low, 2)), sym in active_watchlist, sym in custom_list
            rb_mid = round(rb_low + (rb_rng * 0.5), 2)
            base_score = 10 if is_pinned else (8 if is_custom else 3)
            if not is_pinned and not is_custom and (ltp < 100 or (rb_rng / ltp) * 100 < 0.45): continue

            st_lvl, st_dir, ann_iv, st_dir_series = calc_supertrend(df.rename(columns={"High": "high", "Low": "low", "Close": "close"}), 14, 2.2)
            ema5_series = day_df["Close"].ewm(span=5, adjust=False).mean()
            ema5, pct_chg = round(float(ema5_series.iloc[-1]), 2), round(((ltp - prev_close) / prev_close) * 100, 2)
            post_rb = active_df.iloc[rb_idx + 1:] if rb_idx + 1 < len(active_df) else active_df.iloc[-1:]
            day_rng = max(0.01, float(day_df["High"].max() - day_df["Low"].min()))
            pos_pct = min(94, max(4, int(((ltp - float(day_df["Low"].min())) / day_rng) * 100)))
            cushion = max(0.35, sl_buf + 0.15)
            card = {"symbol": sym, "ltp": ltp, "pct": pct_chg, "rb_high": rb_high, "rb_low": rb_low, "rb_tag": rb_tag, "st": round(st_lvl, 2), "st_dir": st_dir, "ema5": ema5, "pos": pos_pct, "sl_alert": False}

            if replay_today:
                poked_up, poked_dn, bull_cnt, bear_cnt, trap_found, bo_found = False, False, 0, 0, False, False
                for ts, row in post_rb.iterrows():
                    c_px, h_px, l_px, c_ema5, c_st = float(row["Close"]), float(row["High"]), float(row["Low"]), float(ema5_series.loc[ts]), int(st_dir_series.loc[ts])
                    if h_px > rb_high: poked_up = True; bull_cnt += 1
                    if l_px < rb_low: poked_dn = True; bear_cnt += 1
                    after_bars = post_rb[post_rb.index > ts]

                    if not trap_found and ts.time() >= dtime(10, 0) and poked_up and c_px <= rb_mid and c_px < c_ema5 and c_st == -1 and ((rb_high - c_px) / c_px * 100) >= cushion:
                        hit_sl, hit_tgt = not after_bars[after_bars["High"] >= rb_high].empty, not after_bars[after_bars["Low"] <= (rb_low - rb_rng)].empty
                        res = "❌ SL HIT" if hit_sl else ("✅ TARGET" if hit_tgt else "⏳ OPEN")
                        act, px_plan = build_option_plan(c_px, rb_high, rb_low, rb_rng, "SELL_CE", ann_iv)
                        sell_traps.append(dict(card, badge=f"🪤 {rb_tag} BULL TRAP @{ts.strftime('%H:%M')} • {res}", pill_cls="pill-sl-hit" if hit_sl else "pill-trap", action=act, px_plan=px_plan, score=base_score))
                        trap_found = True
                    elif not trap_found and ts.time() >= dtime(10, 0) and poked_dn and c_px >= rb_mid and c_px > c_ema5 and c_st == 1 and ((c_px - rb_low) / c_px * 100) >= cushion:
                        hit_sl, hit_tgt = not after_bars[after_bars["Low"] <= rb_low].empty, not after_bars[after_bars["High"] >= (rb_high + rb_rng)].empty
                        res = "❌ SL HIT" if hit_sl else ("✅ TARGET" if hit_tgt else "⏳ OPEN")
                        act, px_plan = build_option_plan(c_px, rb_high, rb_low, rb_rng, "SELL_PE", ann_iv)
                        sell_traps.append(dict(card, badge=f"🪤 {rb_tag} BEAR TRAP @{ts.strftime('%H:%M')} • {res}", pill_cls="pill-sl-hit" if hit_sl else "pill-trap", action=act, px_plan=px_plan, score=base_score))
                        trap_found = True

                    if not bo_found and ts.time() >= dtime(9, 35) and bull_cnt >= 2 and c_px > rb_high and c_px > c_ema5 and c_st == 1 and ((c_px - rb_low) / c_px * 100) >= cushion:
                        ext = (c_px - rb_high) / rb_rng
                        prefer_sell = (ext > 1.0 or ann_iv > 0.32) and not trap_found
                        hit_sl, hit_tgt = not after_bars[after_bars["Low"] <= rb_low].empty, not after_bars[after_bars["High"] >= (rb_high + rb_rng * (1.2 if prefer_sell else 2.0))].empty
                        res = "❌ SL HIT" if hit_sl else ("✅ TARGET" if hit_tgt else "⏳ OPEN")
                        if prefer_sell:
                            act, px_plan = build_option_plan(c_px, rb_high, rb_low, rb_rng, "SELL_PE", ann_iv)
                            sell_traps.append(dict(card, badge=f"🛡️ {rb_tag} SAFE SELL PE @{ts.strftime('%H:%M')} • {res}", pill_cls="pill-sl-hit" if hit_sl else "pill-trap", action=act, px_plan=px_plan, score=base_score))
                            trap_found = True
                        else:
                            act, px_plan = build_option_plan(c_px, rb_high, rb_low, rb_rng, "BUY_CE", ann_iv)
                            buy_breakouts.append(dict(card, badge=f"🚀 {rb_tag} BUY CE @{ts.strftime('%H:%M')} • {res}", pill_cls="pill-sl-hit" if hit_sl else "pill-bull", action=act, px_plan=px_plan, score=base_score))
                        bo_found = True
                    elif not bo_found and ts.time() >= dtime(9, 35) and bear_cnt >= 2 and c_px < rb_low and c_px < c_ema5 and c_st == -1 and ((rb_high - c_px) / c_px * 100) >= cushion:
                        ext = (rb_low - c_px) / rb_rng
                        prefer_sell = (ext > 1.0 or ann_iv > 0.32) and not trap_found
                        hit_sl, hit_tgt = not after_bars[after_bars["High"] >= rb_high].empty, not after_bars[after_bars["Low"] <= (rb_low - rb_rng * (1.2 if prefer_sell else 2.0))].empty
                        res = "❌ SL HIT" if hit_sl else ("✅ TARGET" if hit_tgt else "⏳ OPEN")
                        if prefer_sell:
                            act, px_plan = build_option_plan(c_px, rb_high, rb_low, rb_rng, "SELL_CE", ann_iv)
                            sell_traps.append(dict(card, badge=f"🛡️ {rb_tag} SAFE SELL CE @{ts.strftime('%H:%M')} • {res}", pill_cls="pill-sl-hit" if hit_sl else "pill-trap", action=act, px_plan=px_plan, score=base_score))
                            trap_found = True
                        else:
                            act, px_plan = build_option_plan(c_px, rb_high, rb_low, rb_rng, "BUY_PE", ann_iv)
                            buy_breakouts.append(dict(card, badge=f"🔻 {rb_tag} BUY PE @{ts.strftime('%H:%M')} • {res}", pill_cls="pill-sl-hit" if hit_sl else "pill-bear", action=act, px_plan=px_plan, score=base_score))
                        bo_found = True

                if not trap_found and not bo_found and is_custom:
                    buy_breakouts.append(dict(card, badge=f"⏳ {rb_tag} NO TRIGGER TODAY", pill_cls="pill-blue", action="DID NOT CLEAR CRITERIA", px_plan=f"RB: {rb_low:.2f}–{rb_high:.2f} | ST {'↑' if st_dir==1 else '↓'}", score=base_score))
                continue





            bull_poke_bars, bear_poke_bars = post_rb[post_rb["High"] > rb_high], post_rb[post_rb["Low"] < rb_low]
            dist_high, dist_low = ((rb_high - ltp) / ltp) * 100, ((ltp - rb_low) / ltp) * 100

            if not bull_poke_bars.empty and ltp <= rb_mid and (is_pinned or (now_ist.time() >= dtime(10, 0) and st_dir == -1 and ltp < ema5 and dist_high >= cushion)):
                after_poke = post_rb[post_rb.index >= bull_poke_bars.index[-1]]
                conf_bars = after_poke[after_poke["Close"] <= rb_mid]
                trig_ts = conf_bars.index[0] if not conf_bars.empty else bull_poke_bars.index[-1]
                age_m = max(0, int((now_ist - trig_ts).total_seconds() // 60))
                if not is_pinned and not is_custom and age_m > 20: continue
                badge, pill_cls = f"{'📌 ' if is_pinned else '🪤 '}{rb_tag} BULL TRAP @{trig_ts.strftime('%H:%M')} ({age_m}m ago)", "pill-trap"
                act, px_plan = build_option_plan(ltp, rb_high, rb_low, rb_rng, "SELL_CE", ann_iv)
                sl_lbl, sl_cls, sl_hit = evaluate_sl_status(ltp, rb_high, "UPPER_SL", sl_buf)
                if is_pinned and sl_hit and sl_lbl: badge, pill_cls = f"{sl_lbl} ({rb_high:.2f})", sl_cls
                sell_traps.append(dict(card, badge=badge, pill_cls=pill_cls, action=act, px_plan=px_plan, score=base_score, sl_alert=(is_pinned and sl_hit)))
            elif not bear_poke_bars.empty and ltp >= rb_mid and (is_pinned or (now_ist.time() >= dtime(10, 0) and st_dir == 1 and ltp > ema5 and dist_low >= cushion)):
                after_poke = post_rb[post_rb.index >= bear_poke_bars.index[-1]]
                conf_bars = after_poke[after_poke["Close"] >= rb_mid]
                trig_ts = conf_bars.index[0] if not conf_bars.empty else bear_poke_bars.index[-1]
                age_m = max(0, int((now_ist - trig_ts).total_seconds() // 60))
                if not is_pinned and not is_custom and age_m > 20: continue
                badge, pill_cls = f"{'📌 ' if is_pinned else '🪤 '}{rb_tag} BEAR TRAP @{trig_ts.strftime('%H:%M')} ({age_m}m ago)", "pill-trap"
                act, px_plan = build_option_plan(ltp, rb_high, rb_low, rb_rng, "SELL_PE", ann_iv)
                sl_lbl, sl_cls, sl_hit = evaluate_sl_status(ltp, rb_low, "LOWER_SL", sl_buf)
                if is_pinned and sl_hit and sl_lbl: badge, pill_cls = f"{sl_lbl} ({rb_low:.2f})", sl_cls
                sell_traps.append(dict(card, badge=badge, pill_cls=pill_cls, action=act, px_plan=px_plan, score=base_score, sl_alert=(is_pinned and sl_hit)))
            elif ltp > rb_high and (is_pinned or (now_ist.time() >= dtime(9, 35) and st_dir == 1 and ltp > ema5 and dist_low >= cushion)) and len(bull_poke_bars) >= 2:
                trig_ts = bull_poke_bars.index[1]
                age_m = max(0, int((now_ist - trig_ts).total_seconds() // 60))
                if not is_pinned and not is_custom and age_m > 20: continue
                ext = round((ltp - rb_high) / rb_rng, 2)
                if ext <= 1.8 or is_pinned or is_custom:
                    prefer_sell = (ext > 1.0 or ann_iv > 0.32) and not is_pinned
                    sl_lbl, sl_cls, sl_hit = evaluate_sl_status(ltp, rb_low, "LOWER_SL", sl_buf)
                    if prefer_sell:
                        badge, pill_cls = f"🛡️ {rb_tag} SAFE SELL PE @{trig_ts.strftime('%H:%M')} ({age_m}m ago)", "pill-trap"
                        act, px_plan = build_option_plan(ltp, rb_high, rb_low, rb_rng, "SELL_PE", ann_iv)
                        sell_traps.append(dict(card, badge=badge, pill_cls=pill_cls, action=act, px_plan=px_plan, score=base_score, sl_alert=False))
                    else:
                        badge, pill_cls = f"{'📌 ' if is_pinned else '🚀 '}BUY CE @{trig_ts.strftime('%H:%M')} ({age_m}m ago)", "pill-bull"
                        act, px_plan = build_option_plan(ltp, rb_high, rb_low, rb_rng, "BUY_CE", ann_iv)
                        if is_pinned and sl_hit and sl_lbl: badge, pill_cls = f"{sl_lbl} ({rb_low:.2f})", sl_cls
                        buy_breakouts.append(dict(card, badge=badge, pill_cls=pill_cls, action=act, px_plan=px_plan, score=base_score, sl_alert=(is_pinned and sl_hit)))
            elif ltp < rb_low and (is_pinned or (now_ist.time() >= dtime(9, 35) and st_dir == -1 and ltp < ema5 and dist_high >= cushion)) and len(bear_poke_bars) >= 2:
                trig_ts = bear_poke_bars.index[1]
                age_m = max(0, int((now_ist - trig_ts).total_seconds() // 60))
                if not is_pinned and not is_custom and age_m > 20: continue
                ext = round((rb_low - ltp) / rb_rng, 2)
                if ext <= 1.8 or is_pinned or is_custom:
                    prefer_sell = (ext > 1.0 or ann_iv > 0.32) and not is_pinned
                    sl_lbl, sl_cls, sl_hit = evaluate_sl_status(ltp, rb_high, "UPPER_SL", sl_buf)
                    if prefer_sell:
                        badge, pill_cls = f"🛡️ {rb_tag} SAFE SELL CE @{trig_ts.strftime('%H:%M')} ({age_m}m ago)", "pill-trap"
                        act, px_plan = build_option_plan(ltp, rb_high, rb_low, rb_rng, "SELL_CE", ann_iv)
                        sell_traps.append(dict(card, badge=badge, pill_cls=pill_cls, action=act, px_plan=px_plan, score=base_score, sl_alert=False))
                    else:
                        badge, pill_cls = f"{'📌 ' if is_pinned else '🔻 '}BUY PE @{trig_ts.strftime('%H:%M')} ({age_m}m ago)", "pill-bear"
                        act, px_plan = build_option_plan(ltp, rb_high, rb_low, rb_rng, "BUY_PE", ann_iv)
                        if is_pinned and sl_hit and sl_lbl: badge, pill_cls = f"{sl_lbl} ({rb_high:.2f})", sl_cls
                        buy_breakouts.append(dict(card, badge=badge, pill_cls=pill_cls, action=act, px_plan=px_plan, score=base_score, sl_alert=(is_pinned and sl_hit)))
            elif is_pinned or (now_ist.time() >= dtime(10, 0) and rb_low < ltp < rb_high and len(post_rb) >= 4 and dist_high >= cushion and dist_low >= cushion and max(0, int((now_ist - last_ts).total_seconds() // 60)) <= 20):
                badge, pill_cls = f"{'📌 PINNED — ' if is_pinned else '🧊 '}{rb_tag} THETA @{last_ts.strftime('%H:%M')}", "pill-blue"
                act, px_plan = build_option_plan(ltp, rb_high, rb_low, rb_rng, "STRANGLE", ann_iv)
                up_lbl, up_cls, up_hit = evaluate_sl_status(ltp, rb_high, "UPPER_SL", sl_buf)
                dn_lbl, dn_cls, dn_hit = evaluate_sl_status(ltp, rb_low, "LOWER_SL", sl_buf)
                sl_hit = up_hit or dn_hit
                if is_pinned and up_hit and up_lbl: badge, pill_cls = f"{up_lbl} ({rb_high:.2f})", up_cls
                elif is_pinned and dn_hit and dn_lbl: badge, pill_cls = f"{dn_lbl} ({rb_low:.2f})", dn_cls
                sell_traps.append(dict(card, badge=badge, pill_cls=pill_cls, action=act, px_plan=px_plan, score=base_score, sl_alert=(is_pinned and sl_hit)))
            elif is_custom:
                buy_breakouts.append(dict(card, badge=f"⏳ {rb_tag} WAITING FOR CRITERIA", pill_cls="pill-blue", action="INSIDE RANGE / NO ALIGNMENT", px_plan=f"Breakout > {rb_high:.2f} / < {rb_low:.2f}", score=base_score))
        except Exception: continue
    sell_traps.sort(key=lambda x: (x["score"], abs(x["pct"])), reverse=True)
    buy_breakouts.sort(key=lambda x: (x["score"], abs(x["pct"])), reverse=True)
    return sell_traps[:5], buy_breakouts[:5]





gainers_5, losers_5 = get_live_fno_movers()
mover_syms = [x["sym"] for x in (gainers_5 + losers_5)]

h1, h2, h3, h4, h5, h6, h7 = st.columns([1.7, 1.0, 0.9, 0.9, 0.85, 0.85, 0.45])
with h1: st.markdown("<div style='font-size:16px; font-weight:800; color:#F8FAFC; padding-top:4px;'>⚡ MAHAKAAL | NSE & MCX</div>", unsafe_allow_html=True)
with h2: sess_mode = st.selectbox("Session", ["Auto (Full Day)", "Session 1 (Morning)", "Session 2 (Afternoon)"], index=0, label_visibility="collapsed")
with h3: low_margin_only = st.checkbox("💰 Low-Margin", value=True)
with h4: replay_today = st.checkbox("📜 Day Replay", value=False, help="Replay today's intraday signals & outcomes")
with h5: auto_refresh = st.checkbox("⏱️ 60s Auto", value=False)
with h6: sound_on = st.checkbox("🗣️ Voice Alert", value=True)
with h7:
    if st.button("🔄", use_container_width=True, help="Scan Now"): st.rerun()

w1, w2, w3, w4, w5, w6 = st.columns([1.5, 1.4, 0.7, 0.65, 0.75, 0.65])
with w1:
    custom_movers_raw = st.text_input("Daily Gainers/Losers", value="", placeholder="➕ Add Gainers/Losers (e.g. TITAGARH, IIFL)...", label_visibility="collapsed")
custom_movers = [s.strip().upper().replace(".NS", "") for s in custom_movers_raw.replace(",", " ").split() if s.strip()]
all_selectable = sorted(list(set(PIN_OPTIONS) | set(mover_syms) | set(custom_movers)))

with w2: pinned_trades = st.multiselect("Pin Open Trades", options=all_selectable, default=[], placeholder="📌 Pin active trade(s) for SL Guard...", label_visibility="collapsed")
with w3: trade_side = st.selectbox("Side", ["SELL OPT", "BUY OPT"], index=0, label_visibility="collapsed")
with w4: lot_qty = st.number_input("Lot Qty", min_value=1, max_value=5000, value=750, step=25, label_visibility="collapsed")
with w5: entry_prem = st.number_input("Entry ₹", min_value=0.5, max_value=500.0, value=16.0, step=0.5, label_visibility="collapsed")
with w6: sl_buffer = st.slider("SL %", 0.10, 0.50, 0.20, 0.05, label_visibility="collapsed")

pts_be, pts_tgt, pts_sl = round(1000.0 / max(1, lot_qty), 2), round(2500.0 / max(1, lot_qty), 2), round(1500.0 / max(1, lot_qty), 2)
be_px  = max(0.05, round(entry_prem - pts_be, 2)) if trade_side == "SELL OPT" else round(entry_prem + pts_be, 2)
tgt_px = max(0.05, round(entry_prem - pts_tgt, 2)) if trade_side == "SELL OPT" else round(entry_prem + pts_tgt, 2)
sl_px  = round(entry_prem + pts_sl, 2) if trade_side == "SELL OPT" else max(0.05, round(entry_prem - pts_sl, 2))

st.markdown(f"<div class='calc-bar'><span>🎯 <b>1-LOT DISCIPLINE ({trade_side} | Qty {lot_qty} @ ₹{entry_prem:.2f}):</b></span><span style='color:#38BDF8;'>🛡️ When @ <b>₹{be_px:.2f}</b> (+₹1k) → Set SL @ <b>₹{entry_prem:.2f}</b></span><span style='color:#00E676;'>💰 Book ₹2,500 Goal @ <b>₹{tgt_px:.2f}</b></span><span style='color:#FF5252;'>🚨 Hard Max SL @ <b>₹{sl_px:.2f}</b> (-₹1.5k)</span><span style='color:#FFB74D;'>📌 Rule: <b>Max 2 Trades/Day</b></span></div>", unsafe_allow_html=True)

if gainers_5 or losers_5:
    g_str = " • ".join(f"{x['sym']} ({x['pct']:+.2f}%)" for x in gainers_5) or "—"
    l_str = " • ".join(f"{x['sym']} ({x['pct']:+.2f}%)" for x in losers_5) or "—"
    strip_html = (
        "<div style='font-size:11px; background:#0F172A; border:1px solid #1E293B; border-radius:6px; padding:4px 10px; margin-bottom:6px; display:flex; justify-content:space-between;'>"
        f"<span style='color:#00E676;'>🔥 <b>Live F&O Top 5 Gainers:</b> {g_str}</span>"
        f"<span style='color:#FF5252;'>❄️ <b>Live F&O Top 5 Losers:</b> {l_str}</span></div>"
    )
    st.markdown(strip_html, unsafe_allow_html=True)

if auto_refresh and not replay_today: enable_auto_refresh(60)

nse_pinned = [s for s in pinned_trades if s not in {"GOLD MINI", "CRUDE OIL", "NATURAL GAS"}]
target_pool = sorted(list((LOW_MARGIN_FNO if low_margin_only else set(FNO_UNIVERSE)) | set(mover_syms) | set(custom_movers) | set(nse_pinned)))

with st.spinner("Scanning NSE (Core + Auto & Custom Daily Movers), MCX & Calculating Option Strikes..."):
    top_sell, top_buy = scan_option_setups(target_pool, session_mode=sess_mode, sl_buf=sl_buffer, active_watchlist=nse_pinned, replay_today=replay_today, custom_list=custom_movers)
    mcx_items = scan_mcx_commodities(session_mode=sess_mode, sl_buf=sl_buffer, active_watchlist=pinned_trades)





if "seen_alerts" not in st.session_state: st.session_state.seen_alerts = set()
actionable = [x for x in (top_sell + top_buy + mcx_items) if "INSIDE RANGE" not in x["badge"] and "STALE" not in x["badge"] and "WAITING" not in x["badge"] and "NO TRIGGER" not in x["badge"]]
current_keys = {f"{x['symbol']}_{x['badge'].split('(')[0].strip()}" for x in actionable}
new_triggers = current_keys - st.session_state.seen_alerts
if new_triggers and sound_on and not replay_today:
    sl_items = [x for x in actionable if x.get("sl_alert") and f"{x['symbol']}_{x['badge'].split('(')[0].strip()}" in new_triggers]
    new_buy = [x for x in (top_buy + [m for m in mcx_items if "INSIDE RANGE" not in m["badge"] and "STALE" not in m["badge"]]) if f"{x['symbol']}_{x['badge'].split('(')[0].strip()}" in new_triggers and not x.get("sl_alert")]
    new_sell = [x for x in top_sell if f"{x['symbol']}_{x['badge'].split('(')[0].strip()}" in new_triggers and not x.get("sl_alert")]
    if sl_items: play_voice_alert(f"Stop Loss Alert on {', '.join(x['symbol'] for x in sl_items)}. Check exit immediately.", True)
    elif new_buy: play_voice_alert(f"Actionable Signal on {', '.join(x['symbol'] for x in new_buy)}", False)
    elif new_sell: play_voice_alert(f"Option Sell Alert on {', '.join(x['symbol'] for x in new_sell)}", False)
st.session_state.seen_alerts = current_keys

def render_row(header_html: str, items: list, dot_col: str, border_col: str, default_curr: str = "₹"):
    st.markdown(header_html, unsafe_allow_html=True)
    if not items:
        st.info("No setups matched right now — toggle '📜 Day Replay' to inspect earlier intraday signals or wait for Red Bar + 5 EMA + Supertrend confirmation.")
        return
    cols = st.columns(5)
    for idx in range(5):
        with cols[idx]:
            if idx >= len(items): continue
            item = items[idx]
            pct_cls, st_arrow, curr = ("pill-bull" if item["pct"] >= 0 else "pill-bear"), ("↑" if item["st_dir"] == 1 else "↓"), item.get("unit", default_curr)
            tv_sym = item.get("tv", f"NSE%3A{item['symbol']}")
            tv_url = f"https://tradingview.com{tv_sym}"
            card_border = "#FF1744" if item.get("sl_alert") else border_col
            mover_badge = " 🔥" if (item["symbol"] in mover_syms or item["symbol"] in custom_movers) else ""
            card_html = (
                f"<div class='mk-card' style='border-top: 2px solid {card_border};'>"
                f"<div style='display:flex; justify-content:space-between; align-items:center;'>"
                f"<a href='{tv_url}' target='_blank' style='text-decoration:none;'><span class='mk-sym'>{item['symbol']}{mover_badge} ↗</span></a>"
                f"<span class='{pct_cls}'>{item['pct']:+.2f}%</span></div>"
                f"<div class='mk-ltp'>{curr}{item['ltp']:,.2f}</div>"
                f"<div class='mk-meta'>{item['rb_tag']}: <b>{item['rb_low']:.2f}–{item['rb_high']:.2f}</b></div>"
                f"<div class='mk-meta'>5EMA: <b>{item['ema5']:.2f}</b> | ST: <b>{item['st']:.2f}{st_arrow}</b></div>"
                f"<div class='track-bar'><div style='width:8px; height:8px; border-radius:50%; background:{dot_col}; position:absolute; top:-2px; left:{item['pos']}%; box-shadow:0 0 7px {dot_col};'></div></div>"
                f"<div><span class='{item['pill_cls']}'>{item['badge']}</span></div>"
                f"<div class='mk-strike'>{item['action']}</div>"
                f"<div class='mk-optpx'>{item['px_plan']}</div></div>"
            )
            st.markdown(card_html, unsafe_allow_html=True)

mode_lbl = "📜 TODAY'S REPLAY" if replay_today else "Fresh <20m + Pinned SL Guard"
render_row(f"<div class='sec-hdr-sell'>🪤 Top 5 NSE Option Selling & Trap Setups ({mode_lbl})</div>", top_sell, "#FFB74D", "#FFB74D")
render_row(f"<div class='sec-hdr-buy'>🚀 Top 5 NSE Selective Option Buying Setups ({mode_lbl})</div>", top_buy, "#00E676", "#00E676")
render_row("<div class='sec-hdr-mcx'>🛢️ MCX Commodity Live Radar (30m Red Bar • Fresh <60m + Pinned SL Guard)</div>", mcx_items, "#38BDF8", "#38BDF8", "$")








import os
import pandas as pd
from PIL import Image
from streamlit_paste_button import paste_image_button
from journal_engine import JOURNAL_CSV, parse_icici_tradebook, save_to_journal

st.divider()
st.subheader("📸 Auto-OCR Trade Journal & Discipline Tracker")

j_col1, j_col2 = st.columns([1, 1])
with j_col1:
    paste_res = paste_image_button("📋 Paste Tradebook Screenshot (Ctrl+V)", key="paste_tb")
with j_col2:
    uploaded_file = st.file_uploader("Or Upload Screenshot (PNG/JPG)", type=["png", "jpg", "jpeg"])

img = None
if paste_res.image_data is not None:
    img = paste_res.image_data
elif uploaded_file is not None:
    img = Image.open(uploaded_file)

if img is not None:
    st.image(img, caption="Uploaded Trade Book", use_container_width=True)
    with st.spinner("Reading contracts, prices & calculating P&L..."):
        parsed_df = parse_icici_tradebook(img)

    if parsed_df.empty:
        st.warning("Could not detect complete Buy/Sell pairs. Ensure Contract, Action, Qty, and Trade Price are visible.")
    else:
        st.success(f"Extracted {len(parsed_df)} completed option trades! Edit any cell below if needed:")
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

        if st.button("💾 Save Trades to Journal", type="primary"):
            save_to_journal(edited_df)
            st.toast("Saved to mahakaal_trade_journal.csv!")

if os.path.exists(JOURNAL_CSV):
    hist_df = pd.read_csv(JOURNAL_CSV)
    st.dataframe(hist_df, use_container_width=True)
    st.download_button("⬇️ Export Journal CSV", hist_df.to_csv(index=False), file_name=JOURNAL_CSV, mime="text/csv")
else:
    st.info("No saved trades yet. Paste your first screenshot above to start tracking.")
