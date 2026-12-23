from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from api.routes.analytics import router as analytics_router
from api.routes.farms import router as farms_router
from api.routes.listings import router as listings_router
from api.routes.orders import router as orders_router
from api.routes.telemetry import router as telemetry_router

app = FastAPI(title="AgriLedger MVP API", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def root():
    web_index = Path(__file__).resolve().parent.parent / "web" / "index.html"
    if web_index.exists():
        return FileResponse(web_index, media_type="text/html")
    return {"status": "ok", "docs": "/docs"}


app.include_router(farms_router, prefix="/farms", tags=["farms"])
app.include_router(listings_router, prefix="/listings", tags=["listings"])
app.include_router(orders_router, prefix="/orders", tags=["orders"])
app.include_router(telemetry_router, prefix="/telemetry", tags=["telemetry"])
app.include_router(analytics_router, prefix="/analytics", tags=["analytics"])