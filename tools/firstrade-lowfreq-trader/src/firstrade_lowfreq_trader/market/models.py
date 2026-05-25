from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class Quote(BaseModel):
    symbol: str
    price: float
    asof: str


class OptionQuote(BaseModel):
    underlying: str
    expiry: str  # YYYY-MM-DD
    right: str  # "P" or "C"
    strike: float
    bid: Optional[float] = None
    ask: Optional[float] = None
    last: Optional[float] = None
    implied_vol: Optional[float] = None
    delta: Optional[float] = None


class OptionChain(BaseModel):
    underlying: str
    expiry: str
    spot: Optional[float] = None
    puts: List[OptionQuote] = Field(default_factory=list)

