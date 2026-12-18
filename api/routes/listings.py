from uuid import UUID, uuid4
from fastapi import APIRouter, HTTPException

from api.db import store
from api.models import Listing, ListingCreate

router = APIRouter()


@router.get("/", response_model=list[Listing])
def list_listings() -> list[Listing]:
    return list(store.listings.values())


@router.post("/", response_model=Listing, status_code=201)
def create_listing(payload: ListingCreate) -> Listing:
    listing = Listing(id=uuid4(), **payload.model_dump())
    store.listings[listing.id] = listing
    return listing


@router.get("/{listing_id}", response_model=Listing)
def get_listing(listing_id: UUID) -> Listing:
    listing = store.listings.get(listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    return listing