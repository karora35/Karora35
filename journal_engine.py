import re
import numpy as np
import pandas as pd
import gspread
import streamlit as st
from google.oauth2.service_account import Credentials

try:
    from rapidocr_onnxruntime import RapidOCR
    _OCR = RapidOCR()
except Exception:
    _OCR = None

SCOPES = [
    "https://googleapis.com",
    "https://googleapis.com",
]
COLS = [
    "Date", "Symbol", "Contract", "Qty", "Sell Price",
    "Buy Price", "Points", "Gross P&L", "Brokerage", "Net P&L", "Status"
]

def _get_sheet():
    info = dict(st.secrets["gcp_service_account"])
    creds = Credentials.from_service_account_info(info, scopes=SCOPES)
    gc = gspread.authorize(creds)
    return gc.open("MAHAKAAL_Trade_Journal").sheet1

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

def _pair_legs(legs: list) -> pd.DataFrame:
    buys = [x for x in legs if x["side"] == "BUY"]
    sells = [x for x in legs if x["side"] == "SELL"]
    paired = []
    for b, s in zip(buys, sells):
        qty = min(b["qty"], s["qty"])
        pts = round(s["price"] - b["price"], 2)
        gross = round(pts * qty, 2)
        tot_b = b["brok"] + s["brok"]
        brok = round(tot_b if tot_b > 0 else 40.0, 2)
        net = round(gross - brok, 2)
        c = b["contract"]
        sym = c.split("-")[1] if "-" in c else c.split()[0]
        paired.append({
            "Date": b["date"], "Symbol": sym, "Contract": c, "Qty": qty,
            "Buy Price": b["price"], "Sell Price": s["price"], "Points": pts,
            "Gross P&L": gross, "Brokerage": brok, "Net P&L": net,
            "Status": "WIN" if net > 0 else "LOSS",
        })
    return pd.DataFrame(paired)

def parse_icici_any(pil_image=None, uploaded_file=None) -> pd.DataFrame:
    legs = []
    if uploaded_file is not None:
        is_csv = uploaded_file.name.lower().endswith(".csv")
        raw_df = pd.read_csv(uploaded_file) if is_csv else pd.read_excel(uploaded_file)
        raw_df.columns = [str(c).strip().lower() for c in raw_df.columns]
        for _, r in raw_df.iterrows():
            txt = " ".join(str(v) for v in r.values)
            side = "BUY" if re.search(r"\bBUY\b", txt, re.I) else ("SELL" if re.search(r"\bSELL\b", txt, re.I) else "")
            if not side:
                continue
            c_col = [c for c in raw_df.columns if any(k in c for k in ("contract", "scrip", "descriptor"))]
            d_col = [c for c in raw_df.columns if "date" in c]
            q_col = [c for c in raw_df.columns if "qty" in c or "quantity" in c]
            p_col = [c for c in raw_df.columns if "price" in c or "rate" in c]
            b_col = [c for c in raw_df.columns if "brok" in c]
            contract = str(r[c_col[0]]) if c_col else "OPT"
            date_s = str(r[d_col[0]]) if d_col else ""
            qty = int(float(r[q_col[0]])) if q_col else 0
            price = float(r[p_col[0]]) if p_col else 0.0
            brok = float(r[b_col[0]] or 0) if b_col else 0.0
            if qty > 0 and price > 0:
                legs.append({"date": date_s, "contract": contract.strip(), "side": side, "qty": qty, "price": price, "brok": brok})
        return _pair_legs(legs)

    if pil_image is not None and _OCR is not None:
        res, _ = _OCR(np.array(pil_image.convert("RGB")))
        if res:
            text = " ".join([item[1] for item in res])
            pat = re.compile(r"(OPT-[A-Z0-9-]+).*?(\d{1,2}-[A-Za-z]{3}-\d{4}).*?(Buy|Sell)\s+(\d+)\s+[\d,.]+\s+([\d,.]+)", re.I)
            for m in pat.finditer(text):
                legs.append({
                    "contract": m.group(1).upper(), "date": m.group(2), "side": m.group(3).upper(),
                    "qty": int(m.group(4)), "price": float(m.group(5).replace(",", "")), "brok": 0.0,
                })
    return _pair_legs(legs)
