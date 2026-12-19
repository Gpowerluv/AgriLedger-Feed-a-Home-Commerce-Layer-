"""Opt-in, minimal public listing data; not an ordering or payment API."""
import os
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from api.middleware_auth import require_api_key
from api.config import get_api_key
from api.repository import NotFoundError, get_repository

router = APIRouter()


def require_marketplace() -> None:
    if os.getenv('ENABLE_PUBLIC_MARKETPLACE', '').lower() != 'true':
        raise HTTPException(status_code=404, detail='Marketplace is not enabled')


def require_publication_key() -> None:
    if not get_api_key():
        raise HTTPException(status_code=503, detail="Publication requires a configured operator key")


class PublicListing(BaseModel):
    id: UUID
    crop_type: str
    quantity_kg: Decimal
    unit_price_ngn: Decimal
    location_state: str


class PublicationUpdate(BaseModel):
    published: bool = Field(description='Publish only after obtaining permission to share this listing and state publicly.')


@router.get('/listings', response_model=list[PublicListing], dependencies=[Depends(require_marketplace)])
def list_public_listings(crop: str | None = Query(default=None, max_length=100),
                         limit: int = Query(default=20, ge=1, le=100),
                         offset: int = Query(default=0, ge=0, le=10000)):
    return get_repository().list_marketplace(crop=crop or None, limit=limit, offset=offset)


@router.put('/listings/{listing_id}/publication', status_code=204,
            dependencies=[Depends(require_marketplace), Depends(require_publication_key), Depends(require_api_key)])
def set_publication(listing_id: UUID, payload: PublicationUpdate):
    try:
        get_repository().set_marketplace_publication(listing_id, payload.published)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
