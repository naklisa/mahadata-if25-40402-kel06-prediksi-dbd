"""Utilitas koneksi PostgreSQL (mendukung pgAdmin 4 lokal maupun Docker Compose)."""

from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(".env"))
except ImportError:
    pass


def postgres_enabled() -> bool:
    """Mengembalikan True jika ENABLE_POSTGRES=1 pada lingkungan/.env."""
    return os.getenv("ENABLE_POSTGRES", "0").strip() == "1"


def get_connection():
    """Membuka koneksi Psycopg2 ke PostgreSQL menggunakan variabel lingkungan."""
    import psycopg2

    return psycopg2.connect(
        host=os.getenv("PGHOST", "127.0.0.1"),
        port=int(os.getenv("PGPORT", "5432")),
        dbname=os.getenv("PGDATABASE", "mahadata_dbd"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", ""),
    )
