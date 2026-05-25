from __future__ import annotations

import datetime as dt
import sqlite3
from dataclasses import dataclass


def _iso_week_key(ts: dt.datetime) -> tuple[int, int]:
    iso = ts.isocalendar()
    return int(iso.year), int(iso.week)


@dataclass
class TradeLedger:
    db_path: str
    timezone: str = "Asia/Shanghai"

    def __post_init__(self) -> None:
        self._init()

    def _init(self) -> None:
        with sqlite3.connect(self.db_path) as cx:
            cx.execute(
                """
                CREATE TABLE IF NOT EXISTS trade_events (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  ts_utc TEXT NOT NULL,
                  note TEXT
                )
                """
            )
            cx.commit()

    def log_trade_event(self, note: str) -> None:
        ts = dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
        with sqlite3.connect(self.db_path) as cx:
            cx.execute("INSERT INTO trade_events(ts_utc, note) VALUES(?, ?)", (ts, note))
            cx.commit()

    def count_trades_this_week(self) -> int:
        now = dt.datetime.utcnow()
        y, w = _iso_week_key(now)
        with sqlite3.connect(self.db_path) as cx:
            rows = cx.execute("SELECT ts_utc FROM trade_events").fetchall()
        n = 0
        for (ts_utc,) in rows:
            try:
                ts = dt.datetime.fromisoformat(ts_utc.replace("Z", "+00:00")).replace(tzinfo=None)
            except Exception:
                continue
            yy, ww = _iso_week_key(ts)
            if (yy, ww) == (y, w):
                n += 1
        return n

    def remaining_trades_this_week(self, max_per_week: int) -> int:
        used = self.count_trades_this_week()
        return max(0, int(max_per_week) - int(used))

