"""Seed a live API with demo data: farm -> listing -> order.

Usage: BASE_URL=http://127.0.0.1:8000 python scripts/seed_demo.py
If AGRILEDGER_API_KEY is set on the server, pass it via X_API_KEY env.
"""

import os

import httpx

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000")
HEADERS = {}
if os.getenv("X_API_KEY"):
    HEADERS["X-API-Key"] = os.environ["X_API_KEY"]


def main() -> None:
    with httpx.Client(base_url=BASE_URL, timeout=10.0, headers=HEADERS) as client:
        farm = client.post(
            "/farms/",
            json={
                "name": "Oka Cluster Co-op",
                "location_state": "Edo",
                "cluster_area": "Benin City",
                "contact_phone": "+2348000000001",
            },
        )
        farm.raise_for_status()
        farm_id = farm.json()["id"]
        print("Seeded farm:", farm_id)

        listing = client.post(
            "/listings/",
            json={
                "farm_id": farm_id,
                "crop_type": "Cassava",
                "quantity_kg": 1200,
                "unit_price_ngn": 350,
                "moisture_pct": 13.5,
            },
        )
        listing.raise_for_status()
        listing_id = listing.json()["id"]
        print("Seeded listing:", listing_id)

        order = client.post(
            "/orders/",
            json={
                "listing_id": listing_id,
                "buyer_name": "Benin Cold Hub",
                "buyer_type": "cold_hub",
                "quantity_kg": 300,
            },
        )
        order.raise_for_status()
        print("Seeded order:", order.json()["id"])


if __name__ == "__main__":
    main()
