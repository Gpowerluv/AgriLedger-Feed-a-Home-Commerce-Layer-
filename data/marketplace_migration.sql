-- Apply as a controlled migration to a BACKED-UP test database first.
-- Existing listings remain private; publish only after explicit consent.
create table if not exists marketplace_publications (
  listing_id uuid primary key references listings(id) on delete cascade,
  published_at timestamptz not null default now()
);
alter table marketplace_publications enable row level security;
-- No direct client policies: only the trusted API server may access this table.
-- Server roles that bypass RLS must remain private and least-privileged.
