# Data Privacy & Governance Notes

- **Minimal PII:** Store only cooperative/business contact details required to fulfill orders (`contact_phone`, `buyer_name`). Never commit real phone numbers, IDs, or bank details to Git.
- **Role Separation:** In Supabase, enable `data/rls_policies.sql` so public clients only read `available` listings while `farms` and `orders` stay restricted to server/service roles.
- **Entity Isolation:** Do not import or commingle beneficiary records from non-profit partner Help Meet Shine Initiative (HMSI) into AgriLedger's commercial database.