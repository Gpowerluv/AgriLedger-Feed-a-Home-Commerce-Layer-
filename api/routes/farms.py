from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from api.middleware_auth import require_api_key
from api.models import Farm, FarmCreate
from api.repository import NotFoundError, get_repository

router = APIRouter()


@router.get("/", response_model=list[Farm])
def list_farms(
    state: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> list[Farm]:
    return get_repository().list_farms(state=state, limit=limit, offset=offset)


@router.post("/", response_model=Farm, status_code=201, dependencies=[Depends(require_api_key)])
def create_farm(payload: FarmCreate) -> Farm:
    return get_repository().create_farm(payload)


@router.get("/{farm_id}", response_model=Farm)
def get_farm(farm_id: UUID) -> Farm:
    try:
        return get_repository().get_farm(farm_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
