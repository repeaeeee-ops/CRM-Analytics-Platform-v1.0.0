# Скрипт для запуска платформы
# Запускает бэкенд и фронтенд одновременно

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "🚀 ЗАПУСК CRM ANALYTICS PLATFORM" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""

$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

# Запуск бэкенда
Write-Host "🔧 Запуск бэкенда (порт 8000)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$scriptPath\backend'; python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload" -WindowStyle Normal

Start-Sleep -Seconds 3

# Запуск фронтенда
Write-Host "🌐 Запуск фронтенда (порт 3000)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$scriptPath\frontend'; npm run dev" -WindowStyle Normal

Start-Sleep -Seconds 5

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "✅ ПЛАТФОРМА ЗАПУЩЕНА!" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""
Write-Host "📊 Откройте в браузере:" -ForegroundColor Cyan
Write-Host "   http://localhost:3000/all-events" -ForegroundColor White
Write-Host ""
Write-Host "🔧 API документация:" -ForegroundColor Cyan
Write-Host "   http://localhost:8000/api/docs" -ForegroundColor White
Write-Host ""
Write-Host "⚠️  Для остановки закройте окна PowerShell с серверами" -ForegroundColor Yellow
Write-Host ""

