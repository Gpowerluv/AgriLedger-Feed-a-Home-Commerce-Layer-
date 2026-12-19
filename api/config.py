"""Centralised runtime configuration (env-driven, hosting-ready)."""

from __future__ import annotations

import os
from decimal import Decimal, InvalidOperation


def get_fee_rate() -> Decimal:
    raw = os.getenv("PLATFORM_FEE_RATE", "0.05")
    try:
        rate = Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError("PLATFORM_FEE_RATE must be a finite number between 0 and 1") from exc
    if not rate.is_finite() or rate < 0 or rate > 1:
        raise ValueError("PLATFORM_FEE_RATE must be between 0 and 1")
    return rate


def get_allowed_origins() -> tuple[list[str], bool]:
    """Return (origins, allow_credentials).

    ALLOWED_ORIGINS env: comma-separated list, or "*" for public cross-origin access.
    Defaults to no cross-origin access; same-origin requests still work.
    Cross-origin credentials are disabled.
    """
    raw = os.getenv("ALLOWED_ORIGINS", "").strip()
    if raw == "*":
        return ["*"], False
    origins = [o.strip() for o in raw.split(",") if o.strip()]
    if "*" in origins:
        return ["*"], False
    return origins, False


def get_api_key() -> str | None:
    key = os.getenv("AGRILEDGER_API_KEY", "").strip()
    return key or None


def get_database_url() -> str | None:
    url = os.getenv("DATABASE_URL", "").strip()
    return url or None


def get_app_env() -> str:
    return os.getenv("APP_ENV", "development").strip().lower()


def is_production() -> bool:
    return get_app_env() == "production"


def get_alert_webhook_url() -> str | None:
    url = os.getenv("ALERT_WEBHOOK_URL", "").strip()
    return url or None
