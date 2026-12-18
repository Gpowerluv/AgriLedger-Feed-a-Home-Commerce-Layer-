# Supabase & Deployment Guide

1. Create a Supabase project and open the SQL Editor.
2. Run `data/schema.sql`, then run `data/seed_edo_ondo.sql`.
3. Set `DATABASE_URL` and `PLATFORM_FEE_RATE=0.05` in your hosting environment (Render, Railway, or Docker host).
4. Deploy using `Dockerfile` (`uvicorn api.main:app --host 0.0.0.0 --port 8000`).
5. Verify `/health` and capture a 60-second demo recording for the competition submission.