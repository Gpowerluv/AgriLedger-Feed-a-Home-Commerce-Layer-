from uuid import UUID, uuid4
from fastapi import APIRouter, HTTPException

from api.db import store
from api.models import Farm, FarmCreate

router = APIRouter()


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