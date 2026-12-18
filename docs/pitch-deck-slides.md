# AgriLedger — 13th Lee Kuan Yew Global Business Plan Competition (Pitch Deck Draft)

## Slide 1: Cover
- **Title:** AgriLedger
- **Tagline:** Turning smallholder harvests into verified, climate-resilient B2B commerce.
- **Track:** Climate / Cities / Health (Food Security & Post-Harvest Loss)
- **Stage:** Working FastAPI MVP (`agriledger-mvp`) — Early Bird Submission (Jan 2027)

## Slide 2: The Problem
- Smallholder clusters in Edo and Ondo States (e.g., Benin City, Akure, Irele) lose margin to fragmented middlemen, slow cash settlement, and post-harvest spoilage.
- Urban grocers and institutional buyers lack reliable supply, batch quality visibility (moisture/temperature), and verifiable invoicing.

## Slide 3: Our Solution
- **Verified Farm Lots:** Cooperative-linked harvest listings with crop type, volume (kg), unit price, and baseline moisture telemetry.
- **Automated Take-Rate Orders:** B2B order matching with transparent 5% platform fee calculation and escrow status tracking (`pending` → `funded` → `released`).
- **Cold-Chain Risk Flags:** Real-time telemetry ingestion that flags `moderate` (≥15% moisture) and `high` (≥20% moisture) spoilage risk automatically.

## Slide 4: Product & Live Architecture
- **Backend:** Python (FastAPI) with `/farms`, `/listings`, `/orders`, `/telemetry`, and `/analytics/summary`.
- **Database:** PostgreSQL / Supabase (`data/schema.sql`) with sample Edo/Ondo cooperative seed data.
- **CI & Deploy:** Dockerized API, Render deployment config, and automated `pytest` checks via GitHub Actions.

## Slide 5: Market & Wedge
- **Initial Wedge:** B2B farm-to-grocer and cold-hub corridors connecting Edo State (Benin City / Oka cluster) and Ondo State (Akure / Irele cluster).
- **Expansion Path:** Scale to regional institutional buyers (schools, hotels, food processors) and adjacent Southwest/South-South corridors.

## Slide 6: Business Model & Unit Economics
- **Primary Revenue:** 5.0% transaction take-rate on settled gross order value (`PLATFORM_FEE_RATE=0.05`).
- **Secondary Revenue:** Cold-hub telemetry & alert subscriptions for market associations and logistics operators.
- **Illustrative Unit Math (Draft Assumption):** A 1,000 kg cassava lot at ₦350/kg = ₦350,000 GMV → ₦17,500 platform fee revenue before payment/logistics costs. *(Replace with pilot invoices before finals.)*

## Slide 7: Go-To-Market & Traction Plan
- **0–90 Days:** Onboard 2–3 verified cooperative clusters and sign pilot LOIs with urban cold hubs and grocers.
- **Distribution Advantage:** Leverage local community trust and field workflows while keeping AgriLedger legally and financially ring-fenced from non-profit partner Help Meet Shine Initiative (HMSI).

## Slide 8: Competitive Edge
- Purpose-built for fragmented West African farm corridors with low-bandwidth mobile/API workflows, not heavy enterprise ERP bloat.
- Combines **transaction escrow** and **spoilage-risk telemetry** in one lightweight ledger.

## Slide 9: Governance & Entity Boundary
- AgriLedger operates as a standalone commercial venture with clean IP ownership and revenue accounting.
- Non-profit field partners (e.g., HMSI) handle community impact/aid independently—zero commingling of donor funds and startup equity.

## Slide 10: Team & Next Milestones
- **Founder / Tech Lead:** Godspower Folorunsho Adebusoye (B.Sc. Computer Science, Benson Idahosa University, 2026) — Python, FastAPI, automation pipelines, and field coordination.
- **Open Co-Founder / Advisor Roles:** Agronomy & Cold-Chain Operations Lead; B2B Commercial / Finance Lead.
- **Next Milestone:** Migrate `api/db.py` to live Supabase Postgres, wire WhatsApp/SMS spoilage alerts, and close first pilot transactions.