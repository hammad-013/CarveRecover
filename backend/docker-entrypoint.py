#!/usr/bin/env python3
"""Container startup: wait for PostgreSQL, run Alembic migrations, start Uvicorn."""

import os
import sys
import time
from pathlib import Path

import psycopg


def wait_for_db(url: str, retries: int = 30, delay: float = 1.5) -> None:
    # psycopg.connect expects postgresql:// rather than postgresql+psycopg://
    conn_url = url.replace("postgresql+psycopg://", "postgresql://", 1)
    for attempt in range(1, retries + 1):
        try:
            with psycopg.connect(conn_url, connect_timeout=3):
                return
        except Exception as exc:
            print(f"[entrypoint] waiting for PostgreSQL ({attempt}/{retries}): {exc}", flush=True)
            time.sleep(delay)
    print("[entrypoint] database unreachable, exiting", file=sys.stderr, flush=True)
    sys.exit(1)


def main() -> None:
    db_url = os.environ.get("CARVE_DATABASE_URL", "")
    if db_url.startswith("postgresql"):
        wait_for_db(db_url)

    storage = Path(os.environ.get("CARVE_STORAGE_DIR", "/app/storage"))
    (storage / "uploads").mkdir(parents=True, exist_ok=True)
    (storage / "recovered").mkdir(parents=True, exist_ok=True)

    rc = os.system("alembic upgrade head")
    if rc != 0:
        print("[entrypoint] alembic upgrade head failed", file=sys.stderr, flush=True)
        sys.exit(1)

    os.execvp(
        "uvicorn",
        [
            "uvicorn",
            "app.main:create_app",
            "--factory",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
        ],
    )


if __name__ == "__main__":
    main()
