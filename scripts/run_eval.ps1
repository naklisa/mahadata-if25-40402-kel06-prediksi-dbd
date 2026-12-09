$ErrorActionPreference = "Stop"
$env:PYTHONPATH = "."
python -m src.train_eval
python -m unittest discover -s tests -v
Write-Host "[run_eval.ps1] Evaluasi dan pengujian unit selesai."
