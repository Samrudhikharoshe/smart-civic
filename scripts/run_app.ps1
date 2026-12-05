# ------------------------------------------------------------------
#  Launch the Smart Civic Streamlit application (PowerShell).
# ------------------------------------------------------------------
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Cyan
    py -m venv .venv
    & ".venv\Scripts\python.exe" -m pip install --upgrade pip
    & ".venv\Scripts\python.exe" -m pip install -r requirements.txt
}

# Train the models on first run so predictions are available immediately.
if (-not (Test-Path "data\models\category_classifier.joblib")) {
    Write-Host "Training AI models (first run)..." -ForegroundColor Cyan
    & ".venv\Scripts\python.exe" -m scripts.train_models
}

Write-Host "Starting Smart Civic..." -ForegroundColor Green
& ".venv\Scripts\python.exe" -m streamlit run app.py
