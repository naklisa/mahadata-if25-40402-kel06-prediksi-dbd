"""Tahap 4: Skrip uji kinerja paralel Apache Spark (partisi 2, 8, 16; 2 core tetap)."""

from __future__ import annotations

import os
import statistics
import time
from pathlib import Path

import pandas as pd


def run_parallel_benchmark(parquet_path: str, partitions: tuple[int, ...] = (2, 8, 16), repeats: int = 3) -> pd.DataFrame:
    """Menjalankan 1 warm-up + repeats ulangan pada setiap jumlah partisi Spark."""
    from pyspark.sql import SparkSession
    from pyspark.sql import functions as F

    cores = os.getenv("SPARK_CORES", "2")
    spark = (
        SparkSession.builder
        .master(f"local[{cores}]")
        .appName("Mahadata_Kel06_Benchmark")
        .getOrCreate()
    )
    records = []
    baseline_median = None
    for part in partitions:
        times = []
        for run_idx in range(repeats + 1):
            t0 = time.perf_counter()
            df = spark.read.parquet(parquet_path) if parquet_path.endswith(".parquet") else spark.read.csv(parquet_path, header=True, inferSchema=True)
            agg = df.repartition(part).groupBy(df.columns[1]).agg(F.count("*").alias("n"))
            agg.count()
            dt = time.perf_counter() - t0
            if run_idx > 0:
                times.append(dt)
        med = statistics.median(times)
        if baseline_median is None:
            baseline_median = med
        records.append({
            "konfigurasi": f"partisi={part}, cores={cores}",
            "median_detik": round(med, 4),
            "min_detik": round(min(times), 4),
            "max_detik": round(max(times), 4),
            "speedup": round(baseline_median / med, 3) if med > 0 else 0.0,
        })
    spark.stop()
    out_df = pd.DataFrame(records)
    Path("results").mkdir(exist_ok=True)
    out_df.to_csv("results/benchmark_paralel.csv", index=False)
    return out_df


if __name__ == "__main__":
    p = os.getenv("DATA_INPUT_PATH", "data/sample/sample_dbd.csv")
    print(run_parallel_benchmark(p))
