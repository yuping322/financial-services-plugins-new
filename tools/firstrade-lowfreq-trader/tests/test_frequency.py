from __future__ import annotations

import os
import tempfile

from firstrade_lowfreq_trader.risk.frequency import TradeLedger


def test_weekly_limit_enforced():
    with tempfile.TemporaryDirectory() as d:
        db = os.path.join(d, "ledger.sqlite3")
        ledger = TradeLedger(db, timezone="Asia/Shanghai")
        assert ledger.remaining_trades_this_week(2) == 2
        ledger.log_trade_event("t1")
        assert ledger.remaining_trades_this_week(2) == 1
        ledger.log_trade_event("t2")
        assert ledger.remaining_trades_this_week(2) == 0


