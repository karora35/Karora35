import os
import re
import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image
import easyocr

JOURNAL_CSV = "mahakaal_trade_journal.csv"

@st.cache_resource
def load_ocr_reader():
    return easyocr.Reader(["en"], gpu=False)

def parse_icici_tradebook(pil_image: Image.Image) -> pd.DataFrame:
    reader = load_ocr_reader()
    w, h = pil_image.size
    upscaled = pil_image.convert("RGB").resize((int(w * 1.5), int(h * 1.5)), Image.LANCZOS)
    results = reader.readtext(np.array(upscaled))

    tokens = []
    for bbox, text, _ in results:
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        tokens.append({
            "x": sum(xs) / 4.0,
            "y": sum(ys) / 4.0,
            "text": text.strip(),
        })

    contract_re = re.compile(r"OPT-[A-Z0-9]+-\d{2}-[A-Z]{3}-\d{4}-\d+-(?:CE|PE)", re.I)
    anchors = [t for t in tokens if contract_re.search(t["text"])]
    anchors.sort(key=lambda a: a["y"])

    raw_legs = []
    date_re = re.compile(r"\d{2}-[A-Za-z]{3}-\d{4}")

    for idx, anchor in enumerate(anchors):
        y_min = (anchors[idx - 1]["y"] + anchor["y"]) / 2.0 if idx > 0 else anchor["y"] - 45
        y_max = (anchor["y"] + anchors[idx + 1]["y"]) / 2.0 if idx + 1 < len(anchors) else anchor["y"] + 45

        row_tokens = [t for t in tokens if y_min <= t["y"] <= y_max]
        row_tokens.sort(key=lambda t: t["x"])
        row_text = " ".join(t["text"] for t in row_tokens)

        m_contract = contract_re.search(anchor["text"])
        contract = m_contract.group(0).upper()
        parts = contract.split("-")
        symbol = parts[1]
        expiry = f"{parts[2]}-{parts[3]}-{parts[4]}"
        strike_type = f"{parts[5]} {parts[6]}"

        m_date = date_re.search(row_text)
        trade_date = m_date.group(0) if m_date else pd.Timestamp.now().strftime("%d-%b-%Y")

        side = ""
        if re.search(r"\bSell\b", row_text, re.I):
            side = "SELL"
        elif re.search(r"\bBuy\b", row_text, re.I):
            side = "BUY"
        if not side:
            continue

        side_tok = next((t for t in row_tokens if re.search(r"\b(?:Buy|Sell)\b", t["text"], re.I)), None)
        right_tokens = [t["text"] for t in row_tokens if side_tok and t["x"] > side_tok["x"]]
        nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.?\d*", " ".join(right_tokens))]

        if len(nums) >= 3:
            qty = int(nums[0])
            trade_price = nums[2]
            brokerage = nums[4] if len(nums) >= 5 else 20.0
            raw_legs.append({
                "Date": trade_date,
                "Symbol": symbol,
                "Contract": f"{symbol} {strike_type}",
                "Expiry": expiry,
                "Side": side,
                "Qty": qty,
                "Price": trade_price,
                "Brokerage": brokerage,
            })

    return pair_option_legs(pd.DataFrame(raw_legs))

def pair_option_legs(df_legs: pd.DataFrame) -> pd.DataFrame:
    if df_legs.empty:
        return pd.DataFrame()

    paired_rows = []
    for (t_date, contract, qty), grp in df_legs.groupby(["Date", "Contract", "Qty"], sort=False):
        sells = grp[grp["Side"] == "SELL"].to_dict("records")
        buys = grp[grp["Side"] == "BUY"].to_dict("records")
        pairs = min(len(sells), len(buys))

        for i in range(pairs):
            s, b = sells[i], buys[i]
            pts = round(s["Price"] - b["Price"], 2)
            gross_pnl = round(pts * qty, 2)
            brok = round(s["Brokerage"] + b["Brokerage"], 2)
            net_pnl = round(gross_pnl - brok, 2)
            paired_rows.append({
                "Date": t_date,
                "Symbol": s["Symbol"],
                "Contract": contract,
                "Qty": qty,
                "Sell Price": s["Price"],
                "Buy Price": b["Price"],
                "Points": pts,
                "Gross P&L": gross_pnl,
                "Brokerage": brok,
                "Net P&L": net_pnl,
                "Status": "WIN" if net_pnl > 0 else "LOSS",
            })

    return pd.DataFrame(paired_rows)

def save_to_journal(new_df: pd.DataFrame) -> pd.DataFrame:
    if os.path.exists(JOURNAL_CSV):
        existing = pd.read_csv(JOURNAL_CSV)
        combined = pd.concat([existing, new_df], ignore_index=True)
        combined.drop_duplicates(
            subset=["Date", "Contract", "Qty", "Sell Price", "Buy Price"], keep="last", inplace=True
        )
    else:
        combined = new_df.copy()
    combined.to_csv(JOURNAL_CSV, index=False)
    return combined

