"""Spoilage alert formatting + optional webhook dispatch.

Alerts are always built as a structured payload. If ALERT_WEBHOOK_URL is
set, the payload is POSTed there (best-effort, never blocks the request).
"""

from __future__ import annotations

import json
import logging
import urllib.request
from datetime import datetime, timezone
from uuid import UUID

from api.config import get_alert_webhook_url

logger = logging.getLogger(__name__)


def format_spoilage_alert(
    listing_id: UUID,
    crop_type: str,
    moisture_pct: float,
    risk_level: str,
) -> dict[str, str | float]:
    """Build a structured alert payload ready for WhatsApp, SMS, or webhook delivery."""
    return {
        "event": "spoilage_risk_detected",
        "listing_id": str(listing_id),
        "crop_type": crop_type,
        "moisture_pct": moisture_pct,
        "risk_level": risk_level,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "recommended_action": (
            "Hold the lot for inspection. Do not sell until a qualified person reviews it."
            if risk_level == "high"
            else "Inspect the lot and check storage conditions using crop-specific guidance."
        ),
    }


def dispatch_alert(alert: dict) -> bool:
    """POST alert to ALERT_WEBHOOK_URL if configured. Returns True if sent."""
    url = get_alert_webhook_url()
    if not url:
        logger.info("Alert (no webhook configured): %s", json.dumps(alert))
        return False
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(alert).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310 (operator-configured URL)
            logger.info("Alert dispatched: HTTP %s", resp.status)
        return True
    except Exception:  # noqa: BLE001 - never break telemetry ingestion
        logger.exception("Failed to dispatch alert webhook")
        return False
