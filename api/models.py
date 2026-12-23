from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field


class FarmCreate(BaseModel):
    name: str = Field(min_length=1)
    location_state: str = Field(min_length=1)
    cluster_area: str | None = None
    contact_phone: str = Field(min_length=6)


class Farm(FarmCreate):
    id: UUID
    verified: bool = False


class ListingCreate(BaseModel):
    farm_id: UUID
    crop_type: str = Field(min_length=1)
    quantity_kg: float = Field(gt=0)
    unit_price_ngn: float = Field(gt=0)
    moisture_pct: float | None = Field(default=None, ge=0, le=100)


class Listing(ListingCreate):
    id: UUID
    status: Literal["available", "reserved", "sold", "spoiled"] = "available"


class OrderCreate(BaseModel):
    listing_id: UUID
    buyer_name: str = Field(min_length=1)
    buyer_type: Literal["grocer", "cold_hub", "institution"]
    quantity_kg: float = Field(gt=0)


class Order(OrderCreate):
    id: UUID
    gross_amount_ngn: float
    platform_fee_ngn: float
    escrow_status: Literal["pending", "funded", "released", "refunded"] = "pending"
    # set when the rail funds the escrow, so a buyer's payment can be traced
    payment_reference: str | None = None
    payment_provider: str | None = None


class TelemetryReading(BaseModel):
    listing_id: UUID
    moisture_pct: float = Field(ge=0, le=100)
    ambient_temp_c: float | None = Field(default=None, ge=-20, le=70)


class TelemetryResponse(BaseModel):
    listing_id: UUID
    risk_level: Literal["low", "moderate", "high"]
    recorded_at: datetime