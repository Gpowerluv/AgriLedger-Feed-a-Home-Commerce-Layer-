# Changelog

## v0.3.0 — LKYGBPC Early Bird Milestone
- Added `/farms`, `/listings`, `/orders`, `/orders/{id}/escrow`, `/telemetry`, and `/analytics/summary`.
- Added shared `api/db.py` in-memory store, `api/db_supabase.py` Postgres helper, and `api/alerts.py` spoilage alert stub.
- Added end-to-end `pytest` suite, GitHub Actions `ci` and `audit` workflows, and `scripts/pre_submit_audit.py`.
- Added `web/index.html` full operator console (farm → listing → order → telemetry → summary).
- Added pitch deck draft, 60-second demo script, LOI template, outreach scripts, and 12-month financial model CSV.