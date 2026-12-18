from uuid import uuid4
import pytest
from pydantic import ValidationError

from api.models import ListingCreate, OrderCreate, TelemetryReading


def test_listing_rejects_non_positive_quantity() -> None:
    with pytest.raises(ValidationError):
        ListingCreate(
            farm_id=uuid4(),
            crop_type="Cassava",
            quantity_kg=0,
            unit_price_ngn=350,
        )


def test_order_rejects_invalid_buyer_type() -> None:
    with pytest.raises(ValidationError):
        OrderCreate(
            listing_id=uuid4(),
            buyer_name="Test Buyer",
            buyer_type="wholesaler",  # type: ignore[arg-type]
            quantity_kg=100,
        )


def test_telemetry_rejects_out_of_range_moisture() -> None:
    with pytest.raises(ValidationError):
        TelemetryReading(listing_id=uuid4(), moisture_pct=120.0)