from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from api.middleware_auth import require_api_key
from api.models import Listing, ListingCreate, ListingStatusUpdate
from api.repository import NotFoundError, ValidationError_, get_repository

router = APIRouter()


@router.get("/", response_model=list[Listing])
def list_listings(
    status: str | None = Query(default=None),
    farm_id: UUID | None = Query(default=None),
    crop_type: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> list[Listing]:
    return get_repository().list_listings(
        status=status, farm_id=farm_id, crop_type=crop_type, limit=limit, offset=offset
    )


@router.post("/", response_model=Listing, status_code=201, dependencies=[Depends(require_api_key)])
def create_listing(payload: ListingCreate) -> Listing:
    try:
        return get_repository().create_listing(payload)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValidationError_ as exc:
        raise HTTPException(status_code=400, detail=exc.detail) from exc


@router.get("/{listing_id}", response_model=Listing)
def get_listing(listing_id: UUID) -> Listing:
    try:
        return get_repository().get_listing(listing_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValidationError_ as exc:
        raise HTTPException(status_code=400, detail=exc.detail) from exc


@router.patch("/{listing_id}/status", response_model=Listing, dependencies=[Depends(require_api_key)])
def update_listing_status(listing_id: UUID, payload: ListingStatusUpdate) -> Listing:
    try:
        return get_repository().update_listing_status(listing_id, payload.status)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValidationError_ as exc:
        raise HTTPException(status_code=400, detail=exc.detail) from exc
