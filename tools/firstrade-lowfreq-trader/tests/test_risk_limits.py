from __future__ import annotations

from firstrade_lowfreq_trader.risk.limits import max_loss_ok
from firstrade_lowfreq_trader.risk.sizing import size_contracts_for_spread
from firstrade_lowfreq_trader.strategy.candidates import PutCreditSpread


def test_size_contracts_and_limits_ok():
    spread = PutCreditSpread(
        candidate_id="X",
        underlying="QQQ",
        expiry="2099-01-01",
        short_put_strike=400,
        long_put_strike=395,
        limit_credit=1.00,
        width=5,
        max_loss_per_contract=400.0,  # (5-1)*100
    )
    nav = 10000.0
    contracts = size_contracts_for_spread(nav=nav, max_loss_pct=0.01, spread=spread)
    assert contracts == 0  # 1% NAV=100 < 400

    spread.max_loss_per_contract = 50.0
    contracts = size_contracts_for_spread(nav=nav, max_loss_pct=0.01, spread=spread)
    assert contracts == 2
    spread.contracts = contracts
    assert max_loss_ok(nav=nav, max_loss_pct=0.01, spread=spread)


