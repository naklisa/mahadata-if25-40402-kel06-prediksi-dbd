"""Skrip bantu unduh dataset penuh DATASET_MULTIMODAL_V8 (Zenodo DOI: 10.5281/zenodo.22029053)."""

from pathlib import Path
import urllib.request

ZENODO_API = "https://zenodo.org/api/records/22029053"
OUT_DIR = Path("data/raw")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Buka halaman Zenodo resmi untuk mengunduh berkas Parquet (564,86 MB, CC BY 4.0):")
    print("  https://doi.org/10.5281/zenodo.22029053")
    print(f"Simpan berkas Parquet ke: {OUT_DIR / 'dataset_multimodal_v8.parquet'}")
    print("Lalu ubah DATA_INPUT_PATH=data/raw/dataset_multimodal_v8.parquet di berkas .env Anda.")


if __name__ == "__main__":
    main()
