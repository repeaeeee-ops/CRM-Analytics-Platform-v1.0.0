# 🚀 Скрипт для запуска полной выгрузки данных из AmoCRM

Write-Host "`n╔════════════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║         🚀 ЗАПУСК ПОЛНОЙ ВЫГРУЗКИ ИЗ AMOCRM 🚀              ║" -ForegroundColor Green
Write-Host "╚════════════════════════════════════════════════════════════════╝" -ForegroundColor Green

Write-Host "`nВыберите вариант выгрузки:`n" -ForegroundColor Yellow
Write-Host "  1️⃣  БЫСТРЫЙ ТЕСТ - 1,000 лидов (~10 минут)" -ForegroundColor White
Write-Host "  2️⃣  СРЕДНИЙ - 10,000 лидов (~2 часа)" -ForegroundColor White
Write-Host "  3️⃣  БОЛЬШОЙ - 50,000 лидов (~8 часов)" -ForegroundColor White
Write-Host "  4️⃣  ПОЛНЫЙ - 100,000 лидов (~15 часов)" -ForegroundColor White
Write-Host "  5️⃣  МАКСИМУМ - 200,000 лидов (~30 часов)`n" -ForegroundColor Yellow

$choice = Read-Host "Введите номер (1-5)"

switch ($choice) {
    "1" {
        Write-Host "`n🚀 Запускаем выгрузку 1,000 лидов...`n" -ForegroundColor Green
        $limit = 1000
        $months = 1
    }
    "2" {
        Write-Host "`n🚀 Запускаем выгрузку 10,000 лидов...`n" -ForegroundColor Green
        $limit = 10000
        $months = 3
    }
    "3" {
        Write-Host "`n🚀 Запускаем выгрузку 50,000 лидов...`n" -ForegroundColor Green
        $limit = 50000
        $months = 6
    }
    "4" {
        Write-Host "`n🚀 Запускаем выгрузку 100,000 лидов...`n" -ForegroundColor Green
        $limit = 100000
        $months = 12
    }
    "5" {
        Write-Host "`n🚀 Запускаем выгрузку 200,000 лидов...`n" -ForegroundColor Green
        $limit = 200000
        $months = 24
    }
    default {
        Write-Host "`n❌ Неверный выбор! Выход.`n" -ForegroundColor Red
        exit
    }
}

Write-Host "⏳ Это займет некоторое время. Можете закрыть окно - процесс продолжится.`n" -ForegroundColor Yellow

try {
    $startTime = Get-Date
    
    Write-Host "📥 Отправляю запрос к AmoCRM API...`n" -ForegroundColor Cyan
    
    $response = Invoke-WebRequest `
        -Uri "http://localhost:3000/amo-events/sync/bulk?months=$months&limit=$limit" `
        -Method POST `
        -UseBasicParsing `
        -TimeoutSec 7200
    
    $result = $response.Content | ConvertFrom-Json
    $endTime = Get-Date
    $duration = ($endTime - $startTime).TotalMinutes
    
    Write-Host "`n╔═══════════════════════════════════════════════════════════════╗" -ForegroundColor Green
    Write-Host "║              ✅ ВЫГРУЗКА ЗАВЕРШЕНА УСПЕШНО! ✅              ║" -ForegroundColor Green
    Write-Host "╚═══════════════════════════════════════════════════════════════╝" -ForegroundColor Green
    
    Write-Host "`n📊 РЕЗУЛЬТАТЫ:`n" -ForegroundColor Yellow
    Write-Host "  ✓ Обработано лидов: $($result.processed)" -ForegroundColor Green
    Write-Host "  ✓ Всего событий в БД: $($result.totalEvents)" -ForegroundColor Green
    Write-Host "  ✓ Успешно: $($result.successful)" -ForegroundColor Green
    
    if ($result.failed -gt 0) {
        Write-Host "  ⚠ Ошибок: $($result.failed)" -ForegroundColor Yellow
    }
    
    Write-Host "  ✓ Время выполнения: $([math]::Round($duration, 1)) минут`n" -ForegroundColor Green
    
    Write-Host "🌐 ОТКРОЙТЕ ПЛАТФОРМУ:`n" -ForegroundColor Cyan
    Write-Host "  http://localhost:3001/all-fields`n" -ForegroundColor White
    
} catch {
    Write-Host "`n❌ ОШИБКА ПРИ ВЫГРУЗКЕ:`n" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host "`n💡 ВОЗМОЖНЫЕ ПРИЧИНЫ:`n" -ForegroundColor Yellow
    Write-Host "  1. Backend не запущен (запустите: cd backend; npm start)" -ForegroundColor White
    Write-Host "  2. Timeout (попробуйте меньший объем)" -ForegroundColor White
    Write-Host "  3. Проблема с AmoCRM API (проверьте токены)`n" -ForegroundColor White
}

Write-Host "Нажмите любую клавишу для выхода..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

