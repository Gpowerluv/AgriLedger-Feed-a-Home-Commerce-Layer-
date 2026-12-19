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


def test_postgres_high_risk_hold_and_review():
    import psycopg
    from api.models import TelemetryReading

    with psycopg.connect(URL) as conn:
        conn.execute(Path('data/schema.sql').read_text())
    repo = PostgresRepository(URL)
    farm = repo.create_farm(FarmCreate(name='Review', location_state='Edo', contact_phone='123456'))
    listing = repo.create_listing(ListingCreate(farm_id=farm.id, crop_type='Test', quantity_kg='10', unit_price_ngn='3', moisture_pct=21))
    assert listing.status == 'reserved'
    repo.record_telemetry(TelemetryReading(listing_id=listing.id, moisture_pct=10))
    assert repo.get_listing(listing.id).status == 'reserved'
    repo.update_listing_status(listing.id, 'available')
    repo.record_telemetry(TelemetryReading(listing_id=listing.id, moisture_pct=25))
    assert repo.get_listing(listing.id).status == 'reserved'
    repo.update_listing_status(listing.id, 'spoiled')
    assert repo.get_listing(listing.id).status == 'spoiled'


def test_postgres_publication_visibility():
    import psycopg
    from api.models import TelemetryReading

    with psycopg.connect(URL) as conn:
        conn.execute(Path('data/schema.sql').read_text())
        conn.execute(Path('data/marketplace_migration.sql').read_text())
    repo = PostgresRepository(URL)
    farm = repo.create_farm(FarmCreate(name='Private name', location_state='Edo', contact_phone='123456'))
    listing = repo.create_listing(ListingCreate(farm_id=farm.id, crop_type='Unique Test Crop', quantity_kg='10', unit_price_ngn='3'))
    assert not any(row['id'] == listing.id for row in repo.list_marketplace(crop='Unique Test Crop'))
    repo.set_marketplace_publication(listing.id, True)
    matches = [row for row in repo.list_marketplace(crop='Unique Test Crop') if row['id'] == listing.id]
    assert len(matches) == 1
    assert set(matches[0]) == {'id', 'crop_type', 'quantity_kg', 'unit_price_ngn', 'location_state'}
    repo.record_telemetry(TelemetryReading(listing_id=listing.id, moisture_pct=25))
    assert not any(row['id'] == listing.id for row in repo.list_marketplace(crop='Unique Test Crop'))
    repo.set_marketplace_publication(listing.id, False)


def test_postgres_account_profile_is_separate_and_immutable():
    import psycopg
    from uuid import uuid4
    with psycopg.connect(URL) as conn:
        conn.execute(Path('data/accounts_migration.sql').read_text())
    repo = PostgresRepository(URL)
    buyer, stranger = uuid4(), uuid4()
    assert repo.get_account_profile(buyer) is None
    assert repo.create_account_profile(buyer, 'buyer')['role'] == 'buyer'
    assert repo.create_account_profile(buyer, 'seller')['role'] == 'buyer'
    assert repo.get_account_profile(stranger) is None


def test_postgres_trade_concurrency_and_cancellation():
    import psycopg
    from decimal import Decimal
    from uuid import uuid4
    from api.trading import trade_store
    with psycopg.connect(URL) as conn:
        conn.execute(Path('data/accounts_migration.sql').read_text())
        conn.execute(Path('data/trading_migration.sql').read_text())
    repo = PostgresRepository(URL)
    seller, buyer1, buyer2 = uuid4(), uuid4(), uuid4()
    repo.create_account_profile(seller, 'seller')
    repo.create_account_profile(buyer1, 'buyer')
    repo.create_account_profile(buyer2, 'buyer')
    store = trade_store(repo)
    listing = store.create_listing(seller, {'crop':'Integration', 'state':'Edo', 'quantity_kg':Decimal('10'), 'price_ngn':Decimal('3')})
    def buy(buyer):
        try:
            return store.place_order(buyer, listing['id'], Decimal('10'), uuid4())
        except ValidationError_:
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        orders = [x for x in pool.map(buy, [buyer1, buyer2]) if x]
    assert len(orders) == 1
    order = orders[0]
    assert store.cancel(order['buyer_id'], order['id'])['status'] == 'cancelled'
    assert store.cancel(order['buyer_id'], order['id'])['status'] == 'cancelled'
    assert store.my_listings(seller)[0]['quantity_kg'] == Decimal('10')


def test_postgres_cancel_dispute_race_preserves_stock():
    import psycopg
    from decimal import Decimal
    from uuid import uuid4
    from api.trading import trade_store
    with psycopg.connect(URL) as conn:
        conn.execute(Path('data/accounts_migration.sql').read_text())
        conn.execute(Path('data/trading_migration.sql').read_text())
    repo = PostgresRepository(URL)
    seller, buyer = uuid4(), uuid4()
    repo.create_account_profile(seller, 'seller')
    repo.create_account_profile(buyer, 'buyer')
    store = trade_store(repo)
    listing = store.create_listing(seller, {'crop':'Race', 'state':'Edo', 'quantity_kg':Decimal('10'), 'price_ngn':Decimal('3')})
    order = store.place_order(buyer, listing['id'], Decimal('4'), uuid4())
    def attempt(kind):
        try:
            return store.cancel(buyer, order['id']) if kind == 'cancel' else store.dispute(seller, order['id'], 'test')
        except ValidationError_:
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        cancelled, disputed = list(pool.map(attempt, ('cancel', 'dispute')))
    assert (cancelled is None) != (disputed is None)
    remaining = store.my_listings(seller)[0]['quantity_kg']
    assert remaining == (Decimal('10') if cancelled else Decimal('6'))


def test_postgres_listing_edit_rejects_stale_stock():
    import psycopg
    from decimal import Decimal
    from uuid import uuid4
    from api.trading import trade_store
    with psycopg.connect(URL) as conn:
        conn.execute(Path('data/accounts_migration.sql').read_text())
        conn.execute(Path('data/trading_migration.sql').read_text())
    repo = PostgresRepository(URL)
    seller, buyer = uuid4(), uuid4()
    repo.create_account_profile(seller, 'seller')
    repo.create_account_profile(buyer, 'buyer')
    store = trade_store(repo)
    listing = store.create_listing(seller, {'crop':'Edit', 'state':'Edo', 'quantity_kg':Decimal('10'), 'price_ngn':Decimal('3')})
    order = store.place_order(buyer, listing['id'], Decimal('4'), uuid4())
    with pytest.raises(ValidationError_):
        store.update_listing(seller, listing['id'], Decimal('0'), Decimal('4'), Decimal('10'), Decimal('3'))
    result = store.update_listing(seller, listing['id'], Decimal('0'), Decimal('4'), Decimal('6'), Decimal('3'))
    assert result['quantity_kg'] == Decimal('0')
    store.cancel(buyer, order['id'])
    assert store.my_listings(seller)[0]['quantity_kg'] == Decimal('4')
    assert store.my_orders(buyer)[0]['total_ngn'] == Decimal('12')
