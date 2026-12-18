"""Integration test against a dedicated throwaway database only."""
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from api.models import FarmCreate, ListingCreate, OrderCreate
from api.repository import PostgresRepository, ValidationError_

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="requires dedicated TEST_DATABASE_URL")


def test_postgres_transaction_and_telemetry():
    import psycopg

    # TEST_DATABASE_URL must point to a disposable database. Schema creation and
    # uniquely identified inserts are intentional; do not use a production URL.
    with psycopg.connect(URL) as conn:
        conn.execute(Path("data/schema.sql").read_text())
    repo = PostgresRepository(URL)
    farm = repo.create_farm(FarmCreate(name="Integration", location_state="Edo", contact_phone="123456"))
    listing = repo.create_listing(ListingCreate(farm_id=farm.id, crop_type="Test", quantity_kg="10", unit_price_ngn="3"))
    order = OrderCreate(listing_id=listing.id, buyer_name="Test", buyer_type="grocer", quantity_kg="10")

    def buy():
        try:
            return repo.create_order(order)
        except ValidationError_:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: buy(), range(2)))
    assert sum(result is not None for result in results) == 1
    assert repo.get_listing(listing.id).status == "sold"
    from api.models import TelemetryReading
    assert repo.record_telemetry(TelemetryReading(listing_id=listing.id, moisture_pct=12)).risk_level == "low"
    assert len(repo.list_telemetry(listing.id)) == 1
