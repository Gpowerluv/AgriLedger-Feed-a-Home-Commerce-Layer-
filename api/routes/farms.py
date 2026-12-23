from uuid import UUID, uuid4
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from api.db import store
from api.models import Farm, FarmCreate

router = APIRouter()


class FarmVerify(BaseModel):
    """Field-office verification of a co-operative's contact details."""

    verified: bool


@router.get("/", response_model=list[Farm])
def list_farms() -> list[Farm]:
    return list(store.farms.values())


@router.post("/", response_model=Farm, status_code=201)
def create_farm(payload: FarmCreate) -> Farm:
    farm = Farm(id=uuid4(), **payload.model_dump())
    store.farms[farm.id] = farm
    return farm


@router.get("/{farm_id}", response_model=Farm)
def get_farm(farm_id: UUID) -> Farm:
    farm = store.farms.get(farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    return farm


@router.patch("/{farm_id}", response_model=Farm)
def set_farm_verified(farm_id: UUID, payload: FarmVerify) -> Farm:
    farm = store.farms.get(farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    farm.verified = payload.verified
    return farm
