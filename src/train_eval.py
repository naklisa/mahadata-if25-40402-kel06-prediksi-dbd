"""Tahap 3: Pelatihan & evaluasi model (PySpark MLlib penuh atau mode ringan) + tulis ke predictions_dbd."""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from src.db import get_connection, postgres_enabled
from src.ingest import load_source_frame
from src.preprocess import add_strict_weekly_lag, chronological_split, clean_domain


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Menghitung MAE, RMSE, dan R2 pada skala asli jumlah kasus."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    err = y_true - y_pred
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(np.mean(err ** 2)))
    ss_res = float(np.sum(err ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    r2 = float(1.0 - ss_res / ss_tot) if ss_tot > 0 else 0.0
    return {"mae": round(mae, 4), "rmse": round(rmse, 4), "r2": round(r2, 4)}


def classify_risk_zone(pred_cases: float, population: float) -> tuple[float, str]:
    """Menghitung insidensi per 100 ribu penduduk dan klasifikasi zona risiko."""
    inc = round((max(float(pred_cases), 0.0) / max(float(population), 1.0)) * 100_000.0, 1)
    if inc >= 300.0:
        return inc, "Tinggi"
    if inc >= 100.0:
        return inc, "Sedang"
    return inc, "Rendah"


def train_spark_mllib(train_df: pd.DataFrame, test_df: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Melatih Baseline Naive, Ridge (regParam=0.1), dan Random Forest (numTrees=40, maxDepth=7) di PySpark MLlib."""
    from pyspark.ml import Pipeline
    from pyspark.ml.feature import Imputer, StandardScaler, VectorAssembler
    from pyspark.ml.regression import LinearRegression, RandomForestRegressor
    from pyspark.sql import SparkSession

    seed = int(os.getenv("SPARK_SEED", "42"))
    cores = os.getenv("SPARK_CORES", "2")
    spark = (
        SparkSession.builder
        .master(f"local[{cores}]")
        .appName("Mahadata_Kel06_TrainEval")
        .getOrCreate()
    )
    feat_cols = ["kasus_lag_1", "hujan", "suhu", "kelembapan", "populasi"]
    imp_cols = [f"{c}_imp" for c in feat_cols]

    tr_sdf = spark.createDataFrame(train_df)
    te_sdf = spark.createDataFrame(test_df)

    imputer = Imputer(inputCols=feat_cols, outputCols=imp_cols, strategy="median")
    assembler = VectorAssembler(inputCols=imp_cols, outputCol="raw_features")
    scaler = StandardScaler(inputCol="raw_features", outputCol="features", withMean=True, withStd=True)

    ridge = LinearRegression(featuresCol="features", labelCol="kasus", maxIter=100, regParam=0.1, elasticNetParam=0.0)
    rf = RandomForestRegressor(featuresCol="features", labelCol="kasus", numTrees=40, maxDepth=7, seed=seed)

    results = {
        "naive_lag1": compute_metrics(test_df["kasus"].values, test_df["kasus_lag_1"].values),
    }

    ridge_model = Pipeline(stages=[imputer, assembler, scaler, ridge]).fit(tr_sdf)
    ridge_pred = ridge_model.transform(te_sdf).select("prediction").toPandas()["prediction"].values
    results["ridge_mllib"] = compute_metrics(test_df["kasus"].values, ridge_pred)

    rf_model = Pipeline(stages=[imputer, assembler, scaler, rf]).fit(tr_sdf)
    rf_pred = rf_model.transform(te_sdf).select("prediction").toPandas()["prediction"].values
    results["random_forest_mllib"] = compute_metrics(test_df["kasus"].values, rf_pred)

    spark.stop()
    pred_out = test_df.copy()
    pred_out["model_name"] = "random_forest_mllib"
    pred_out["prediksi"] = np.maximum(rf_pred, 0.0)
    return results, pred_out


def save_predictions_postgres(pred_df: pd.DataFrame) -> int:
    """Menyimpan hasil prediksi dan zona risiko ke tabel predictions_dbd di PostgreSQL."""
    from psycopg2.extras import execute_values

    conn = get_connection()
    rows = []
    for _, row in pred_df.iterrows():
        inc, zona = classify_risk_zone(row["prediksi"], row.get("populasi", 100000))
        rows.append((
            str(row.get("model_name", "naive_lag1")),
            "test",
            str(row.get("uf", ""))[:8],
            str(row["wilayah"]),
            str(row.get("nama_wilayah", "")),
            pd.Timestamp(row["minggu"]).strftime("%Y-%m-%d"),
            float(row["kasus"]),
            float(row["prediksi"]),
            float(row.get("populasi", 100000)),
            inc,
            zona,
        ))
    sql = """
        INSERT INTO predictions_dbd
            (model_name, split_part, uf, wilayah, nama_wilayah, target_minggu,
             kasus_aktual, kasus_prediksi, populasi, insidensi_per_100k, zona_risiko)
        VALUES %s
        ON CONFLICT (model_name, split_part, wilayah, target_minggu) DO UPDATE SET
            kasus_prediksi = EXCLUDED.kasus_prediksi,
            insidensi_per_100k = EXCLUDED.insidensi_per_100k,
            zona_risiko = EXCLUDED.zona_risiko
    """
    with conn:
        with conn.cursor() as cur:
            execute_values(cur, sql, rows, page_size=1000)
            written = cur.rowcount
    conn.close()
    return written


def run_evaluation(input_path: str, out_json: str = "results/eval_summary.json") -> dict:
    """Menjalankan evaluasi kronologis dan menyimpan ringkasan serta prediksi."""
    df = load_source_frame(input_path)
    df = clean_domain(df)
    df = add_strict_weekly_lag(df, col="kasus", lag_weeks=1)
    df = df.dropna(subset=["kasus_lag_1"]).copy()
    train_df, test_df = chronological_split(df, train_ratio=0.75)

    use_spark = os.getenv("USE_SPARK", "0").strip() == "1"
    if use_spark:
        metrics, pred_out = train_spark_mllib(train_df, test_df)
    else:
        metrics = {
            "naive_lag1": compute_metrics(test_df["kasus"].values, test_df["kasus_lag_1"].values),
        }
        pred_out = df.copy()
        pred_out["model_name"] = "naive_lag1"
        pred_out["prediksi"] = pred_out["kasus_lag_1"]

    Path("results").mkdir(exist_ok=True)
    pred_out.to_csv("results/predictions_sample.csv", index=False)

    summary = {
        "input_file": input_path,
        "engine": "pyspark_mllib" if use_spark else "offline_baseline",
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "metrics_test": metrics,
    }
    Path(out_json).write_text(json.dumps(summary, indent=2), encoding="utf-8")

    if postgres_enabled():
        n = save_predictions_postgres(pred_out)
        print(f"[train_eval] upserted_rows={n} ke PostgreSQL predictions_dbd")
    return summary


if __name__ == "__main__":
    p = os.getenv("DATA_INPUT_PATH", "data/sample/sample_dbd.csv")
    res = run_evaluation(p)
    print("[train_eval]", json.dumps(res))
