from fastapi import APIRouter

from api.repository import get_repository

router = APIRouter()


@router.get("/summary")
def get_summary() -> dict[str, float | int]:
    return get_repository().summary()
