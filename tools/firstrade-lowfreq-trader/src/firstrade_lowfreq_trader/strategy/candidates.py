from __future__ import annotations

import datetime as dt
import hashlib
import math
from typing import List

from pydantic import BaseModel, Field

from ..market.models import OptionChain, OptionQuote
from .rules import StrategyRules


class PutCreditSpread(BaseModel):
    candidate_id: str
    underlying: str
    expiry: str

    short_put_strike: float
    long_put_strike: float

    limit_credit: float
    width: float
    max_loss_per_contract: float

    contracts: int = 0


def _mid(bid: float | None, ask: float | None, last: float | None) -> float | None:
    if bid is not None and ask is not None and bid >= 0 and ask >= 0 and ask >= bid:
        return (bid + ask) / 2.0
    if last is not None and last > 0:
        return float(last)
    return None


def _dte(expiry: str) -> int | None:
    try:
        e = dt.date.fromisoformat(expiry)
    except Exception:
        return None
    return (e - dt.date.today()).days


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _bs_put_delta(spot: float, strike: float, t_years: float, r: float, sigma: float) -> float:
    # European put delta approximation: N(d1) - 1
    if spot <= 0 or strike <= 0 or t_years <= 0 or sigma <= 0:
        raise ValueError("invalid inputs")
    d1 = (math.log(spot / strike) + (r + 0.5 * sigma * sigma) * t_years) / (sigma * math.sqrt(t_years))
    return _norm_cdf(d1) - 1.0


def build_candidates(chains: dict[str, list[OptionChain]], rules: StrategyRules) -> List[PutCreditSpread]:
    out: list[PutCreditSpread] = []

    for sym, chain_list in chains.items():
        for ch in chain_list:
            dte = _dte(ch.expiry)
            if dte is None or dte < rules.dte_min or dte > rules.dte_max:
                continue
            puts = sorted([p for p in ch.puts if p.right == "P"], key=lambda p: p.strike)
            if len(puts) < 2:
                continue
            strike_to_put = {p.strike: p for p in puts}
            strikes = sorted(strike_to_put.keys())

            for i in range(1, len(strikes)):
                short_strike = strikes[i]
                long_strike = short_strike - rules.width_usd
                if long_strike not in strike_to_put:
                    continue

                short_q = strike_to_put[short_strike]
                long_q = strike_to_put[long_strike]

                # Delta filter (best-effort): yfinance doesn't provide greeks reliably.
                # If we have spot + IV, approximate put delta via Black-Scholes; otherwise skip delta filter.
                if ch.spot and short_q.implied_vol:
                    try:
                        delta = _bs_put_delta(
                            spot=float(ch.spot),
                            strike=float(short_strike),
                            t_years=float(dte) / 365.0,
                            r=0.0,
                            sigma=float(short_q.implied_vol),
                        )
                        ad = abs(delta)
                        if ad < rules.delta_short_put_min or ad > rules.delta_short_put_max:
                            continue
                    except Exception:
                        pass

                short_mid = _mid(short_q.bid, short_q.ask, short_q.last)
                long_mid = _mid(long_q.bid, long_q.ask, long_q.last)
                if short_mid is None or long_mid is None:
                    continue
                credit = short_mid - long_mid
                if credit <= 0 or credit < rules.min_credit:
                    continue

                width = short_strike - long_strike
                max_loss = (width - credit) * 100.0
                if max_loss <= 0:
                    continue

                raw = f"{sym}|{ch.expiry}|P|{short_strike}|{long_strike}|{credit:.4f}"
                cid = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16].upper()
                out.append(
                    PutCreditSpread(
                        candidate_id=cid,
                        underlying=sym,
                        expiry=ch.expiry,
                        short_put_strike=short_strike,
                        long_put_strike=long_strike,
                        limit_credit=round(credit, 2),
                        width=width,
                        max_loss_per_contract=round(max_loss, 2),
                    )
                )

    return out

