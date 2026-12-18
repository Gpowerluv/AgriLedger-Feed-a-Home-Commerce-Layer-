# Render Deployment Checklist

1. Connect the `agriledger-mvp` GitHub repo to Render as a Blueprint (uses `render.yaml`).
2. Confirm env vars: `APP_ENV=production`, `PLATFORM_FEE_RATE=0.05`.
3. Once deployed, open `https://<your-service>.onrender.com/health` and verify `{"status":"ok"}`.
4. Paste your live Render URL into the **API Base URL** field in `web/index.html` to run a live browser demo.