# CRM Analytics Platform - System Health Check
# Проверяет состояние всех компонентов системы

Write-Host ""
Write-Host "═══════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  CRM Analytics Platform - Диагностика" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# Check Node.js
Write-Host "1. Проверка Node.js..." -ForegroundColor Yellow
try {
    $nodeVersion = node --version
    Write-Host "   ✅ Node.js установлен: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "   ❌ Node.js не найден!" -ForegroundColor Red
    Write-Host "   Установите Node.js: https://nodejs.org/" -ForegroundColor Gray
}

# Check Python
Write-Host ""
Write-Host "2. Проверка Python..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version
    Write-Host "   ✅ Python установлен: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "   ❌ Python не найден!" -ForegroundColor Red
    Write-Host "   Установите Python: https://www.python.org/" -ForegroundColor Gray
}

# Check PostgreSQL
Write-Host ""
Write-Host "3. Проверка PostgreSQL..." -ForegroundColor Yellow
try {
    $pgResult = Test-NetConnection -ComputerName localhost -Port 5432 -WarningAction SilentlyContinue
    if ($pgResult.TcpTestSucceeded) {
        Write-Host "   ✅ PostgreSQL запущен (порт 5432)" -ForegroundColor Green
    } else {
        Write-Host "   ❌ PostgreSQL не отвечает на порту 5432" -ForegroundColor Red
        Write-Host "   Запустите PostgreSQL сервер" -ForegroundColor Gray
    }
} catch {
    Write-Host "   ⚠️  Не удалось проверить PostgreSQL" -ForegroundColor Yellow
}

# Check Python Backend (port 3000)
Write-Host ""
Write-Host "4. Проверка Python Backend (порт 3000)..." -ForegroundColor Yellow
try {
    $backendResult = Invoke-WebRequest -Uri "http://localhost:3000/health" -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop
    Write-Host "   ✅ Python Backend работает!" -ForegroundColor Green
    Write-Host "   URL: http://localhost:3000" -ForegroundColor Gray
} catch {
    Write-Host "   ❌ Python Backend не запущен" -ForegroundColor Red
    Write-Host "   Запустите: .\START_ALL.ps1 или .\ЗАПУСК_PYTHON.ps1" -ForegroundColor Gray
}

# Check Frontend (port 3001)
Write-Host ""
Write-Host "5. Проверка Frontend (порт 3001)..." -ForegroundColor Yellow
try {
    $frontendResult = Invoke-WebRequest -Uri "http://localhost:3001" -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop
    Write-Host "   ✅ Frontend работает!" -ForegroundColor Green
    Write-Host "   URL: http://localhost:3001" -ForegroundColor Gray
} catch {
    Write-Host "   ❌ Frontend не запущен" -ForegroundColor Red
    Write-Host "   Запустите: cd frontend && npm run dev" -ForegroundColor Gray
}

# Check Database data
Write-Host ""
Write-Host "6. Проверка данных в базе..." -ForegroundColor Yellow
try {
    $statsResult = Invoke-WebRequest -Uri "http://localhost:3000/amo-events/stats" -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop
    $stats = $statsResult.Content | ConvertFrom-Json
    Write-Host "   ✅ Событий в базе: $($stats.total)" -ForegroundColor Green
} catch {
    Write-Host "   ⚠️  Не удалось получить статистику" -ForegroundColor Yellow
    Write-Host "   Убедитесь что Backend запущен" -ForegroundColor Gray
}

# Check files
Write-Host ""
Write-Host "7. Проверка конфигурации..." -ForegroundColor Yellow

$filesOk = $true

# Check Python backend venv
if (Test-Path "backend\venv") {
    Write-Host "   ✅ Python виртуальное окружение создано" -ForegroundColor Green
} else {
    Write-Host "   ⚠️  Python виртуальное окружение не создано" -ForegroundColor Yellow
    Write-Host "   Запустите: cd backend && python -m venv venv" -ForegroundColor Gray
}

# Check frontend node_modules
if (Test-Path "frontend\node_modules") {
    Write-Host "   ✅ Frontend зависимости установлены" -ForegroundColor Green
} else {
    Write-Host "   ❌ Frontend зависимости не установлены" -ForegroundColor Red
    Write-Host "   Запустите: cd frontend && npm install" -ForegroundColor Gray
    $filesOk = $false
}

# Check Python backend tokens
if (Test-Path "backend\tokens.json") {
    Write-Host "   ✅ AmoCRM токены найдены" -ForegroundColor Green
} else {
    Write-Host "   ⚠️  AmoCRM токены не найдены" -ForegroundColor Yellow
    Write-Host "   Создайте файл backend\tokens.json" -ForegroundColor Gray
}

# Check Python requirements
if (Test-Path "backend\requirements.txt") {
    Write-Host "   ✅ Python requirements.txt найден" -ForegroundColor Green
} else {
    Write-Host "   ❌ Python requirements.txt не найден" -ForegroundColor Red
    $filesOk = $false
}

# Summary
Write-Host ""
Write-Host "═══════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  ИТОГИ ПРОВЕРКИ" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# Count issues
$critical = 0
$warnings = 0

# Check if backend is running
try {
    $null = Invoke-WebRequest -Uri "http://localhost:3000/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
} catch {
    $critical++
    Write-Host "❌ КРИТИЧНО: Python Backend не запущен" -ForegroundColor Red
}

# Check if frontend is running
try {
    $null = Invoke-WebRequest -Uri "http://localhost:3001" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
} catch {
    $critical++
    Write-Host "❌ КРИТИЧНО: Frontend не запущен" -ForegroundColor Red
}

# Check if PostgreSQL is running
try {
    $pgResult = Test-NetConnection -ComputerName localhost -Port 5432 -WarningAction SilentlyContinue -InformationLevel Quiet
    if (-not $pgResult.TcpTestSucceeded) {
        $critical++
        Write-Host "❌ КРИТИЧНО: PostgreSQL не запущен" -ForegroundColor Red
    }
} catch {
    $warnings++
    Write-Host "⚠️  ПРЕДУПРЕЖДЕНИЕ: Не удалось проверить PostgreSQL" -ForegroundColor Yellow
}

# Check dependencies
if (-not (Test-Path "backend\venv")) {
    $warnings++
    Write-Host "⚠️  ПРЕДУПРЕЖДЕНИЕ: Python виртуальное окружение не создано" -ForegroundColor Yellow
}

if (-not (Test-Path "frontend\node_modules")) {
    $critical++
    Write-Host "❌ КРИТИЧНО: Frontend зависимости не установлены" -ForegroundColor Red
}

# Final result
Write-Host ""
if ($critical -eq 0 -and $warnings -eq 0) {
    Write-Host "🎉 ВСЁ ОТЛИЧНО! Система полностью работоспособна!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Откройте в браузере: http://localhost:3001/all-fields" -ForegroundColor Cyan
} elseif ($critical -eq 0) {
    Write-Host "✅ ХОРОШО! Система работает, но есть предупреждения ($warnings)" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Откройте в браузере: http://localhost:3001/all-fields" -ForegroundColor Cyan
} else {
    Write-Host "❌ ОШИБКИ! Найдено критичных проблем: $critical" -ForegroundColor Red
    Write-Host ""
    Write-Host "РЕКОМЕНДАЦИИ:" -ForegroundColor Yellow
    Write-Host ""
    
    # Show recommendations
    try {
        $null = Invoke-WebRequest -Uri "http://localhost:3000/health" -UseBasicParsing -TimeoutSec 1 -ErrorAction Stop
    } catch {
        Write-Host "1. Запустите Python Backend:" -ForegroundColor White
        Write-Host "   .\START_ALL.ps1" -ForegroundColor Cyan
        Write-Host "   ИЛИ:" -ForegroundColor Gray
        Write-Host "   .\ЗАПУСК_PYTHON.ps1" -ForegroundColor Cyan
        Write-Host ""
    }
    
    try {
        $null = Invoke-WebRequest -Uri "http://localhost:3001" -UseBasicParsing -TimeoutSec 1 -ErrorAction Stop
    } catch {
        Write-Host "2. Запустите Frontend:" -ForegroundColor White
        Write-Host "   cd frontend" -ForegroundColor Gray
        Write-Host "   npm run dev" -ForegroundColor Gray
        Write-Host ""
    }
    
    if (-not (Test-Path "frontend\node_modules")) {
        Write-Host "3. Установите зависимости Frontend:" -ForegroundColor White
        Write-Host "   cd frontend && npm install" -ForegroundColor Gray
        Write-Host ""
    }
    
    if (-not (Test-Path "backend\venv")) {
        Write-Host "4. Создайте Python окружение:" -ForegroundColor White
        Write-Host "   cd backend" -ForegroundColor Gray
        Write-Host "   python -m venv venv" -ForegroundColor Gray
        Write-Host "   .\venv\Scripts\Activate.ps1" -ForegroundColor Gray
        Write-Host "   pip install -r requirements.txt" -ForegroundColor Gray
        Write-Host ""
    }
    
    Write-Host "ИЛИ запустите автоматически:" -ForegroundColor Yellow
    Write-Host "   .\START_ALL.ps1" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "═══════════════════════════════════════" -ForegroundColor DarkGray
Write-Host ""

# Ask to open browser
if ($critical -eq 0) {
    $openBrowser = Read-Host "Открыть платформу в браузере? (y/n)"
    if ($openBrowser -eq "y") {
        Start-Process "http://localhost:3001/all-fields"
    }
}

Write-Host ""

