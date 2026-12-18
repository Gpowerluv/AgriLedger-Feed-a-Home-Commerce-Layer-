# 60-Second Demo Recording Runbook

1. Start the API locally (`uvicorn api.main:app --reload`) and open `http://127.0.0.1:8000/docs`.
2. Show `POST /farms/` with an Edo/Ondo cooperative (`Oka Cluster Co-op`, Benin City).
3. Show `POST /listings/` with `Cassava` (`500 kg`, `350 NGN/kg`, `13.0%` moisture).
4. Show `POST /orders/` (`200 kg` -> `70,000` gross, `3,500` platform fee) and `PATCH /orders/{id}/escrow` (`funded`).
5. Show `POST /telemetry/` (`21.5%` moisture -> `high` risk) and end on `GET /analytics/summary`.