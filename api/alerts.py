from datetime import datetime, timezone
from uuid import UUID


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
            "Dispatch immediately or reroute to cold hub / discount buyer."
            if risk_level == "high"
            else "Monitor storage ventilation and re-check within 6 hours."
        ),
    }