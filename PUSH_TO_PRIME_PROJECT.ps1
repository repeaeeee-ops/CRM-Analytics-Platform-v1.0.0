# Скрипт для отправки проекта в новый репозиторий Prime Project
# Использование: .\PUSH_TO_PRIME_PROJECT.ps1

Write-Host "🚀 Отправка проекта в Prime Project репозиторий..." -ForegroundColor Green

# Проверяем, что все файлы закоммичены
Write-Host "`n📋 Проверка статуса git..." -ForegroundColor Yellow
git status

# Проверяем наличие remote
Write-Host "`n🔗 Проверка remote репозиториев..." -ForegroundColor Yellow
git remote -v

# Отправляем в prime-project
Write-Host "`n📤 Отправка в prime-project репозиторий..." -ForegroundColor Yellow
try {
    git push -u prime-project main
    Write-Host "`n✅ УСПЕШНО! Все файлы отправлены в Prime Project!" -ForegroundColor Green
    Write-Host "`n🔗 Репозиторий: https://github.com/repeaeeee-ops/prime-project" -ForegroundColor Cyan
} catch {
    Write-Host "`n❌ ОШИБКА: Репозиторий не найден на GitHub!" -ForegroundColor Red
    Write-Host "`n📝 ИНСТРУКЦИЯ:" -ForegroundColor Yellow
    Write-Host "1. Откройте: https://github.com/new" -ForegroundColor White
    Write-Host "2. Название: prime-project" -ForegroundColor White
    Write-Host "3. НЕ добавляйте README, .gitignore, лицензию" -ForegroundColor White
    Write-Host "4. Нажмите 'Create repository'" -ForegroundColor White
    Write-Host "5. Запустите этот скрипт снова" -ForegroundColor White
}

Write-Host "`n✨ Готово!" -ForegroundColor Green

