from fastapi import FastAPI

from api.routes.listings import router as listings_router
from api.routes.orders import router as orders_router
from api.routes.telemetry import router as telemetry_router

app = FastAPI(title="AgriLedger MVP API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(listings_router, prefix="/listings", tags=["listings"])
app.include_router(orders_router, prefix="/orders", tags=["orders"])
app.include_router(telemetry_router, prefix="/telemetry", tags=["telemetry"])