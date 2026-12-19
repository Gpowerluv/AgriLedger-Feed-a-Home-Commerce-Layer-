"""AgriLedger API prototype.

Serves the marketplace at `/` and the operator console at `/operator`.
Persistence: Postgres when DATABASE_URL is set, in-memory otherwise.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import Depends
from api.middleware_auth import require_api_key
from api.config import get_api_key, is_production, get_fee_rate

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from api.config import get_allowed_origins, get_app_env, get_database_url
from api.repository import get_repository
from api.routes.weather import router as weather_router
from api.routes.accounts import router as accounts_router
from api.routes.trading import router as trading_router
from api.routes.marketplace import router as marketplace_router
from api.routes.analytics import router as analytics_router
from api.routes.farms import router as farms_router
from api.routes.listings import router as listings_router
from api.routes.orders import router as orders_router
from api.routes.telemetry import router as telemetry_router

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))

VERSION = "0.4.0-prototype"

@asynccontextmanager
async def lifespan(app: FastAPI):
    get_fee_rate()  # Fail closed for invalid financial configuration.
    if is_production():
        if not get_api_key() or not get_database_url():
            raise RuntimeError("Production requires DATABASE_URL and AGRILEDGER_API_KEY")
        if not get_repository().ping():
            raise RuntimeError("Database is unreachable")
    yield


app = FastAPI(
    lifespan=lifespan,
    title="AgriLedger API",
    version=VERSION,
    description=(
        "B2B farm-to-buyer trace, cold-chain risk, and escrow-ready order API "
        "for Edo/Ondo smallholder clusters. Data routes require X-API-Key "
        "when AGRILEDGER_API_KEY is set."
    ),
)

_origins, _allow_credentials = get_allowed_origins()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=_allow_credentials,
    allow_methods=["GET", "POST", "PUT", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):  # type: ignore[no-untyped-def]
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    if request.url.path in ("/", "/marketplace", "/account", "/operator", "/farmer-guide"):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; connect-src 'self'; "
            "img-src 'self' data:; object-src 'none'; base-uri 'self'"
        )
    return response


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception) -> JSONResponse:  # type: ignore[override]
    logging.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health")
def health(response: Response) -> dict:
    repo = get_repository()
    db_ok: bool | None = None
    try:
        db_ok = repo.ping()
    except Exception:  # noqa: BLE001 - health must never 500 on DB blip
        db_ok = False
    if not db_ok:
        response.status_code = 503
    return {
        "status": "ok" if db_ok else "degraded",
        "version": VERSION,
        "env": get_app_env(),
        "store": repo.name,
        "database_configured": get_database_url() is not None,
        "database_reachable": db_ok,
    }


@app.get("/", include_in_schema=False)
def root():
    return FileResponse(Path(__file__).resolve().parent.parent / "web" / "marketplace.html", media_type="text/html")


@app.get("/operator", include_in_schema=False)
def operator_console():
    return FileResponse(Path(__file__).resolve().parent.parent / "web" / "index.html", media_type="text/html")


app.include_router(farms_router, prefix="/farms", tags=["farms"], dependencies=[Depends(require_api_key)])
app.include_router(listings_router, prefix="/listings", tags=["listings"], dependencies=[Depends(require_api_key)])
app.include_router(orders_router, prefix="/orders", tags=["orders"], dependencies=[Depends(require_api_key)])
app.include_router(telemetry_router, prefix="/telemetry", tags=["telemetry"], dependencies=[Depends(require_api_key)])
app.include_router(analytics_router, prefix="/analytics", tags=["analytics"], dependencies=[Depends(require_api_key)])


@app.get("/marketplace", include_in_schema=False)
def marketplace_page():
    return FileResponse(Path(__file__).resolve().parent.parent / "web" / "marketplace.html", media_type="text/html")


app.include_router(marketplace_router, prefix="/public-marketplace", tags=["marketplace"])
app.include_router(accounts_router, prefix="/accounts", tags=["accounts"])
app.include_router(trading_router, prefix="/test-trading", tags=["test trading"])
app.include_router(weather_router, prefix="/test-weather", tags=["test weather"])


@app.get("/account", include_in_schema=False)
def account_page():
    return FileResponse(Path(__file__).resolve().parent.parent / "web" / "account.html", media_type="text/html")


@app.get("/farmer-guide", include_in_schema=False)
def farmer_guide():
    return FileResponse(Path(__file__).resolve().parent.parent / "web" / "farmer-guide.html", media_type="text/html")


@app.get("/farmer-guide-sw.js", include_in_schema=False)
def farmer_guide_worker():
    return FileResponse(Path(__file__).resolve().parent.parent / "web" / "farmer-guide-sw.js", media_type="text/javascript")
