# Автоматическая загрузка проекта на GitHub
# ВАЖНО: Сначала создайте репозиторий "tablicapro" на GitHub.com

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Загрузка проекта на GitHub" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Проверка текущего remote
Write-Host "1. Проверка текущих настроек..." -ForegroundColor Yellow
$currentRemote = git remote get-url origin 2>$null
if ($currentRemote) {
    Write-Host "   Текущий remote: $currentRemote" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "   Удаляю старый remote..." -ForegroundColor Yellow
    git remote remove origin
}

# Настройка нового remote
Write-Host ""
Write-Host "2. Настройка нового remote для 'tablicapro'..." -ForegroundColor Yellow
try {
    git remote add origin https://github.com/repeaeeee-ops/tablicapro.git
    Write-Host "   ✓ Remote настроен!" -ForegroundColor Green
} catch {
    Write-Host "   ⚠ Remote уже существует" -ForegroundColor Yellow
}

# Проверка remote
Write-Host ""
Write-Host "3. Проверка настроек:" -ForegroundColor Yellow
git remote -v
Write-Host ""

# Инструкции
Write-Host "========================================" -ForegroundColor Green
Write-Host "  ✓ Настройка завершена!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "ВАЖНО: Перед отправкой создайте репозиторий на GitHub!" -ForegroundColor Red
Write-Host "  1. Откройте: https://github.com/new" -ForegroundColor Yellow
Write-Host "  2. Название: tablicapro" -ForegroundColor Yellow
Write-Host "  3. Нажмите 'Create repository'" -ForegroundColor Yellow
Write-Host ""
Write-Host "После создания репозитория выполните:" -ForegroundColor Cyan
Write-Host "  git push -u origin main" -ForegroundColor White
Write-Host ""
Write-Host "Если попросит пароль, используйте Personal Access Token:" -ForegroundColor Yellow
Write-Host "  https://github.com/settings/tokens" -ForegroundColor Cyan
Write-Host ""

