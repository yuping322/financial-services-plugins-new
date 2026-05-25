from __future__ import annotations

import re
from typing import Iterable, List, Optional

from .schemas import MailSignal


def _extract_levels(text: str, keys: Iterable[str]) -> List[float]:
    # Heuristic: capture numbers near keywords; supports 5-digit futures levels or 2-4 digit ETF levels.
    levels: list[float] = []
    for k in keys:
        if re.fullmatch(r"[A-Za-z0-9]+", k):
            key_pat = rf"\b{re.escape(k)}\b"
        else:
            key_pat = re.escape(k)
        for m in re.finditer(
            rf"{key_pat}[^0-9]{{0,20}}([0-9]{{2,6}}(?:\\.[0-9]+)?)",
            text,
            flags=re.IGNORECASE,
        ):
            try:
                levels.append(float(m.group(1)))
            except ValueError:
                continue
    # de-dup with stable sort
    out: list[float] = []
    for x in levels:
        if x not in out:
            out.append(x)
    return out


def _extract_etf_tickers(text: str) -> tuple[list[str], list[str]]:
    # Heuristic: find uppercase tickers 2-5 chars; tag as strong/weak if nearby label appears.
    tickers = sorted(set(re.findall(r"\b[A-Z]{2,5}\b", text)))
    strong: list[str] = []
    weak: list[str] = []
    for t in tickers:
        window_pat = rf"(强势|強勢|leading|strong).{{0,30}}\b{t}\b|\b{t}\b.{{0,30}}(强势|強勢|leading|strong)"
        if re.search(window_pat, text, flags=re.IGNORECASE):
            strong.append(t)
            continue
        window_pat2 = rf"(弱势|弱勢|lagging|weak).{{0,30}}\b{t}\b|\b{t}\b.{{0,30}}(弱势|弱勢|lagging|weak)"
        if re.search(window_pat2, text, flags=re.IGNORECASE):
            weak.append(t)
    return strong, weak


def _extract_cp_sentiment(text: str) -> Optional[str]:
    t = text.lower()
    if "call" in t and "put" in t:
        if re.search(r"call\s*(heavy|dominant)|calls?\s*over\s*puts?", t):
            return "call-heavy"
        if re.search(r"put\s*(heavy|dominant)|puts?\s*over\s*calls?", t):
            return "put-heavy"
        if re.search(r"calls?\s*>\s*puts?|puts?\s*<\s*calls?", t):
            return "call-heavy"
        if re.search(r"puts?\s*>\s*calls?|calls?\s*<\s*puts?", t):
            return "put-heavy"
    if "看涨" in text and "看跌" in text:
        if "看涨占优" in text or "偏看涨" in text:
            return "call-heavy"
        if "看跌占优" in text or "偏看跌" in text:
            return "put-heavy"
    return None


def _extract_tqqq_position_change(text: str) -> Optional[float]:
    # Heuristic: "TQQQ 仓位 从 60% 降至 55%" -> -5
    m = re.search(r"(?i)TQQQ.*?([0-9]{1,3}(?:\\.[0-9]+)?)%.*?(降至|到|to).*?([0-9]{1,3}(?:\\.[0-9]+)?)%", text)
    if not m:
        return None
    try:
        a = float(m.group(1))
        b = float(m.group(3))
        return b - a
    except ValueError:
        return None


def extract_mail_signal(source: str, subject: str, body: str) -> MailSignal:
    text = f"{subject}\n{body}"
    nq_levels = _extract_levels(text, keys=["NQ", "纳指期货", "納指期貨"])
    qqq_levels = _extract_levels(text, keys=["QQQ", "纳指", "納指"])
    strong, weak = _extract_etf_tickers(text)
    return MailSignal(
        source=source,
        subject=subject,
        nq_key_levels=nq_levels,
        qqq_key_levels=qqq_levels,
        tqqq_position_change_pct=_extract_tqqq_position_change(text),
        strong_etfs=strong,
        weak_etfs=weak,
        cp_sentiment=_extract_cp_sentiment(text),
    )
