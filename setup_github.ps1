# Скрипт для настройки GitHub репозитория "таблицапро"
# ВАЖНО: Сначала создайте репозиторий на GitHub с именем "таблицапро"

Write-Host "Настройка GitHub репозитория 'таблицапро'..." -ForegroundColor Green

# Проверка существующего remote
Write-Host "`nПроверка текущего remote..." -ForegroundColor Yellow
$currentRemote = git remote get-url origin 2>$null
if ($currentRemote) {
    Write-Host "Текущий remote: $currentRemote" -ForegroundColor Cyan
    $response = Read-Host "Удалить текущий remote и настроить новый? (y/n)"
    if ($response -eq "y" -or $response -eq "Y") {
        git remote remove origin
        Write-Host "Старый remote удален." -ForegroundColor Green
    }
}

# Добавление нового remote
Write-Host "`nДобавление нового remote для репозитория 'таблицапро'..." -ForegroundColor Yellow
git remote add origin https://github.com/repeaeeee-ops/таблицапро.git

# Проверка remote
Write-Host "`nПроверка настроек remote:" -ForegroundColor Yellow
git remote -v

Write-Host "`n✓ Remote настроен!" -ForegroundColor Green
Write-Host "`nТеперь выполните команду для отправки кода:" -ForegroundColor Cyan
Write-Host "  git push -u origin main" -ForegroundColor White
Write-Host "`nВАЖНО: Убедитесь, что репозиторий 'таблицапро' уже создан на GitHub!" -ForegroundColor Red

