insert into farms (id, name, location_state, cluster_area, contact_phone, verified)
values
  ('11111111-1111-1111-1111-111111111111', 'Oka Cluster Co-op', 'Edo', 'Benin City', '+2348000000001', true),
  ('22222222-2222-2222-2222-222222222222', 'Irele Harvest Group', 'Ondo', 'Irele', '+2348000000002', true)
on conflict (id) do nothing;

insert into listings (id, farm_id, crop_type, quantity_kg, unit_price_ngn, moisture_pct, status)
values
  ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa1', '11111111-1111-1111-1111-111111111111', 'Cassava', 1200.00, 350.00, 13.5, 'available'),
  ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa2', '22222222-2222-2222-2222-222222222222', 'Plantain', 600.00, 900.00, 18.0, 'available')
on conflict (id) do nothing;