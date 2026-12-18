-- AgriLedger production schema (Postgres / Supabase).
-- Idempotent: safe to re-run. Run in Supabase SQL Editor or via psql.
create extension if not exists "pgcrypto";

create table if not exists farms (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  location_state text not null,
  cluster_area text,
  contact_phone text not null,
  verified boolean not null default false,
  created_at timestamptz not null default now()
);

create table if not exists listings (
  id uuid primary key default gen_random_uuid(),
  farm_id uuid not null references farms(id) on delete cascade,
  crop_type text not null,
  quantity_kg numeric(12, 2) not null check (quantity_kg >= 0),
  unit_price_ngn numeric(12, 2) not null check (unit_price_ngn > 0),
  moisture_pct numeric(5, 2) check (moisture_pct between 0 and 100),
  status text not null default 'available'
    check (status in ('available', 'reserved', 'sold', 'spoiled')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists orders (
  id uuid primary key default gen_random_uuid(),
  listing_id uuid not null references listings(id),
  buyer_name text not null,
  buyer_type text not null check (buyer_type in ('grocer', 'cold_hub', 'institution')),
  quantity_kg numeric(12, 2) not null check (quantity_kg > 0),
  gross_amount_ngn numeric(14, 2) not null check (gross_amount_ngn >= 0),
  platform_fee_ngn numeric(14, 2) not null check (platform_fee_ngn >= 0),
  escrow_status text not null default 'pending'
    check (escrow_status in ('pending', 'funded', 'released', 'refunded')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- Upgrade installations created by the original MVP schema.
alter table listings add column if not exists updated_at timestamptz not null default now();
alter table orders add column if not exists updated_at timestamptz not null default now();
alter table listings drop constraint if exists listings_quantity_kg_check;
alter table listings add constraint listings_quantity_kg_check check (quantity_kg >= 0);

create table if not exists telemetry_readings (
  id uuid primary key default gen_random_uuid(),
  listing_id uuid not null references listings(id) on delete cascade,
  moisture_pct numeric(5, 2) not null check (moisture_pct between 0 and 100),
  ambient_temp_c numeric(5, 2),
  risk_level text not null check (risk_level in ('low', 'moderate', 'high')),
  recorded_at timestamptz not null default now()
);

create index if not exists idx_listings_status on listings(status);
create index if not exists idx_listings_farm on listings(farm_id);
create index if not exists idx_orders_escrow on orders(escrow_status);
create index if not exists idx_telemetry_listing on telemetry_readings(listing_id, recorded_at desc);

-- Keep updated_at fresh on writes.
create or replace function touch_updated_at() returns trigger as $$
begin
  new.updated_at = now();
  return new;
end;
$$ language plpgsql;

drop trigger if exists trg_listings_touch on listings;
create trigger trg_listings_touch before update on listings
  for each row execute function touch_updated_at();

drop trigger if exists trg_orders_touch on orders;
create trigger trg_orders_touch before update on orders
  for each row execute function touch_updated_at();
