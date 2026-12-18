#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://127.0.0.1:8000}"
AUTH_HEADER="X-API-Key: ${X_API_KEY:-}"
echo "WARNING: this script creates real records. Use only on a test deployment."

echo "Checking /health..."
curl -sf "${BASE_URL}/health" | python3 -m json.tool

echo "Creating farm..."
FARM_ID=$(curl -sf -X POST "${BASE_URL}/farms/" \
  -H "$AUTH_HEADER" -H "Content-Type: application/json" \
  -d '{"name":"Oka Cluster Co-op","location_state":"Edo","cluster_area":"Benin City","contact_phone":"+2348000000001"}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")

echo "Creating listing for farm ${FARM_ID}..."
LISTING_ID=$(curl -sf -X POST "${BASE_URL}/listings/" \
  -H "$AUTH_HEADER" -H "Content-Type: application/json" \
  -d "{\"farm_id\":\"${FARM_ID}\",\"crop_type\":\"Cassava\",\"quantity_kg\":500,\"unit_price_ngn\":350,\"moisture_pct\":13.0}" \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")

echo "Creating order for listing ${LISTING_ID}..."
ORDER_ID=$(curl -sf -X POST "${BASE_URL}/orders/" \
  -H "$AUTH_HEADER" -H "Content-Type: application/json" \
  -d "{\"listing_id\":\"${LISTING_ID}\",\"buyer_name\":\"Benin Cold Hub\",\"buyer_type\":\"cold_hub\",\"quantity_kg\":200}" \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")

echo "Funding escrow for order ${ORDER_ID}..."
curl -sf -X PATCH "${BASE_URL}/orders/${ORDER_ID}/escrow" \
  -H "$AUTH_HEADER" -H "Content-Type: application/json" \
  -d '{"escrow_status":"funded"}' | python3 -m json.tool

echo "Posting high-risk telemetry..."
curl -sf -X POST "${BASE_URL}/telemetry/" \
  -H "$AUTH_HEADER" -H "Content-Type: application/json" \
  -d "{\"listing_id\":\"${LISTING_ID}\",\"moisture_pct\":21.5,\"ambient_temp_c\":32.0}" | python3 -m json.tool

echo "Summary analytics:"
curl -sf -H "$AUTH_HEADER" "${BASE_URL}/analytics/summary" | python3 -m json.tool