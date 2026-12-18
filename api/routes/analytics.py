from fastapi import APIRouter

from api.db import store

router = APIRouter()


@router.get("/summary")
def get_summary() -> dict[str, float | int]:
    total_farms = len(store.farms)
    total_listings = len(store.listings)
    available_kg = round(
        sum(l.quantity_kg for l in store.listings.values() if l.status == "available"),
        2,
    )
    spoiled_lots = sum(1 for l in store.listings.values() if l.status == "spoiled")
    total_orders = len(store.orders)
    gross_gmv_ngn = round(sum(o.gross_amount_ngn for o in store.orders.values()), 2)
    platform_revenue_ngn = round(sum(o.platform_fee_ngn for o in store.orders.values()), 2)

    return {
        "total_farms": total_farms,
        "total_listings": total_listings,
        "available_kg": available_kg,
        "spoiled_lots": spoiled_lots,
        "total_orders": total_orders,
        "gross_gmv_ngn": gross_gmv_ngn,
        "platform_revenue_ngn": platform_revenue_ngn,
    }