from __future__ import annotations

import datetime as dt
from typing import Any, Dict, List

import yfinance as yf

from .models import OptionChain, OptionQuote


class MarketDataClient:
    def snapshot(self, universe: list[str]) -> dict:
        now = dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
        out: dict[str, Any] = {"asof": now, "quotes": {}, "universe": universe}
        for sym in universe:
            t = yf.Ticker(sym)
            info = getattr(t, "fast_info", None) or {}
            price = info.get("last_price") or info.get("lastPrice") or info.get("last") or None
            out["quotes"][sym] = {"price": float(price) if price is not None else None}
        return out

    def get_option_chains(self, universe: list[str]) -> dict[str, list[OptionChain]]:
        out: dict[str, list[OptionChain]] = {}
        for sym in universe:
            t = yf.Ticker(sym)
            info = getattr(t, "fast_info", None) or {}
            spot = info.get("last_price") or info.get("lastPrice") or info.get("last") or None
            expiries = list(t.options or [])
            chains: list[OptionChain] = []
            for exp in expiries:
                try:
                    oc = t.option_chain(exp)
                except Exception:
                    continue
                puts_df = oc.puts
                puts: list[OptionQuote] = []
                for _idx, row in puts_df.iterrows():
                    puts.append(
                        OptionQuote(
                            underlying=sym,
                            expiry=str(exp),
                            right="P",
                            strike=float(row.get("strike")),
                            bid=float(row.get("bid")) if row.get("bid") is not None else None,
                            ask=float(row.get("ask")) if row.get("ask") is not None else None,
                            last=float(row.get("lastPrice")) if row.get("lastPrice") is not None else None,
                            implied_vol=float(row.get("impliedVolatility"))
                            if row.get("impliedVolatility") is not None
                            else None,
                            delta=None,  # yfinance doesn't reliably provide greeks here
                        )
                    )
                chains.append(OptionChain(underlying=sym, expiry=str(exp), spot=float(spot) if spot else None, puts=puts))
            out[sym] = chains
        return out

