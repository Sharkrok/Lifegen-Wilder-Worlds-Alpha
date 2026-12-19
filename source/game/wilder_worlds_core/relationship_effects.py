def describe(changes, thresholds):
    amounts = [
        (-amount if field in ("dislike", "jealousy") else amount)
        for row in changes
        for field, amount in row.items()
        if amount
    ]
    if not amounts:
        return "(no effect)"
    magnitude = max(abs(amount) for amount in amounts)
    intensity = (
        "high"
        if magnitude >= thresholds["high"]
        else "medium"
        if magnitude >= thresholds["medium"]
        else "low"
    )
    direction = (
        "mixed"
        if min(amounts) < 0 < max(amounts)
        else "positive"
        if max(amounts) > 0
        else "negative"
    )
    return f"({intensity} {direction} effect)"
