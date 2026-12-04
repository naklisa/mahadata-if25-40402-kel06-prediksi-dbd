"""Tahap 2: Pembersihan domain, karantina konflik, fitur lag (datediff == 7), dan simpan ke clean_dbd."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from src.db import get_connection, postgres_enabled
from src.ingest import load_source_frame


def clean_domain(df: pd.DataFrame) -> pd.DataFrame:
    """Membersihkan kelembapan di luar [0, 100] ke NaN, gabung duplikat, dan karantina konflik kunci."""
    out = df.copy()
    out["minggu"] = pd.to_datetime(out["minggu"])
    if "kelembapan" in out.columns:
        invalid_mask = (out["kelembapan"] < 0) | (out["kelembapan"] > 100)
        out.loc[invalid_mask, "kelembapan"] = pd.NA

    out = out.drop_duplicates()
    dup_keys = out.duplicated(subset=["wilayah", "minggu"], keep=False)
    out = out.loc[~dup_keys].copy()
    return out.sort_values(["wilayah", "minggu"]).reset_index(drop=True)


def add_strict_weekly_lag(df: pd.DataFrame, col: str = "kasus", lag_weeks: int = 1) -> pd.DataFrame:
    """Menambahkan fitur lag hanya jika jarak kalender tepat 7 * lag_weeks hari."""
    out = df.sort_values(["wilayah", "minggu"]).copy()
    prev_date = out.groupby("wilayah")["minggu"].shift(lag_weeks)
    prev_val = out.groupby("wilayah")[col].shift(lag_weeks)
    day_diff = (out["minggu"] - prev_date).dt.days
    out[f"{col}_lag_{lag_weeks}"] = prev_val.where(day_diff == 7 * lag_weeks)
    return out


def chronological_split(df: pd.DataFrame, train_ratio: float = 0.8) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Membagi data secara kronologis berdasarkan tanggal unik tanpa kebocoran masa depan."""
    dates = sorted(df["minggu"].unique())
    cutoff_idx = max(1, int(len(dates) * train_ratio))
    train_dates = set(dates[:cutoff_idx])
    train_df = df[df["minggu"].isin(train_dates)].copy()
    test_df = df[~df["minggu"].isin(train_dates)].copy()
    return train_df, test_df


def save_clean_postgres(df: pd.DataFrame) -> int:
    """Menyimpan data bersih dan fitur lag ke tabel clean_dbd di PostgreSQL."""
    from psycopg2.extras import execute_values

    conn = get_connection()
    rows = []
    for _, row in df.iterrows():
        rows.append((
            str(row.get("uf", ""))[:8],
            str(row["wilayah"]),
            str(row.get("nama_wilayah", "")),
            pd.Timestamp(row["minggu"]).strftime("%Y-%m-%d"),
            float(row["kasus"]),
            float(row["hujan"]) if pd.notna(row.get("hujan")) else None,
            float(row["suhu"]) if pd.notna(row.get("suhu")) else None,
            float(row["kelembapan"]) if pd.notna(row.get("kelembapan")) else None,
            float(row["populasi"]) if pd.notna(row.get("populasi")) else None,
            float(row["kasus_lag_1"]) if pd.notna(row.get("kasus_lag_1")) else None,
        ))
    sql = """
        INSERT INTO clean_dbd
            (uf, wilayah, nama_wilayah, minggu, kasus, hujan, suhu, kelembapan, populasi, kasus_lag_1)
        VALUES %s
        ON CONFLICT (wilayah, minggu) DO UPDATE SET
            kasus = EXCLUDED.kasus,
            hujan = EXCLUDED.hujan,
            suhu = EXCLUDED.suhu,
            kelembapan = EXCLUDED.kelembapan,
            populasi = EXCLUDED.populasi,
            kasus_lag_1 = EXCLUDED.kasus_lag_1
    """
    with conn:
        with conn.cursor() as cur:
            execute_values(cur, sql, rows, page_size=1000)
            written = cur.rowcount
    conn.close()
    return written


if __name__ == "__main__":
    src_path = os.getenv("DATA_INPUT_PATH", "data/sample/sample_dbd.csv")
    df = load_source_frame(src_path)
    df = clean_domain(df)
    df = add_strict_weekly_lag(df, col="kasus", lag_weeks=1)
    Path("results").mkdir(exist_ok=True)
    df.to_csv("results/clean_sample.csv", index=False)
    print(f"[preprocess] baris_bersih={len(df)} disimpan ke results/clean_sample.csv")
    if postgres_enabled():
        n = save_clean_postgres(df)
        print(f"[preprocess] upserted_rows={n} ke PostgreSQL clean_dbd")
