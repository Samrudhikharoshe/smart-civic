# =====================================================================
#  Reset the local MySQL root password.
#  Run this in an ELEVATED (Administrator) PowerShell window:
#
#      Right-click PowerShell -> "Run as administrator"
#      cd "C:\Users\lenovo\Desktop\smart civic"
#      powershell -ExecutionPolicy Bypass -File .\scripts\reset_mysql_root.ps1
#
#  The script temporarily starts MySQL with --skip-grant-tables so the root
#  password can be changed without knowing the old one, then restarts the
#  MySQL80 service.
# =====================================================================

$ErrorActionPreference = "Stop"

$serviceName = "MySQL80"
$binDir = "C:\Program Files\MySQL\MySQL Server 8.0\bin"
$mysqld = Join-Path $binDir "mysqld.exe"
$mysql = Join-Path $binDir "mysql.exe"

if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Error "This script must be run as Administrator (right-click PowerShell -> Run as administrator)."
    exit 1
}

if (-not (Test-Path $mysqld)) { Write-Error "mysqld.exe not found at $mysqld"; exit 1 }

$secure = Read-Host -Prompt "Enter the NEW password for MySQL user 'root'" -AsSecureString
$plain = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
            [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
if ([string]::IsNullOrWhiteSpace($plain)) { Write-Error "Password cannot be empty."; exit 1 }

Write-Host "Stopping $serviceName..." -ForegroundColor Cyan
Stop-Service -Name $serviceName -Force
Start-Sleep -Seconds 3

Write-Host "Starting MySQL in recovery mode (--skip-grant-tables)..." -ForegroundColor Cyan
$proc = Start-Process -FilePath $mysqld -ArgumentList "--skip-grant-tables","--skip-networking" -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 6

try {
    Write-Host "Updating root password..." -ForegroundColor Cyan
    & $mysql -u root --skip-password -e "FLUSH PRIVILEGES; ALTER USER 'root'@'localhost' IDENTIFIED BY '$plain'; FLUSH PRIVILEGES;"
    Write-Host "Password updated successfully." -ForegroundColor Green
}
finally {
    if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force }
    Start-Sleep -Seconds 3
    Write-Host "Restarting $serviceName..." -ForegroundColor Cyan
    Start-Service -Name $serviceName
}

Write-Host ""
Write-Host "Done. Put the new password in the .env file:" -ForegroundColor Green
Write-Host "    MYSQL_PASSWORD=$plain"
Write-Host ""
Write-Host "Then verify with:  python -m scripts.init_db"
