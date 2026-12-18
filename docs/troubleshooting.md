# Troubleshooting Guide

- **GitHub web editor says `Expected branch to point to ...`:** The branch moved after opening the editor. Tap **X**, reload the repo page, then re-open the file and commit again.
- **`ModuleNotFoundError: No module named 'api'`:** Run commands from the repository root (`uvicorn api.main:app --reload` or `pytest -q`).
- **Browser blocks `web/index.html` requests:** Make sure you are running `api/main.py` v0.2.0+ (which enables `CORSMiddleware`) and that Uvicorn is listening on `http://127.0.0.1:8000`.
- **In-memory data resets on restart:** Expected until you wire `api/db.py` to Supabase/Postgres using `data/schema.sql` and `api/db_supabase.py`.