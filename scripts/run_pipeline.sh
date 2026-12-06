#!/usr/bin/env bash
set -euo pipefail

export PYTHONPATH="${PYTHONPATH:-.}"
python3 -m src.migrate
python3 -m src.ingest
python3 -m src.preprocess
python3 -m src.train_eval
python3 -m src.visualize
echo "[run_pipeline.sh] Selesai. Buka results/dashboard_dbd.html di browser."
