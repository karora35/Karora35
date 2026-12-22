def detect_pill_side(img_np: np.ndarray, y_min: float, y_max: float, x_left: float, x_right: float) -> str:
    h, w, _ = img_np.shape
    y1, y2 = max(0, int(y_min)), min(h, int(y_max))
    x1, x2 = max(0, int(x_left)), min(w, int(x_right))
    if y2 <= y1 or x2 <= x1:
        return ""
    crop = img_np[y1:y2, x1:x2].astype(int)
    r, g, b = crop[:, :, 0], crop[:, :, 1], crop[:, :, 2]
    # Count distinctly green pixels (Buy outline/text) vs red pixels (Sell outline/text)
    green_px = np.sum((g - r > 25) & (g - b > 20))
    red_px = np.sum((r - g > 25) & (r - b > 20))
    if green_px > red_px and green_px > 15:
        return "BUY"
    if red_px > green_px and red_px > 15:
        return "SELL"
    return ""

def parse_icici_tradebook(pil_image: Image.Image) -> pd.DataFrame:
    reader = load_ocr_reader()
    w, h = pil_image.size
    upscaled = pil_image.convert("RGB").resize((int(w * 1.5), int(h * 1.5)), Image.LANCZOS)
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

    # Relaxed regex handles OCR confusions (e.g. O vs 0, I vs 1, hyphens/spaces)
    contract_re = re.compile(r"OPT[\s\-_]+([A-Z0-9]+)[\s\-_]+(\d{2}[\s\-_]+[A-Z]{3}[\s\-_]+\d{4})[\s\-_]+(\d+)[\s\-_]+(CE|PE)", re.I)
    anchors = [t for t in tokens if contract_re.search(t["text"])]
    anchors.sort(key=lambda a: a["y"])

    raw_legs = []
    date_re = re.compile(r"\d{2}-[A-Za-z]{3}-\d{4}")

    for idx, anchor in enumerate(anchors):
        y_min = (anchors[idx - 1]["y"] + anchor["y"]) / 2.0 if idx > 0 else max(0, anchor["y"] - 50)
        y_max = (anchor["y"] + anchors[idx + 1]["y"]) / 2.0 if idx + 1 < len(anchors) else min(img_np.shape[0], anchor["y"] + 50)

        row_tokens = [t for t in tokens if y_min <= t["y"] <= y_max]
        row_tokens.sort(key=lambda t: t["x"])
        row_text = " ".join(t["text"] for t in row_tokens)

        m_contract = contract_re.search(anchor["text"])
        symbol = m_contract.group(1).upper()
        expiry = re.sub(r"[\s_]+", "-", m_contract.group(2).upper())
        strike_type = f"{m_contract.group(3)} {m_contract.group(4).upper()}"

        m_date = date_re.search(row_text)
        trade_date = m_date.group(0) if m_date else pd.Timestamp.now().strftime("%d-%b-%Y")

        # 1. Try reading Buy/Sell from OCR text
        side = ""
        if re.search(r"\bSell\b", row_text, re.I):
            side = "SELL"
        elif re.search(r"\bBuy\b", row_text, re.I):
            side = "BUY"

        # 2. Fallback: detect green vs red Buy/Sell badge color right after the Date column
        date_tok = next((t for t in row_tokens if date_re.search(t["text"])), None)
        if not side and date_tok:
            side = detect_pill_side(img_np, y_min, y_max, date_tok["x_max"], date_tok["x_max"] + 220)
        if not side:
            continue

        # Take numeric columns to the right of the Date (skipping the date digits themselves)
        cutoff_x = date_tok["x_max"] if date_tok else anchor["x_max"]
        right_tokens = [t["text"] for t in row_tokens if t["x"] > cutoff_x]
        nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.?\d*", " ".join(right_tokens))]

        if len(nums) >= 3:
            qty = int(nums[0])
            # ICICI columns after Buy/Sell pill: [0]=Qty, [1]=LTP, [2]=Trade Price, [3]=Trade Value, [4]=Brokerage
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

