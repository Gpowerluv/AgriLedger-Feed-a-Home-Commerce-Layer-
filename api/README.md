# API Notes

- Interactive Swagger docs are available at `/docs` once Uvicorn is running.
- `api/db.py` currently uses an in-memory store for fast local demos; wire `DATABASE_URL` to Supabase/Postgres before real escrow payouts.