# Start Python Backend + Frontend
# Python-only version (TypeScript removed)

Write-Host ""
Write-Host "═══════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  🐍 CRM Analytics Platform - Python" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# Check we are in the right directory
if (-not (Test-Path "backend_python") -or -not (Test-Path "frontend")) {
    Write-Host "❌ Error: Run this script from the project root directory!" -ForegroundColor Red
    exit 1
}

# Check Python
Write-Host "Checking Python..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version
    Write-Host "✅ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python not found! Please install Python 3.11+" -ForegroundColor Red
    exit 1
}

# Check Node.js
Write-Host "Checking Node.js..." -ForegroundColor Yellow
try {
    $nodeVersion = node --version
    Write-Host "✅ Node.js found: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Node.js not found! Please install Node.js" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Starting services..." -ForegroundColor Yellow
Write-Host ""

# Start Python Backend
Write-Host "1. Starting Python Backend (port 3000)..." -ForegroundColor Cyan
$backendPath = Join-Path $PWD "backend_python"
Start-Process powershell -ArgumentList "-NoExit", "-Command", @"
cd '$backendPath'
Write-Host '🐍 Python Backend' -ForegroundColor Green
Write-Host '════════════════════════════════════' -ForegroundColor Green
Write-Host ''
if (Test-Path 'venv\Scripts\Activate.ps1') {
    Write-Host 'Activating virtual environment...' -ForegroundColor Yellow
    .\venv\Scripts\Activate.ps1
} else {
    Write-Host '⚠️  Virtual environment not found. Creating...' -ForegroundColor Yellow
    python -m venv venv
    .\venv\Scripts\Activate.ps1
    Write-Host 'Installing dependencies...' -ForegroundColor Yellow
    pip install -r requirements.txt
}
Write-Host ''
Write-Host 'Starting server on http://localhost:3000' -ForegroundColor Cyan
Write-Host ''
python app/main.py
"@

# Wait 5 seconds for backend to start
Write-Host "Waiting for backend to start..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# Start Frontend
Write-Host "2. Starting Frontend (port 3001)..." -ForegroundColor Cyan
$frontendPath = Join-Path $PWD "frontend"
Start-Process powershell -ArgumentList "-NoExit", "-Command", @"
cd '$frontendPath'
Write-Host '⚛️  Frontend (Next.js)' -ForegroundColor Blue
Write-Host '════════════════════════════════════' -ForegroundColor Blue
Write-Host ''
Write-Host 'Starting on http://localhost:3001' -ForegroundColor Cyan
Write-Host ''
npm run dev
"@

Write-Host ""
Write-Host "✅ Services are starting!" -ForegroundColor Green
Write-Host ""
Write-Host "Two PowerShell windows opened:" -ForegroundColor Yellow
Write-Host "  1. 🐍 Python Backend (http://localhost:3000)" -ForegroundColor Cyan
Write-Host "  2. ⚛️  Frontend (http://localhost:3001)" -ForegroundColor Cyan
Write-Host ""
Write-Host "Please wait 10-15 seconds..." -ForegroundColor Yellow
Write-Host ""

# Wait 15 seconds
Start-Sleep -Seconds 15

# Check services
Write-Host "Checking services..." -ForegroundColor Yellow
Write-Host ""

try {
    $backend = Invoke-WebRequest -Uri "http://localhost:3000/health" -UseBasicParsing -TimeoutSec 5
    Write-Host "✅ Python Backend is running!" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Python Backend is still starting..." -ForegroundColor Yellow
    Write-Host "   Check the Backend window" -ForegroundColor Gray
}

try {
    $frontend = Invoke-WebRequest -Uri "http://localhost:3001" -UseBasicParsing -TimeoutSec 5
    Write-Host "✅ Frontend is running!" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Frontend is still starting..." -ForegroundColor Yellow
    Write-Host "   Check the Frontend window" -ForegroundColor Gray
}

Write-Host ""
Write-Host "════════════════════════════════════" -ForegroundColor DarkGray
Write-Host ""
Write-Host "NEXT STEPS:" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. Open the platform:" -ForegroundColor Yellow
Write-Host "   http://localhost:3001/all-fields" -ForegroundColor Blue
Write-Host ""
Write-Host "2. API Documentation:" -ForegroundColor Yellow
Write-Host "   http://localhost:3000/api/docs" -ForegroundColor Blue
Write-Host ""
Write-Host "3. Check browser console (F12) for errors" -ForegroundColor Yellow
Write-Host ""

$openBrowser = Read-Host "Open platform in browser? (y/n)"
if ($openBrowser -eq "y") {
    Start-Process "http://localhost:3001/all-fields"
}

Write-Host ""
Write-Host "✅ Platform is running!" -ForegroundColor Green
Write-Host ""
Write-Host "To stop services, close the PowerShell windows or press Ctrl+C" -ForegroundColor Gray
Write-Host ""

