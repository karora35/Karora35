import re
import numpy as np
import pandas as pd
import gspread
import streamlit as st

try:
    from rapidocr_onnxruntime import RapidOCR
    _OCR = RapidOCR()
except Exception:
    _OCR = None

COLS = [
    "Date", "Symbol", "Contract", "Qty", "Sell Price",
    "Buy Price", "Points", "Gross P&L", "Brokerage", "Net P&L", "Status"
]
ICICI_SYM_MAP = {"NIITEC": "COFORGE", "SHRTRA": "SHRIRAMFIN"}

def _get_sheet():
    info = dict(st.secrets["gcp_service_account"])
    if "private_key" in info:
        info["private_key"] = info["private_key"].replace("\\n", "\n")
    gc = gspread.service_account_from_dict(info)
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
    grouped = {}
    for x in legs:
        key = (x["date"], x["contract"])
        grouped.setdefault(key, {"BUY": [], "SELL": []})[x["side"]].append(x)
    paired = []
    for (dt_s, c), sides in grouped.items():
        for b, s in zip(sides["BUY"], sides["SELL"]):
            qty = min(b["qty"], s["qty"])
            pts = round(s["price"] - b["price"], 2)
            gross = round(pts * qty, 2)
            tot_b = b["brok"] + s["brok"]
            brok = round(tot_b if tot_b > 0 else 40.0, 2)
            net = round(gross - brok, 2)
            raw_sym = c.split("-")[1] if "-" in c else c.split()[0]
            sym = ICICI_SYM_MAP.get(raw_sym, raw_sym)
            paired.append({
                "Date": dt_s, "Symbol": sym, "Contract": c, "Qty": qty,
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

    if pil_image is not None:
        if _OCR is None:
            st.warning("⚠️ Add `rapidocr-onnxruntime` to `requirements.txt` for screenshot OCR, or upload ICICI CSV/Excel.")
            return pd.DataFrame()
        res, _ = _OCR(np.array(pil_image.convert("RGB")))
        if res:
            rows_by_y = {}
            for box, txt, _ in res:
                yc = sum(pt[1] for pt in box) / 4.0
                xc = box[0][0]
                bucket = next((k for k in rows_by_y if abs(k - yc) < 22), yc)
                rows_by_y.setdefault(bucket, []).append((xc, txt.strip()))
            for yc in sorted(rows_by_y):
                line = " ".join(t for _, t in sorted(rows_by_y[yc], key=lambda z: z[0]))
                m_c = re.search(r"(OPT-[A-Z0-9-]+)", line, re.I)
                m_d = re.search(r"(\d{1,2}-[A-Za-z]{3}-\d{4})", line)
                m_s = re.search(r"\b(Buy|Sell)\s+(\d+)\s+(?:[\d,.]+\s+)?([\d,.]+)", line, re.I)
                if m_c and m_d and m_s:
                    legs.append({
                        "contract": m_c.group(1).upper(), "date": m_d.group(1), "side": m_s.group(1).upper(),
                        "qty": int(m_s.group(2)), "price": float(m_s.group(3).replace(",", "")), "brok": 20.0,
                    })
    return _pair_legs(legs)
