import io
import os
import re
import requests
import pandas as pd
from PIL import Image

JOURNAL_CSV = "mahakaal_trade_journal.csv"

def ocr_image_to_text(pil_image: Image.Image) -> str:
    img = pil_image.convert("RGB")
    if img.width > 1600:
        ratio = 1600 / img.width
        img = img.resize((1600, int(img.height * ratio)), Image.LANCZOS)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    buf.seek(0)

    api_url = "https://" + "api.ocr.space/parse/image"
    try:
        resp = requests.post(
            api_url,
            files={"file": ("tradebook.jpg", buf, "image/jpeg")},
            data={"apikey": "helloworld", "OCREngine": "2", "isTable": "true"},
            timeout=25,
        )
        data = resp.json()
        parsed = data.get("ParsedResults", [])
        return "\n".join(p.get("ParsedText", "") for p in parsed)
    except Exception:
        return ""

def parse_icici_any(pil_image=None, raw_text: str = "", uploaded_file=None) -> pd.DataFrame:
    if pil_image is not None:
        raw_text = ocr_image_to_text(pil_image)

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

    elif raw_text.strip():
        upper_txt = raw_text.upper()
        # 1. Extract every OPT-... contract in top-to-bottom order
        contracts = re.findall(r"OPT-([A-Z0-9]+)-(\d{2}-[A-Z]{3}-\d{4})-(\d+)-(CE|PE)", upper_txt)
        # 2. Extract every standalone Buy/Sell action in top-to-bottom order
        sides = re.findall(r"\b(BUY|SELL)\b", upper_txt)
        # 3. Extract trade date (excluding contract expiry dates)
        txt_no_exp = re.sub(r"OPT-[A-Z0-9]+-\d{2}-[A-Z]{3}-\d{4}-\d+-(?:CE|PE)(?:-[A-Z])?", "", upper_txt)
        dates = re.findall(r"\b(\d{2}-[A-Z]{3}-\d{4})\b", txt_no_exp)
        default_date = dates[0].title() if dates else pd.Timestamp.now().strftime("%d-%b-%Y")

        # Parse line-by-line where each row has Qty, LTP, Trade Price, Trade Value, Brokerage
        row_nums = []
        for line in txt_no_exp.splitlines():
            if "TOTAL" in line:
                continue
            cleaned_line = re.sub(r"\b\d{2}-[A-Z]{3}-\d{4}\b", "", line)
            nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.\d+|\b\d{2,4}\b", cleaned_line)]
            # A valid ICICI trade row has at least Qty (int) + 3 decimal prices (LTP, Trade Price, Trade Value)
            if len(nums) >= 4 and nums[0] >= 10:
                row_nums.append(nums)

        n_rows = min(len(contracts), len(sides), len(row_nums))
        for i in range(n_rows):
            sym, _, strike, opt_type = contracts[i]
            nums = row_nums[i]
            qty = int(nums[0])
            price = nums[2]
            if len(nums) >= 4 and nums[3] > 0 and price > 0:
                exp_qty = round(nums[3] / price)
                if exp_qty > 0 and abs(exp_qty * price - nums[3]) < 1.0:
                    qty = int(exp_qty)
            t_date = dates[i].title() if i < len(dates) else default_date
            raw_legs.append({
                "Date": t_date,
                "Symbol": sym,
                "Contract": f"{sym} {strike} {opt_type}",
                "Side": sides[i],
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

def save_to_journal(new_df: pd.DataFrame) -> pd.DataFrame:
    if os.path.exists(JOURNAL_CSV):
        existing = pd.read_csv(JOURNAL_CSV)
        combined = pd.concat([existing, new_df], ignore_index=True)
        combined.drop_duplicates(subset=["Date", "Contract", "Qty", "Sell Price", "Buy Price"], keep="last", inplace=True)
    else:
        combined = new_df.copy()
    combined.to_csv(JOURNAL_CSV, index=False)
    return combined
