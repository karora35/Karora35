import io
import os
import re
import requests
import pandas as pd
import streamlit as st
from PIL import Image
import gspread
from google.oauth2.service_account import Credentials

JOURNAL_CSV = "mahakaal_trade_journal.csv"
SCOPES = gspread.auth.DEFAULT_SCOPES



def get_single_worksheet():
    if "gcp_service_account" not in st.secrets or "sheet_url" not in st.secrets:
        return None
    creds = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=SCOPES)
    client = gspread.authorize(creds)
    return client.open_by_url(st.secrets["sheet_url"]).sheet1

def load_journal() -> pd.DataFrame:
    try:
        ws = get_single_worksheet()
        if ws is not None:
            values = ws.get_all_values()
            if len(values) <= 1 or "Date" not in values[0]:
                return pd.DataFrame()
            df = pd.DataFrame(values[1:], columns=values[0])
            for col in ["Qty", "Sell Price", "Buy Price", "Points", "Gross P&L", "Brokerage", "Net P&L"]:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors="coerce")
            return df
    except Exception as e:
        st.warning(f"Google Sheet sync warning: {e}")
    return pd.read_csv(JOURNAL_CSV) if os.path.exists(JOURNAL_CSV) else pd.DataFrame()



def save_to_journal(new_df: pd.DataFrame) -> pd.DataFrame:
    existing = load_journal()
    if not existing.empty:
        combined = pd.concat([existing, new_df], ignore_index=True)
        combined.drop_duplicates(
            subset=["Date", "Contract", "Qty", "Sell Price", "Buy Price"], keep="last", inplace=True
        )
    else:
        combined = new_df.copy()

    combined["_dt"] = pd.to_datetime(combined["Date"], format="%d-%b-%Y", errors="coerce")
    combined.sort_values(by=["_dt", "Contract"], ascending=[True, True], inplace=True)
    combined.drop(columns=["_dt"], inplace=True)

    try:
        ws = get_single_worksheet()
        if ws is not None:
            ws.clear()
            ws.update([combined.columns.values.tolist()] + combined.fillna("").values.tolist())
            return combined
    except Exception as e:
        st.error(f"Could not write to Google Sheet: {e}")

    combined.to_csv(JOURNAL_CSV, index=False)
    return combined

def ocr_image_to_words(pil_image: Image.Image) -> list:
    img = pil_image.convert("RGB")
    if img.width > 1600:
        ratio = 1600 / img.width
        img = img.resize((1600, int(img.height * ratio)), Image.LANCZOS)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    buf.seek(0)

    api_url = "https://" + "api.ocr.space/parse/image"
    try:
        resp = requests.post(
            api_url,
            files={"file": ("tradebook.jpg", buf, "image/jpeg")},
            data={"apikey": "helloworld", "OCREngine": "2", "isOverlayRequired": "true"},
            timeout=25,
        )
        data = resp.json()
        words = []
        for page in data.get("ParsedResults", []):
            for line in page.get("TextOverlay", {}).get("Lines", []):
                for w in line.get("Words", []):
                    words.append({
                        "text": w.get("WordText", "").strip(),
                        "x": float(w.get("Left", 0)),
                        "y": float(w.get("Top", 0)) + float(w.get("Height", 0)) / 2.0,
                    })
        return words
    except Exception:
        return []

def parse_icici_any(pil_image=None, raw_text: str = "", uploaded_file=None) -> pd.DataFrame:
    raw_legs = []

    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file) if uploaded_file.name.endswith(".csv") else pd.read_excel(uploaded_file)
        df.columns = [str(c).strip() for c in df.columns]
        for _, row in df.iterrows():
            contract_raw = str(row.get("Contract", row.get("Stock", ""))).upper()
            m = re.search(r"OPT-([A-Z0-9]+)-(\d{2}-[A-Z]{3}-\d{4})-(\d+)-(CE|PE)", contract_raw)
            if not m:
                continue
            side_raw = str(row.get("Action", row.get("Buy/Sell", ""))).upper()
            side = "SELL" if "SELL" in side_raw else ("BUY" if "BUY" in side_raw else "")
            if not side:
                continue
            raw_legs.append({
                "Date": str(row.get("Trade Date", row.get("Date", pd.Timestamp.now().strftime("%d-%b-%Y")))).strip(),
                "Symbol": m.group(1),
                "Contract": f"{m.group(1)} {m.group(3)} {m.group(4)}",
                "Side": side,
                "Qty": int(float(str(row.get("Qty", row.get("Quantity", 0))).replace(",", ""))),
                "Price": float(str(row.get("Trade Price", row.get("Price", 0))).replace(",", "")),
                "Brokerage": float(str(row.get("Brokerage", 20.0)).replace(",", "")),
            })

    elif pil_image is not None:
        words = ocr_image_to_words(pil_image)
        anchors = [w for w in words if re.search(r"OPT-[A-Z0-9]+-\d{2}-[A-Z]{3}-\d{4}-\d+-(?:CE|PE)", w["text"], re.I)]
        anchors.sort(key=lambda a: a["y"])

        for idx, anchor in enumerate(anchors):
                        y_min = ((anchors[idx - 1]["y"] + anchor["y"]) / 2.0 - 6) if idx > 0 else anchor["y"] - 40
            y_max = ((anchor["y"] + anchors[idx + 1]["y"]) / 2.0 + 6) if idx + 1 < len(anchors) else anchor["y"] + 40


            row_words = [w for w in words if y_min <= w["y"] <= y_max]
            row_words.sort(key=lambda w: w["x"])
            row_str = " ".join(w["text"] for w in row_words).upper()

            m = re.search(r"OPT-([A-Z0-9]+)-(\d{2}-[A-Z]{3}-\d{4})-(\d+)-(CE|PE)", row_str)
            if not m:
                continue

            no_contract = row_str.replace(m.group(0), "")
            m_date = re.search(r"\b(\d{2}-[A-Z]{3}-\d{4})\b", no_contract)
            trade_date = m_date.group(1).title() if m_date else pd.Timestamp.now().strftime("%d-%b-%Y")

            side = "SELL" if re.search(r"\bSELL\b", no_contract) else ("BUY" if re.search(r"\bBUY\b", no_contract) else "")
            if not side:
                continue

            after_side = re.split(r"\b(?:BUY|SELL)\b", no_contract, maxsplit=1)[-1]
            nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.?\d*", after_side)]
            if len(nums) >= 3:
                qty = int(nums[0])
                price = nums[2]
                if len(nums) >= 4 and nums[3] > 0 and price > 0:
                    exp_qty = round(nums[3] / price)
                    if exp_qty > 0 and abs(exp_qty * price - nums[3]) < 1.0:
                        qty = int(exp_qty)
                raw_legs.append({
                    "Date": trade_date,
                    "Symbol": m.group(1),
                    "Contract": f"{m.group(1)} {m.group(3)} {m.group(4)}",
                    "Side": side,
                    "Qty": qty,
                    "Price": price,
                    "Brokerage": nums[4] if len(nums) >= 5 else 20.0,
                })

    return pair_option_legs(pd.DataFrame(raw_legs))

def pair_option_legs(df_legs: pd.DataFrame) -> pd.DataFrame:
    if df_legs.empty:
        return pd.DataFrame()
    paired_rows = []
    for (t_date, contract, qty), grp in df_legs.groupby(["Date", "Contract", "Qty"], sort=False):
        sells = grp[grp["Side"] == "SELL"].to_dict("records")
        buys = grp[grp["Side"] == "BUY"].to_dict("records")
        for i in range(min(len(sells), len(buys))):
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
