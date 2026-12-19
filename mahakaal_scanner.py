import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import time as dtime

st.set_page_config(page_title="MAHAKAAL | NSE & MCX 1-Lot Seller Radar", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    .block-container { padding-top: 0.6rem !important; padding-bottom: 0.4rem !important; padding-left: 1.2rem !important; padding-right: 1.2rem !important; }
    header[data-testid="stHeader"] { display: none; }
    .stApp { background: radial-gradient(circle at top right, #131B2E 0%, #090C12 65%); color: #E6EDF3; }
    .sec-hdr-sell { font-size: 14px; font-weight: 800; color: #FFB74D; margin: 4px 0 6px 0; letter-spacing: 0.4px; }
    .sec-hdr-buy  { font-size: 14px; font-weight: 800; color: #00E676; margin: 8px 0 6px 0; letter-spacing: 0.4px; }
    .sec-hdr-mcx  { font-size: 14px; font-weight: 800; color: #38BDF8; margin: 8px 0 6px 0; letter-spacing: 0.4px; }
    .mk-card {
        background: linear-gradient(145deg, #141926 0%, #0F131D 100%);
        border: 1px solid #232A3B; border-radius: 10px;
        padding: 9px 11px; box-shadow: 0 4px 12px rgba(0,0,0,0.35);
    }
    .mk-sym { font-size: 13.5px; font-weight: 800; color: #FFFFFF; }
    .mk-ltp { font-size: 15.5px; font-weight: 700; color: #F8FAFC; margin: 1px 0; }
    .mk-meta { font-size: 10.5px; color: #94A3B8; line-height: 1.35; }
    .mk-strike { font-size: 10.5px; font-weight: 700; color: #E2E8F0; background: #1B2234; padding: 2px 6px; border-radius: 4px; margin-top: 4px; display: inline-block; }
    .pill-bull { background: rgba(0,230,118,0.14); color: #00E676; padding: 1px 6px; border-radius: 5px; font-weight: 700; font-size: 10px; }
    .pill-bear { background: rgba(255,82,82,0.14); color: #FF5252; padding: 1px 6px; border-radius: 5px; font-weight: 700; font-size: 10px; }
    .pill-trap { background: rgba(255,183,77,0.16); color: #FFB74D; padding: 1px 6px; border-radius: 5px; font-weight: 700; font-size: 10px; }
    .pill-blue { background: rgba(41,182,246,0.15); color: #29B6F6; padding: 1px 6px; border-radius: 5px; font-weight: 700; font-size: 10px; }
    .track-bar { width: 100%; height: 4px; background: #1E2536; border-radius: 3px; position: relative; margin: 6px 0 4px 0; }
</style>
""", unsafe_allow_html=True)

LOW_MARGIN_FNO = {
    "AXISBANK", "SBIN", "ICICIBANK", "HINDALCO", "VEDL", "TATAMOTORS",
    "DLF", "TECHM", "WIPRO", "BPCL", "BEL", "IRCTC", "RVNL", "ITC",
    "NTPC", "POWERGRID", "COALINDIA", "NATIONALUM", "BANKBARODA", "CANBK"
}

FNO_UNIVERSE = sorted(list(LOW_MARGIN_FNO | {
    "RELIANCE", "TCS", "INFY", "HDFCBANK", "KOTAKBANK", "BAJFINANCE", "BAJAJFINSV",
    "LT", "SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN", "M&M", "MARUTI",
    "BAJAJ-AUTO", "EICHERMOT", "HEROMOTOCO", "TVSMOTOR", "ASIANPAINT", "TITAN",
    "ULTRACEMCO", "GRASIM", "AMBUJACEM", "HCLTECH", "LTIM", "PERSISTENT", "COFORGE",
    "ADANIENT", "ADANIPORTS", "JSWSTEEL", "BHARTIARTL", "GODREJPROP", "OBEROIRLTY",
    "LODHA", "AUBANK", "INDUSINDBK", "BSE", "CDSL", "MCX", "ANGELONE",
    "DIXON", "TRENT", "HAL", "MAZDOCK", "INDIGO", "POLICYBZR", "PAYTM",
    "CHOLAFIN", "SHRIRAMFIN", "MUTHOOTFIN", "PFC", "RECLTD", "POLYCAB",
    "HAVELLS", "VOLTAS", "BLUESTARCO", "SIEMENS", "ABB", "CUMMINSIND", "BHARATFORG"
}))

# MCX Commodity Benchmarks (30m Red Bar, 09:00 & 17:00 IST sessions, direct MCX TradingView links)
MCX_COMMODITIES = [
    {"name": "GOLD MINI",   "yf": "GC=F", "tv": "MCX%3AGOLDM1%21",      "unit": "$"},
    {"name": "NATURAL GAS", "yf": "NG=F", "tv": "MCX%3ANATURALGAS1%21", "unit": "$"}
]

def play_browser_chime():
    components.html("""
    <script>
    try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)();
        const playTone = (freq, start, dur) => {
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(freq, ctx.currentTime + start);
            gain.gain.setValueAtTime(0.18, ctx.currentTime + start);
            gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + start + dur);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start(ctx.currentTime + start);
            osc.stop(ctx.currentTime + start + dur);
        };
        playTone(660, 0.0, 0.16);
        playTone(880, 0.17, 0.24);
    } catch (e) {}
    </script>
    """, height=0, width=0)

def enable_auto_refresh(seconds: int = 60):
    components.html(f"""
    <script>
        setTimeout(function() {{
            window.parent.document.querySelectorAll('button').forEach(btn => {{
                if (btn.innerText.includes('🔄')) {{ btn.click(); }}
            }});
        }}, {seconds * 1000});
    </script>
    """, height=0, width=0)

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



def get_session_rb(sub_df: pd.DataFrame):
    if len(sub_df) < 2:
        return None, None, -1
    for i in range(1, len(sub_df)):
        if float(sub_df["Close"].iloc[i]) < float(sub_df["Open"].iloc[i]):
            return round(float(sub_df["High"].iloc[i]), 2), round(float(sub_df["Low"].iloc[i]), 2), i
    return None, None, -1

def scan_mcx_commodities(session_mode: str = "Auto (Full Day)"):
    yf_syms = [c["yf"] for c in MCX_COMMODITIES]
    raw = yf.download(yf_syms, period="5d", interval="30m", group_by="ticker", progress=False, threads=True)
    mcx_cards = []

    for comm in MCX_COMMODITIES:
        try:
            df = raw[comm["yf"]].dropna().copy()
            if df.empty:
                continue
            if df.index.tz is None:
                df.index = df.index.tz_localize("UTC").dt.tz_convert("Asia/Kolkata")
            else:
                df.index = df.index.tz_convert("Asia/Kolkata")

            unique_dates = sorted(list(set(df.index.date)))
            if len(unique_dates) < 2:
                continue
            prev_close = float(df[df.index.date == unique_dates[-2]]["Close"].iloc[-1])
            day_df = df[(df.index.date == unique_dates[-1]) & (df.index.time >= dtime(9, 0))]
            if len(day_df) < 3:
                continue

            # MCX 30m Sessions: S1 (09:00-16:59) & S2 (17:00-23:30)
            s1_df = day_df[day_df.index.time < dtime(17, 0)]
            s2_df = day_df[day_df.index.time >= dtime(17, 0)]
            s1_h, s1_l, s1_idx = get_session_rb(s1_df)
            s2_h, s2_l, s2_idx = get_session_rb(s2_df)

            use_s2 = (session_mode == "Session 2 (Afternoon)" and s2_h is not None) or \
                     (session_mode == "Auto (Full Day)" and s2_h is not None)
            active_df = s2_df if use_s2 else s1_df
            rb_high, rb_low, rb_idx = (s2_h, s2_l, s2_idx) if use_s2 else (s1_h, s1_l, s1_idx)
            rb_tag = "S2 (30m)" if use_s2 else "S1 (30m)"
            if rb_high is None:
                continue

            df_st = df.rename(columns={"High": "high", "Low": "low", "Close": "close"})
            st_lvl, st_dir = calc_supertrend(df_st, 14, 2.2)
            ema5 = round(float(day_df["Close"].ewm(span=5, adjust=False).mean().iloc[-1]), 2)
            ltp = round(float(day_df["Close"].iloc[-1]), 2)
            pct_chg = round(((ltp - prev_close) / prev_close) * 100, 2)
            rb_rng = max(0.01, round(rb_high - rb_low, 2))
            rb_mid = round(rb_low + (rb_rng * 0.5), 2)

            post_rb = active_df.iloc[rb_idx + 1:] if rb_idx + 1 < len(active_df) else active_df.iloc[-1:]
            poked_above = not post_rb[post_rb["High"] > rb_high].empty
            poked_below = not post_rb[post_rb["Low"] < rb_low].empty

            day_rng = max(0.01, float(day_df["High"].max() - day_df["Low"].min()))
            pos_pct = min(94, max(4, int(((ltp - float(day_df["Low"].min())) / day_rng) * 100)))

            if poked_above and ltp <= rb_mid and st_dir == -1:
                badge, pill_cls, act = f"🪤 {rb_tag} BULL TRAP", "pill-trap", "SELL CE / SHORT FUT"
            elif poked_below and ltp >= rb_mid and st_dir == 1:
                badge, pill_cls, act = f"🪤 {rb_tag} BEAR TRAP", "pill-trap", "SELL PE / LONG FUT"
            elif ltp > rb_high and st_dir == 1:
                badge, pill_cls, act = f"🚀 {rb_tag} BREAKOUT", "pill-bull", "BUY CE / SELL PE"
            elif ltp < rb_low and st_dir == -1:
                badge, pill_cls, act = f"🔻 {rb_tag} BREAKDOWN", "pill-bear", "BUY PE / SELL CE"
            else:
                badge, pill_cls, act = f"🧊 {rb_tag} INSIDE RANGE", "pill-blue", "SELL STRANGLE / WAIT"

            mcx_cards.append({
                "symbol": comm["name"], "tv": comm["tv"], "unit": comm["unit"],
                "ltp": ltp, "pct": pct_chg, "rb_high": rb_high, "rb_low": rb_low,
                "rb_tag": rb_tag, "st": round(st_lvl, 2), "st_dir": st_dir,
                "ema5": ema5, "pos": pos_pct, "badge": badge, "pill_cls": pill_cls, "action": act
            })
        except Exception:
            continue
    return mcx_cards

def scan_option_setups(symbols: list, session_mode: str = "Auto (Full Day)"):
    tickers = [f"{s}.NS" for s in symbols]
    raw = yf.download(tickers, period="5d", interval="5m", group_by="ticker", progress=False, threads=True)
    sell_traps, buy_breakouts = [], []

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
            prev_close = float(df[df.index.date == unique_dates[-2]]["Close"].iloc[-1])
            day_df = df[(df.index.date == unique_dates[-1]) & (df.index.time >= dtime(9, 15))]
            if len(day_df) < 4:
                continue

            s1_df = day_df[day_df.index.time < dtime(12, 45)]
            s2_df = day_df[day_df.index.time >= dtime(12, 45)]
            s1_h, s1_l, s1_idx = get_session_rb(s1_df)
            s2_h, s2_l, s2_idx = get_session_rb(s2_df)

            use_s2 = (session_mode == "Session 2 (Afternoon)" and s2_h is not None) or \
                     (session_mode == "Auto (Full Day)" and s2_h is not None)
            active_df = s2_df if use_s2 else s1_df
            rb_high, rb_low, rb_idx = (s2_h, s2_l, s2_idx) if use_s2 else (s1_h, s1_l, s1_idx)
            rb_tag = "S2" if use_s2 else "S1"
            if rb_high is None:
                continue

            ltp = round(float(day_df["Close"].iloc[-1]), 2)
            rb_rng = max(0.05, round(rb_high - rb_low, 2))
            rb_pct = (rb_rng / ltp) * 100

            if ltp < 350 or rb_pct < 0.22:
                continue

            df_st = df.rename(columns={"High": "high", "Low": "low", "Close": "close"})
            st_lvl, st_dir = calc_supertrend(df_st, 14, 2.2)
            ema5 = round(float(day_df["Close"].ewm(span=5, adjust=False).mean().iloc[-1]), 2)
            pct_chg = round(((ltp - prev_close) / prev_close) * 100, 2)
            rb_mid = round(rb_low + (rb_rng * 0.5), 2)

            post_rb = active_df.iloc[rb_idx + 1:] if rb_idx + 1 < len(active_df) else active_df.iloc[-1:]

            bull_poke_bars = post_rb[post_rb["High"] > rb_high]
            bear_poke_bars = post_rb[post_rb["Low"] < rb_low]
            poked_above = not bull_poke_bars.empty
            poked_below = not bear_poke_bars.empty

            day_rng = max(0.01, float(day_df["High"].max() - day_df["Low"].min()))
            pos_pct = min(94, max(4, int(((ltp - float(day_df["Low"].min())) / day_rng) * 100)))
            safe_ce = round(rb_high + (rb_rng * 2.0), 1)
            safe_pe = round(rb_low - (rb_rng * 2.0), 1)

            base_card = {
                "symbol": sym, "ltp": ltp, "pct": pct_chg,
                "rb_high": rb_high, "rb_low": rb_low, "rb_tag": rb_tag,
                "st": round(st_lvl, 2), "st_dir": st_dir, "ema5": ema5, "pos": pos_pct
            }

            if poked_above and ltp <= rb_mid and st_dir == -1:
                trig_time = bull_poke_bars.index[-1].strftime("%H:%M")
                base_card.update({
                    "badge": f"🪤 {rb_tag} BULL TRAP @{trig_time}", "pill_cls": "pill-trap",
                    "action": f"SELL CE > ₹{safe_ce:.1f} | SL > {rb_high:.2f}", "score": 3
                })
                sell_traps.append(base_card)
            elif poked_below and ltp >= rb_mid and st_dir == 1:
                trig_time = bear_poke_bars.index[-1].strftime("%H:%M")
                ext_up = (ltp - rb_high) / rb_rng
                tag_lbl = f"🪤 {rb_tag} BEAR TRAP @{trig_time}" if ext_up <= 2.0 else f"✅ {rb_tag} TRAP RUN @{trig_time}"
                base_card.update({
                    "badge": tag_lbl, "pill_cls": "pill-trap",
                    "action": f"SELL PE < ₹{safe_pe:.1f} | SL < {rb_low:.2f}",
                    "score": 3 if ext_up <= 2.0 else 2
                })
                sell_traps.append(base_card)
            elif rb_low <= ltp <= rb_high and len(post_rb) >= 4:
                trig_time = post_rb.index[-1].strftime("%H:%M")
                base_card.update({
                    "badge": f"🧊 {rb_tag} THETA @{trig_time}", "pill_cls": "pill-blue",
                    "action": f"CE > {safe_ce:.1f} / PE < {safe_pe:.1f}", "score": 2
                })
                sell_traps.append(base_card)
            elif ltp > rb_high and st_dir == 1 and len(bull_poke_bars) >= 2:
                ext = round((ltp - rb_high) / rb_rng, 2)
                if ext <= 1.6:
                    trig_time = bull_poke_bars.index[1].strftime("%H:%M")
                    near_ema = (abs(ltp - ema5) / ltp * 100) <= 0.35
                    base_card.update({
                        "badge": f"🚀 BUY CE @{trig_time}", "pill_cls": "pill-bull",
                        "action": f"TGT: ₹{safe_ce:.1f} | SL: {rb_low:.2f}", "score": 2 if near_ema else 1
                    })
                    buy_breakouts.append(base_card)
            elif ltp < rb_low and st_dir == -1 and len(bear_poke_bars) >= 2:
                ext = round((rb_low - ltp) / rb_rng, 2)
                if ext <= 1.6:
                    trig_time = bear_poke_bars.index[1].strftime("%H:%M")
                    near_ema = (abs(ltp - ema5) / ltp * 100) <= 0.35
                    base_card.update({
                        "badge": f"🔻 BUY PE @{trig_time}", "pill_cls": "pill-bear",
                        "action": f"TGT: ₹{safe_pe:.1f} | SL: {rb_high:.2f}", "score": 2 if near_ema else 1
                    })
                    buy_breakouts.append(base_card)
        except Exception:
            continue




    sell_traps.sort(key=lambda x: (x["score"], abs(x["pct"])), reverse=True)
    buy_breakouts.sort(key=lambda x: (x["score"], abs(x["pct"])), reverse=True)
    return sell_traps[:5], buy_breakouts[:5]

# --- TOP CONTROL BAR ---
h1, h2, h3, h4, h5, h6 = st.columns([1.9, 1.1, 1.0, 0.9, 0.9, 0.5])
with h1:
    st.markdown("<div style='font-size:16px; font-weight:800; color:#F8FAFC; padding-top:4px;'>⚡ MAHAKAAL | NSE & MCX Radar</div>", unsafe_allow_html=True)
with h2:
    sess_mode = st.selectbox("Session", ["Auto (Full Day)", "Session 1 (Morning)", "Session 2 (Afternoon)"], index=0, label_visibility="collapsed")
with h3:
    low_margin_only = st.checkbox("💰 Low-Margin", value=True)
with h4:
    auto_refresh = st.checkbox("⏱️ 60s Auto", value=False)
with h5:
    sound_on = st.checkbox("🔔 Sound", value=True)
with h6:
    if st.button("🔄", use_container_width=True, help="Scan Now"):
        st.rerun()

if auto_refresh:
    enable_auto_refresh(60)

target_pool = sorted(list(LOW_MARGIN_FNO)) if low_margin_only else FNO_UNIVERSE
with st.spinner("Scanning NSE & MCX setups..."):
    top_sell, top_buy = scan_option_setups(target_pool, session_mode=sess_mode)
    mcx_items = scan_mcx_commodities(session_mode=sess_mode)

if "seen_alerts" not in st.session_state:
    st.session_state.seen_alerts = set()

current_keys = {f"{x['symbol']}_{x['badge']}" for x in (top_sell + top_buy + mcx_items)}
new_triggers = current_keys - st.session_state.seen_alerts
if new_triggers and sound_on:
    play_browser_chime()
st.session_state.seen_alerts = current_keys

def render_row(header_html: str, items: list, dot_col: str, border_col: str, default_curr: str = "₹"):
    st.markdown(header_html, unsafe_allow_html=True)
    if not items:
        st.info("No confirmed setups right now — waiting for Red Bar + Supertrend confirmation.")
        return
    cols = st.columns(5)
    for idx in range(5):
        with cols[idx]:
            if idx >= len(items):
                continue
            item = items[idx]
            pct_cls = "pill-bull" if item["pct"] >= 0 else "pill-bear"
            st_arrow = "↑" if item["st_dir"] == 1 else "↓"
            curr = item.get("unit", default_curr)
            tv_sym = item.get("tv", f"NSE%3A{item['symbol']}")
            tv_url = f"https://tradingview.com{tv_sym}"
            st.markdown(f"""
            <div class="mk-card" style="border-top: 2px solid {border_col};">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <a href="{tv_url}" target="_blank" style="text-decoration:none;"><span class="mk-sym">{item['symbol']} ↗</span></a>
                    <span class="{pct_cls}">{item['pct']:+.2f}%</span>
                </div>
                <div class="mk-ltp">{curr}{item['ltp']:,.2f}</div>
                <div class="mk-meta">{item['rb_tag']}: <b>{item['rb_low']:.2f}–{item['rb_high']:.2f}</b></div>
                <div class="mk-meta">5EMA: <b>{item['ema5']:.2f}</b> | ST: <b>{item['st']:.2f}{st_arrow}</b></div>
                <div class="track-bar">
                    <div style="width:8px; height:8px; border-radius:50%; background:{dot_col}; position:absolute; top:-2px; left:{item['pos']}%; box-shadow:0 0 7px {dot_col};"></div>
                </div>
                <div><span class="{item['pill_cls']}">{item['badge']}</span></div>
                <div class="mk-strike">{item['action']}</div>
            </div>
            """, unsafe_allow_html=True)

render_row("<div class='sec-hdr-sell'>🪤 Top 5 NSE Option Selling & Trap Setups (0.50 Cross + ST Confirmed)</div>", top_sell, "#FFB74D", "#FFB74D")
render_row("<div class='sec-hdr-buy'>🚀 Top 5 NSE Selective Option Buying Setups (2-Bar Confirmed + 5EMA)</div>", top_buy, "#00E676", "#00E676")
render_row("<div class='sec-hdr-mcx'>🛢️ MCX Commodity Live Radar (30m Red Bar • 09:00 & 17:00 IST)</div>", mcx_items, "#38BDF8", "#38BDF8", "$")
