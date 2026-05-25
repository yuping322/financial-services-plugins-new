from __future__ import annotations

from typing import Optional

from ..config import AppConfig
from .candidates import PutCreditSpread


def enforce_hard_constraints(spread: PutCreditSpread, cfg: AppConfig) -> Optional[PutCreditSpread]:
    # Only whitelisted underlyings
    if spread.underlying not in set(cfg.universe.allowed_underlyings):
        return None

    # No single-leg options (spread must have width > 0)
    if spread.width <= 0:
        return None

    # Ensure "put spread" structure: short strike higher than long strike
    if not (spread.short_put_strike > spread.long_put_strike):
        return None

    # Only limit orders are supported in v1 (candidate implies limit credit)
    if cfg.strategy.order_type != "LIMIT":
        return None

    # Block keywords (defense-in-depth: though universe already blocks single names)
    joined = f"{spread.underlying}".upper()
    for kw in cfg.universe.blocked_keywords:
        if kw.upper() in joined:
            return None

    return spread


