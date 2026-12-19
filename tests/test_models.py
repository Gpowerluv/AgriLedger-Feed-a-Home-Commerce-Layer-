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


def test_fee_configuration_rejects_invalid_or_non_finite(monkeypatch):
    from api.config import get_fee_rate
    for value in ('invalid', 'NaN', 'Infinity', '-1', '1.01'):
        monkeypatch.setenv('PLATFORM_FEE_RATE', value)
        with pytest.raises(ValueError):
            get_fee_rate()
    monkeypatch.setenv('PLATFORM_FEE_RATE', '0.05')
    assert get_fee_rate() == Decimal('0.05')


def test_order_amounts_round_half_up():
    from api.repository import calculate_order_amounts
    gross, fee = calculate_order_amounts(Decimal('1.00'), Decimal('1.10'))
    assert gross == Decimal('1.10')
    assert fee == Decimal('0.06')


def test_cors_defaults_to_same_origin(monkeypatch):
    from api.config import get_allowed_origins
    monkeypatch.delenv('ALLOWED_ORIGINS', raising=False)
    assert get_allowed_origins() == ([], False)
    monkeypatch.setenv('ALLOWED_ORIGINS', 'https://dashboard.example')
    assert get_allowed_origins() == (['https://dashboard.example'], False)
