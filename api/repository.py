"""Repository layer: Postgres when DATABASE_URL is set, in-memory otherwise.

Routes talk to this layer only, so swapping stores never touches the API.
Money is handled as Decimal end-to-end (quantised to kobo / 2dp).
"""

from __future__ import annotations

import threading
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID, uuid4

from api.alerts import dispatch_alert, format_spoilage_alert
from api.config import get_database_url, get_fee_rate
from api.models import (
    ALLOWED_ESCROW_TRANSITIONS,
    EscrowStatus,
    Farm,
    FarmCreate,
    Listing,
    ListingCreate,
    Order,
    OrderCreate,
    TelemetryReading,
    TelemetryRecord,
    TelemetryResponse,
    risk_for_moisture,
    utcnow,
)

CENT = Decimal("0.01")
MAX_ORDER_AMOUNT = Decimal("999999999999.99")  # numeric(14,2)


class NotFoundError(Exception):
    pass


class ValidationError_(Exception):
    """Domain validation failure -> HTTP 400."""

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class InvalidTransitionError(Exception):
    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


def calculate_order_amounts(quantity: Decimal, price: Decimal) -> tuple[Decimal, Decimal]:
    """Calculate positive, database-safe indicative amounts before changing inventory."""
    gross = (quantity * price).quantize(CENT, rounding=ROUND_HALF_UP)
    if gross <= 0 or gross > MAX_ORDER_AMOUNT:
        raise ValidationError_("Order amount must be at least ₦0.01 and fit the supported limit")
    fee = (gross * get_fee_rate()).quantize(CENT, rounding=ROUND_HALF_UP)
    return gross, fee


# ---------------------------------------------------------------------------
# In-memory implementation (local dev, CI, demo without a database)
# ---------------------------------------------------------------------------
class InMemoryRepository:
    name = "memory"

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.farms: dict[UUID, Farm] = {}
        self.listings: dict[UUID, Listing] = {}
        self.orders: dict[UUID, Order] = {}
        self.telemetry: list[TelemetryRecord] = []
        self.marketplace_published: set[UUID] = set()
        self.account_profiles: dict[UUID, str] = {}

    def create_account_profile(self, user_id: UUID, role: str) -> dict:
        with self._lock:
            existing = self.account_profiles.setdefault(user_id, role)
            return {"user_id": user_id, "role": existing}

    def get_account_profile(self, user_id: UUID) -> dict | None:
        with self._lock:
            role = self.account_profiles.get(user_id)
            return {"user_id": user_id, "role": role} if role else None

    # -- farms -------------------------------------------------------------
    def create_farm(self, payload: FarmCreate) -> Farm:
        with self._lock:
            farm = Farm(id=uuid4(), created_at=utcnow(), **payload.model_dump())
            self.farms[farm.id] = farm
            return farm

    def list_farms(self, *, state: str | None = None, limit: int = 100, offset: int = 0) -> list[Farm]:
        with self._lock:
            items = list(self.farms.values())
        if state:
            items = [f for f in items if f.location_state.lower() == state.lower()]
        return items[offset : offset + limit]

    def get_farm(self, farm_id: UUID) -> Farm:
        with self._lock:
            farm = self.farms.get(farm_id)
        if not farm:
            raise NotFoundError("Farm not found")
        return farm

    # -- listings ----------------------------------------------------------
    def create_listing(self, payload: ListingCreate) -> Listing:
        with self._lock:
            if payload.farm_id not in self.farms:
                raise NotFoundError("Farm not found")
            now = utcnow()
            status = "reserved" if payload.moisture_pct is not None and risk_for_moisture(payload.moisture_pct) == "high" else "available"
            listing = Listing(id=uuid4(), status=status, created_at=now, updated_at=now, **payload.model_dump())
            self.listings[listing.id] = listing
            return listing

    def list_listings(
        self,
        *,
        status: str | None = None,
        farm_id: UUID | None = None,
        crop_type: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Listing]:
        with self._lock:
            items = list(self.listings.values())
        if status:
            items = [l for l in items if l.status == status]
        if farm_id:
            items = [l for l in items if l.farm_id == farm_id]
        if crop_type:
            items = [l for l in items if l.crop_type.lower() == crop_type.lower()]
        return items[offset : offset + limit]

    def get_listing(self, listing_id: UUID) -> Listing:
        with self._lock:
            listing = self.listings.get(listing_id)
        if not listing:
            raise NotFoundError("Listing not found")
        return listing

    def update_listing_status(self, listing_id: UUID, status: str) -> Listing:
        with self._lock:
            listing = self.listings.get(listing_id)
            if not listing:
                raise NotFoundError("Listing not found")
            if listing.status == "sold" or listing.quantity_kg == 0:
                raise ValidationError_("Sold listings cannot be reopened")
            listing.status = status  # type: ignore[assignment]
            listing.updated_at = utcnow()
            return listing

    def set_marketplace_publication(self, listing_id: UUID, published: bool) -> None:
        with self._lock:
            if listing_id not in self.listings:
                raise NotFoundError("Listing not found")
            if published:
                self.marketplace_published.add(listing_id)
            else:
                self.marketplace_published.discard(listing_id)

    def list_marketplace(self, *, crop: str | None = None, limit: int = 20, offset: int = 0) -> list[dict]:
        with self._lock:
            listings = sorted(self.listings.values(), key=lambda l: (l.created_at, l.id))
            return [{"id": l.id, "crop_type": l.crop_type, "quantity_kg": l.quantity_kg,
                     "unit_price_ngn": l.unit_price_ngn, "location_state": self.farms[l.farm_id].location_state}
                    for l in listings if l.id in self.marketplace_published and l.status == "available"
                    and l.quantity_kg > 0 and (not crop or crop.casefold() in l.crop_type.casefold())][offset:offset + limit]

    # -- orders ------------------------------------------------------------
    def create_order(self, payload: OrderCreate) -> Order:
        with self._lock:
            listing = self.listings.get(payload.listing_id)
            if not listing:
                raise NotFoundError("Listing not found")
            if listing.status != "available":
                raise ValidationError_(
                    f"Listing is not available (status: {listing.status})"
                )
            if payload.quantity_kg > listing.quantity_kg:
                raise ValidationError_("Requested quantity exceeds listing")

            gross, fee = calculate_order_amounts(payload.quantity_kg, listing.unit_price_ngn)

            listing.quantity_kg = (listing.quantity_kg - payload.quantity_kg).quantize(CENT)
            listing.updated_at = utcnow()
            if listing.quantity_kg == 0:
                listing.status = "sold"

            now = utcnow()
            order = Order(
                id=uuid4(),
                created_at=now,
                updated_at=now,
                gross_amount_ngn=gross,
                platform_fee_ngn=fee,
                **payload.model_dump(),
            )
            self.orders[order.id] = order
            return order

    def list_orders(
        self,
        *,
        escrow_status: str | None = None,
        buyer_type: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Order]:
        with self._lock:
            items = list(self.orders.values())
        if escrow_status:
            items = [o for o in items if o.escrow_status == escrow_status]
        if buyer_type:
            items = [o for o in items if o.buyer_type == buyer_type]
        return items[offset : offset + limit]

    def get_order(self, order_id: UUID) -> Order:
        with self._lock:
            order = self.orders.get(order_id)
        if not order:
            raise NotFoundError("Order not found")
        return order

    def update_escrow(self, order_id: UUID, new_status: EscrowStatus) -> Order:
        with self._lock:
            order = self.orders.get(order_id)
            if not order:
                raise NotFoundError("Order not found")
            allowed = ALLOWED_ESCROW_TRANSITIONS.get(order.escrow_status, set())
            if new_status not in allowed:
                raise InvalidTransitionError(
                    f"Invalid escrow transition: {order.escrow_status} -> {new_status}. "
                    f"Allowed: {sorted(allowed) or 'none (terminal)'}"
                )
            order.escrow_status = new_status
            order.updated_at = utcnow()
            return order

    # -- telemetry ---------------------------------------------------------
    def record_telemetry(self, payload: TelemetryReading) -> TelemetryResponse:
        with self._lock:
            listing = self.listings.get(payload.listing_id)
            if not listing:
                raise NotFoundError("Listing not found")
            risk = risk_for_moisture(payload.moisture_pct)
            now = utcnow()
            listing.moisture_pct = payload.moisture_pct
            listing.updated_at = now
            if risk == "high" and listing.status == "available":
                listing.status = "reserved"
            record = TelemetryRecord(
                id=uuid4(),
                listing_id=payload.listing_id,
                moisture_pct=payload.moisture_pct,
                ambient_temp_c=payload.ambient_temp_c,
                risk_level=risk,
                recorded_at=now,
            )
            self.telemetry.append(record)
            crop_type = listing.crop_type

        alert = None
        if risk in ("moderate", "high"):
            alert = format_spoilage_alert(payload.listing_id, crop_type, payload.moisture_pct, risk)
            dispatch_alert(alert)
        return TelemetryResponse(
            listing_id=payload.listing_id, risk_level=risk, recorded_at=now, alert=alert
        )

    def list_telemetry(self, listing_id: UUID | None = None, limit: int = 100, offset: int = 0) -> list[TelemetryRecord]:
        with self._lock:
            items = list(self.telemetry)
        if listing_id:
            items = [t for t in items if t.listing_id == listing_id]
        items.sort(key=lambda t: (t.recorded_at, t.id), reverse=True)
        return items[offset : offset + limit]

    # -- analytics ---------------------------------------------------------
    def summary(self) -> dict[str, float | int]:
        with self._lock:
            farms = list(self.farms.values())
            listings = list(self.listings.values())
            orders = list(self.orders.values())
        available_kg = sum(
            (l.quantity_kg for l in listings if l.status == "available"), Decimal("0")
        )
        return {
            "total_farms": len(farms),
            "total_listings": len(listings),
            "available_kg": float(available_kg.quantize(CENT)),
            "spoiled_lots": sum(1 for l in listings if l.status == "spoiled"),
            "total_orders": len(orders),
            "gross_gmv_ngn": float(
                sum((o.gross_amount_ngn for o in orders), Decimal("0")).quantize(CENT)
            ),
            "platform_revenue_ngn": float(
                sum((o.platform_fee_ngn for o in orders), Decimal("0")).quantize(CENT)
            ),
        }

    def ping(self) -> bool:
        return True


# ---------------------------------------------------------------------------
# Postgres implementation (Supabase / Render Postgres / any Postgres)
# ---------------------------------------------------------------------------
def _require_psycopg():
    try:
        import psycopg  # type: ignore
        from psycopg.rows import dict_row  # type: ignore

        return psycopg, dict_row
    except ImportError as exc:
        raise RuntimeError(
            'Postgres mode needs psycopg: pip install "psycopg[binary]"'
        ) from exc


class PostgresRepository:
    name = "postgres"

    def __init__(self, database_url: str):
        self._psycopg, self._dict_row = _require_psycopg()
        self._url = database_url

    def _conn(self):
        return self._psycopg.connect(self._url, row_factory=self._dict_row)

    def create_account_profile(self, user_id: UUID, role: str) -> dict:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("insert into account_profiles (user_id, role) values (%s, %s) on conflict do nothing", (str(user_id), role))
            cur.execute("select user_id, role from account_profiles where user_id=%s", (str(user_id),))
            return cur.fetchone()

    def get_account_profile(self, user_id: UUID) -> dict | None:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("select user_id, role from account_profiles where user_id=%s", (str(user_id),))
            return cur.fetchone()

    @staticmethod
    def _farm(row: dict) -> Farm:
        return Farm(
            id=row["id"],
            name=row["name"],
            location_state=row["location_state"],
            cluster_area=row["cluster_area"],
            contact_phone=row["contact_phone"],
            verified=row["verified"],
            created_at=row.get("created_at"),
        )

    @staticmethod
    def _listing(row: dict) -> Listing:
        return Listing(
            id=row["id"],
            farm_id=row["farm_id"],
            crop_type=row["crop_type"],
            quantity_kg=Decimal(str(row["quantity_kg"])),
            unit_price_ngn=Decimal(str(row["unit_price_ngn"])),
            moisture_pct=float(row["moisture_pct"]) if row["moisture_pct"] is not None else None,
            status=row["status"],
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at"),
        )

    @staticmethod
    def _order(row: dict) -> Order:
        return Order(
            id=row["id"],
            listing_id=row["listing_id"],
            buyer_name=row["buyer_name"],
            buyer_type=row["buyer_type"],
            quantity_kg=Decimal(str(row["quantity_kg"])),
            gross_amount_ngn=Decimal(str(row["gross_amount_ngn"])),
            platform_fee_ngn=Decimal(str(row["platform_fee_ngn"])),
            escrow_status=row["escrow_status"],
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at"),
        )

    def create_farm(self, payload: FarmCreate) -> Farm:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "insert into farms (name, location_state, cluster_area, contact_phone)"
                " values (%s,%s,%s,%s) returning *",
                (payload.name, payload.location_state, payload.cluster_area, payload.contact_phone),
            )
            return self._farm(cur.fetchone())

    def list_farms(self, *, state: str | None = None, limit: int = 100, offset: int = 0) -> list[Farm]:
        with self._conn() as conn, conn.cursor() as cur:
            if state:
                cur.execute(
                    "select * from farms where lower(location_state)=lower(%s) order by created_at, id limit %s offset %s",
                    (state, limit, offset),
                )
            else:
                cur.execute("select * from farms order by created_at, id limit %s offset %s", (limit, offset))
            return [self._farm(r) for r in cur.fetchall()]

    def get_farm(self, farm_id: UUID) -> Farm:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("select * from farms where id=%s", (str(farm_id),))
            row = cur.fetchone()
        if not row:
            raise NotFoundError("Farm not found")
        return self._farm(row)

    def create_listing(self, payload: ListingCreate) -> Listing:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("select id from farms where id=%s", (str(payload.farm_id),))
            if not cur.fetchone():
                raise NotFoundError("Farm not found")
            cur.execute(
                "insert into listings (farm_id, crop_type, quantity_kg, unit_price_ngn, moisture_pct, status)"
                " values (%s,%s,%s,%s,%s,%s) returning *",
                (
                    str(payload.farm_id),
                    payload.crop_type,
                    str(payload.quantity_kg),
                    str(payload.unit_price_ngn),
                    payload.moisture_pct,
                    "reserved" if payload.moisture_pct is not None and risk_for_moisture(payload.moisture_pct) == "high" else "available",
                ),
            )
            return self._listing(cur.fetchone())

    def list_listings(
        self,
        *,
        status: str | None = None,
        farm_id: UUID | None = None,
        crop_type: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Listing]:
        clauses, params = [], []
        if status:
            clauses.append("status=%s")
            params.append(status)
        if farm_id:
            clauses.append("farm_id=%s")
            params.append(str(farm_id))
        if crop_type:
            clauses.append("lower(crop_type)=lower(%s)")
            params.append(crop_type)
        where = f"where {' and '.join(clauses)}" if clauses else ""
        params += [limit, offset]
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(f"select * from listings {where} order by created_at, id limit %s offset %s", params)
            return [self._listing(r) for r in cur.fetchall()]

    def get_listing(self, listing_id: UUID) -> Listing:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("select * from listings where id=%s", (str(listing_id),))
            row = cur.fetchone()
        if not row:
            raise NotFoundError("Listing not found")
        return self._listing(row)

    def update_listing_status(self, listing_id: UUID, status: str) -> Listing:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("select status, quantity_kg from listings where id=%s for update", (str(listing_id),))
            existing = cur.fetchone()
            if not existing:
                raise NotFoundError("Listing not found")
            if existing["status"] == "sold" or existing["quantity_kg"] == 0:
                raise ValidationError_("Sold listings cannot be reopened")
            cur.execute(
                "update listings set status=%s, updated_at=now() where id=%s returning *",
                (status, str(listing_id)),
            )
            row = cur.fetchone()
        if not row:
            raise NotFoundError("Listing not found")
        return self._listing(row)

    def set_marketplace_publication(self, listing_id: UUID, published: bool) -> None:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("select id from listings where id=%s for update", (str(listing_id),))
            if not cur.fetchone():
                raise NotFoundError("Listing not found")
            if published:
                cur.execute("insert into marketplace_publications (listing_id) values (%s) on conflict do nothing", (str(listing_id),))
            else:
                cur.execute("delete from marketplace_publications where listing_id=%s", (str(listing_id),))

    def list_marketplace(self, *, crop: str | None = None, limit: int = 20, offset: int = 0) -> list[dict]:
        with self._conn() as conn, conn.cursor() as cur:
            # Treat filter text literally, not as SQL LIKE wildcards.
            cur.execute("select l.id, l.crop_type, l.quantity_kg, l.unit_price_ngn, f.location_state "
                        "from marketplace_publications p join listings l on l.id=p.listing_id "
                        "join farms f on f.id=l.farm_id where l.status='available' and l.quantity_kg>0 "
                        "and (%s::text is null or position(lower(%s::text) in lower(l.crop_type))>0) "
                        "order by l.created_at, l.id limit %s offset %s", (crop, crop, limit, offset))
            return list(cur.fetchall())

    def create_order(self, payload: OrderCreate) -> Order:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("select * from listings where id=%s for update", (str(payload.listing_id),))
            row = cur.fetchone()
            if not row:
                raise NotFoundError("Listing not found")
            listing = self._listing(row)
            if listing.status != "available":
                raise ValidationError_(f"Listing is not available (status: {listing.status})")
            if payload.quantity_kg > listing.quantity_kg:
                raise ValidationError_("Requested quantity exceeds listing")
            gross, fee = calculate_order_amounts(payload.quantity_kg, listing.unit_price_ngn)
            remaining = (listing.quantity_kg - payload.quantity_kg).quantize(CENT)
            new_status = "sold" if remaining == 0 else listing.status
            cur.execute(
                "update listings set quantity_kg=%s, status=%s, updated_at=now() where id=%s",
                (str(remaining), new_status, str(payload.listing_id)),
            )
            cur.execute(
                "insert into orders (listing_id, buyer_name, buyer_type, quantity_kg, gross_amount_ngn, platform_fee_ngn)"
                " values (%s,%s,%s,%s,%s,%s) returning *",
                (
                    str(payload.listing_id),
                    payload.buyer_name,
                    payload.buyer_type,
                    str(payload.quantity_kg),
                    str(gross),
                    str(fee),
                ),
            )
            return self._order(cur.fetchone())

    def list_orders(
        self,
        *,
        escrow_status: str | None = None,
        buyer_type: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Order]:
        clauses, params = [], []
        if escrow_status:
            clauses.append("escrow_status=%s")
            params.append(escrow_status)
        if buyer_type:
            clauses.append("buyer_type=%s")
            params.append(buyer_type)
        where = f"where {' and '.join(clauses)}" if clauses else ""
        params += [limit, offset]
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(f"select * from orders {where} order by created_at, id limit %s offset %s", params)
            return [self._order(r) for r in cur.fetchall()]

    def get_order(self, order_id: UUID) -> Order:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("select * from orders where id=%s", (str(order_id),))
            row = cur.fetchone()
        if not row:
            raise NotFoundError("Order not found")
        return self._order(row)

    def update_escrow(self, order_id: UUID, new_status: EscrowStatus) -> Order:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("select * from orders where id=%s for update", (str(order_id),))
            row = cur.fetchone()
            if not row:
                raise NotFoundError("Order not found")
            allowed = ALLOWED_ESCROW_TRANSITIONS.get(row["escrow_status"], set())
            if new_status not in allowed:
                raise InvalidTransitionError(
                    f"Invalid escrow transition: {row['escrow_status']} -> {new_status}. "
                    f"Allowed: {sorted(allowed) or 'none (terminal)'}"
                )
            cur.execute(
                "update orders set escrow_status=%s, updated_at=now() where id=%s returning *",
                (new_status, str(order_id)),
            )
            return self._order(cur.fetchone())

    def record_telemetry(self, payload: TelemetryReading) -> TelemetryResponse:
        risk = risk_for_moisture(payload.moisture_pct)
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("select * from listings where id=%s for update", (str(payload.listing_id),))
            row = cur.fetchone()
            if not row:
                raise NotFoundError("Listing not found")
            listing = self._listing(row)
            new_status = listing.status
            if risk == "high" and listing.status == "available":
                new_status = "reserved"
            cur.execute(
                "update listings set moisture_pct=%s, status=%s, updated_at=now() where id=%s",
                (payload.moisture_pct, new_status, str(payload.listing_id)),
            )
            cur.execute(
                "insert into telemetry_readings (listing_id, moisture_pct, ambient_temp_c, risk_level)"
                " values (%s,%s,%s,%s) returning recorded_at",
                (str(payload.listing_id), payload.moisture_pct, payload.ambient_temp_c, risk),
            )
            recorded_at = cur.fetchone()["recorded_at"]
        alert = None
        if risk in ("moderate", "high"):
            alert = format_spoilage_alert(payload.listing_id, listing.crop_type, payload.moisture_pct, risk)
            dispatch_alert(alert)
        return TelemetryResponse(
            listing_id=payload.listing_id, risk_level=risk, recorded_at=recorded_at, alert=alert
        )

    def list_telemetry(self, listing_id: UUID | None = None, limit: int = 100, offset: int = 0) -> list[TelemetryRecord]:
        with self._conn() as conn, conn.cursor() as cur:
            if listing_id:
                cur.execute(
                    "select * from telemetry_readings where listing_id=%s order by recorded_at desc, id desc limit %s offset %s",
                    (str(listing_id), limit, offset),
                )
            else:
                cur.execute(
                    "select * from telemetry_readings order by recorded_at desc, id desc limit %s offset %s", (limit, offset)
                )
            return [
                TelemetryRecord(
                    id=r["id"],
                    listing_id=r["listing_id"],
                    moisture_pct=float(r["moisture_pct"]),
                    ambient_temp_c=float(r["ambient_temp_c"]) if r["ambient_temp_c"] is not None else None,
                    risk_level=r["risk_level"],
                    recorded_at=r["recorded_at"],
                )
                for r in cur.fetchall()
            ]

    def summary(self) -> dict[str, float | int]:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("select count(*) as c from farms")
            farms = cur.fetchone()["c"]
            cur.execute("select count(*) as c from listings")
            listings = cur.fetchone()["c"]
            cur.execute(
                "select coalesce(sum(quantity_kg),0) as s from listings where status='available'"
            )
            available = cur.fetchone()["s"]
            cur.execute("select count(*) as c from listings where status='spoiled'")
            spoiled = cur.fetchone()["c"]
            cur.execute("select count(*) as c from orders")
            orders = cur.fetchone()["c"]
            cur.execute("select coalesce(sum(gross_amount_ngn),0) as s from orders")
            gmv = cur.fetchone()["s"]
            cur.execute("select coalesce(sum(platform_fee_ngn),0) as s from orders")
            revenue = cur.fetchone()["s"]
        return {
            "total_farms": farms,
            "total_listings": listings,
            "available_kg": float(Decimal(str(available)).quantize(CENT)),
            "spoiled_lots": spoiled,
            "total_orders": orders,
            "gross_gmv_ngn": float(Decimal(str(gmv)).quantize(CENT)),
            "platform_revenue_ngn": float(Decimal(str(revenue)).quantize(CENT)),
        }

    def ping(self) -> bool:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("select 1")
            return cur.fetchone() is not None


# ---------------------------------------------------------------------------
# Factory (singleton)
# ---------------------------------------------------------------------------
_repository = None
_repository_lock = threading.Lock()


def get_repository():
    global _repository
    if _repository is None:
        with _repository_lock:
            if _repository is None:
                url = get_database_url()
                if url:
                    _repository = PostgresRepository(url)
                else:
                    _repository = InMemoryRepository()
    return _repository


def reset_repository_for_tests() -> None:
    """Tests call this to force a fresh in-memory store."""
    global _repository
    with _repository_lock:
        _repository = InMemoryRepository()
