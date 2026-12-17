import time
import warnings
from datetime import datetime, timezone, timedelta, time as dt_time
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf

warnings.filterwarnings("ignore")

st.set_page_config(page_title="Master v6 + Mahakaal Fib Cloud Scanner", layout="wide")

IST = timezone(timedelta(hours=5, minutes=30))
now_ist_dt = datetime.now(IST)
now_ist = now_ist_dt.strftime("%d-%b-%Y %H:%M:%S IST")

st.title("Master Option Seller v6 + Mahakaal Fib [Cloud Scanner]")
st.caption(f"Last Updated: **{now_ist}** | Scanning Full ~215 NSE F&O Universe + Indices | Morning ORB + 10:00 AM Pullback Engine")

c1, c2, c3, c4 = st.columns([1.1, 1.2, 1.2, 1.2])
with c1:
    tf_choice = st.selectbox("Timeframe", ["15m", "5m"], index=0)
    show_mode = st.selectbox("Display Filter", ["Actionable Only (ORB, READY & 3x Vol)", "All Trending (Include WAIT PB)"], index=0)
with c2:
    mode_filter = st.selectbox("Direction Filter", ["All Active Setups", "Bullish Only (BUY CE / SHORT PE)", "Bearish Only (BUY PE / SHORT CE)"])
with c3:
    sound_on = st.toggle("🔔 Browser Sound Alarm", value=True)
    auto_ref = st.toggle("⏱️ Auto-Refresh (60s)", value=False)
with c4:
    st.write("")
    if st.button("🔄 Refresh Now (Unlock Audio)", use_container_width=True):
        st.cache_data.clear()

def play_alarm():
    components.html(
        """
        <script>
        try {
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(880, ctx.currentTime);
            osc.frequency.setValueAtTime(1100, ctx.currentTime + 0.15);
            gain.gain.setValueAtTime(0.3, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.45);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start();
            osc.stop(ctx.currentTime + 0.45);
        } catch(e) {}
        </script>
        """,
        height=0,
    )


GROUP_INDEX_MAP = {
    "INDICES (OPTION BUYING)": ("NIFTY 50", "^NSEI"),
    "BANKING & PSU BANKS": ("BANK NIFTY", "^NSEBANK"),
    "NBFC, INSURANCE & CAPITAL MARKETS": ("BANK NIFTY", "^NSEBANK"),
    "NIFTY IT & TECH": ("NIFTY IT", "^CNXIT"),
    "PHARMA & HEALTHCARE": ("NIFTY PHARMA", "^CNXPHARMA"),
    "DEFENSE, CAPITAL GOODS & INFRA": ("NIFTY INFRA", "^CNXINFRA"),
    "NIFTY AUTO & ANCILLARIES": ("NIFTY AUTO", "^CNXAUTO"),
    "METALS, MINING & CHEMICALS": ("NIFTY METAL", "^CNXMETAL"),
    "POWER, OIL, GAS & ENERGY": ("NIFTY ENERGY", "^CNXENERGY"),
    "FMCG, CONSUMER & RETAIL": ("NIFTY FMCG", "^CNXFMCG"),
    "REALTY, CEMENT, TELECOM & LOGISTICS": ("NIFTY 50", "^NSEI")
}

SECTOR_GROUPS = {
    "INDICES (OPTION BUYING)": ["^NSEI", "^NSEBANK", "^BSESN"],
    "BANKING & PSU BANKS": [
        "HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "AXISBANK.NS", "KOTAKBANK.NS",
        "INDUSINDBK.NS", "BANKBARODA.NS", "PNB.NS", "CANBK.NS", "UNIONBANK.NS",
        "INDIANB.NS", "BANKINDIA.NS", "FEDERALBNK.NS", "IDFCFIRSTB.NS", "AUBANK.NS",
        "BANDHANBNK.NS", "RBLBANK.NS", "YESBANK.NS"
    ],
    "NBFC, INSURANCE & CAPITAL MARKETS": [
        "BAJFINANCE.NS", "BAJAJFINSV.NS", "CHOLAFIN.NS", "SHRIRAMFIN.NS", "MUTHOOTFIN.NS",
        "MANAPPURAM.NS", "LICHSGFIN.NS", "PNBHOUSING.NS", "HUDCO.NS", "IRFC.NS",
        "PFC.NS", "RECLTD.NS", "JIOFIN.NS", "ABCAPITAL.NS", "LTF.NS", "M&MFIN.NS",
        "POONAWALLA.NS", "SBICARD.NS", "BAJAJHLDNG.NS", "SBILIFE.NS", "HDFCLIFE.NS",
        "ICICIPRULI.NS", "ICICIGI.NS", "LICI.NS", "MFSL.NS", "BSE.NS", "CDSL.NS",
        "MCX.NS", "ANGELONE.NS", "CAMS.NS", "HDFCAMC.NS", "360ONE.NS", "NUVAMA.NS",
        "IEX.NS", "PAYTM.NS", "POLICYBZR.NS"
    ],
    "NIFTY IT & TECH": [
        "TCS.NS", "INFY.NS", "HCLTECH.NS", "WIPRO.NS", "TECHM.NS", "LTIM.NS",
        "PERSISTENT.NS", "COFORGE.NS", "MPHASIS.NS", "LTTS.NS", "KPITTECH.NS",
        "TATAELXSI.NS", "TATATECH.NS", "OFSS.NS", "CYIENT.NS", "BSOFT.NS",
        "SONATSOFTW.NS", "NAUKRI.NS", "ZOMATO.NS", "DELHIVERY.NS"
    ],
    "PHARMA & HEALTHCARE": [
        "SUNPHARMA.NS", "CIPLA.NS", "DRREDDY.NS", "DIVISLAB.NS", "LUPIN.NS",
        "AUROPHARMA.NS", "TORNTPHARM.NS", "ALKEM.NS", "ZYDUSLIFE.NS", "GLENMARK.NS",
        "BIOCON.NS", "LAURUSLABS.NS", "GRANULES.NS", "IPCALAB.NS", "SYNGENE.NS",
        "APOLLOHOSP.NS", "MAXHEALTH.NS", "FORTIS.NS", "LALPATHLAB.NS", "METROPOLIS.NS",
        "MANKIND.NS", "PPLPHARMA.NS"
    ],
    "DEFENSE, CAPITAL GOODS & INFRA": [
        "LT.NS", "HAL.NS", "BEL.NS", "BDL.NS", "MAZDOCK.NS", "COCHINSHIP.NS",
        "DATAPATTNS.NS", "SOLARINDS.NS", "SIEMENS.NS", "ABB.NS", "BHEL.NS",
        "CGPOWER.NS", "CUMMINSIND.NS", "THERMAX.NS", "POLYCAB.NS", "KEI.NS",
        "ASTRAL.NS", "SUPREMEIND.NS", "TIINDIA.NS", "KAYNES.NS", "DIXON.NS",
        "AMBER.NS", "RVNL.NS", "IRCTC.NS", "TITAGARH.NS", "NBCC.NS", "NCC.NS",
        "GMRAIRPORT.NS", "IRB.NS"
    ],
    "NIFTY AUTO & ANCILLARIES": [
        "M&M.NS", "MARUTI.NS", "TATAMOTORS.NS", "BAJAJ-AUTO.NS", "EICHERMOT.NS",
        "HEROMOTOCO.NS", "TVSMOTOR.NS", "ASHOKLEY.NS", "ESCORTS.NS", "BHARATFORG.NS",
        "BALKRISIND.NS", "MRF.NS", "APOLLOTYRE.NS", "MOTHERSON.NS", "SONACOMS.NS",
        "UNOMINDA.NS", "EXIDEIND.NS", "AMARAJABAT.NS", "BOSCHLTD.NS"
    ],
    "METALS, MINING & CHEMICALS": [
        "TATASTEEL.NS", "JSWSTEEL.NS", "HINDALCO.NS", "JINDALSTEL.NS", "VEDL.NS",
        "SAIL.NS", "NMDC.NS", "NATIONALUM.NS", "HINDCOPPER.NS", "HINDZINC.NS",
        "APLAPOLLO.NS", "JSL.NS", "PIDILITIND.NS", "SRF.NS", "PIIND.NS",
        "DEEPAKNTR.NS", "NAVINFLUOR.NS", "ATUL.NS", "AARTIIND.NS", "TATACHEM.NS",
        "UPL.NS", "COROMANDEL.NS", "CHAMBLFERT.NS", "GNFC.NS"
    ],
    "POWER, OIL, GAS & ENERGY": [
        "RELIANCE.NS", "ONGC.NS", "NTPC.NS", "POWERGRID.NS", "TATAPOWER.NS",
        "ADANIPOWER.NS", "ADANIGREEN.NS", "ADANIENSOL.NS", "JSWENERGY.NS",
        "NHPC.NS", "SJVN.NS", "TORNTPOWER.NS", "CESC.NS", "SUZLON.NS", "INOXWIND.NS",
        "IOC.NS", "BPCL.NS", "HINDPETRO.NS", "GAIL.NS", "PETRONET.NS", "IGL.NS",
        "MGL.NS", "GUJGASLTD.NS", "OIL.NS", "COALINDIA.NS"
    ],
    "FMCG, CONSUMER & RETAIL": [
        "HINDUNILVR.NS", "ITC.NS", "NESTLEIND.NS", "BRITANNIA.NS", "TATACONSUM.NS",
        "GODREJCP.NS", "DABUR.NS", "MARICO.NS", "COLPAL.NS", "VBL.NS", "UBL.NS",
        "UNITDSPR.NS", "PATANJALI.NS", "TRENT.NS", "TITAN.NS", "KALYANKJIL.NS",
        "DMART.NS", "NYKAA.NS", "PAGEIND.NS", "ABFRL.NS", "BATAINDIA.NS",
        "HAVELLS.NS", "VOLTAS.NS", "BLUESTARCO.NS", "CROMPTON.NS", "WHIRLPOOL.NS",
        "ASIANPAINT.NS", "BERGEPAINT.NS", "INDHOTEL.NS", "JUBLFOOD.NS"
    ],
    "REALTY, CEMENT, TELECOM & LOGISTICS": [
        "DLF.NS", "GODREJPROP.NS", "OBEROIRLTY.NS", "MACROTECH.NS", "PRESTIGE.NS",
        "PHOENIXLTD.NS", "BRIGADE.NS", "ULTRACEMCO.NS", "GRASIM.NS", "AMBUJACEM.NS",
        "ACC.NS", "SHREECEM.NS", "DALBHARAT.NS", "JKCEMENT.NS", "RAMCOCEM.NS",
        "BHARTIARTL.NS", "INDUSTOWER.NS", "IDEA.NS", "HFCL.NS", "ADANIENT.NS",
        "ADANIPORTS.NS", "CONCOR.NS", "INDIGO.NS"
    ]
}

INDEX_NAMES = {"^NSEI": "NIFTY 50", "^NSEBANK": "BANK NIFTY", "^BSESN": "SENSEX"}
SECTOR_INDEX_TICKERS = list(set(idx_tkr for _, idx_tkr in GROUP_INDEX_MAP.values()))
ALL_TICKERS = list(set(SECTOR_INDEX_TICKERS + [t for grp in SECTOR_GROUPS.values() for t in grp]))



def calc_indicators(df, is_index=False):
    if df is None or len(df) < 30:
        return None
    df['Date'] = df.index.date
    df['Typical'] = (df['High'] + df['Low'] + df['Close']) / 3.0

    if is_index or df['Volume'].sum() == 0:
        df['VWAP'] = df['Typical']
        df['Vol_Ratio'] = 0.0
    else:
        df['VP'] = df['Typical'] * df['Volume']
        df['VWAP'] = df.groupby('Date')['VP'].cumsum() / df.groupby('Date')['Volume'].cumsum()
        df['Turnover'] = df['Close'] * df['Volume']
        df['Vol_Ratio'] = df['Turnover'] / df['Turnover'].rolling(20).mean()

    df['EMA20'] = df['Close'].ewm(span=20, adjust=False).mean()
    df['EMA20_Up'] = df['EMA20'] > df['EMA20'].shift(3)
    df['EMA20_Dn'] = df['EMA20'] < df['EMA20'].shift(3)

    high, low, close = df['High'], df['Low'], df['Close']
    plus_dm = np.where((high.diff() > -low.diff()) & (high.diff() > 0), high.diff(), 0.0)
    minus_dm = np.where((-low.diff() > high.diff()) & (-low.diff() > 0), -low.diff(), 0.0)
    tr = pd.concat([high - low, (high - close.shift(1)).abs(), (low - close.shift(1)).abs()], axis=1).max(axis=1)

    atr14 = tr.ewm(alpha=1/14, adjust=False).mean()
    plus_di = 100 * (pd.Series(plus_dm, index=df.index).ewm(alpha=1/14, adjust=False).mean() / atr14)
    minus_di = 100 * (pd.Series(minus_dm, index=df.index).ewm(alpha=1/14, adjust=False).mean() / atr14)
    dx = (abs(plus_di - minus_di) / (plus_di + minus_di).replace(0, np.nan)) * 100
    df['ADX'] = dx.ewm(alpha=1/14, adjust=False).mean()
    df['Plus_DI'] = plus_di
    df['Minus_DI'] = minus_di
    return df


@st.cache_data(ttl=55)
def fetch_and_scan(interval):
    data = yf.download(ALL_TICKERS, period="5d", interval=interval, group_by="ticker", progress=False, threads=True)
    
    sector_pct_lookup = {}
    for s_tkr in SECTOR_INDEX_TICKERS:
        try:
            sdf = data[s_tkr].dropna()
            if len(sdf) >= 2:
                sdf = sdf.copy()
                sdf['Date'] = sdf.index.date
                curr_p = float(sdf.iloc[-1]['Close'])
                last_day = sdf['Date'].iloc[-1]
                prev_days = sdf[sdf['Date'] < last_day]
                prev_close = float(prev_days.iloc[-1]['Close']) if len(prev_days) > 0 else float(sdf.iloc[0]['Open'])
                sector_pct_lookup[s_tkr] = ((curr_p - prev_close) / prev_close) * 100
        except Exception:
            sector_pct_lookup[s_tkr] = 0.0

    grouped_rows = {}
    ready_alerts = []

    for grp_name, tickers in SECTOR_GROUPS.items():
        rows = []
        for ticker in tickers:
            try:
                is_idx = ticker in INDEX_NAMES
                df = calc_indicators(data[ticker].dropna().copy(), is_index=is_idx)
                if df is None or len(df) < 5:
                    continue

                curr, prev = df.iloc[-1], df.iloc[-2]
                price = float(curr['Close'])

                if not is_idx and price < 50:
                    continue

                bar_ts = df.index[-1]
                bar_ts_ist = bar_ts.astimezone(IST) if bar_ts.tzinfo is not None else bar_ts
                bar_time = bar_ts_ist.time()
                candle_time_str = bar_ts_ist.strftime("%d-%b %H:%M")

                #if bar_time > dt_time(14, 30):
                # Replace: if bar_time > dt_time(14, 30):
is_live_market = dt_time(9, 15) <= now_ist_dt.time() <= dt_time(15, 30)
if is_live_market and bar_time > dt_time(14, 30):
    continue
 
                continue

                last_day = df['Date'].iloc[-1]
                today_df = df[df['Date'] == last_day]
                prev_days = df[df['Date'] < last_day]
                prev_close = float(prev_days.iloc[-1]['Close']) if len(prev_days) > 0 else float(today_df.iloc[0]['Open'])
                
                day_open = float(today_df.iloc[0]['Open'])
                day_high = float(today_df['High'].max())
                day_low = float(today_df['Low'].min())
                
                gap_pct = ((day_open - prev_close) / prev_close) * 100
                pct_chg = ((price - prev_close) / prev_close) * 100

                adx = float(curr['ADX'])
                adx_rising = adx > float(prev['ADX'])
                vol_ratio = float(curr['Vol_Ratio'])

                sym = INDEX_NAMES[ticker] if is_idx else ticker.replace(".NS", "")
                vol_str = "INDEX" if is_idx else f"{vol_ratio:.1f}x"

                recent = df.tail(25)
                sw_high, sw_low = float(recent['High'].max()), float(recent['Low'].min())
                sw_rng = sw_high - sw_low

                # MODE 1: MORNING ORB / OPEN=LOW-HIGH / GAP-TRAP ENGINE (09:20 - 10:15 IST)
                morning_triggered = False
                if dt_time(9, 20) <= bar_time <= dt_time(10, 15) and len(today_df) >= 2:
                    orb_high = float(today_df.iloc[0]['High'])
                    orb_low = float(today_df.iloc[0]['Low'])
                    
                    open_is_low = ((day_open - day_low) / day_open) <= 0.0025
                    open_is_high = ((day_high - day_open) / day_open) <= 0.0025
                    vol_ok = True if is_idx else (vol_ratio >= 2.0)

                    if (-0.85 <= gap_pct <= 1.2) and open_is_low and (price > orb_high) and (price > curr['VWAP']) and vol_ok:
                        tgt = sw_high + (sw_rng * 0.66)
                        sig = "ORB BUY CE (OPEN=LOW)" if is_idx else "ORB SHORT PE (OPEN=LOW)"
                        ready_alerts.append(f"{sym}:{sig}:{candle_time_str}")
                        rows.append({
                            "Stock": sym, "Candle Time": candle_time_str, "Price": round(price, 2), "Day %": round(pct_chg, 2),
                            "ADX": f"{adx:.1f} (ORB ↑)", "Vol": vol_str,
                            "Fib / ORB Zone": f"ORB > {orb_high:.1f}", "1.66 Target": round(tgt, 1),
                            "Action Signal": sig, "Side": "BULL", "Score": 4
                        })
                        morning_triggered = True

                    elif (-1.2 <= gap_pct <= 0.85) and open_is_high and (price < orb_low) and (price < curr['VWAP']) and vol_ok:
                        tgt = sw_low - (sw_rng * 0.66)
                        sig = "ORB BUY PE (OPEN=HIGH)" if is_idx else "ORB SHORT CE (OPEN=HIGH)"
                        ready_alerts.append(f"{sym}:{sig}:{candle_time_str}")
                        rows.append({
                            "Stock": sym, "Candle Time": candle_time_str, "Price": round(price, 2), "Day %": round(pct_chg, 2),
                            "ADX": f"{adx:.1f} (ORB ↓)", "Vol": vol_str,
                            "Fib / ORB Zone": f"ORB < {orb_low:.1f}", "1.66 Target": round(tgt, 1),
                            "Action Signal": sig, "Side": "BEAR", "Score": 4
                        })
                        morning_triggered = True

                    elif (gap_pct >= 1.5) and (price < day_open) and (price < curr['VWAP']) and vol_ok:
                        tgt = sw_low - (sw_rng * 0.66)
                        sig = "GAP-UP TRAP (SHORT CE)"
                        ready_alerts.append(f"{sym}:{sig}:{candle_time_str}")
                        rows.append({
                            "Stock": sym, "Candle Time": candle_time_str, "Price": round(price, 2), "Day %": round(pct_chg, 2),
                            "ADX": f"{adx:.1f} (TRAP ↓)", "Vol": vol_str,
                            "Fib / ORB Zone": f"Open {day_open:.1f}", "1.66 Target": round(tgt, 1),
                            "Action Signal": sig, "Side": "BEAR", "Score": 4
                        })
                        morning_triggered = True

                if morning_triggered:
                    continue

                # MODE 2: MASTER OPTION SELLER v6 PULLBACK ENGINE (10:00 - 14:30 IST)
                if bar_time < dt_time(10, 0):
                    continue

                vwap_ok_bull = True if is_idx else (price > curr['VWAP'])
                vwap_ok_bear = True if is_idx else (price < curr['VWAP'])
                dist_vwap = 0.0 if is_idx else (abs(price - curr['VWAP']) / curr['VWAP'] * 100)

                not_overextended_bear = True if is_idx else not (gap_pct < -0.85 and dist_vwap > 1.2)
                not_overextended_bull = True if is_idx else not (gap_pct > 0.85 and dist_vwap > 1.2)

                bull = vwap_ok_bull and not_overextended_bull and (price > curr['EMA20']) and curr['EMA20_Up'] and (adx >= 20) and (curr['Plus_DI'] > curr['Minus_DI'])
                bear = vwap_ok_bear and not_overextended_bear and (price < curr['EMA20']) and curr['EMA20_Dn'] and (adx >= 20) and (curr['Minus_DI'] > curr['Plus_DI'])

                dist_ema = abs(price - curr['EMA20']) / curr['EMA20'] * 100

                if bull:
                    z_top, z_bot = sw_high - (sw_rng * 0.382), sw_high - (sw_rng * 0.618)
                    tgt = sw_high + (sw_rng * 0.66)
                    ready_lbl = "BUY CE (READY)" if is_idx else "SHORT PE (READY)"
                    sig = ready_lbl if (dist_ema <= 0.65 and adx_rising) else ("BIG BUY (3x VOL)" if (not is_idx and vol_ratio >= 3.0) else "BULLISH (WAIT PB)")
                    score = 3 if "READY" in sig else (2 if "BIG" in sig else 1)
                    if score >= 2:
                        ready_alerts.append(f"{sym}:{sig}:{candle_time_str}")
                    rows.append({
                        "Stock": sym, "Candle Time": candle_time_str, "Price": round(price, 2), "Day %": round(pct_chg, 2),
                        "ADX": f"{adx:.1f} (BULL {'↑' if adx_rising else '↓'})", "Vol": vol_str,
                        "Fib / ORB Zone": f"{z_bot:.1f} - {z_top:.1f}", "1.66 Target": round(tgt, 1),
                        "Action Signal": sig, "Side": "BULL", "Score": score
                    })
                elif bear:
                    z_bot, z_top = sw_low + (sw_rng * 0.382), sw_low + (sw_rng * 0.618)
                    tgt = sw_low - (sw_rng * 0.66)
                    ready_lbl = "BUY PE (READY)" if is_idx else "SHORT CE (READY)"



                    ready_lbl = "BUY PE (READY)" if is_idx else "SHORT CE (READY)"
                    sig = ready_lbl if (dist_ema <= 0.65 and adx_rising) else ("BIG SELL (3x VOL)" if (not is_idx and vol_ratio >= 3.0) else "BEARISH (WAIT PB)")
                    score = 3 if "READY" in sig else (2 if "BIG" in sig else 1)
                    if score >= 2:
                        ready_alerts.append(f"{sym}:{sig}:{candle_time_str}")
                    rows.append({
                        "Stock": sym, "Candle Time": candle_time_str, "Price": round(price, 2), "Day %": round(pct_chg, 2),
                        "ADX": f"{adx:.1f} (BEAR {'↑' if adx_rising else '↓'})", "Vol": vol_str,
                        "Fib / ORB Zone": f"{z_bot:.1f} - {z_top:.1f}", "1.66 Target": round(tgt, 1),
                        "Action Signal": sig, "Side": "BEAR", "Score": score
                    })
            except Exception:
                continue

        if rows:
            gdf = pd.DataFrame(rows).sort_values(by=["Score", "Day %"], ascending=[False, False]).reset_index(drop=True)
            grouped_rows[grp_name] = gdf

    return sector_pct_lookup, grouped_rows, sorted(ready_alerts)


with st.spinner("Scanning ~215 Liquid NSE F&O Stocks & Indices..."):
    sector_pct_lookup, grouped_rows, ready_alerts = fetch_and_scan(tf_choice)

if "last_alerts" not in st.session_state:
    st.session_state.last_alerts = []

if sound_on and ready_alerts and ready_alerts != st.session_state.last_alerts:
    play_alarm()
    st.session_state.last_alerts = ready_alerts

any_shown = False
for grp_name, gdf in grouped_rows.items():
    if "Actionable Only" in show_mode:
        gdf = gdf[gdf["Score"] >= 2]
    if "Bullish" in mode_filter:
        gdf = gdf[gdf["Side"] == "BULL"]
    elif "Bearish" in mode_filter:
        gdf = gdf[gdf["Side"] == "BEAR"]

    if not gdf.empty:
        any_shown = True
        idx_label, idx_tkr = GROUP_INDEX_MAP.get(grp_name, ("NIFTY 50", "^NSEI"))
        sec_chg = sector_pct_lookup.get(idx_tkr, 0.0)

        if sec_chg >= 0:
            st.subheader(f"📌 {grp_name} — :green[{idx_label}: +{sec_chg:.2f}%]")
        else:
            st.subheader(f"📌 {grp_name} — :red[{idx_label}: {sec_chg:.2f}%]")

        st.dataframe(gdf.drop(columns=["Side", "Score"]), use_container_width=True, hide_index=True)

if not any_shown:
    st.info("No ORB, READY, or 3x Volume setups right now. Switch 'Display Filter' to 'All Trending' to see stocks waiting for pullback.")

if auto_ref:
    time.sleep(60)
    st.rerun()
