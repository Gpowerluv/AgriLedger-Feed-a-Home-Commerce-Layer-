from uuid import UUID
import httpx

BASE_URL = "http://127.0.0.1:8000"


def main() -> None:
    farm_id = UUID("11111111-1111-1111-1111-111111111111")
    with httpx.Client(base_url=BASE_URL, timeout=10.0) as client:
        listing = client.post(
            "/listings/",
            json={
                "farm_id": str(farm_id),
                "crop_type": "Cassava",
                "quantity_kg": 1200,
                "unit_price_ngn": 350,
                "moisture_pct": 13.5,
            },
        )
        listing.raise_for_status()
        listing_id = listing.json()["id"]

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
        print("Seeded listing:", listing_id)
        print("Seeded order:", order.json()["id"])


if __name__ == "__main__":
    main()