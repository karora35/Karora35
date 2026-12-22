import os
import re
import pandas as pd

JOURNAL_CSV = "mahakaal_trade_journal.csv"

def parse_icici_text_or_df(raw_text: str = "", uploaded_file=None) -> pd.DataFrame:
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
        # Split pasted browser text by each OPT-... contract occurrence
        chunks = re.split(r"(?=OPT-[A-Z0-9]+-\d{2}-[A-Z]{3}-\d{4}-\d+-(?:CE|PE))", raw_text.upper())
        for chunk in chunks:
            m = re.search(r"OPT-([A-Z0-9]+)-(\d{2}-[A-Z]{3}-\d{4})-(\d+)-(CE|PE)", chunk)
            if not m:
                continue
            m_date = re.search(r"(\d{2}-[A-Z]{3}-\d{4})", chunk.replace(m.group(2), ""))
            trade_date = m_date.group(1).title() if m_date else pd.Timestamp.now().strftime("%d-%b-%Y")

            side = "SELL" if re.search(r"\bSELL\b", chunk) else ("BUY" if re.search(r"\bBUY\b", chunk) else "")
            if not side:
                continue

            after_side = re.split(r"\b(?:BUY|SELL)\b", chunk, maxsplit=1)[-1]
            nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.?\d*", after_side)]
            if len(nums) >= 3:
                raw_legs.append({
                    "Date": trade_date,
                    "Symbol": m.group(1),
                    "Contract": f"{m.group(1)} {m.group(3)} {m.group(4)}",
                    "Side": side,
                    "Qty": int(nums[0]),
                    "Price": nums[2],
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
