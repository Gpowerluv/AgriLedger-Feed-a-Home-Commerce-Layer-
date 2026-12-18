from datetime import datetime, timezone
from uuid import UUID
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from api.routes.listings import LISTINGS

router = APIRouter()


class TelemetryReading(BaseModel):
    listing_id: UUID
    moisture_pct: float = Field(ge=0, le=100)
    ambient_temp_c: float | None = None


class TelemetryResponse(BaseModel):
    listing_id: UUID
    risk_level: str
    recorded_at: datetime


@router.post("/", response_model=TelemetryResponse)
def record_telemetry(payload: TelemetryReading) -> TelemetryResponse:
    listing = LISTINGS.get(payload.listing_id)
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