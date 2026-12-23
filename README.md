<h1 align="center">AgriLedger</h1>

<p align="center"><b>B2B farm-to-buyer trace, cold-chain risk and escrow-ready orders for Edo &amp; Ondo, Nigeria.</b></p>

<h3 align="center">▶&nbsp; <a href="https://gpowerluv.github.io/AgriLedger-Feed-a-Home-Commerce-Layer-/">Open the live platform</a> &nbsp;◀</h3>

<p align="center">
  <a href="https://gpowerluv.github.io/AgriLedger-Feed-a-Home-Commerce-Layer-/"><img alt="Live site" src="https://img.shields.io/badge/live%20site-open%20the%20platform-1F7A46?style=for-the-badge"></a>
  <a href="https://gpowerluv.github.io/AgriLedger-Feed-a-Home-Commerce-Layer-/console.html"><img alt="Operator console" src="https://img.shields.io/badge/operator%20console-live-0C2A1E?style=for-the-badge"></a>
</p>

## Where to go

| What | Link |
| --- | --- |
| **Investor overview + interactive demo** | **https://gpowerluv.github.io/AgriLedger-Feed-a-Home-Commerce-Layer-/** |
| Operator console (talks to a live API) | https://gpowerluv.github.io/AgriLedger-Feed-a-Home-Commerce-Layer-/console.html |
| **Pilot pack** (summary, LOI, onboarding, API) | https://gpowerluv.github.io/AgriLedger-Feed-a-Home-Commerce-Layer-/pilot-pack.html |
| Investor page source | [`web/index.html`](web/index.html) |
| API reference (when running locally) | `http://127.0.0.1:8000/docs` |

The investor page is a single self-contained HTML file — no server, no dependencies,
no network calls. It runs the real 5% fee, escrow and spoilage-risk logic in the browser.

> **Make it a one-click link on the repo page:** [Settings](https://github.com/Gpowerluv/AgriLedger-Feed-a-Home-Commerce-Layer-/settings)
> → **Website** → paste `https://gpowerluv.github.io/AgriLedger-Feed-a-Home-Commerce-Layer-/` → Save.
> GitHub then shows it as a clickable "Website" link in the repo sidebar.

### Run it locally

| Command | Serves |
| --- | --- |
| `make run` or `uvicorn api.main:app --reload` | `GET /` investor page · `GET /console` console · `GET /docs` OpenAPI |

### Cluster workspaces

The console runs one workspace per cluster, where a cluster is the
`(location_state, cluster_area)` pair a co-operative sits in. The selector in the
top bar scopes **the whole console** — KPI strip, charts, all four tables, the
order and telemetry pickers, and the farm form's defaults — to that cluster, and
the banner says so while it is on.

Scope is a view over the ledger the API already returned, **not tenancy**: there
is no auth and no per-tenant database, so the console says "scoped to" rather
than implying isolation. `Export JSON` always carries every cluster and records
which scope was on screen, and the scope survives a reload.

`Seed a demo trade` cycles through Benin City (Edo), Irele (Ondo) and Ekpoma
(Edo), so a second click shows the switcher doing its job.

### Escrow and the payment rail

\`PATCH /orders/{id}/escrow\` only moves forward:

\`\`\`
pending → funded → released
   ↓         ↓
refunded  refunded        (released and refunded are final)
\`\`\`

Funding is the only transition that moves money, and it is the only one that
calls `api/payments.py`. The default rail is **`paystack_test`**: it mints a
reference locally, prefixed `PSK_TEST_`, so nobody ever mistakes it for a real
charge. `PAYMENT_RAIL=paystack` selects the live rail, which **refuses** rather
than pretending — it raises unless `PAYSTACK_SECRET_KEY` is set, and the charge
call itself is still unimplemented on purpose. Wire
`api/payments.py:LiveRail.charge` before taking a naira.

A failed charge returns `502` and leaves the order exactly as it was.

### Test the console

The console has no build step, so its tests run it instead — in jsdom, once
against the in-browser demo store and once against a real API over HTTP.

```bash
cd tests/js && npm ci
npm run test:demo                          # 49 checks, no server needed
npm run test:workspace                     # 35 checks, cluster switching
BASE_URL=http://127.0.0.1:8010 npm run test:live   # 37 checks against a live API
```

The live suite is what proves the operator path end to end: registering a co-op,
publishing a lot, placing an order, moving escrow and verifying a farm all reach
the API, and the figures on screen match `/analytics/summary`. CI runs both on
every pull request (`.github/workflows/console.yml`).

Built for the **13th Lee Kuan Yew Global Business Plan Competition** (Early Bird: January 31, 2027).

## E2B Sandbox
Run commands in an E2B cloud sandbox: `pip install -r requirements-e2b.txt`, put `E2B_API_KEY` in a gitignored `.env`, then `make e2b` — or run the **Actions → e2b** workflow.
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