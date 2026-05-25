from __future__ import annotations

from dataclasses import dataclass

from ..config import StrategyConfig


@dataclass(frozen=True)
class StrategyRules:
    dte_min: int
    dte_max: int
    delta_short_put_min: float
    delta_short_put_max: float
    width_usd: float
    min_credit: float

    @classmethod
    def from_config(cls, cfg: StrategyConfig) -> "StrategyRules":
        return cls(
            dte_min=cfg.dte_min,
            dte_max=cfg.dte_max,
            delta_short_put_min=cfg.delta_short_put_min,
            delta_short_put_max=cfg.delta_short_put_max,
            width_usd=cfg.width_usd,
            min_credit=cfg.min_credit,
        )


