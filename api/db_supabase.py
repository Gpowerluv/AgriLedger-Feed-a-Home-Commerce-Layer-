"""PostgreSQL / Supabase helpers.

Live mode is enabled automatically when DATABASE_URL is set — the API then
uses `PostgresRepository` (see api/repository.py). This module keeps the
small standalone helpers used by scripts and health checks.
"""

import os
from contextlib import contextmanager
from typing import Iterator

try:
    import psycopg
except ImportError:
    psycopg = None  # type: ignore[assignment]


@contextmanager
def get_conn() -> Iterator["psycopg.Connection"]:
    if psycopg is None:
        raise RuntimeError('Install psycopg first: pip install "psycopg[binary]"')
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not set")
    with psycopg.connect(database_url) as conn:
        yield conn


def fetch_counts() -> dict[str, int]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("select count(*) from farms")
            farms = cur.fetchone()[0]
            cur.execute("select count(*) from listings")
            listings = cur.fetchone()[0]
            cur.execute("select count(*) from orders")
            orders = cur.fetchone()[0]
    return {"farms": farms, "listings": listings, "orders": orders}


def ping_database() -> bool:
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("select 1")
                return cur.fetchone() is not None
    except Exception:
        return False
