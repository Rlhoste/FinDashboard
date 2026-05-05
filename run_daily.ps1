$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $root ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Virtual environment not found at .venv."
}

Write-Host "Fetching historical data..."
& $python (Join-Path $root "fetch_daily_history.py")

Write-Host "Building dashboard..."
& $python (Join-Path $root "build_financial_dashboard.py")

Write-Host "Done."
Write-Host "Dashboard: $(Join-Path $root 'plots\financial_dashboard.html')"
