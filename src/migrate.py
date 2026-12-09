"""Tahap 0: Migrasi skema PostgreSQL idempoten dari config/init.sql."""

from __future__ import annotations

from pathlib import Path

from src.db import get_connection, postgres_enabled


def run_migration(sql_path: str | Path = "config/init.sql") -> list[str]:
    """Menjalankan DDL config/init.sql dan memverifikasi keberadaan tabel inti."""
    ddl = Path(sql_path).read_text(encoding="utf-8")
    conn = get_connection()
    with conn:
        with conn.cursor() as cur:
            cur.execute(ddl)
            cur.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_name IN ('raw_dbd', 'clean_dbd', 'predictions_dbd')
                ORDER BY table_name;
                """
            )
            tables = [row[0] for row in cur.fetchall()]
    conn.close()
    return tables


if __name__ == "__main__":
    if postgres_enabled():
        created = run_migration()
        print(f"[migrate] Migrasi PostgreSQL sukses. Tabel aktif: {', '.join(created)}")
    else:
        print("[migrate] Mode offline (set ENABLE_POSTGRES=1 di .env untuk migrasi ke PostgreSQL / pgAdmin 4).")
