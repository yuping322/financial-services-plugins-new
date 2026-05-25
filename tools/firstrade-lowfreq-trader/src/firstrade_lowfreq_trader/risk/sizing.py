from __future__ import annotations

import math

from ..strategy.candidates import PutCreditSpread


def size_contracts_for_spread(nav: float, max_loss_pct: float, spread: PutCreditSpread) -> int:
    max_allowed = nav * max_loss_pct
    per = float(spread.max_loss_per_contract)
    if per <= 0:
        return 0
    return int(math.floor(max_allowed / per))


