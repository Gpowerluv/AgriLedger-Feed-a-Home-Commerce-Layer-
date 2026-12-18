# AgriLedger MVP

Commercial B2B farm-to-buyer trace, cold-chain risk, and escrow-ready order API built for the **13th Lee Kuan Yew Global Business Plan Competition** (Early Bird: January 31, 2027).

## Key Files
- **API:** `api/main.py`, `api/models.py`, `api/db.py`, `api/routes/`
- **Database:** `data/schema.sql`, `data/seed_edo_ondo.sql`, `api/db_supabase.py`
- **Demo UI:** `web/index.html`
- **Tests & Audit:** `tests/test_api.py`, `scripts/pre_submit_audit.py`, `scripts/smoke_test.sh`
- **Pitch & Pilot Docs:** `docs/pitch-deck-slides.md`, `docs/pitch-deck-script.md`, `docs/pilot-loi-template.md`, `docs/financial_model_12m.csv`, `docs/submission-checklist.md`

## Quick Start
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --reload