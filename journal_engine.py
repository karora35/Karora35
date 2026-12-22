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

def detect_pill_side(img_np: np.ndarray, y_min: float, y_max: float, x_left: float, x_right: float) -> str:
    h, w, _ = img_np.shape
    y1, y2 = max(0, int(y_min)), min(h, int(y_max))
    x1, x2 = max(0, int(x_left)), min(w, int(x_right))
    if y2 <= y1 or x2 <= x1:
        return ""
    crop = img_np[y1:y2, x1:x2].astype(int)
    r, g, b = crop[:, :, 0], crop[:, :, 1], crop[:, :, 2]
    green_px = np.sum((g - r > 20) & (g - b > 15))
    red_px = np.sum((r - g > 20) & (r - b > 15))
    if green_px > red_px and green_px > 10:
        return "BUY"
    if red_px > green_px and red_px > 10:
        return "SELL"
    return ""

def parse_icici_tradebook(pil_image: Image.Image) -> pd.DataFrame:
    reader = load_ocr_reader()
    w, h = pil_image.size
    scale = 2.0 if w < 1400 else 1.5
    upscaled = pil_image.convert("RGB").resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    img_np = np.array(upscaled)
    results = reader.readtext(img_np)

    tokens = []
    for bbox, text, _ in results:
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        tokens.append({
            "x": sum(xs) / 4.0,
            "y": sum(ys) / 4.0,
            "x_min": min(xs),
            "x_max": max(xs),
            "text": text.strip(),
        })

    # Match any left-column anchor starting with OPT- (even if OCR splits the rest of the string)
    anchor_re = re.compile(r"^OPT[\s\-_\.]", re.I)
    anchors = [t for t in tokens if anchor_re.search(t["text"]) and t["x_min"] < img_np.shape[1] * 0.25]
    anchors.sort(key=lambda a: a["y"])

    raw_legs = []
    debug_rows = []
    date_re = re.compile(r"\d{2}[\s\-_\.][A-Za-z]{3}[\s\-_\.]\d{4}")

    for idx, anchor in enumerate(anchors):
        y_min = (anchors[idx - 1]["y"] + anchor["y"]) / 2.0 if idx > 0 else max(0, anchor["y"] - 55)
        y_max = (anchor["y"] + anchors[idx + 1]["y"]) / 2.0 if idx + 1 < len(anchors) else min(img_np.shape[0], anchor["y"] + 55)

        row_tokens = [t for t in tokens if y_min <= t["y"] <= y_max]
        row_tokens.sort(key=lambda t: t["x"])
        row_text = " ".join(t["text"] for t in row_tokens)
        debug_rows.append(row_text)

        # Clean common OCR swaps in contract name (O->0 in strike/year)
        clean_row = row_text.upper()
        m_contract = re.search(
            r"OPT[\s\-_\.]+([A-Z0-9]+)[\s\-_\.]+(\d{2}[\s\-_\.]+[A-Z]{3}[\s\-_\.]+[0-9O]{4})[\s\-_\.]+([0-9O]+)[\s\-_\.]+(CE|PE)",
            clean_row,
        )
        if not m_contract:
            continue

        symbol = m_contract.group(1)
        expiry = re.sub(r"[\s_\.]+", "-", m_contract.group(2)).replace("O", "0")
        strike = m_contract.group(3).replace("O", "0")
        opt_type = m_contract.group(4)
        strike_type = f"{strike} {opt_type}"

        m_date = date_re.search(row_text)
        trade_date = re.sub(r"[\s_\.]+", "-", m_date.group(0)) if m_date else pd.Timestamp.now().strftime("%d-%b-%Y")

        side = ""
        if re.search(r"\bSell\b", row_text, re.I):
            side = "SELL"
        elif re.search(r"\bBuy\b", row_text, re.I):
            side = "BUY"

        date_tok = next((t for t in row_tokens if date_re.search(t["text"])), None)
        if not side and date_tok:
            side = detect_pill_side(img_np, y_min, y_max, date_tok["x_max"], date_tok["x_max"] + 260)
        if not side:
            continue

        cutoff_x = date_tok["x_max"] if date_tok else anchor["x_max"]
        right_tokens = [t["text"] for t in row_tokens if t["x"] > cutoff_x]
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

    paired_df = pair_option_legs(pd.DataFrame(raw_legs))
    if paired_df.empty:
        with st.expander("🔍 OCR Debug Log (Click to see what OCR read)"):
            st.write("Anchors found:", len(anchors))
            st.write("Extracted single legs:", raw_legs)
            st.write("Raw OCR rows:", debug_rows)
    return paired_df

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
