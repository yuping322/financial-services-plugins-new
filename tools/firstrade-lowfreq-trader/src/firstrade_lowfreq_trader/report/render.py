from __future__ import annotations

from typing import Any, Dict


def render_trade_plan_cn(plan: Dict[str, Any]) -> str:
    nav = float(plan.get("nav_usd") or 0.0)
    remaining = plan.get("max_trades_remaining_this_week")
    candidates = plan.get("candidates") or []

    lines: list[str] = []
    lines.append(f"交易计划（v1，仅候选单） | NAV=${nav:.2f} | 本周剩余次数={remaining}")
    if not candidates:
        lines.append("无满足风控与规则的候选 Put Spread。")
        return "\n".join(lines)

    lines.append("候选单：")
    for c in candidates[:10]:
        lines.append(
            f"- {c['underlying']} {c['expiry']} P: Sell {c['short_put_strike']} / Buy {c['long_put_strike']} | "
            f"Credit {c['limit_credit']} | Qty {c.get('contracts', 0)} | MaxLoss/ct {c['max_loss_per_contract']}"
        )
    if len(candidates) > 10:
        lines.append(f"... ({len(candidates)} total)")
    return "\n".join(lines)

