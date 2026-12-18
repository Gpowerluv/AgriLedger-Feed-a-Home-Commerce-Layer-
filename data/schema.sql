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
  quantity_kg numeric(12, 2) not null check (quantity_kg > 0),
  unit_price_ngn numeric(12, 2) not null check (unit_price_ngn > 0),
  moisture_pct numeric(5, 2),
  status text not null default 'available'
    check (status in ('available', 'reserved', 'sold', 'spoiled')),
  created_at timestamptz not null default now()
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
  created_at timestamptz not null default now()
);