"""Reference snippet for migrating api/db.py from in-memory to PostgreSQL/Supabase.

Requires: pip install psycopg[binary]
Set DATABASE_URL in your environment before calling get_connection().
"""

import os


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set")
    return url