"""Tahap 1: Ingesti batch idempoten dari Parquet/CSV ke tabel raw_dbd PostgreSQL."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import pandas as pd

from src.db import get_connection, postgres_enabled


def compute_sha256(file_path: str | Path) -> str:
    """Menghitung checksum SHA-256 berkas sumber untuk audit versi data."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_source_frame(file_path: str | Path) -> pd.DataFrame:
    """Membaca berkas Parquet atau CSV sumber menjadi DataFrame."""
    path = Path(file_path)
    if path.suffix.lower() == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


def upsert_raw_postgres(df: pd.DataFrame, source_name: str) -> int:
    """Melakukan batch upsert idempoten (ON CONFLICT DO NOTHING) ke raw_dbd."""
    from psycopg2.extras import execute_values

    conn = get_connection()
    rows = []
    for idx, row in df.iterrows():
        key = hashlib.sha256(f"{source_name}:{idx}".encode("utf-8")).hexdigest()
        rows.append((
            key,
            str(row.get("uf", ""))[:8],
            str(row["wilayah"]),
            str(row.get("nama_wilayah", "")),
            str(row["minggu"]),
            float(row["kasus"]) if pd.notna(row["kasus"]) else None,
            float(row["hujan"]) if pd.notna(row.get("hujan")) else None,
            float(row["suhu"]) if pd.notna(row.get("suhu")) else None,
            float(row["kelembapan"]) if pd.notna(row.get("kelembapan")) else None,
            float(row["populasi"]) if pd.notna(row.get("populasi")) else None,
        ))

    sql = """
        INSERT INTO raw_dbd
            (source_hash, uf, wilayah, nama_wilayah, minggu, kasus, hujan, suhu, kelembapan, populasi)
        VALUES %s
        ON CONFLICT (source_hash) DO NOTHING
    """
    with conn:
        with conn.cursor() as cur:
            execute_values(cur, sql, rows, page_size=1000)
            inserted = cur.rowcount
    conn.close()
    return inserted


if __name__ == "__main__":
    src_path = os.getenv("DATA_INPUT_PATH", "data/sample/sample_dbd.csv")
    checksum = compute_sha256(src_path)
    frame = load_source_frame(src_path)
    print(f"[ingest] file={src_path} rows={len(frame)} sha256={checksum[:12]}...")
    if postgres_enabled():
        n = upsert_raw_postgres(frame, Path(src_path).name)
        print(f"[ingest] inserted_rows={n} ke PostgreSQL raw_dbd")
    else:
        print("[ingest] mode offline (set ENABLE_POSTGRES=1 untuk menulis ke PostgreSQL)")
