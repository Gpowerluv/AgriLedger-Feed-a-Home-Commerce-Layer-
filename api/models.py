from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, computed_field

ListingStatus = Literal["available", "reserved", "sold", "spoiled"]
EscrowStatus = Literal["pending", "funded", "released", "refunded"]
BuyerType = Literal["grocer", "cold_hub", "institution"]
RiskLevel = Literal["low", "moderate", "high"]

# Escrow state machine: only these transitions are legal.
# released / refunded are terminal.
ALLOWED_ESCROW_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"funded", "refunded"},
    "funded": {"released", "refunded"},
    "released": set(),
    "refunded": set(),
}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class FarmCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    location_state: str = Field(min_length=1, max_length=100)
    cluster_area: str | None = Field(default=None, max_length=200)
    contact_phone: str = Field(min_length=6, max_length=30)


class Farm(FarmCreate):
    id: UUID
    verified: bool = False
    created_at: datetime | None = None


class ListingCreate(BaseModel):
    farm_id: UUID
    crop_type: str = Field(min_length=1, max_length=100)
    quantity_kg: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    unit_price_ngn: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    moisture_pct: float | None = Field(default=None, ge=0, le=100)


class Listing(ListingCreate):
    quantity_kg: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    id: UUID
    status: ListingStatus = "available"
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ListingStatusUpdate(BaseModel):
    status: Literal["available", "reserved", "spoiled"]


class OrderCreate(BaseModel):
    listing_id: UUID
    buyer_name: str = Field(min_length=1, max_length=200)
    buyer_type: BuyerType
    quantity_kg: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class Order(OrderCreate):
    id: UUID
    gross_amount_ngn: Decimal
    platform_fee_ngn: Decimal
    escrow_status: EscrowStatus = "pending"
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @computed_field  # type: ignore[prop-override]
    @property
    def net_payout_ngn(self) -> Decimal:
        return (self.gross_amount_ngn - self.platform_fee_ngn).quantize(Decimal("0.01"))


class EscrowUpdate(BaseModel):
    escrow_status: EscrowStatus


class TelemetryReading(BaseModel):
    listing_id: UUID
    moisture_pct: float = Field(ge=0, le=100)
    ambient_temp_c: float | None = Field(default=None, ge=-20, le=70)


class TelemetryRecord(BaseModel):
    id: UUID | None = None
    listing_id: UUID
    moisture_pct: float
    ambient_temp_c: float | None = None
    risk_level: RiskLevel
    recorded_at: datetime


class TelemetryResponse(BaseModel):
    listing_id: UUID
    risk_level: RiskLevel
    recorded_at: datetime
    alert: dict | None = None


def risk_for_moisture(moisture_pct: float) -> RiskLevel:
    if moisture_pct >= 20:
        return "high"
    if moisture_pct >= 15:
        return "moderate"
    return "low"
