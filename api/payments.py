"""Escrow funding through a payment rail.

The pilot runs on a **test rail** that mints a reference locally. That is
deliberate: a fake reference must never be mistaken for money that moved, so
every reference it produces is prefixed ``PSK_TEST_`` and the provider name says
``paystack_test``. The production rail exists as an interface with a loud
failure — asking for it without the key wired up raises instead of quietly
pretending to charge somebody.
"""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID


class RailError(RuntimeError):
    """The rail could not take the payment. Maps to 502 at the edge."""


@dataclass(frozen=True)
class PaymentIntent:
    """A reference the escrow can be funded against."""

    reference: str
    provider: str
    amount_ngn: float
    status: str
    created_at: datetime


class TestRail:
    """Deterministic, offline rail for demos, tests and the pilot pack."""

    name = "paystack_test"

    def charge(self, *, order_id: UUID, amount_ngn: float, buyer_name: str) -> PaymentIntent:
        if amount_ngn <= 0:
            raise RailError("Cannot fund an escrow of zero naira")
        reference = "PSK_TEST_" + secrets.token_hex(6).upper()
        return PaymentIntent(
            reference=reference,
            provider=self.name,
            amount_ngn=round(float(amount_ngn), 2),
            status="authorized",
            created_at=datetime.now(timezone.utc),
        )


class LiveRail:
    """Placeholder for a real Paystack charge.

    Not implemented on purpose. Shipping an untested network call that appears
    to move money is worse than refusing the request and saying so.
    """

    name = "paystack_live"

    def charge(self, *, order_id: UUID, amount_ngn: float, buyer_name: str) -> PaymentIntent:
        if not os.getenv("PAYSTACK_SECRET_KEY"):
            raise RailError("PAYSTACK_SECRET_KEY is not configured")
        raise RailError(
            "live Paystack charges are not implemented yet — set PAYMENT_RAIL=test "
            "for the pilot, or wire api/payments.py:LiveRail.charge before taking money"
        )


def get_rail():
    """Pick the rail per call so a test can switch it with an env var."""
    choice = os.getenv("PAYMENT_RAIL", "test").strip().lower()
    if choice in ("test", "paystack_test", ""):
        return TestRail()
    if choice in ("live", "paystack", "paystack_live"):
        return LiveRail()
    raise RailError(f"Unknown PAYMENT_RAIL {choice!r} — use 'test' or 'paystack'")
