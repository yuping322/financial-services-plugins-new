from __future__ import annotations

from firstrade_lowfreq_trader.config import AppConfig, FirstradeConfig, GmailConfig, RiskConfig, StrategyConfig, UniverseConfig
from firstrade_lowfreq_trader.strategy.candidates import PutCreditSpread
from firstrade_lowfreq_trader.strategy.filters import enforce_hard_constraints


def _cfg() -> AppConfig:
    return AppConfig(
        gmail=GmailConfig(credentials_json_path="/tmp/creds.json", token_path="state/token.json", queries={}),
        universe=UniverseConfig(allowed_underlyings=["QQQ", "SPY", "IWM", "VNQ"], blocked_keywords=["SMH"]),
        strategy=StrategyConfig(order_type="LIMIT"),
        risk=RiskConfig(),
        firstrade=FirstradeConfig(),
    )


def test_only_whitelist_underlyings():
    cfg = _cfg()
    s = PutCreditSpread(
        candidate_id="X",
        underlying="AAPL",
        expiry="2099-01-01",
        short_put_strike=100,
        long_put_strike=95,
        limit_credit=0.5,
        width=5,
        max_loss_per_contract=450,
    )
    assert enforce_hard_constraints(s, cfg) is None


def test_put_spread_structure_required():
    cfg = _cfg()
    s = PutCreditSpread(
        candidate_id="X",
        underlying="QQQ",
        expiry="2099-01-01",
        short_put_strike=95,
        long_put_strike=100,
        limit_credit=0.5,
        width=-5,
        max_loss_per_contract=0,
    )
    assert enforce_hard_constraints(s, cfg) is None


