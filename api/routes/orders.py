import os
from uuid import UUID, uuid4
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from api.routes.listings import LISTINGS

router = APIRouter()


class OrderCreate(BaseModel):
    listing_id: UUID
    buyer_name: str = Field(min_length=1)
    buyer_type: str = Field(pattern="^(grocer|cold_hub|institution)$")
    quantity_kg: float = Field(gt=0)


class Order(OrderCreate):
    id: UUID
    gross_amount_ngn: float
    platform_fee_ngn: float
    escrow_status: str = "pending"


ORDERS: dict[UUID, Order] = {}


@router.get("/", response_model=list[Order])
def list_orders() -> list[Order]:
    return list(ORDERS.values())


@router.post("/", response_model=Order, status_code=201)
def create_order(payload: OrderCreate) -> Order:
    listing = LISTINGS.get(payload.listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    if payload.quantity_kg > listing.quantity_kg:
        raise HTTPException(status_code=400, detail="Requested quantity exceeds listing")

    fee_rate = float(os.getenv("PLATFORM_FEE_RATE", "0.05"))
    gross = round(payload.quantity_kg * listing.unit_price_ngn, 2)
    fee = round(gross * fee_rate, 2)

    listing.quantity_kg = round(listing.quantity_kg - payload.quantity_kg, 2)
    if listing.quantity_kg == 0:
        listing.status = "sold"

    order = Order(
        id=uuid4(),
        **payload.model_dump(),
        gross_amount_ngn=gross,
        platform_fee_ngn=fee,
    )
    ORDERS[order.id] = order
    return order