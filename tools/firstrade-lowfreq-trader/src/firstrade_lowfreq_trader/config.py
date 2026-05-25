from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

import yaml
from pydantic import BaseModel, Field


class GmailQuery(BaseModel):
    query: str


class GmailConfig(BaseModel):
    credentials_json_path: str
    token_path: str = "state/gmail_token.json"
    queries: Dict[str, GmailQuery] = Field(default_factory=dict)


class UniverseConfig(BaseModel):
    allowed_underlyings: List[str] = Field(default_factory=lambda: ["QQQ", "SPY", "IWM", "VNQ"])
    blocked_keywords: List[str] = Field(default_factory=list)


class StrategyConfig(BaseModel):
    dte_min: int = 30
    dte_max: int = 45
    delta_short_put_min: float = 0.15
    delta_short_put_max: float = 0.25
    width_usd: float = 5.0
    order_type: Literal["LIMIT"] = "LIMIT"
    min_credit: float = 0.30


class RiskConfig(BaseModel):
    max_trades_per_week: int = 2
    max_loss_pct_nav: float = 0.01
    nav_source: Literal["auto_from_broker", "manual"] = "manual"
    manual_nav_usd: float = 10000.0


class FirstradeConfig(BaseModel):
    base_url: str = "https://www.firstrade.com/"
    username_env_var: str = "FIRSTRADE_USERNAME"
    password_env_var: str = "FIRSTRADE_PASSWORD"
    storage_state_path: str = "state/firstrade_storage_state.json"


class AppConfig(BaseModel):
    timezone: str = "Asia/Shanghai"
    gmail: GmailConfig
    universe: UniverseConfig = Field(default_factory=UniverseConfig)
    strategy: StrategyConfig = Field(default_factory=StrategyConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    firstrade: FirstradeConfig = Field(default_factory=FirstradeConfig)


def load_config(path: str | Path) -> AppConfig:
    p = Path(path).expanduser().resolve()
    raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return AppConfig.model_validate(raw)


def resolve_state_path(config_path: Path, maybe_relative: str) -> Path:
    p = Path(maybe_relative).expanduser()
    if p.is_absolute():
        return p
    return (config_path.parent / p).resolve()


def get_secret_from_env(env_var: str) -> str:
    v = os.environ.get(env_var)
    if not v:
        raise RuntimeError(f"Missing required env var: {env_var}")
    return v


