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
    img_np = np.array(pil_image.convert("RGB"))
    results = reader.readtext(img_np)

    # Sort detected text blocks top-to-bottom, then left-to-right
    results.sort(key=lambda r: (round(r[0][0][1] / 18), r[0][0][0]))

    # Group tokens into visual rows based on Y-coordinate proximity
    rows, current_row, last_y = [], [], None
    for bbox, text, _ in results:
        y_top = bbox[0][1]
        if last_y is None or abs(y_top - last_y) <= 22:
            current_row.append((bbox[0][0], text.strip()))
        else:
            current_row.sort(key=lambda x: x[0])
            rows.append(" ".join(t for _, t in current_row))
            current_row = [(bbox[0][0], text.strip())]
        last_y = y_top
    if current_row:
        current_row.sort(key=lambda x: x[0])
        rows.append(" ".join(t for _, t in current_row))

    # Merge wrapped contract lines and extract structured fields
    raw_legs = []
    contract_re = re.compile(r"(OPT-[A-Z0-9]+-\d{2}-[A-Z]{3}-\d{4}-\d+-(?:CE|PE))", re.I)
    date_re = re.compile(r"(\d{2}-[A-Za-z]{3}-\d{4})")

    for line in rows:
        m_contract = contract_re.search(line)
        if not m_contract:
            continue
        contract = m_contract.group(1).upper()
        parts = contract.split("-")
        symbol = parts[1]
        expiry = f"{parts[2]}-{parts[3]}-{parts[4]}"
        strike_type = f"{parts[5]} {parts[6]}"

        m_date = date_re.search(line)
        trade_date = m_date.group(1) if m_date else pd.Timestamp.now().strftime("%d-%b-%Y")

        side = "SELL" if re.search(r"\bSell\b", line, re.I) else ("BUY" if re.search(r"\bBuy\b", line, re.I) else "")
        if not side:
            continue

        # Extract numeric tokens after the Buy/Sell keyword
        after_side = re.split(r"\b(?:Buy|Sell)\b", line, maxsplit=1, flags=re.I)[-1]
        nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.?\d*", after_side)]
        if len(nums) >= 3:
            qty = int(nums[0])
            # ICICI columns: Qty | LTP | Trade Price | Trade Value | Brokerage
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




import io
from PIL import Image
from streamlit_paste_button import paste_image_button
from journal_engine import JOURNAL_CSV, parse_icici_tradebook, save_to_journal

def render_trade_journal_tab():
    st.subheader("📸 Auto-OCR Trade Journal & Discipline Tracker")
    col1, col2 = st.columns([1, 1])

    with col1:
        paste_res = paste_image_button("📋 Paste Tradebook Screenshot (Ctrl+V)", key="paste_tb")
    with col2:
        uploaded_file = st.file_uploader("Or Upload Screenshot (PNG/JPG)", type=["png", "jpg", "jpeg"])

    img = None
    if paste_res.image_data is not None:
        img = paste_res.image_data
    elif uploaded_file is not None:
        img = Image.open(uploaded_file)

    if img is not None:
        st.image(img, caption="Uploaded Trade Book", use_container_width=True)
        with st.spinner("Reading contracts, prices & calculating P&L..."):
            parsed_df = parse_icici_tradebook(img)

        if parsed_df.empty:
            st.warning("Could not detect complete Buy/Sell pairs. Ensure the Contract, Action, Qty, and Trade Price columns are visible.")
        else:
            st.success(f"Extracted {len(parsed_df)} completed option trades! Edit any cell below if needed before saving:")
            edited_df = st.data_editor(parsed_df, num_rows="dynamic", use_container_width=True)

            # Recompute P&L dynamically in case you tweaked a price cell
            edited_df["Points"] = (edited_df["Sell Price"] - edited_df["Buy Price"]).round(2)
            edited_df["Gross P&L"] = (edited_df["Points"] * edited_df["Qty"]).round(2)
            edited_df["Net P&L"] = (edited_df["Gross P&L"] - edited_df["Brokerage"]).round(2)

            gross_sum = edited_df["Gross P&L"].sum()
            net_sum = edited_df["Net P&L"].sum()
            trade_count = len(edited_df)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Gross P&L", f"₹{gross_sum:,.2f}")
            m2.metric("Net P&L (After Brok)", f"₹{net_sum:,.2f}")
            m3.metric("Legs Closed", f"{trade_count}", delta="Over Max 2 Rule!" if trade_count > 2 else "Within Limit", delta_color="inverse" if trade_count > 2 else "normal")
            m4.metric("Win Rate", f"{(edited_df['Net P&L'] > 0).mean() * 100:.0f}%")

            if st.button("💾 Save Trades to Permanent Journal", type="primary"):
                save_to_journal(edited_df)
                st.toast("Saved to mahakaal_trade_journal.csv!")

    st.divider()
    st.markdown("### 📊 Historical Journal Log")
    if os.path.exists(JOURNAL_CSV):
        hist_df = pd.read_csv(JOURNAL_CSV)
        st.dataframe(hist_df, use_container_width=True)
        st.download_button("⬇️ Export Journal CSV", hist_df.to_csv(index=False), file_name=JOURNAL_CSV, mime="text/csv")
    else:
        st.info("No saved trades yet. Paste your first screenshot above to start tracking.")
