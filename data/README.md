# Dokumentasi Data — Kelompok 6 Mahadata (IF25-40402)

## Sumber Data Utama
- **Dataset:** `DATASET_MULTIMODAL_V8` (rilis `v8.2.2`)
- **Penyedia:** Sánchez-Marqués, R., & Sánchez, J. S. (2026) — Zenodo (`DOI: 10.5281/zenodo.22029053`)
- **Provenans:** InfoDengue (`info.dengue.mat.br/services/api`) & CHIRPS (presipitasi mingguan)
- **Tahun Akses:** 2026
- **Lisensi:** Creative Commons Attribution 4.0 International (**CC BY 4.0**)
- **Ukuran & Format:** 4.701.298 baris, 87 kolom, 564,86 MB (Apache Parquet), 5.570 munisipalitas di 27 negara bagian Brasil (2010–2025). Data 100% riil tanpa replikasi sintetis.

## Pengambilan Data Penuh
Berkas Parquet penuh (564,86 MB) dikecualikan melalui `.gitignore`. Unduh otomatis ke `data/raw/` dengan:
```bash
python3 scripts/download_data.py
```
atau unduh manual dari `https://doi.org/10.5281/zenodo.22029053`.

## Sampel Uji Cepat (`data/sample/sample_dbd.csv`)
Menyediakan 24 baris sampel (6 munisipalitas nyata dari EDA M9 & M1: São Paulo, Belo Horizonte, Brasília, Campinas, São José dos Campos, dan Guajará selama 4 minggu berturut-turut) agar migrasi PostgreSQL, pipeline `src/`, unit test, dan dasbor HTML dapat diuji seketika dari klon baru.
