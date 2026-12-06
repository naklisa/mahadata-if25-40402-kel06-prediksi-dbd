$ErrorActionPreference = "Stop"
$env:PYTHONPATH = "."
python -m src.migrate
python -m src.ingest
python -m src.preprocess
python -m src.train_eval
python -m src.visualize
Write-Host "[run_pipeline.ps1] Selesai. Buka results\dashboard_dbd.html di browser."
