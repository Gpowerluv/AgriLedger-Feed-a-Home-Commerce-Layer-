-- Enable Row-Level Security on core tables.
-- Adjust policies once Supabase Auth roles (service_role vs authenticated) are wired.

alter table farms enable row level security;
alter table listings enable row level security;
alter table orders enable row level security;

-- Read-only public view of available listings (no phone numbers exposed).
create policy "public_read_available_listings"
  on listings for select
  using (status = 'available');

-- Restrict farm contact details and order records to authenticated service requests.
create policy "service_all_farms"
  on farms for all
  using (auth.role() = 'service_role')
  with check (auth.role() = 'service_role');

create policy "service_all_orders"
  on orders for all
  using (auth.role() = 'service_role')
  with check (auth.role() = 'service_role');