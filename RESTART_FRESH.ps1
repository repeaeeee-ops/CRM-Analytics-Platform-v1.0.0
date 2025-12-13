# Fresh Restart Script
# Stops all processes and starts everything fresh

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "FRESH RESTART - CRM ANALYTICS PLATFORM" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# Stop all Node.js processes
Write-Host "1. Stopping all Node.js processes..." -ForegroundColor Yellow
Get-Process node -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Write-Host "   Done!`n" -ForegroundColor Green

# Check directories exist
if (-not (Test-Path "backend") -or -not (Test-Path "frontend")) {
    Write-Host "ERROR: Run this script from project root!" -ForegroundColor Red
    exit 1
}

# Start Backend
Write-Host "2. Starting Backend (http://localhost:3000)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD\backend'; Write-Host '=== BACKEND ===' -ForegroundColor Cyan; npm run start:dev"
Start-Sleep -Seconds 5

# Start Frontend
Write-Host "3. Starting Frontend (http://localhost:3001)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD\frontend'; Write-Host '=== FRONTEND ===' -ForegroundColor Cyan; npm run dev"
Start-Sleep -Seconds 10

# Check Backend
Write-Host "4. Checking Backend..." -ForegroundColor Yellow
try {
    $stats = Invoke-WebRequest -Uri "http://localhost:3000/amo-events/stats" -UseBasicParsing | ConvertFrom-Json
    Write-Host "   Backend is running!" -ForegroundColor Green
    Write-Host "   Total events: $($stats.totalEvents)" -ForegroundColor Cyan
    Write-Host "   Last sync: $($stats.lastSync)" -ForegroundColor Cyan
} catch {
    Write-Host "   Backend is still starting..." -ForegroundColor Yellow
}

# Check Frontend
Write-Host "`n5. Checking Frontend..." -ForegroundColor Yellow
try {
    $frontend = Invoke-WebRequest -Uri "http://localhost:3001" -UseBasicParsing -TimeoutSec 5
    Write-Host "   Frontend is running!" -ForegroundColor Green
} catch {
    Write-Host "   Frontend is still starting..." -ForegroundColor Yellow
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "PLATFORM IS RUNNING!" -ForegroundColor Green
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "Backend:  http://localhost:3000" -ForegroundColor Cyan
Write-Host "Frontend: http://localhost:3001/all-data" -ForegroundColor Cyan
Write-Host ""

# Open browser
Write-Host "Opening browser..." -ForegroundColor Yellow
Start-Sleep -Seconds 2
Start-Process "http://localhost:3001/all-data"

Write-Host "`nREADY! Platform is running fresh.`n" -ForegroundColor Green

