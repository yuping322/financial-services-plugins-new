from __future__ import annotations

from pathlib import Path
from typing import Optional


def storage_state_exists(path: str) -> bool:
    return Path(path).expanduser().exists()


