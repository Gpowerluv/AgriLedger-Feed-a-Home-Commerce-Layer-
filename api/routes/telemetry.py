from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from api.middleware_auth import require_api_key
from api.models import TelemetryReading, TelemetryRecord, TelemetryResponse
from api.repository import NotFoundError, get_repository

router = APIRouter()


@router.post("/", response_model=TelemetryResponse, dependencies=[Depends(require_api_key)])
def record_telemetry(payload: TelemetryReading) -> TelemetryResponse:
    try:
        return get_repository().record_telemetry(payload)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/", response_model=list[TelemetryRecord])
def list_telemetry(
    listing_id: UUID | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> list[TelemetryRecord]:
    return get_repository().list_telemetry(listing_id=listing_id, limit=limit, offset=offset)
