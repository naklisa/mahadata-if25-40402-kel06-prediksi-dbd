#!/usr/bin/env bash
set -euo pipefail

export PYTHONPATH="${PYTHONPATH:-.}"
python3 -m src.train_eval
if command -v pytest >/dev/null 2>&1; then
  pytest -q
else
  python3 -m unittest discover -s tests -v
fi
echo "[run_eval.sh] Evaluasi dan pengujian unit selesai."
