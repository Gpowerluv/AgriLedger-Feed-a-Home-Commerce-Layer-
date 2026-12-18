# AgriLedger MVP — Repository Handoff Summary

All core layers are in place for the **13th Lee Kuan Yew Global Business Plan Competition** Early Bird submission (Jan 31, 2027):
- **Backend:** FastAPI (`api/main.py`, `api/routes/`) with `/health`, `/farms`, `/listings`, `/orders`, `/orders/{id}/escrow`, `/telemetry`, and `/analytics/summary`.
- **Database:** Postgres/Supabase schema (`data/schema.sql`), seed data (`data/seed_edo_ondo.sql`), RLS baseline (`data/rls_policies.sql`), and `api/db_supabase.py`.
- **Frontend:** Browser operator console (`web/index.html`) supporting local or live Render URLs.
- **Quality & Ops:** `pytest` suite, `pre_submit_audit.py`, `smoke_test.sh`, `Dockerfile`, `render.yaml`, and GitHub Actions (`ci`, `audit`, `docker`).
- **Competition Pack:** Executive summary, 10-slide pitch deck draft, 60-second demo script, judge Q&A, non-binding LOI template, outreach scripts, and 12-month financial model CSV.