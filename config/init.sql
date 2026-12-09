-- Migrasi Skema PostgreSQL Kelompok 6 (Mahadata IF25-40402)
-- Dapat dijalankan otomatis via `python -m src.migrate` atau langsung di Query Tool pgAdmin 4.

CREATE TABLE IF NOT EXISTS raw_dbd (
    source_hash TEXT PRIMARY KEY,
    uf VARCHAR(8),
    wilayah VARCHAR(16) NOT NULL,
    nama_wilayah TEXT,
    minggu DATE NOT NULL,
    kasus DOUBLE PRECISION,
    hujan DOUBLE PRECISION,
    suhu DOUBLE PRECISION,
    kelembapan DOUBLE PRECISION,
    populasi DOUBLE PRECISION,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS clean_dbd (
    uf VARCHAR(8),
    wilayah VARCHAR(16) NOT NULL,
    nama_wilayah TEXT,
    minggu DATE NOT NULL,
    kasus DOUBLE PRECISION NOT NULL CHECK (kasus >= 0),
    hujan DOUBLE PRECISION,
    suhu DOUBLE PRECISION,
    kelembapan DOUBLE PRECISION CHECK (kelembapan IS NULL OR (kelembapan >= 0 AND kelembapan <= 100)),
    populasi DOUBLE PRECISION CHECK (populasi > 0),
    kasus_lag_1 DOUBLE PRECISION,
    PRIMARY KEY (wilayah, minggu)
);

CREATE TABLE IF NOT EXISTS predictions_dbd (
    model_name VARCHAR(64) NOT NULL,
    split_part VARCHAR(16) NOT NULL,
    uf VARCHAR(8),
    wilayah VARCHAR(16) NOT NULL,
    nama_wilayah TEXT,
    target_minggu DATE NOT NULL,
    kasus_aktual DOUBLE PRECISION,
    kasus_prediksi DOUBLE PRECISION NOT NULL,
    populasi DOUBLE PRECISION,
    insidensi_per_100k DOUBLE PRECISION,
    zona_risiko VARCHAR(16),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (model_name, split_part, wilayah, target_minggu)
);

CREATE INDEX IF NOT EXISTS idx_raw_wilayah_minggu ON raw_dbd (wilayah, minggu);
CREATE INDEX IF NOT EXISTS idx_clean_wilayah_minggu ON clean_dbd (wilayah, minggu);
CREATE INDEX IF NOT EXISTS idx_pred_target_minggu ON predictions_dbd (target_minggu, insidensi_per_100k DESC);
