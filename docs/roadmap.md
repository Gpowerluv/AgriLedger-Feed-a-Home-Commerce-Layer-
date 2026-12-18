# AgriLedger Roadmap

## Phase 1 — Early Bird Submission (by Jan 31, 2027)
- Working FastAPI MVP with `/farms`, `/listings`, `/orders`, `/telemetry`, and `/analytics/summary`.
- Automated CI checks via GitHub Actions (`pytest -q`).
- Pitch deck outline, unit-economics assumptions, and 60-second demo script.

## Phase 2 — Pilot & Persistence
- Replace in-memory `api/db.py` store with Supabase PostgreSQL queries (`data/schema.sql`).
- Add WhatsApp/SMS webhook alerts when telemetry moisture hits `high` risk.
- Integrate payment/escrow reconciliation webhooks.