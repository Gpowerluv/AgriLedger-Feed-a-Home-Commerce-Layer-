-- Identity profiles are isolated from legacy operator records.
-- Apply to a backed-up test database only; no existing records are assigned.
create table if not exists account_profiles (
  user_id uuid primary key,
  role text not null check (role in ('buyer', 'seller')),
  created_at timestamptz not null default now()
);
alter table account_profiles enable row level security;
-- No direct client policies; only trusted server database connections may access.
