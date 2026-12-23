from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_full_farm_to_analytics_flow() -> None:
    farm_res = client.post(
        "/farms/",
        json={
            "name": "Oka Cluster Co-op",
            "location_state": "Edo",
            "cluster_area": "Benin City",
            "contact_phone": "+2348000000001",
        },
    )
    assert farm_res.status_code == 201
    farm_id = farm_res.json()["id"]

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
    order_id = order_data["id"]
    assert order_data["gross_amount_ngn"] == 70000.0
    assert order_data["platform_fee_ngn"] == 3500.0

    escrow_res = client.patch(
        f"/orders/{order_id}/escrow",
        json={"escrow_status": "funded"},
    )
    assert escrow_res.status_code == 200
    assert escrow_res.json()["escrow_status"] == "funded"

    telemetry_res = client.post(
        "/telemetry/",
        json={"listing_id": listing_id, "moisture_pct": 21.5, "ambient_temp_c": 32.0},
    )
    assert telemetry_res.status_code == 200
    assert telemetry_res.json()["risk_level"] == "high"

    summary_res = client.get("/analytics/summary")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["total_farms"] >= 1
    assert summary["total_orders"] >= 1
    assert summary["platform_revenue_ngn"] >= 3500.0


def test_verify_farm() -> None:
    farm_res = client.post(
        "/farms/",
        json={
            "name": "Irele Growers Co-op",
            "location_state": "Ondo",
            "cluster_area": "Irele",
            "contact_phone": "+2348000000009",
        },
    )
    assert farm_res.status_code == 201
    farm_id = farm_res.json()["id"]
    assert farm_res.json()["verified"] is False

    res = client.patch(f"/farms/{farm_id}", json={"verified": True})
    assert res.status_code == 200
    assert res.json()["verified"] is True

    assert client.get(f"/farms/{farm_id}").json()["verified"] is True


def test_verify_unknown_farm_returns_404() -> None:
    res = client.patch("/farms/00000000-0000-4000-a000-000000000000", json={"verified": True})
    assert res.status_code == 404
    assert res.json()["detail"] == "Farm not found"
