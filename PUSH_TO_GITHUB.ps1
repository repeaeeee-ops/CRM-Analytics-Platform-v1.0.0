# Скрипт для сохранения проекта в GitHub репозиторий pochti-prime
# Выполните после создания репозитория на GitHub

Write-Host "🚀 Сохранение проекта в GitHub репозиторий pochti-prime" -ForegroundColor Cyan
Write-Host ""

# Проверка, что мы в правильной директории
if (-not (Test-Path "backend") -or -not (Test-Path "frontend")) {
    Write-Host "❌ Ошибка: Запустите скрипт из корня проекта!" -ForegroundColor Red
    exit 1
}

# Запрос GitHub username
$username = Read-Host "Введите ваш GitHub username"

if ([string]::IsNullOrWhiteSpace($username)) {
    Write-Host "❌ Username не может быть пустым!" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "📋 Инструкция:" -ForegroundColor Yellow
Write-Host "1. Создайте новый приватный репозиторий на GitHub:" -ForegroundColor White
Write-Host "   https://github.com/new" -ForegroundColor Blue
Write-Host "   Название: pochti-prime" -ForegroundColor White
Write-Host "   Тип: Private (приватный)" -ForegroundColor White
Write-Host "   НЕ добавляйте README, .gitignore или лицензию" -ForegroundColor White
Write-Host ""
Write-Host "2. После создания репозитория нажмите Enter для продолжения..." -ForegroundColor Yellow
Read-Host

Write-Host ""
Write-Host "🔧 Настройка remote..." -ForegroundColor Cyan

# Проверка существующего remote
$existingRemote = git remote get-url origin 2>$null
if ($existingRemote) {
    Write-Host "   Текущий origin: $existingRemote" -ForegroundColor Gray
    $action = Read-Host "   Добавить новый remote 'pochti-prime' или заменить 'origin'? (n/r)"
    
    if ($action -eq "r" -or $action -eq "R") {
        git remote set-url origin "https://github.com/$username/pochti-prime.git"
        Write-Host "   ✅ Origin обновлен" -ForegroundColor Green
        $remoteName = "origin"
    } else {
        git remote add pochti-prime "https://github.com/$username/pochti-prime.git"
        Write-Host "   ✅ Remote 'pochti-prime' добавлен" -ForegroundColor Green
        $remoteName = "pochti-prime"
    }
} else {
    git remote add origin "https://github.com/$username/pochti-prime.git"
    Write-Host "   ✅ Remote 'origin' добавлен" -ForegroundColor Green
    $remoteName = "origin"
}

Write-Host ""
Write-Host "📤 Отправка в GitHub..." -ForegroundColor Cyan

try {
    git push -u $remoteName main
    Write-Host ""
    Write-Host "✅ Проект успешно сохранен в GitHub!" -ForegroundColor Green
    Write-Host ""
    Write-Host "🔗 Репозиторий:" -ForegroundColor Cyan
    Write-Host "   https://github.com/$username/pochti-prime" -ForegroundColor Blue
    Write-Host ""
} catch {
    Write-Host ""
    Write-Host "❌ Ошибка при отправке:" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Yellow
    Write-Host ""
    Write-Host "💡 Возможные причины:" -ForegroundColor Yellow
    Write-Host "   1. Репозиторий еще не создан на GitHub" -ForegroundColor White
    Write-Host "   2. Проблемы с аутентификацией (нужен токен или SSH)" -ForegroundColor White
    Write-Host "   3. Неправильный username" -ForegroundColor White
    Write-Host ""
    Write-Host "Попробуйте выполнить команду вручную:" -ForegroundColor Yellow
    Write-Host "   git push -u $remoteName main" -ForegroundColor Blue
}
