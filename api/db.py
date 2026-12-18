"""Backwards-compatible store handle.

New code should use `api.repository.get_repository()`. `store` is kept so
older imports (`from api.db import store`) keep working and expose the
in-memory dicts for tests/scripts that inspect them directly.
"""

from api.repository import InMemoryRepository, get_repository

# Legacy in-memory store (kept for compatibility / inspection).
store = InMemoryRepository()

# Active repository (Postgres if DATABASE_URL set, else in-memory).
# NOTE: routes resolve the repository per-request via get_repository(),
# so tests can reset it without stale references.
repository = get_repository()
