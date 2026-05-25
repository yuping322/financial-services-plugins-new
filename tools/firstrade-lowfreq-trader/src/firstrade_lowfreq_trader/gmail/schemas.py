from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from pydantic import BaseModel, Field


class MailSignal(BaseModel):
    source: str
    subject: str

    nq_key_levels: List[float] = Field(default_factory=list)
    qqq_key_levels: List[float] = Field(default_factory=list)
    tqqq_position_change_pct: Optional[float] = None

    strong_etfs: List[str] = Field(default_factory=list)
    weak_etfs: List[str] = Field(default_factory=list)
    cp_sentiment: Optional[str] = None  # e.g. "call-heavy" / "put-heavy" / "neutral"


class GmailMessageHeader(BaseModel):
    id: str
    subject: str
    snippet: str


