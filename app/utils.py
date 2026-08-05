from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime


def utc_now() -> datetime:
    return datetime.now(UTC)


def utc_now_iso() -> str:
    return utc_now().isoformat().replace("+00:00", "Z")


def make_id(prefix: str, when: datetime | None = None) -> str:
    stamp = (when or utc_now()).strftime("%Y%m%d")
    return f"{prefix}_{stamp}_{secrets.token_hex(3)}"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
