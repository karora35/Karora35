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

def clean_ocr_num(tok: str) -> str:
    return (
        tok.replace(",", "")
        .replace("O", "0").replace("o", "0")
        .replace("C", "0").replace("c", "0")
        .replace("s", "5").replace("S", "5")
        .replace("I", "1").replace("l", "1")
    )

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

    anchors = [t for t in tokens if re.search(r"OPT[\s\-_\.]", t["text"], re.I) and t["x_min"] < img_np.shape[1] * 0.30]
    anchors.sort(key=lambda a: a["y"])

    # Compute median vertical distance between consecutive rows dynamically
    gaps = [anchors[i + 1]["y"] - anchors[i]["y"] for i in range(len(anchors) - 1) if anchors[i + 1]["y"] - anchors[i]["y"] > 15]
    row_pitch = float(np.median(gaps)) if gaps else 65.0

    raw_legs = []
    debug_rows = []
    date_re = re.compile(r"(\d{2})[\s\-_\.]*([A-Za-z]{3})[\s\-_\.]*(\d{4})")
    contract_re = re.compile(
        r"OPT[\s\-_\.]*([A-Z0-9]+)[\s\-_\.]*(\d{2}[\s\-_\.]*[A-Z]{3}[\s\-_\.]*[0-9OC]{4})[\s\-_\.]*([0-9OCS]+)[\s\-_\.]*(CE|PE)",
        re.I,
    )

    for idx, anchor in enumerate(anchors):
        up_gap = (anchor["y"] - anchors[idx - 1]["y"]) * 0.45 if idx > 0 else row_pitch * 0.45
        dn_gap = (anchors[idx + 1]["y"] - anchor["y"]) * 0.45 if idx + 1 < len(anchors) else row_pitch * 0.45
        y_min = max(0, anchor["y"] - min(up_gap, row_pitch * 0.48))
        y_max = min(img_np.shape[0], anchor["y"] + min(dn_gap, row_pitch * 0.48))

        row_tokens = [t for t in tokens if y_min <= t["y"] <= y_max]
        row_tokens.sort(key=lambda t: t["x"])
        row_text = " ".join(t["text"] for t in row_tokens)
        debug_rows.append(row_text)

        m_contract = contract_re.search(row_text.upper())
        if not m_contract:
            continue

        symbol = m_contract.group(1)
        expiry = clean_ocr_num(re.sub(r"[\s_\.]+", "-", m_contract.group(2)))
        strike = clean_ocr_num(m_contract.group(3))
        opt_type = m_contract.group(4)
        strike_type = f"{strike} {opt_type}"

        right_of_contract = [t for t in row_tokens if t["x"] > anchor["x_max"] - 10]
        right_str = " ".join(t["text"] for t in right_of_contract)

        m_date = date_re.search(right_str)
        trade_date = f"{m_date.group(1)}-{m_date.group(2).capitalize()}-{m_date.group(3)}" if m_date else pd.Timestamp.now().strftime("%d-%b-%Y")

        side = ""
        if re.search(r"\bSell\b", right_str, re.I):
            side = "SELL"
        elif re.search(r"\bBuy\b", right_str, re.I):
            side = "BUY"

        date_tok = next((t for t in right_of_contract if date_re.search(t["text"])), None)
        if not side and date_tok:
            side = detect_pill_side(img_np, y_min, y_max, date_tok["x_max"], date_tok["x_max"] + 260)
        if not side:
            continue

        cutoff_x = date_tok["x_max"] if date_tok else anchor["x_max"]
        num_tokens = [t["text"] for t in row_tokens if t["x"] > cutoff_x]
        raw_nums = re.findall(r"[0-9OCcSs][0-9OCcSs,\.]*", " ".join(num_tokens))
        nums = []
        for rn in raw_nums:
            cleaned = clean_ocr_num(rn)
            try:
                nums.append(float(cleaned))
            except ValueError:
                pass

        if len(nums) >= 4:
            qty = int(round(nums[0]))
            trade_price = nums[2]
            trade_value = nums[3]
            brokerage = nums[4] if len(nums) >= 5 else 20.0

            if trade_value > 0 and trade_price > 0:
                expected_qty = round(trade_value / trade_price)
                if expected_qty > 0 and abs(expected_qty * trade_price - trade_value) < 1.0 and qty != expected_qty:
                    qty = int(expected_qty)
                elif qty > 0:
                    expected_price = round(trade_value / qty, 2)
                    if abs(qty * expected_price - trade_value) < 1.0 and abs(trade_price - expected_price) > 0.05:
                        trade_price = expected_price

            raw_legs.append({
                "Date": trade_date,
                "Symbol": symbol,
                "Contract": f"{symbol} {strike_type}",
                "Expiry": expiry,
                "Side": side,
                "Qty": qty,
                "Price": round(trade_price, 2),
                "Brokerage": round(brokerage, 2),
            })

    paired_df = pair_option_legs(pd.DataFrame(raw_legs))
    if paired_df.empty:
        with st.expander("🔍 OCR Debug Log"):
            st.write("Row pitch:", row_pitch, "| Anchors:", len(anchors))
            st.write("Single legs:", raw_legs)
            st.write("Raw rows:", debug_rows)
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
