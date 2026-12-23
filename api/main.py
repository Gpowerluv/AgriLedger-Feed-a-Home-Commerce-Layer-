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


WEB_DIR = Path(__file__).resolve().parent.parent / "web"


def _page(filename: str):
    """Serve a file from web/ if it exists, else fall back to a JSON pointer."""
    path = WEB_DIR / filename
    if path.exists():
        return FileResponse(path)
    return {"status": "ok", "docs": "/docs", "console": "/console"}


@app.get("/", include_in_schema=False)
def landing():
    """Investor landing page + self-contained product demo."""
    return _page("index.html")


@app.get("/console", include_in_schema=False)
@app.get("/console.html", include_in_schema=False)
def console():
    """Operator console that talks to this live API."""
    return _page("console.html")


app.include_router(farms_router, prefix="/farms", tags=["farms"])
app.include_router(listings_router, prefix="/listings", tags=["listings"])
app.include_router(orders_router, prefix="/orders", tags=["orders"])
app.include_router(telemetry_router, prefix="/telemetry", tags=["telemetry"])
app.include_router(analytics_router, prefix="/analytics", tags=["analytics"])