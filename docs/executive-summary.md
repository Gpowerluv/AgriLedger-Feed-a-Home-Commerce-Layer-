# Executive Summary — AgriLedger

**Competition:** 13th Lee Kuan Yew Global Business Plan Competition (Early Bird: January 31, 2027)  
**Focus:** Climate / Cities / Health (Food Security & Post-Harvest Loss)

## Problem
Smallholder farm clusters in Edo and Ondo States (e.g., Benin City, Akure, Irele) lose margin to fragmented middlemen, slow cash settlement, and post-harvest spoilage, while urban grocers and institutional buyers lack reliable batch quality visibility.

## Solution
AgriLedger is a lightweight B2B farm-to-buyer trace, cold-chain risk, and escrow-ready order API. Verified harvest lots are listed with baseline moisture telemetry, matched with urban buyers, and tracked through automated spoilage-risk flags and a transparent 5% platform fee.

## Product & Current Stage
- Working FastAPI MVP (`agriledger-mvp`) with `/farms`, `/listings`, `/orders`, `/orders/{id}/escrow`, `/telemetry`, and `/analytics/summary`.
- Full operator console (`web/index.html`), PostgreSQL/Supabase schema (`data/schema.sql`), Docker/Render config, and automated GitHub Actions CI (`ci`, `audit`, `docker`).
- Pilot LOI outreach and 60-second demo runbook prepared for Early Bird submission.

## Business Model
- **Primary:** 5.0% transaction take-rate on settled gross order value (`PLATFORM_FEE_RATE=0.05`).
- **Secondary:** Cold-hub telemetry and spoilage-alert subscriptions for market associations and logistics operators.
- **Governance:** Standalone commercial entity legally and financially ring-fenced from non-profit field partner Help Meet Shine Initiative (HMSI).

## Ask / Next 90 Days
Migrate `api/db.py` to live Supabase PostgreSQL, onboard 2–3 verified Edo/Ondo clusters, close initial pilot orders with signed LOIs, and validate unit economics ahead of the finals.