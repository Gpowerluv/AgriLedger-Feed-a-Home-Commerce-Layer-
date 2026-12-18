# AgriLedger MVP

Commercial B2B farm-to-buyer trace, cold-chain risk, and escrow-ready order API built for the **13th Lee Kuan Yew Global Business Plan Competition** (Early Bird: January 31, 2027).

## Problem & Wedge
Smallholder farmers in Edo and Ondo States lose value to fragmented middlemen and post-harvest spoilage. AgriLedger pairs verified farm lots with urban grocers, cold hubs, and institutional buyers, charging a transparent platform take-rate on settled orders.

## Stack
- **API:** Python (FastAPI)
- **Database:** PostgreSQL / Supabase
- **CI:** GitHub Actions

## Quick Start
```bash
python -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn pydantic
uvicorn api.main:app --reload