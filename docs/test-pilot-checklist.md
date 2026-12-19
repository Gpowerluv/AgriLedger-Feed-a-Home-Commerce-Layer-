# No-payment test pilot checklist

This is a preparation and test runbook, not evidence that any step has been completed. Use fictional produce and identities in the existing AgriLedger Test environment. Do not collect money, real customer details, or send participants the shared operator key. Never paste credentials, access tokens, email links, or personal information into test reports. Stop if a real transaction or privacy incident occurs.

## Before inviting testers

- [ ] Name an operator and a backup contact; agree how testers report problems outside the app. The app has no support or dispute-resolution workflow.
- [ ] Confirm a restorable backup of the existing test database and practice a restore using an approved isolated destination. Record date and outcome without secrets. Do not assume a backup exists. Do not restore over the active database as a test.
- [ ] Confirm Render points to the intended AgriLedger Test database and Supabase Auth project; check secrets and exact redirect URLs privately. Never share the operator API key. Verify email confirmation and configure reliable test email delivery; do not disable confirmation to make the pilot work.
- [ ] Verify HTTPS, health, access controls, rate limits and provider quotas; confirm features and provider terms. Verify disabled features remain disabled where appropriate. A successful health check alone is not a security or operational assessment.
- [ ] Arrange informed consent, local-language review, a privacy/retention policy, abuse controls, independent security review and a support process before involving real participants or personal data. This prototype is not yet approved for a real-data pilot.
- [ ] Check every currently pending test order with its owner. Pending orders do not expire; disputed orders cannot be cancelled or resolved in the application. Do not modify database rows as an ad-hoc workaround.

## Scripted checks (fictional data only)

Use two test accounts with distinct email addresses and roles, plus a third unrelated test buyer. Never put passwords in the report. Test on a phone as well as a desktop, including a slow or interrupted connection.

1. Register seller and buyer; verify confirmation emails, link destination and sign-in. Test sign-out, invalid sessions and password recovery. If email or links fail, stop and investigate provider configuration instead of bypassing confirmation.
2. Seller creates a small fictional listing and confirms it appears in their workspace. Change its available stock and price, then verify a stale edit is rejected after a buyer reserves stock. Existing order totals must not change. Setting available stock to zero is not a permanent withdrawal: cancellation may make it available again. An unrelated seller must not see it in their own listings. Buyer sees available stock and places a test order. Confirm the seller and buyer can see the same order and its indicative value. No funds are collected.
3. Buyer cancels an undisputed order twice; confirm inventory returns once. Create another test order; seller opens a dispute. Confirm the buyer can view it, a third user cannot, and cancellation is blocked. Record that no in-app resolution exists.
4. Interrupt an order response. In the same page, retry the uncertain request using the supplied retry button. Confirm only one order and one stock deduction. If the tab closes or reloads, check order history before submitting again; only 100 most recent records are displayed. This is not a reliable reconciliation mechanism at scale.
5. Sign out and test cross-account access, expired links and direct URL access. Do not rely on hidden buttons as authorization. Where possible, have a qualified reviewer independently test server-side ownership and permissions.
6. With permission, save the farmer guide, disconnect and reopen that same guide. Verify account, trading and updated weather are not represented as offline features. Check keyboard navigation, text size, device speech and whether local speakers understand the unreviewed Pidgin wording.
7. If the non-commercial test forecast is explicitly enabled and terms permit it, choose each supported area. Compare forecast date, location and rain/temperature values with current NiMet information and suitable local observations; record source, issue time, method and differences. Do not infer accuracy from a single comparison, send alerts, or treat model data as official warnings. Ask a qualified local expert to review any farming advice.

## Record and decide

Record date, build/commit, browser and device, test scenario, expected and observed outcome, severity, owner and follow-up date. Exclude personal information and secrets. Record accessibility feedback and any confusion about simulated payments. Pause the test for unauthorized access, incorrect inventory, exposed data, misleading payment claims or failed backup/restore. Resolve and retest before proceeding.

For any future real-data or live-money use, first complete the gates in [real-market readiness](real-market-readiness.md): audited access and recovery, tested backup/restore, privacy and legal review, monitoring and incident response, operational ownership, and independent security testing. Provider selection, licensed custody/settlement, reconciliation, refunds and payout controls are separate work. Weather alerts, SMS/USSD and locally validated advice require their own trusted sources, consent, costs and procedures.
