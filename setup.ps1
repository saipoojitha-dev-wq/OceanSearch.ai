# OceanSearch.ai — Windows Setup Script
# Run from project root: powershell -ExecutionPolicy Bypass -File .\setup.ps1

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

Write-Host "===============================================" -ForegroundColor Cyan
Write-Host "  OceanSearch.ai — Local Environment Setup" -ForegroundColor Cyan
Write-Host "===============================================" -ForegroundColor Cyan

# 1. Check existing Python virtual environment
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$VenvPip = Join-Path $ProjectRoot ".venv\Scripts\pip.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Error "Expected Python 3.11 virtual environment at $VenvPython was not found. Please preserve or recreate .venv first."
    exit 1
}
Write-Host "[1/6] Checking Python environment..." -ForegroundColor Green
& $VenvPython --version

# 2. Verify existing AI model weights
Write-Host "[2/6] Verifying marine AI model files..." -ForegroundColor Green
$RequiredModels = @(
    "models\mbari_315k_yolov8.pt",
    "models\marine_detection_v1.pt"
)
foreach ($ModelRel in $RequiredModels) {
    $ModelFull = Join-Path $ProjectRoot $ModelRel
    if (-not (Test-Path $ModelFull)) {
        Write-Warning "Missing model file: $ModelFull"
    } else {
        $SizeMB = [math]::Round((Get-Item $ModelFull).Length / 1MB, 2)
        Write-Host "  Verified $ModelRel ($SizeMB MB)"
    }
}

# 3. Create storage directories
Write-Host "[3/6] Creating controlled local storage directories..." -ForegroundColor Green
$StorageDirs = @(
    "storage",
    "storage\uploads",
    "storage\uploads\images",
    "storage\uploads\videos",
    "storage\annotated",
    "storage\snapshots",
    "storage\reports",
    "storage\cache",
    "storage\tmp",
    "storage\.ultralytics"
)
foreach ($Dir in $StorageDirs) {
    $Target = Join-Path $ProjectRoot $Dir
    if (-not (Test-Path $Target)) {
        New-Item -ItemType Directory -Path $Target -Force | Out-Null
    }
}

# 4. Install missing Python dependencies into .venv
Write-Host "[4/6] Checking/installing backend Python dependencies into .venv..." -ForegroundColor Green
& $VenvPip install -r (Join-Path $ProjectRoot "backend\requirements.txt")

# 5. Install frontend dependencies
Write-Host "[5/6] Installing frontend npm dependencies..." -ForegroundColor Green
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Error "Node.js / npm was not found on PATH. Install Node.js 18+ and re-run setup.ps1."
    exit 1
}
Push-Location (Join-Path $ProjectRoot "frontend")
try {
    npm install
} finally {
    Pop-Location
}

# 6. Initialize .env and SQLite database
Write-Host "[6/6] Initializing SQLite database and configuration..." -ForegroundColor Green
$EnvFile = Join-Path $ProjectRoot ".env"
$EnvExample = Join-Path $ProjectRoot ".env.example"
if (-not (Test-Path $EnvFile) -and (Test-Path $EnvExample)) {
    Copy-Item $EnvExample $EnvFile
    Write-Host "  Created .env from .env.example"
}

$env:YOLO_CONFIG_DIR = Join-Path $ProjectRoot "storage\.ultralytics"
& $VenvPython -c "from backend.config import get_settings; from backend.database.db import init_database; s = get_settings(); init_database(s.database_path); print('  SQLite initialized at:', s.database_path)"

# Report optional credentials status
$EnvContent = if (Test-Path $EnvFile) { Get-Content $EnvFile -Raw } else { "" }
Write-Host ""
Write-Host "Optional External Credentials Status:" -ForegroundColor Yellow
if ($EnvContent -match "(?m)^GEMINI_API_KEY=.+") {
    Write-Host "  - GEMINI_API_KEY: Configured (Generative AI Assistant enabled)" -ForegroundColor Green
} else {
    Write-Host "  - GEMINI_API_KEY: Not set (Assistant runs in Local Non-Generative Query Mode)" -ForegroundColor Yellow
}
if ($EnvContent -match "(?m)^IUCN_API_TOKEN=.+") {
    Write-Host "  - IUCN_API_TOKEN: Configured (IUCN Red List v4 enabled)" -ForegroundColor Green
} else {
    Write-Host "  - IUCN_API_TOKEN: Not set (Conservation status displays 'Information unavailable')" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Setup complete! Launch OceanSearch.ai with:" -ForegroundColor Cyan
Write-Host "  powershell -ExecutionPolicy Bypass -File .\start.ps1" -ForegroundColor White
