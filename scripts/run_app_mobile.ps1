# ------------------------------------------------------------------
#  Launch the Smart Civic app so a phone on the same Wi-Fi can use it.
#  Opens the app on all network interfaces and prints the LAN URL.
# ------------------------------------------------------------------
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$python = if (Test-Path ".venv\Scripts\python.exe") {
    ".venv\Scripts\python.exe"
} else {
    "py"
}

if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Cyan
    py -m venv .venv
    & ".venv\Scripts\python.exe" -m pip install --upgrade pip
    & ".venv\Scripts\python.exe" -m pip install -r requirements.txt
}

if (-not (Test-Path "data\models\category_classifier.joblib")) {
    Write-Host "Training AI models (first run)..." -ForegroundColor Cyan
    & $python -m scripts.train_models
}

# Resolve the machine's LAN address so we can print a phone-friendly URL.
$ip = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object {
        $_.IPAddress -notlike '127.*' -and
        $_.IPAddress -notlike '169.254.*' -and
        $_.PrefixOrigin -ne 'WellKnown'
    } | Select-Object -First 1 -ExpandProperty IPAddress)

if (-not $ip) { $ip = "<your-pc-ip>" }

Write-Host ""
Write-Host "Smart Civic is starting - open one of these:" -ForegroundColor Green
Write-Host "  This PC :  http://localhost:8501"
Write-Host "  Phone   :  http://${ip}:8501   (same Wi-Fi / hotspot)" -ForegroundColor Cyan
Write-Host ""
Write-Host "If your phone cannot connect, allow port 8501 through Windows" -ForegroundColor Yellow
Write-Host "Firewall (run once in an Administrator PowerShell):" -ForegroundColor Yellow
Write-Host "  New-NetFirewallRule -DisplayName 'Smart Civic' -Direction Inbound -LocalPort 8501 -Protocol TCP -Action Allow"
Write-Host ""

& $python -m streamlit run app.py --server.address 0.0.0.0 --server.port 8501
