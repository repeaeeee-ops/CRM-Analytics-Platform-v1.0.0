# Скрипт для полной синхронизации данных из AmoCRM за 3 месяца
# Проверяет подключение, обновляет токены и синхронизирует данные

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "🔄 СИНХРОНИЗАЦИЯ ДАННЫХ ИЗ AMOCRM" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""

# Переход в директорию backend
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

Write-Host "📂 Текущая директория: $scriptPath" -ForegroundColor Yellow
Write-Host ""

# Шаг 1: Проверка подключения и токенов
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "ШАГ 1: ПРОВЕРКА ПОДКЛЮЧЕНИЯ И ТОКЕНОВ" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""

python check_and_refresh_tokens.py

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "❌ ОШИБКА: Не удалось проверить подключение" -ForegroundColor Red
    Write-Host "Проверьте настройки в .env файле" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "✅ Подключение проверено успешно" -ForegroundColor Green
Write-Host ""

# Шаг 2: Проверка конфликтов в БД
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "ШАГ 2: ПРОВЕРКА КОНФЛИКТОВ В БАЗЕ ДАННЫХ" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""

python check_database_conflicts.py

Write-Host ""
Write-Host "✅ Проверка конфликтов завершена" -ForegroundColor Green
Write-Host ""

# Шаг 3: Синхронизация данных за 3 месяца
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "ШАГ 3: СИНХРОНИЗАЦИЯ ДАННЫХ ЗА 3 МЕСЯЦА" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""

Write-Host "⏳ Это может занять несколько минут..." -ForegroundColor Yellow
Write-Host ""

python sync_3_months.py

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "❌ ОШИБКА: Синхронизация завершилась с ошибками" -ForegroundColor Red
    Write-Host "Проверьте логи в файле sync_3_months.log" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "✅ СИНХРОНИЗАЦИЯ ЗАВЕРШЕНА УСПЕШНО!" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""
Write-Host "📊 Данные доступны в базе данных" -ForegroundColor Cyan
Write-Host "🌐 Проверьте данные на фронтенде: http://localhost:3000" -ForegroundColor Cyan
Write-Host ""

