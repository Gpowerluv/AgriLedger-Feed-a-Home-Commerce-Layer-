from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from api.middleware_auth import require_api_key
from api.models import EscrowUpdate, Order, OrderCreate
from api.repository import (
    InvalidTransitionError,
    NotFoundError,
    ValidationError_,
    get_repository,
)

router = APIRouter()


@router.get("/", response_model=list[Order])
def list_orders(
    escrow_status: str | None = Query(default=None),
    buyer_type: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> list[Order]:
    return get_repository().list_orders(
        escrow_status=escrow_status, buyer_type=buyer_type, limit=limit, offset=offset
    )


@router.post("/", response_model=Order, status_code=201, dependencies=[Depends(require_api_key)])
def create_order(payload: OrderCreate) -> Order:
    try:
        return get_repository().create_order(payload)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValidationError_ as exc:
        raise HTTPException(status_code=400, detail=exc.detail) from exc


@router.get("/{order_id}", response_model=Order)
def get_order(order_id: UUID) -> Order:
    try:
        return get_repository().get_order(order_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/{order_id}/escrow", response_model=Order, dependencies=[Depends(require_api_key)])
def update_escrow_status(order_id: UUID, payload: EscrowUpdate) -> Order:
    try:
        return get_repository().update_escrow(order_id, payload.escrow_status)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidTransitionError as exc:
        raise HTTPException(status_code=400, detail=exc.detail) from exc
