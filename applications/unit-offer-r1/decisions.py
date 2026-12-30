"""Optional application examples. Use a trusted Host.read_many, never untrusted result rows."""

def assess(read_many, queries, purpose):
    """One atomic snapshot, in query order. Returns decisions for the chosen purpose only."""
    if purpose not in ("checkout", "delivery_free", "money_only"):
        raise ValueError("unsupported purpose")
    rows = read_many(queries)
    if type(rows) is not list or not 1 <= len(rows) == len(queries) <= 24:
        raise ValueError("batch mismatch")
    result = []
    for row, (sku, variant, cap) in zip(rows, queries, strict=True):
        if (row[:3] != rows[0][:3] or row[3] != sku or row[8][1] != variant
                or type(row[11]) is not int or row[11] != 0):
            raise ValueError("scope")
        price, fee = row[8][3:5]
        answer = row[10]
        if purpose == "money_only":
            # This answers only the price question. An unavailable item may fit a budget.
            if (type(price) is int and price > cap) or (type(fee) is int and fee > cap):
                answer = "no"
            elif row[9] == "?":
                answer = "hold"
            else:
                answer = "yes" if row[9] <= cap else "no"
        elif purpose == "delivery_free" and type(fee) is int and fee > 0:
            answer = "no"
        result.append(answer)
    return result
