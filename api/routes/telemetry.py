from datetime import datetime, timezone
from uuid import UUID
from fastapi import APIRouter, HTTPException

from api.db import store
from api.models import TelemetryReading, TelemetryResponse

router = APIRouter()


@router.post("/", response_model=TelemetryResponse)
def record_telemetry(payload: TelemetryReading) -> TelemetryResponse:
    listing = store.listings.get(payload.listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    listing.moisture_pct = payload.moisture_pct
    risk = "high" if payload.moisture_pct >= 20 else "moderate" if payload.moisture_pct >= 15 else "low"
    if risk == "high":
        listing.status = "spoiled"

    return TelemetryResponse(
        listing_id=payload.listing_id,
        risk_level=risk,
        recorded_at=datetime.now(timezone.utc),
    )