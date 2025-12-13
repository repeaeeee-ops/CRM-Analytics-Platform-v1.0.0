# Start CRM Analytics Platform
# Launches Python Backend + Frontend in separate windows
# Python-only version (TypeScript removed)

Write-Host "Starting CRM Analytics Platform (Python)..." -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Check we are in the right directory
if (-not (Test-Path "backend") -or -not (Test-Path "frontend")) {
    Write-Host "Error: Run this script from the project root directory!" -ForegroundColor Red
    Write-Host "Expected folders: backend, frontend" -ForegroundColor Yellow
    exit 1
}

# Start Python Backend
Write-Host "Starting Python Backend..." -ForegroundColor Yellow
$backendPath = Join-Path $PWD "backend"
Start-Process powershell -ArgumentList "-NoExit", "-Command", @"
cd '$backendPath'
Write-Host '🐍 Python Backend' -ForegroundColor Green
if (Test-Path 'venv\Scripts\Activate.ps1') {
    .\venv\Scripts\Activate.ps1
}
python app/main.py
"@

# Wait 5 seconds
Start-Sleep -Seconds 5

# Start Frontend
Write-Host "Starting Frontend..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD\frontend'; npm run dev"

Write-Host ""
Write-Host "Platform is starting!" -ForegroundColor Green
Write-Host ""
Write-Host "Two PowerShell windows will open:" -ForegroundColor Yellow
Write-Host "  1. 🐍 Python Backend (http://localhost:3000)" -ForegroundColor Cyan
Write-Host "  2. ⚛️  Frontend (http://localhost:3001)" -ForegroundColor Cyan
Write-Host ""
Write-Host "Please wait 10-15 seconds for everything to start..." -ForegroundColor Yellow
Write-Host ""

# Wait 15 seconds
Start-Sleep -Seconds 15

# Check that everything started
Write-Host "Checking..." -ForegroundColor Yellow
Write-Host ""

try {
    $backend = Invoke-WebRequest -Uri "http://localhost:3000/health" -UseBasicParsing -TimeoutSec 5
    Write-Host "🐍 Python Backend is running!" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Python Backend is still starting or failed to start" -ForegroundColor Yellow
    Write-Host "   Check the Backend window" -ForegroundColor Gray
}

try {
    $frontend = Invoke-WebRequest -Uri "http://localhost:3001" -UseBasicParsing -TimeoutSec 5
    Write-Host "Frontend is running!" -ForegroundColor Green
} catch {
    Write-Host "Frontend is still starting or failed to start" -ForegroundColor Yellow
    Write-Host "   Check the Frontend window" -ForegroundColor Gray
}

Write-Host ""
Write-Host "========================================" -ForegroundColor DarkGray
Write-Host ""
Write-Host "NEXT STEPS:" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. Open the platform in browser:" -ForegroundColor Yellow
Write-Host "   http://localhost:3001/all-data" -ForegroundColor Blue
Write-Host ""
Write-Host "2. Check browser console (F12) for errors" -ForegroundColor Yellow
Write-Host ""

$openBrowser = Read-Host "Open browser now? (y/n)"
if ($openBrowser -eq "y") {
    Start-Process "http://localhost:3001/all-data"
}

Write-Host ""
Write-Host "Done! Platform is running." -ForegroundColor Green
Write-Host ""
