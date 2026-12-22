# OceanSearch.ai — Windows Launch Script
# Run from project root: powershell -ExecutionPolicy Bypass -File .\start.ps1

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Error "Virtual environment python not found at $VenvPython. Run setup.ps1 first."
    exit 1
}

function Test-PortInUse {
    param([int]$Port)
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return $null -ne $conn
}

Write-Host "===============================================" -ForegroundColor Cyan
Write-Host "  OceanSearch.ai — Launching Local Platform" -ForegroundColor Cyan
Write-Host "===============================================" -ForegroundColor Cyan

$BackendPort = 8000
$FrontendPort = 5173
$env:YOLO_CONFIG_DIR = Join-Path $ProjectRoot "storage\.ultralytics"

# Check Backend Port
if (Test-PortInUse -Port $BackendPort) {
    Write-Warning "Port $BackendPort is already listening. Skipping duplicate backend launch (verify it is OceanSearch.ai)."
} else {
    Write-Host "Starting FastAPI backend on http://127.0.0.1:$BackendPort ..." -ForegroundColor Green
    $BackendProc = Start-Process -FilePath $VenvPython `
        -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "$BackendPort" `
        -WorkingDirectory $ProjectRoot `
        -PassThru `
        -WindowStyle Normal
    Write-Host "  Backend PID: $($BackendProc.Id)"
}

# Check Frontend Port
if (Test-PortInUse -Port $FrontendPort) {
    Write-Warning "Port $FrontendPort is already listening. Skipping duplicate frontend launch."
} else {
    Write-Host "Starting Vite React frontend on http://localhost:$FrontendPort ..." -ForegroundColor Green
    $FrontendDir = Join-Path $ProjectRoot "frontend"
    $FrontendProc = Start-Process -FilePath "cmd.exe" `
        -ArgumentList "/c", "npm run dev" `
        -WorkingDirectory $FrontendDir `
        -PassThru `
        -WindowStyle Normal
    Write-Host "  Frontend PID: $($FrontendProc.Id)"
}

Write-Host ""
Write-Host "OceanSearch.ai URLs:" -ForegroundColor Cyan
Write-Host "  Frontend UI:       http://localhost:5173" -ForegroundColor White
Write-Host "  Backend API:       http://localhost:8000" -ForegroundColor White
Write-Host "  API Documentation: http://localhost:8000/docs" -ForegroundColor White
Write-Host ""
Write-Host "Manual fallback commands (if needed in two separate terminals):" -ForegroundColor DarkGray
Write-Host "  Backend:  .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000" -ForegroundColor DarkGray
Write-Host "  Frontend: cd frontend; npm run dev" -ForegroundColor DarkGray
