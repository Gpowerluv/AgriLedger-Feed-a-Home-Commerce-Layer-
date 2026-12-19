import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.repository import reset_repository_for_tests

client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_store():
    reset_repository_for_tests()
    yield


def _make_farm(client: TestClient) -> str:
    res = client.post(
        "/farms/",
        json={
            "name": "Oka Cluster Co-op",
            "location_state": "Edo",
            "cluster_area": "Benin City",
            "contact_phone": "+2348000000001",
        },
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


def _make_listing(client: TestClient, farm_id: str, qty: float = 500) -> str:
    res = client.post(
        "/listings/",
        json={
            "farm_id": farm_id,
            "crop_type": "Cassava",
            "quantity_kg": qty,
            "unit_price_ngn": 350,
            "moisture_pct": 13.0,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


def test_health() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["store"] == "memory"
    assert "version" in body


def test_root_serves_console() -> None:
    res = client.get("/")
    assert res.status_code == 200
    assert "AgriLedger" in res.text


def test_full_farm_to_analytics_flow() -> None:
    farm_id = _make_farm(client)
    listing_id = _make_listing(client, farm_id)

    order_res = client.post(
        "/orders/",
        json={
            "listing_id": listing_id,
            "buyer_name": "Benin Cold Hub",
            "buyer_type": "cold_hub",
            "quantity_kg": 200,
        },
    )
    assert order_res.status_code == 201, order_res.text
    order_data = order_res.json()
    order_id = order_data["id"]
    assert order_data["gross_amount_ngn"] == "70000.00"
    assert order_data["platform_fee_ngn"] == "3500.00"
    assert order_data["net_payout_ngn"] == "66500.00"

    escrow_res = client.patch(f"/orders/{order_id}/escrow", json={"escrow_status": "funded"})
    assert escrow_res.status_code == 200
    assert escrow_res.json()["escrow_status"] == "funded"

    telemetry_res = client.post(
        "/telemetry/",
        json={"listing_id": listing_id, "moisture_pct": 21.5, "ambient_temp_c": 32.0},
    )
    assert telemetry_res.status_code == 200
    assert telemetry_res.json()["risk_level"] == "high"
    assert telemetry_res.json()["alert"] is not None

    summary_res = client.get("/analytics/summary")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["total_farms"] == 1
    assert summary["total_orders"] == 1
    assert summary["platform_revenue_ngn"] == 3500.0
    assert summary["spoiled_lots"] == 1


def test_listing_requires_existing_farm() -> None:
    res = client.post(
        "/listings/",
        json={
            "farm_id": "11111111-1111-1111-1111-111111111111",
            "crop_type": "Cassava",
            "quantity_kg": 100,
            "unit_price_ngn": 350,
        },
    )
    assert res.status_code == 404


def test_order_rejects_oversell_and_spoiled() -> None:
    farm_id = _make_farm(client)
    listing_id = _make_listing(client, farm_id, qty=100)

    over = client.post(
        "/orders/",
        json={"listing_id": listing_id, "buyer_name": "B", "buyer_type": "grocer", "quantity_kg": 101},
    )
    assert over.status_code == 400

    client.post("/telemetry/", json={"listing_id": listing_id, "moisture_pct": 25.0})
    spoiled = client.post(
        "/orders/",
        json={"listing_id": listing_id, "buyer_name": "B", "buyer_type": "grocer", "quantity_kg": 10},
    )
    assert spoiled.status_code == 400


def test_escrow_state_machine() -> None:
    farm_id = _make_farm(client)
    listing_id = _make_listing(client, farm_id)
    order_id = client.post(
        "/orders/",
        json={"listing_id": listing_id, "buyer_name": "B", "buyer_type": "grocer", "quantity_kg": 10},
    ).json()["id"]

    # pending -> released is illegal
    bad = client.patch(f"/orders/{order_id}/escrow", json={"escrow_status": "released"})
    assert bad.status_code == 400

    assert client.patch(f"/orders/{order_id}/escrow", json={"escrow_status": "funded"}).status_code == 200
    assert client.patch(f"/orders/{order_id}/escrow", json={"escrow_status": "released"}).status_code == 200
    # released is terminal
    terminal = client.patch(f"/orders/{order_id}/escrow", json={"escrow_status": "refunded"})
    assert terminal.status_code == 400


def test_pagination_and_filters() -> None:
    farm_id = _make_farm(client)
    _make_listing(client, farm_id)
    _make_listing(client, farm_id)

    all_listings = client.get("/listings/")
    assert len(all_listings.json()) == 2
    paged = client.get("/listings/?limit=1&offset=1")
    assert len(paged.json()) == 1
    filtered = client.get("/listings/?status=available&crop_type=cassava")
    assert len(filtered.json()) == 2
    none = client.get("/listings/?status=sold")
    assert len(none.json()) == 0


def test_telemetry_history() -> None:
    farm_id = _make_farm(client)
    listing_id = _make_listing(client, farm_id)
    client.post("/telemetry/", json={"listing_id": listing_id, "moisture_pct": 12.0})
    client.post("/telemetry/", json={"listing_id": listing_id, "moisture_pct": 16.0})
    res = client.get(f"/telemetry/?listing_id={listing_id}")
    assert res.status_code == 200
    assert len(res.json()) == 2
    assert res.json()[0]["risk_level"] == "moderate"
    page = client.get(f"/telemetry/?listing_id={listing_id}&limit=1&offset=1")
    assert len(page.json()) == 1
    assert page.json()[0]["risk_level"] == "low"
    assert client.get("/telemetry/?offset=-1").status_code == 422


def test_api_key_guard(monkeypatch) -> None:
    monkeypatch.setenv("AGRILEDGER_API_KEY", "test-secret")
    try:
        denied = client.post(
            "/farms/",
            json={"name": "X", "location_state": "Edo", "contact_phone": "+2348000000001"},
        )
        assert denied.status_code == 401
        allowed = client.post(
            "/farms/",
            json={"name": "X", "location_state": "Edo", "contact_phone": "+2348000000001"},
            headers={"X-API-Key": "test-secret"},
        )
        assert allowed.status_code == 201
        # Reads require the same key to protect personal and commercial data
        assert client.get("/farms/").status_code == 401
        assert client.get("/farms/", headers={"X-API-Key": "test-secret"}).status_code == 200
    finally:
        monkeypatch.delenv("AGRILEDGER_API_KEY", raising=False)


def test_sold_listing_is_readable_and_cannot_reopen() -> None:
    farm = _make_farm(client)
    listing = _make_listing(client, farm, qty=10)
    order = client.post('/orders/', json={'listing_id': listing, 'buyer_name': 'B', 'buyer_type': 'grocer', 'quantity_kg': 10})
    assert order.status_code == 201
    assert client.get(f'/listings/{listing}').json()['status'] == 'sold'
    assert client.patch(f'/listings/{listing}/status', json={'status': 'available'}).status_code == 400
    assert client.post('/orders/', json={'listing_id': listing, 'buyer_name': 'B', 'buyer_type': 'grocer', 'quantity_kg': 1}).status_code == 400


def test_quantity_precision_is_rejected() -> None:
    farm = _make_farm(client)
    response = client.post('/listings/', json={'farm_id': farm, 'crop_type': 'Cassava', 'quantity_kg': '0.001', 'unit_price_ngn': '3'})
    assert response.status_code == 422


def test_unrepresentable_order_rejected_without_reducing_stock() -> None:
    farm = _make_farm(client)
    listing_res = client.post('/listings/', json={
        'farm_id': farm, 'crop_type': 'Cassava',
        'quantity_kg': '9999999999.99', 'unit_price_ngn': '9999999999.99',
    })
    assert listing_res.status_code == 201
    listing = listing_res.json()['id']
    response = client.post('/orders/', json={
        'listing_id': listing, 'buyer_name': 'Test', 'buyer_type': 'grocer',
        'quantity_kg': '9999999999.99',
    })
    assert response.status_code == 400
    assert client.get(f'/listings/{listing}').json()['quantity_kg'] == '9999999999.99'
    assert client.get('/orders/').json() == []


def test_sub_kobo_order_rejected_without_reducing_stock() -> None:
    farm = _make_farm(client)
    listing = client.post('/listings/', json={
        'farm_id': farm, 'crop_type': 'Test', 'quantity_kg': '1.00', 'unit_price_ngn': '0.01',
    }).json()['id']
    response = client.post('/orders/', json={
        'listing_id': listing, 'buyer_name': 'Test', 'buyer_type': 'grocer', 'quantity_kg': '0.01',
    })
    assert response.status_code == 400
    assert client.get(f'/listings/{listing}').json()['quantity_kg'] == '1.00'


def test_console_security_headers() -> None:
    response = client.get('/')
    assert "connect-src 'self'" in response.headers['content-security-policy']
    assert response.headers['cache-control'] == 'no-store'


def test_concurrent_orders_cannot_oversell() -> None:
    from concurrent.futures import ThreadPoolExecutor
    farm = _make_farm(client)
    listing = _make_listing(client, farm, qty=10)
    payload = {'listing_id': listing, 'buyer_name': 'Test', 'buyer_type': 'grocer', 'quantity_kg': 10}
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: client.post('/orders/', json=payload), range(2)))
    assert sorted(r.status_code for r in responses) == [201, 400]
    assert len(client.get('/orders/').json()) == 1
    assert client.get(f'/listings/{listing}').json()['quantity_kg'] == '0.00'


def test_missing_resources_are_404():
    missing = '11111111-1111-1111-1111-111111111111'
    assert client.get(f'/farms/{missing}').status_code == 404
    assert client.get(f'/listings/{missing}').status_code == 404
    assert client.get(f'/orders/{missing}').status_code == 404
    assert client.post('/telemetry/', json={'listing_id': missing, 'moisture_pct': 12}).status_code == 404
