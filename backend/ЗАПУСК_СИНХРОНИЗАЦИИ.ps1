# ========================================
# ЗАПУСК СИНХРОНИЗАЦИИ С ГРУППАМИ
# ========================================

Write-Host ""
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host "  СИНХРОНИЗАЦИЯ ДАННЫХ ИЗ AMOCRM С ГРУППАМИ ПОЛЬЗОВАТЕЛЕЙ" -ForegroundColor White
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host ""

# Переход в директорию backend
Set-Location -Path $PSScriptRoot

# Проверка Python
Write-Host "Проверка Python..." -ForegroundColor Yellow
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "ОШИБКА: Python не найден!" -ForegroundColor Red
    Write-Host "Установите Python 3.8+ с https://www.python.org" -ForegroundColor Red
    pause
    exit 1
}
Write-Host "✓ Python найден" -ForegroundColor Green
Write-Host ""

# Проверка токенов
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host "ШАГ 1: ПРОВЕРКА ТОКЕНОВ" -ForegroundColor White
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host ""

python check_and_refresh_tokens.py
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "ОШИБКА: Проблема с токенами!" -ForegroundColor Red
    Write-Host "Проверьте файл .env и tokens.json" -ForegroundColor Red
    pause
    exit 1
}

Write-Host ""
Write-Host "✓ Токены валидны" -ForegroundColor Green
Write-Host ""

# Запуск синхронизации
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host "ШАГ 2: ЗАПУСК СИНХРОНИЗАЦИИ" -ForegroundColor White
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Период: последние 3 месяца" -ForegroundColor Yellow
Write-Host "Загрузка: все поля + группы пользователей" -ForegroundColor Yellow
Write-Host ""
Write-Host "Это займет 15-30 минут..." -ForegroundColor Yellow
Write-Host "Не закрывайте это окно!" -ForegroundColor Yellow
Write-Host ""

python sync_with_groups.py

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "=====================================================================" -ForegroundColor Green
    Write-Host "  ✓ СИНХРОНИЗАЦИЯ ЗАВЕРШЕНА УСПЕШНО!" -ForegroundColor White
    Write-Host "=====================================================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Откройте в браузере:" -ForegroundColor Yellow
    Write-Host "  http://localhost:3000/all-events" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Вы увидите:" -ForegroundColor Yellow
    Write-Host "  ✓ Все лиды за 3 месяца" -ForegroundColor Green
    Write-Host "  ✓ Все поля (location, source, market, UTM)" -ForegroundColor Green
    Write-Host "  ✓ Группы пользователей (Call-center, Admins, и т.д.)" -ForegroundColor Green
    Write-Host ""
} else {
    Write-Host ""
    Write-Host "=====================================================================" -ForegroundColor Red
    Write-Host "  ОШИБКА СИНХРОНИЗАЦИИ!" -ForegroundColor White
    Write-Host "=====================================================================" -ForegroundColor Red
    Write-Host ""
    Write-Host "Проверьте логи в файле: sync_with_groups.log" -ForegroundColor Yellow
    Write-Host ""
}

Write-Host ""
Write-Host "Нажмите любую клавишу для выхода..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

