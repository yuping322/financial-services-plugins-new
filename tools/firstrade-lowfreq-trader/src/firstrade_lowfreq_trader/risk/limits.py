from __future__ import annotations

from ..strategy.candidates import PutCreditSpread


def max_loss_ok(nav: float, max_loss_pct: float, spread: PutCreditSpread) -> bool:
    max_allowed = nav * max_loss_pct
    total_max_loss = spread.max_loss_per_contract * float(spread.contracts)
    return total_max_loss <= max_allowed + 1e-9


