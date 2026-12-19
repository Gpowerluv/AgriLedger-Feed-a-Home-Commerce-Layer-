-- Test only. Apply accounts_migration.sql first; legacy records remain isolated.
create table if not exists trade_listings (
  id uuid primary key, seller_id uuid not null references account_profiles(user_id),
  crop text not null, state text not null,
  quantity_kg numeric(12,2) not null check (quantity_kg >= 0),
  price_ngn numeric(12,2) not null check (price_ngn > 0),
  created_at timestamptz not null default now()
);
create table if not exists trade_orders (
  id uuid primary key, request_id uuid not null,
  listing_id uuid not null references trade_listings(id),
  buyer_id uuid not null references account_profiles(user_id),
  seller_id uuid not null references account_profiles(user_id),
  quantity_kg numeric(12,2) not null check (quantity_kg > 0),
  total_ngn numeric(14,2) not null check (total_ngn > 0),
  status text not null check (status in ('pending', 'cancelled')),
  created_at timestamptz not null default now(), unique (buyer_id, request_id)
);
create table if not exists trade_disputes (
  id uuid primary key, order_id uuid not null references trade_orders(id),
  opened_by uuid not null references account_profiles(user_id),
  reason text not null, created_at timestamptz not null default now(), unique(order_id)
);
create index if not exists trade_orders_buyer_idx on trade_orders(buyer_id, created_at);
create index if not exists trade_orders_seller_idx on trade_orders(seller_id, created_at);
alter table trade_listings enable row level security;
alter table trade_orders enable row level security;
alter table trade_disputes enable row level security;
-- No direct client policies. The API enforces authorization on every operation.
