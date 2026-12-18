import os
from typing import Literal
from uuid import UUID, uuid4
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from api.db import store
from api.models import Order, OrderCreate

router = APIRouter()


class EscrowUpdate(BaseModel):
    escrow_status: Literal["pending", "funded", "released", "refunded"]


@router.get("/", response_model=list[Order])
def list_orders() -> list[Order]:
    return list(store.orders.values())


@router.post("/", response_model=Order, status_code=201)
def create_order(payload: OrderCreate) -> Order:
    listing = store.listings.get(payload.listing_id)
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
    store.orders[order.id] = order
    return order


@router.patch("/{order_id}/escrow", response_model=Order)
def update_escrow_status(order_id: UUID, payload: EscrowUpdate) -> Order:
    order = store.orders.get(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    order.escrow_status = payload.escrow_status
    return order