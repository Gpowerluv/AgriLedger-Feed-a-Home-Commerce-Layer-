# AgriLedger MVP

Commercial B2B farm-to-buyer trace, cold-chain risk, and escrow-ready order API built for the **13th Lee Kuan Yew Global Business Plan Competition** (Early Bird: January 31, 2027).

## Live Pages
- **Investor overview + interactive demo:** `web/index.html` (published via `.github/workflows/pages.yml`)
- **Operator console (talks to the live API):** `web/console.html`
- Locally: `GET /` serves the investor page, `GET /console` serves the console, `GET /docs` serves OpenAPI.

## E2B Sandbox
Run commands in an E2B cloud sandbox: `pip install -r requirements-e2b.txt`, put `E2B_API_KEY` in a gitignored `.env`, then `make e2b`.
See `docs/e2b-setup.md`.

## Key Files
- **API:** `api/main.py`, `api/models.py`, `api/db.py`, `api/routes/`
- **Database:** `data/schema.sql`, `data/seed_edo_ondo.sql`, `api/db_supabase.py`
- **Demo UI:** `web/index.html` (investor page), `web/console.html` (operator console)
- **Tests & Audit:** `tests/test_api.py`, `scripts/pre_submit_audit.py`, `scripts/smoke_test.sh`
- **Pitch & Pilot Docs:** `docs/pitch-deck-slides.md`, `docs/pitch-deck-script.md`, `docs/pilot-loi-template.md`, `docs/financial_model_12m.csv`, `docs/submission-checklist.md`

## Quick Start
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --reload