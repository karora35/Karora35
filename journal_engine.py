def parse_icici_tradebook(pil_image: Image.Image) -> pd.DataFrame:
    reader = load_ocr_reader()
    # Upscale 1.5x so small pills like "Buy" / "Sell" and decimals read cleanly
    w, h = pil_image.size
    upscaled = pil_image.convert("RGB").resize((int(w * 1.5), int(h * 1.5)), Image.LANCZOS)
    results = reader.readtext(np.array(upscaled))

    # Store each OCR token with its center X, center Y, and height
    tokens = []
    for bbox, text, _ in results:
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        tokens.append({
            "x": sum(xs) / 4.0,
            "y": sum(ys) / 4.0,
            "h": max(ys) - min(ys),
            "text": text.strip(),
        })

    # Find every OPT-... contract anchor on the left side of the table
    contract_re = re.compile(r"OPT-[A-Z0-9]+-\d{2}-[A-Z]{3}-\d{4}-\d+-(?:CE|PE)", re.I)
    anchors = [t for t in tokens if contract_re.search(t["text"])]
    anchors.sort(key=lambda a: a["y"])

    raw_legs = []
    date_re = re.compile(r"\d{2}-[A-Za-z]{3}-\d{4}")

    for idx, anchor in enumerate(anchors):
        # Define vertical band halfway to the previous and next contract row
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

        # Take tokens strictly to the right of the Buy/Sell pill
        side_tok = next((t for t in row_tokens if re.search(r"\b(?:Buy|Sell)\b", t["text"], re.I)), None)
        right_tokens = [t["text"] for t in row_tokens if side_tok and t["x"] > side_tok["x"]]
        nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.?\d*", " ".join(right_tokens))]

        if len(nums) >= 3:
            qty = int(nums[0])
            # ICICI columns: [0]=Qty, [1]=LTP, [2]=Trade Price, [3]=Trade Value, [4]=Brokerage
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
