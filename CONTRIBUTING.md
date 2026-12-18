# Contributing to AgriLedger

1. Create a feature branch from `main`.
2. Keep changes scoped and include/update tests in `tests/`.
3. Run locally before opening a PR:

   ```bash
   python scripts/pre_submit_audit.py
   pytest -q
   python scripts/export_openapi.py   # if you changed any route/model
   ```

4. Never commit secrets, real phone numbers, or donor records. See `SECURITY.md`.
