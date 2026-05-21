def liquidation_price(entry_price: float, leverage: float, side: str) -> float:
    lev = max(leverage, 1.0)
    if side.lower() == "long":
        return entry_price * (1.0 - ((1.0 / lev) * 0.85))
    return entry_price * (1.0 + ((1.0 / lev) * 0.85))
