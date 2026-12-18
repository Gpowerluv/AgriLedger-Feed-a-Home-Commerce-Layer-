from uuid import UUID, uuid4
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter()


class ListingCreate(BaseModel):
    farm_id: UUID
    crop_type: str = Field(min_length=1)
    quantity_kg: float = Field(gt=0)
    unit_price_ngn: float = Field(gt=0)
    moisture_pct: float | None = Field(default=None, ge=0, le=100)


class Listing(ListingCreate):
    id: UUID
    status: str = "available"


LISTINGS: dict[UUID, Listing] = {}


@router.get("/", response_model=list[Listing])
def list_listings() -> list[Listing]:
    return list(LISTINGS.values())


@router.post("/", response_model=Listing, status_code=201)
def create_listing(payload: ListingCreate) -> Listing:
    listing = Listing(id=uuid4(), **payload.model_dump())
    LISTINGS[listing.id] = listing
    return listing


@router.get("/{listing_id}", response_model=Listing)
def get_listing(listing_id: UUID) -> Listing:
    listing = LISTINGS.get(listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    return listing