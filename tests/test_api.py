from uuid import uuid4
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_listing_order_and_telemetry_flow() -> None:
    farm_id = str(uuid4())
    listing_res = client.post(
        "/listings/",
        json={
            "farm_id": farm_id,
            "crop_type": "Cassava",
            "quantity_kg": 500,
            "unit_price_ngn": 350,
            "moisture_pct": 13.0,
        },
    )
    assert listing_res.status_code == 201
    listing_id = listing_res.json()["id"]

    order_res = client.post(
        "/orders/",
        json={
            "listing_id": listing_id,
            "buyer_name": "Benin Cold Hub",
            "buyer_type": "cold_hub",
            "quantity_kg": 200,
        },
    )
    assert order_res.status_code == 201
    order_data = order_res.json()
    assert order_data["gross_amount_ngn"] == 70000.0
    assert order_data["platform_fee_ngn"] == 3500.0

    telemetry_res = client.post(
        "/telemetry/",
        json={"listing_id": listing_id, "moisture_pct": 21.5, "ambient_temp_c": 32.0},
    )
    assert telemetry_res.status_code == 200
    assert telemetry_res.json()["risk_level"] == "high"