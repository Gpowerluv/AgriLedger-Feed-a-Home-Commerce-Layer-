# AgriLedger MVP — v0.3.0 (LKYGBPC Early Bird Milestone)

## Included
- FastAPI backend with `/health`, `/farms`, `/listings`, `/orders`, `/orders/{id}/escrow`, `/telemetry`, and `/analytics/summary`.
- PostgreSQL/Supabase schema (`data/schema.sql`), Edo/Ondo seed data (`data/seed_edo_ondo.sql`), and optional `psycopg` helper (`api/db_supabase.py`).
- End-to-end `pytest` suite and GitHub Actions CI workflow.
- Docker / Render deployment configuration and static operator console (`web/index.html`).
- Pitch deck draft, 60-second demo script, judge Q&A, non-binding LOI template, and 12-month financial model CSV.

## Known Limitations (Pre-Pilot)
- Default `api/db.py` uses an in-memory store for local/CI demos; switch to `api/db_supabase.py` before handling live funds or persistent orders.
- Financial projections in `docs/financial_model_12m.csv` are illustrative draft assumptions and should be replaced with verified pilot invoices and signed LOIs.