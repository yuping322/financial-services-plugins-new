from __future__ import annotations

from firstrade_lowfreq_trader.gmail.parsers import extract_mail_signal


def test_extract_key_levels_and_cp_sentiment():
    body = (
        "NQ 29450 should hold. QQQ key at 720.\n"
        "Calls over puts.\n"
        "TQQQ 仓位 从 60% 降至 55%"
    )
    sig = extract_mail_signal(source="themarketmemo", subject="交易筆記", body=body)
    assert 29450.0 in sig.nq_key_levels
    assert 720.0 in sig.qqq_key_levels
    assert sig.cp_sentiment == "call-heavy"
    assert sig.tqqq_position_change_pct == -5.0

