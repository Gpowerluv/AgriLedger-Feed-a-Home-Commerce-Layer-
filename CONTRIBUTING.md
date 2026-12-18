# Contributing to AgriLedger MVP

1. Create a feature branch from `main`.
2. Keep changes scoped and include/update tests in `tests/test_api.py`.
3. Run locally before opening a PR:
   ```bash
   python scripts/pre_submit_audit.py
   pytest -q