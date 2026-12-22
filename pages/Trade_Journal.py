import io
import os
import pandas as pd
import streamlit as st
from PIL import Image
from streamlit_paste_button import paste_image_button
from journal_engine import JOURNAL_CSV, parse_icici_tradebook, save_to_journal

st.set_page_config(page_title="MAHAKAAL Trade Journal", layout="wide")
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
        st.warning("Could not detect complete Buy/Sell pairs. Ensure Contract, Action, Qty, and Trade Price are visible.")
    else:
        st.success(f"Extracted {len(parsed_df)} completed option trades! Edit any cell below if needed:")
        edited_df = st.data_editor(parsed_df, num_rows="dynamic", use_container_width=True)

        edited_df["Points"] = (edited_df["Sell Price"] - edited_df["Buy Price"]).round(2)
        edited_df["Gross P&L"] = (edited_df["Points"] * edited_df["Qty"]).round(2)
        edited_df["Net P&L"] = (edited_df["Gross P&L"] - edited_df["Brokerage"]).round(2)

        gross_sum = edited_df["Gross P&L"].sum()
        net_sum = edited_df["Net P&L"].sum()
        trade_count = len(edited_df)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Gross P&L", f"₹{gross_sum:,.2f}")
        m2.metric("Net P&L (After Brok)", f"₹{net_sum:,.2f}")
        m3.metric(
            "Legs Closed",
            f"{trade_count}",
            delta="Over Max 2 Rule!" if trade_count > 2 else "Within Limit",
            delta_color="inverse" if trade_count > 2 else "normal",
        )
        m4.metric("Win Rate", f"{(edited_df['Net P&L'] > 0).mean() * 100:.0f}%")

        if st.button("💾 Save Trades to Journal", type="primary"):
            save_to_journal(edited_df)
            st.toast("Saved to mahakaal_trade_journal.csv!")

st.divider()
st.markdown("### 📊 Saved Journal Log")
if os.path.exists(JOURNAL_CSV):
    hist_df = pd.read_csv(JOURNAL_CSV)
    st.dataframe(hist_df, use_container_width=True)
    st.download_button("⬇️ Export Journal CSV", hist_df.to_csv(index=False), file_name=JOURNAL_CSV, mime="text/csv")
else:
    st.info("No saved trades yet. Paste your first screenshot above to start tracking.")
