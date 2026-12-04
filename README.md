# Prediksi Kasus DBD Mingguan Berbasis Data Iklim dan Riwayat Kasus dengan PostgreSQL & Apache Spark MLlib

Repositori resmi Tugas Besar **Mahadata (IF25-40402)** — Program Studi Teknik Informatika, Fakultas Teknologi Industri, Institut Teknologi Sumatera (ITERA).  
**Dosen Pengampu:** Meida Cahyo Untoro, S.Kom., M.Kom.

## Anggota Kelompok 6 (Kelas R)
| Nama | NIM | Peran |
| :--- | :--- | :--- |
| Atalie Salsabila | 123140027 | Koordinator dan Etika |
| Ray Regan Sitepu | 123140047 | Data Engineer |
| Nahli Saud Ramdani | 123140049 | Analis dan Model |
| Muhammad Dzaky | 123140039 | Visualisasi dan Kinerja |

## Ringkasan Arsitektur (Revisi M1 → PostgreSQL)
Pipeline batch 6 tahap:
1. **Parquet Sumber** (`DATASET_MULTIMODAL_V8` v8.2.2, Zenodo) diverifikasi checksum via PyArrow.
2. **PostgreSQL (`raw_dbd`)** menyimpan data mentah lewat upsert idempoten (`ON CONFLICT DO NOTHING`).
3. **Spark DataFrame** memvalidasi domain, mengkarantina konflik kunci `(wilayah, minggu)`, dan membentuk fitur lag (`datediff == 7`).
4. **Spark MLlib** melatih dan membandingkan Baseline Naive (Lag-1), Ridge Linear Regression (`regParam=0.1`), dan Random Forest (`numTrees=40, maxDepth=7, seed=42`) dengan split kronologis 80%/20%.
5. **PostgreSQL (`clean_dbd` & `predictions_dbd`)** menyimpan data bersih dan hasil prediksi terindeks.
6. **Laporan HTML Mandiri** (`results/dashboard_dbd.html`) menampilkan zona risiko per 100.000 penduduk, Top 10 kota prioritas, dan tren aktual vs prediksi.

> **Catatan Revisi Arsitektur:** Pada dokumen M1 (Minggu 13) penyimpanan awal dirancang menggunakan MongoDB Community. Pada tahap implementasi repositori ini dilakukan penyesuaian ke **PostgreSQL 17** agar skema tabel `raw_dbd`, `clean_dbd`, dan `predictions_dbd` memiliki validasi relasional ketat, indeks komposit `(wilayah, minggu)`, serta konsistensi ACID penuh, sementara pemrosesan paralel 4,70 juta baris tetap dijalankan dengan Apache Spark dan Parquet.

## Lingkungan & Versi
- **OS:** Linux / macOS / WSL2 (Windows)
- **Python:** 3.10+
- **Apache Spark / PySpark:** 4.0.1
- **Database:** PostgreSQL 17 (via Docker Compose, bind `127.0.0.1:5432`)
- **Random Seed:** `42` (konsisten pada seluruh algoritma pohon & sampling)

## Cara Menjalankan Ulang (Reproduksibilitas)
```bash
# 1. Klon repositori dan masuk ke direktori
git clone https://github.com/naklisa/mahadata-if25-40402-kel06-prediksi-dbd.git
cd mahadata-if25-40402-kel06-prediksi-dbd

# 2. Siapkan lingkungan Python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Salin konfigurasi lingkungan lokal (tanpa kredensial di Git)
cp config/contoh.env .env

# 4. Jalankan PostgreSQL lokal (opsional jika menggunakan sampel offline)
docker compose up -d

# 5. Jalankan pipeline end-to-end dan evaluasi (default memakai data/sample/sample_dbd.csv)
bash scripts/run_pipeline.sh
bash scripts/run_eval.sh

# 6. Jalankan pengujian unit
pytest -q
```
Perkiraan waktu eksekusi pada `data/sample/sample_dbd.csv`: < 15 detik. Keluaran disimpan di `results/`.

## Tag Rilis Milestone
- `v0.1-m1` — Dokumen M1, README awal, `data/README.md`, diagram arsitektur di `docs/`.
- `v0.2-m2` — Pipeline modular (`src/`), sampel data (`data/sample/`), `requirements.txt`, `scripts/`.
- `v0.3-m3` — Pipeline end-to-end, hasil evaluasi & dasbor (`results/`), slide presentasi di `docs/`.
- `v1.0-final` — Kelengkapan akhir, laporan akhir di `docs/`, dan hasil benchmark paralel lengkap.

## Etika, Lisensi Data, dan Transparansi AI
- **Sumber Data & Lisensi:** Sánchez-Marqués, R., & Sánchez, J. S. (2026). *DATASET_MULTIMODAL_V8* (v8.2.2) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22029053 (Lisensi **CC BY 4.0**). Data teragregasi tingkat munisipalitas tanpa informasi pribadi individu (selaras UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi).
- **Penggunaan Bantuan AI:** Alat bantu berbasis AI digunakan untuk membantu penyusunan kerangka kode, perapian dokumentasi, dan pengecekan tata letak presentasi; seluruh kode, hasil eksperimen, dan keputusan teknis diverifikasi serta dapat dijelaskan oleh seluruh anggota kelompok.
