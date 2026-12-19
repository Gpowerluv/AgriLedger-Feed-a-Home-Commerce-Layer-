# AgriLedger

Operator-assisted farm listings, orders, and moisture-risk tracking for an Edo/Ondo pilot. The application has a FastAPI API and a same-origin operator console.

**Status: prototype, not approved for live funds or sensitive production data.** Escrow statuses are manual labels: no funds are held, verified, released, or refunded. Fee and GMV figures are estimates from all recorded orders, not settled revenue. Alerts are best-effort webhooks; no SMS/WhatsApp delivery or retries are provided. Independent security review, user access controls, operational safeguards, real payment integration, and Postgres integration testing are needed before a live pilot. Consult appropriate legal and financial advisers before offering escrow.

## Try locally

Python 3.12 is recommended. Without `DATABASE_URL`, data is stored in memory and lost on restart. Never use demo mode for real records.

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

Open `/` for the console, `/docs` for API documentation and `/health` for health status. If `AGRILEDGER_API_KEY` is set, enter it in the console before pressing Refresh. Do not share the key. Both reads and writes require it; this shared key is not a substitute for per-user authentication.

## Deployment preparation (Render + PostgreSQL/Supabase)

1. Provision a private PostgreSQL database and back it up. For an existing installation, test the schema changes on a backup first. Apply `data/schema.sql` with an appropriately privileged database administrator; `CREATE TABLE IF NOT EXISTS` is not a general migration system.
2. Create a Render web service from this repository using its Dockerfile. In the Render dashboard set `APP_ENV=production`, `DATABASE_URL` to the private PostgreSQL connection string (use provider-recommended TLS), and `AGRILEDGER_API_KEY` to a long random secret. Set `PLATFORM_FEE_RATE` as needed. Never commit or share secrets. Production refuses to start without the database and key.
3. Open the Render service URL, enter the API key, and press Refresh. Cross-origin access is off by default. Configure `ALLOWED_ORIGINS` to the exact allowed frontend origins if using a separate frontend; the same-origin console does not need CORS. For existing deployments, check and remove any old wildcard value in Render. The health endpoint is public and should report `store: postgres`.
4. Run `X_API_KEY=... bash scripts/smoke_test.sh https://YOUR-TEST-HOST` against a **test environment only**: it creates records and changes statuses. Verify backups, restore procedure, access control and monitoring before any real records.

`ALERT_WEBHOOK_URL` is optional and receives alert payloads; configure only a trusted HTTPS endpoint. Delivery can fail without retry. Consult `.env.example` for settings. Deploying is not automatic: an actual hosted URL exists only after a service is provisioned.

## Tests

```bash
python -m pytest
python scripts/pre_submit_audit.py
python scripts/check_openapi.py
# after API model/route changes:
python scripts/export_openapi.py
```

The regular local suite uses an in-memory repository; the PostgreSQL CI job runs a separate integration test against a disposable database. Neither substitutes for deployment and security testing. `docs/openapi.json` describes the API. Money fields serialize as decimal strings to avoid precision loss. The SQL RLS example targets Supabase roles and must be reviewed for your deployment; direct PostgreSQL server credentials may bypass RLS.
