# Financial Model Assumptions (Draft)

- **Take-rate:** 5.0% of gross order value (`PLATFORM_FEE_RATE=0.05`).
- **Unit economics check:** `gross_amount = quantity_kg * unit_price`; `platform_fee = gross_amount * fee_rate`; `net_payout = gross_amount - platform_fee`.
- **Cost centers:** Cloud hosting/DB, SMS/WhatsApp verification, field QA, payment/escrow rails.
- **Next step:** Replace placeholder NGN prices and volumes with signed LOIs and pilot invoices before final submission.