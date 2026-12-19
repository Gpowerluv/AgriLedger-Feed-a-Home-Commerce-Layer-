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

Open `/` for the marketplace home, `/account` for buyer/seller test sign-in, `/operator` for the operator console, `/docs` for API documentation and `/health` for health status. If `AGRILEDGER_API_KEY` is set, enter it in the console before pressing Refresh. Do not share the key. Both reads and writes require it; this shared key is not a substitute for per-user authentication.

## Deployment preparation (Render + PostgreSQL/Supabase)

1. Provision a private PostgreSQL database and back it up. For an existing installation, test the schema changes on a backup first. Apply `data/schema.sql` with an appropriately privileged database administrator; `CREATE TABLE IF NOT EXISTS` is not a general migration system.
2. Create a Render web service from this repository using its Dockerfile. In the Render dashboard set `APP_ENV=production`, `DATABASE_URL` to the private PostgreSQL connection string (use provider-recommended TLS), and `AGRILEDGER_API_KEY` to a long random secret. Set `PLATFORM_FEE_RATE` as needed. Never commit or share secrets. Production refuses to start without the database and key.
3. Open the Render service URL followed by `/operator`, enter the API key, and press Refresh. Cross-origin access is off by default. Configure `ALLOWED_ORIGINS` to the exact allowed frontend origins if using a separate frontend; the same-origin console does not need CORS. For existing deployments, check and remove any old wildcard value in Render. The health endpoint is public and should report `store: postgres`.
4. Run `X_API_KEY=... bash scripts/smoke_test.sh https://YOUR-TEST-HOST` against a **test environment only**: it creates records and changes statuses. Verify backups, restore procedure, access control and monitoring before any real records.

`ALERT_WEBHOOK_URL` is optional and receives alert payloads; configure only a trusted HTTPS endpoint. Delivery can fail without retry. Consult `.env.example` for settings. Deploying is not automatic: an actual hosted URL exists only after a service is provisioned.

## Tests

```bash
python -m pytest
python scripts/pre_submit_audit.py
python scripts/check_openapi.py
# DOM and offline-worker tests (Node.js 20+):
npm ci
npm test
# after API model/route changes:
python scripts/export_openapi.py
```

The DOM tests simulate the API and are not a substitute for a real browser or hosted end-to-end test. The regular local suite uses an in-memory repository; the PostgreSQL CI job runs a separate integration test against a disposable database. Neither substitutes for deployment and security testing. `docs/openapi.json` describes the API. Money fields serialize as decimal strings to avoid precision loss. The SQL RLS example targets Supabase roles and must be reviewed for your deployment; direct PostgreSQL server credentials may bypass RLS.

## Moisture alerts and manual inspection

The moisture thresholds are generic placeholders, not crop-specific food-safety guidance. A high reading (20% or more) places an available listing on hold (`reserved`), including when supplied during listing creation; it does not establish that produce is spoiled. Orders cannot be placed while a listing is on hold. A later low reading does not automatically release it: an operator must inspect the lot and explicitly select its status. Existing lots previously marked spoiled are not changed automatically. A high initial reading does not create a telemetry record or send an alert; record telemetry separately for history and a best-effort webhook. Review decisions currently have no individual actor attribution or audit history and are not a certification of safety.

## Optional test marketplace

`/` and `/marketplace` show the read-only public demo; buyer and seller test accounts use the separate `/account` workspace. Public access is **disabled by default**. To try it on a test deployment only, first back up the database and apply `data/marketplace_migration.sql` to a disposable/test database, then set `ENABLE_PUBLIC_MARKETPLACE=true` and configure a strong `AGRILEDGER_API_KEY`. No existing listings are automatically public. Use the operator console's Manage visibility form only after obtaining permission to publish each listing's crop, price, remaining quantity and state. No farm name, contact phone, buyer or order information is published by this endpoint. Unpublish at any time; held, sold and spoiled lots are not displayed. A held lot will reappear if manually made available while still published. The consent and inspection decisions are not yet attributed or audited. This feature does not provide a contact mechanism, user accounts, privacy compliance, payments or settlement.

## Test account foundation (not marketplace authorization)

The experimental `/account` page supports email/password signup, sign-in and a one-time buyer/seller profile. It is disabled by default. Profiles are isolated from legacy operator data. An experimental, separately enabled API provides test-only account-owned listings, orders and disputes; it has no payment integration. The browser holds an access token in page memory; signing out clears the page’s copy and requests provider sign-out; issued access tokens may remain valid until expiry. Password recovery uses a Supabase email link, but the hosted recovery journey and email delivery still need end-to-end testing. There is no refresh-token persistence, profile role-change flow, or independent security review. Use fictional test data only.

For a test deployment: apply `data/accounts_migration.sql` to a backed-up test database; use the same Supabase project for authentication and the database; set `ENABLE_ACCOUNTS=true`, `SUPABASE_URL` to that project's HTTPS URL, and `SUPABASE_PUBLISHABLE_KEY` to its **publishable/anon** key (never a service-role/secret key). Keep the operator key private. Verify Supabase email confirmation is required, configure the test site's confirmation redirect URL and allowed redirect list in Supabase, and arrange test email delivery. Login uses email, not a username. Passwords are sent to Supabase through the backend and are not stored by this app. Before real use verify ownership checks throughout, test account recovery and session revocation, add rate limiting/abuse protection, monitoring, audited roles, secure deployment configuration and a security review.

## Test trading API (disabled by default)

For isolated testing only, after configuring test accounts and applying `data/accounts_migration.sql`, apply `data/trading_migration.sql` to a backed-up **test** database and set `ENABLE_TEST_TRADING=true`. The test API requires verified account bearer tokens. Sellers create and view only their own listings; buyers can browse and reserve stock; participants can view their own orders and open/view a dispute. Buyers can cancel an undisputed pending order, returning inventory exactly once. Each buyer order requires a client-generated UUID `request_id`; retry an uncertain request with the same ID and payload to avoid duplicates. Amounts are indicative only and no payment or settlement takes place. These new tables do not automatically migrate or expose the legacy operator records. API lists return only the 100 most recent records and do not support paging; older records may not appear.

Sellers can edit **available** quantity and price in the test workspace. Existing order totals do not change. Edits are rejected if the displayed quantity or price is stale; refresh before retrying. Quantity excludes stock already reserved by orders. Cancelling an order adds its quantity back, so setting available stock to zero is **not** a permanent withdrawal and may become visible again after cancellation. There is no listing audit history or permanent unpublish control.

The `/account` test workspace provides basic listing, ordering, cancellation and dispute controls when test trading is enabled. It is not a completed buyer/seller interface. There is no delivery confirmation, dispute resolution, cancellation policy after payment, expiry of unpaid reservations, notification, provider webhook, ledger, payout, or independent security assessment. Test users must not submit real customer data or payments. Never enable this against production data.

The order form keeps an uncertain request ID only while the page remains open. Retry the same request before placing another; after closing or reloading, check order history before retrying manually. Creating listings and disputes does not yet have retry protection.

## Farmer-friendly test listing

The seller test workspace offers a five-step listing guide, common crop choices, optional device-generated spoken prompts and test Pidgin instructions. Pidgin wording needs review by local speakers; spoken voices depend on the device. The rest of the application remains in English. The optional draft button stores crop, state, quantity and price in browser local storage on the device. It does not send a listing; shared-device users may access locally stored data. Drafts are associated with the account ID on that device, persist until deleted, and are not a substitute for a secure offline system. Sign-in, page availability and publishing still require an internet connection. Saved drafts are not automatically deleted after publishing. The general harvest-care reminder is not crop-specific or a safety decision; there are no live weather alerts, SMS/USSD, climate measurements or emissions claims.

## Opt-in offline farmer guide

`/farmer-guide` provides a small instructional page and optional device speech. While online, a user may choose **Save this guide for offline use** on a supported HTTPS browser, and later open that same address offline in the same browser. They may remove the saved guide from the page. Returning users should save it again while online to receive the latest offline guide. The service worker is restricted to the guide and does not cache or intercept account, order or API traffic. Browser storage can be cleared or evicted, and device speech may not be available offline. This is **not full offline marketplace access**: login, listing submission, orders and weather updates still need internet. There is no offline weather service, SMS/USSD integration, or locally validated crop-specific advice. The test Pidgin listing instructions still need local review.

## Optional non-commercial test forecast

The farmer guide can request two-day **model forecasts** for the approximate Benin City or Auchi areas in Edo, or Akure in Ondo from Open-Meteo. It is disabled by default: set `ENABLE_TEST_WEATHER=true` only for a non-commercial test after checking the provider's terms. The free hosted API is not a commercial-use authorization; obtain the appropriate service/terms before commercial use. Data attribution: [Open-Meteo](https://open-meteo.com/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); values are not adjusted. The API sends only the selected town’s fixed approximate coordinates, not a user’s GPS position or account details. Coordinates are rounded from Open-Meteo geocoding / GeoNames. A 10-minute in-process cache limits repeated provider calls; production rate limiting and monitoring still need implementation.

The server validates data shape, units, location, plausible ranges and forecast dates. This is **not validation of meteorological accuracy** or local farming advice. No forecast is saved for offline use or converted into automated alerts; failures show unavailable. Forecasts are not official warnings. Check [NiMet](https://nimet.gov.ng/) for official weather information and consult local agricultural experts for crop-specific decisions.

For a practical no-payment test pilot, see [the pilot and safety checklist](docs/test-pilot-checklist.md).
