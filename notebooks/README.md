# Catatan Folder `notebooks/`

Folder ini dipertahankan sesuai struktur minimal pada *Standar Pengumpulan Kode Tugas Besar Mahadata (IF25-40402)*.

Seluruh logika eksplorasi (M9) dan pemodelan baseline (M10) yang sebelumnya berada pada notebook Colab telah direfaktor sepenuhnya menjadi skrip Python modular di folder `src/` (`migrate.py`, `ingest.py`, `preprocess.py`, `train_eval.py`, `benchmark.py`, dan `visualize.py`) agar repositori 100% dapat dijalankan ulang dari klon baru tanpa ketergantungan lingkungan Colab maupun jalur berkas Google Drive.
