"""Account-owned trading demo. These orders do not take payments."""
import os
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StringConstraints
from typing import Annotated, Literal

from api.routes.accounts import current_user
from api.repository import NotFoundError, ValidationError_, get_repository
from api.trading import trade_store

router = APIRouter()
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Quantity = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


def enabled():
    if os.getenv('ENABLE_TEST_TRADING', '').lower() != 'true':
        raise HTTPException(status_code=404, detail='Test trading is not enabled')


def role_user(role: str):
    def require(user: UUID = Depends(current_user)):
        profile = get_repository().get_account_profile(user)
        if not profile or profile['role'] != role:
            raise HTTPException(status_code=403, detail=f'{role.capitalize()} account required')
        return user
    return require


class ListingInput(BaseModel):
    crop: Name
    state: Name
    quantity_kg: Quantity
    price_ngn: Quantity


class ListingUpdate(BaseModel):
    expected_quantity_kg: Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
    expected_price_ngn: Quantity
    quantity_kg: Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
    price_ngn: Quantity


class BrowseListing(ListingInput):
    id: UUID
    quantity_kg: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    created_at: datetime


class OwnedListing(BrowseListing):
    seller_id: UUID


class OrderInput(BaseModel):
    listing_id: UUID
    quantity_kg: Quantity
    request_id: UUID


class OrderView(OrderInput):
    id: UUID
    buyer_id: UUID
    seller_id: UUID
    total_ngn: Decimal
    status: Literal['pending', 'cancelled']
    created_at: datetime


class DisputeInput(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class DisputeView(DisputeInput):
    id: UUID
    order_id: UUID
    opened_by: UUID
    created_at: datetime


def map_errors(fn):
    try:
        return fn()
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValidationError_ as exc:
        raise HTTPException(status_code=409, detail=exc.detail) from exc


@router.post('/listings', response_model=OwnedListing, status_code=201, dependencies=[Depends(enabled)])
def create_listing(data: ListingInput, user: UUID = Depends(role_user('seller'))):
    return trade_store(get_repository()).create_listing(user, data.model_dump())


@router.get('/listings/mine', response_model=list[OwnedListing], dependencies=[Depends(enabled)])
def my_listings(user: UUID = Depends(role_user('seller'))):
    return trade_store(get_repository()).my_listings(user)


@router.patch('/listings/{listing_id}', response_model=OwnedListing, dependencies=[Depends(enabled)])
def update_listing(listing_id: UUID, data: ListingUpdate, user: UUID = Depends(role_user('seller'))):
    return map_errors(lambda: trade_store(get_repository()).update_listing(user, listing_id, data.quantity_kg, data.price_ngn, data.expected_quantity_kg, data.expected_price_ngn))


@router.get('/listings', response_model=list[BrowseListing], dependencies=[Depends(enabled)])
def browse(user: UUID = Depends(role_user('buyer'))):
    return trade_store(get_repository()).browse()


@router.post('/orders', response_model=OrderView, dependencies=[Depends(enabled)])
def order(data: OrderInput, user: UUID = Depends(role_user('buyer'))):
    return map_errors(lambda: trade_store(get_repository()).place_order(user, data.listing_id, data.quantity_kg, data.request_id))


@router.get('/orders', response_model=list[OrderView], dependencies=[Depends(enabled)])
def my_orders(user: UUID = Depends(current_user)):
    return trade_store(get_repository()).my_orders(user)


@router.post('/orders/{order_id}/cancel', response_model=OrderView, dependencies=[Depends(enabled)])
def cancel(order_id: UUID, user: UUID = Depends(role_user('buyer'))):
    return map_errors(lambda: trade_store(get_repository()).cancel(user, order_id))


@router.post('/orders/{order_id}/dispute', response_model=DisputeView, status_code=201, dependencies=[Depends(enabled)])
def dispute(order_id: UUID, data: DisputeInput, user: UUID = Depends(current_user)):
    return map_errors(lambda: trade_store(get_repository()).dispute(user, order_id, data.reason))


@router.get('/orders/{order_id}/dispute', response_model=DisputeView, dependencies=[Depends(enabled)])
def get_dispute(order_id: UUID, user: UUID = Depends(current_user)):
    return map_errors(lambda: trade_store(get_repository()).get_dispute(user, order_id))
