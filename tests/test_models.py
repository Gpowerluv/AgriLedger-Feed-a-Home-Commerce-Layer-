from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from api.models import ListingCreate, OrderCreate, TelemetryReading, risk_for_moisture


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


def test_money_is_decimal() -> None:
    listing = ListingCreate(farm_id=uuid4(), crop_type="Cassava", quantity_kg="500.50", unit_price_ngn="350")
    assert isinstance(listing.quantity_kg, Decimal)
    assert listing.quantity_kg == Decimal("500.50")


def test_risk_thresholds() -> None:
    assert risk_for_moisture(10.0) == "low"
    assert risk_for_moisture(14.9) == "low"
    assert risk_for_moisture(15.0) == "moderate"
    assert risk_for_moisture(19.9) == "moderate"
    assert risk_for_moisture(20.0) == "high"
