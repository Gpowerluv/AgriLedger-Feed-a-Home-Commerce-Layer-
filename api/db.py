import os
from uuid import UUID

from api.models import Farm, Listing, Order


class InMemoryStore:
    def __init__(self) -> None:
        self.farms: dict[UUID, Farm] = {}
        self.listings: dict[UUID, Listing] = {}
        self.orders: dict[UUID, Order] = {}
        self.database_url: str | None = os.getenv("DATABASE_URL")


store = InMemoryStore()