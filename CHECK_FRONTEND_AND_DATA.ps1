# 🎯 Полная проверка Frontend и данных
# Запускает все проверки автоматически

$ErrorActionPreference = "Continue"

Write-Host "🎯 ПОЛНАЯ ПРОВЕРКА ПЛАТФОРМЫ" -ForegroundColor Cyan
Write-Host "=============================" -ForegroundColor Cyan
Write-Host ""

# Функция ожидания
function Wait-ForService {
    param($Url, $Name, $MaxAttempts = 30)
    
    Write-Host "⏳ Ожидание запуска $Name..." -ForegroundColor Yellow
    $attempt = 0
    while ($attempt -lt $MaxAttempts) {
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -ErrorAction Stop
            Write-Host "✅ $Name запущен!" -ForegroundColor Green
            return $true
        } catch {
            $attempt++
            Write-Host "  Попытка $attempt/$MaxAttempts..." -ForegroundColor Gray
            Start-Sleep -Seconds 2
        }
    }
    Write-Host "❌ $Name не запустился за отведенное время" -ForegroundColor Red
    return $false
}

# Шаг 1: Проверка Backend
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host "📡 ШАГ 1: ПРОВЕРКА BACKEND" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host ""

$backendRunning = Wait-ForService -Url "http://localhost:3000/health" -Name "Backend" -MaxAttempts 15

if (-not $backendRunning) {
    Write-Host ""
    Write-Host "⚠️  Backend не работает!" -ForegroundColor Yellow
    Write-Host "Запустите вручную:" -ForegroundColor Yellow
    Write-Host "  cd backend" -ForegroundColor Cyan
    Write-Host "  npm run start:dev" -ForegroundColor Cyan
    Write-Host ""
    exit 1
}

Write-Host ""

# Шаг 2: Получение статистики
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host "📊 ШАГ 2: СТАТИСТИКА ДАННЫХ" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host ""

try {
    $stats = Invoke-WebRequest -Uri "http://localhost:3000/amo-events/stats" -UseBasicParsing | ConvertFrom-Json
    
    Write-Host "Всего событий: " -NoNewline -ForegroundColor Yellow
    Write-Host "$($stats.totalEvents)" -ForegroundColor Green
    
    Write-Host "Последняя синхронизация: " -NoNewline -ForegroundColor Yellow
    if ($stats.lastSync) {
        Write-Host "$($stats.lastSync)" -ForegroundColor Green
    } else {
        Write-Host "НЕТ ДАННЫХ" -ForegroundColor Red
    }
    
    Write-Host ""
    Write-Host "События по типам:" -ForegroundColor Yellow
    foreach ($et in $stats.eventsByType) {
        Write-Host "  • $($et.type): " -NoNewline -ForegroundColor Gray
        Write-Host "$($et.count)" -ForegroundColor Cyan
    }
    
    if ($stats.totalEvents -eq 0) {
        Write-Host ""
        Write-Host "⚠️  БД ПУСТАЯ! Запустите синхронизацию:" -ForegroundColor Yellow
        Write-Host "  Invoke-WebRequest -Uri 'http://localhost:3000/amo-events/sync/quick' -Method POST" -ForegroundColor Cyan
        Write-Host ""
        Read-Host "Нажмите Enter для продолжения"
    }
    
} catch {
    Write-Host "❌ Ошибка получения статистики: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""

# Шаг 3: Проверка качества данных
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host "🔍 ШАГ 3: КАЧЕСТВО ДАННЫХ" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host ""

try {
    $events = Invoke-WebRequest -Uri "http://localhost:3000/amo-events?limit=10" -UseBasicParsing | ConvertFrom-Json
    
    if ($events.events.Count -eq 0) {
        Write-Host "⚠️  Нет событий для проверки" -ForegroundColor Yellow
    } else {
        Write-Host "Проверка $($events.events.Count) событий..." -ForegroundColor Yellow
        Write-Host ""
        
        $validDates = 0
        $validLeadIds = 0
        $validCustomFields = 0
        
        foreach ($event in $events.events) {
            # Проверка дат
            if ($event.leadCreatedAt -and $event.leadCreatedAt -gt 0) {
                $validDates++
            }
            
            # Проверка Lead ID
            if ($event.leadId -and $event.leadId -gt 0) {
                $validLeadIds++
            }
            
            # Проверка кастомных полей
            if ($event.leadLeadSource -or $event.leadRequestLocation -or $event.leadMarketRequest) {
                $validCustomFields++
            }
        }
        
        $totalEvents = $events.events.Count
        
        Write-Host "✅ Валидные даты: " -NoNewline -ForegroundColor Green
        Write-Host "$validDates/$totalEvents ($([math]::Round($validDates/$totalEvents*100, 1))%)" -ForegroundColor Cyan
        
        Write-Host "✅ Валидные Lead ID: " -NoNewline -ForegroundColor Green
        Write-Host "$validLeadIds/$totalEvents ($([math]::Round($validLeadIds/$totalEvents*100, 1))%)" -ForegroundColor Cyan
        
        Write-Host "✅ Заполнены кастомные поля: " -NoNewline -ForegroundColor Green
        Write-Host "$validCustomFields/$totalEvents ($([math]::Round($validCustomFields/$totalEvents*100, 1))%)" -ForegroundColor Cyan
        
        Write-Host ""
        
        # Оценка качества
        $qualityScore = ($validDates + $validLeadIds + $validCustomFields) / (3 * $totalEvents) * 100
        
        Write-Host "ОЦЕНКА КАЧЕСТВА: " -NoNewline -ForegroundColor Yellow
        if ($qualityScore -ge 90) {
            Write-Host "$([math]::Round($qualityScore, 1))% - ОТЛИЧНО" -ForegroundColor Green
        } elseif ($qualityScore -ge 70) {
            Write-Host "$([math]::Round($qualityScore, 1))% - ХОРОШО" -ForegroundColor Cyan
        } elseif ($qualityScore -ge 50) {
            Write-Host "$([math]::Round($qualityScore, 1))% - УДОВЛЕТВОРИТЕЛЬНО" -ForegroundColor Yellow
        } else {
            Write-Host "$([math]::Round($qualityScore, 1))% - ТРЕБУЕТ ВНИМАНИЯ" -ForegroundColor Red
        }
    }
} catch {
    Write-Host "❌ Ошибка проверки качества: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""

# Шаг 4: Проверка дат (детально)
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host "📅 ШАГ 4: ДЕТАЛЬНАЯ ПРОВЕРКА ДАТ" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host ""

if ($events.events.Count -gt 0) {
    $firstEvent = $events.events[0]
    
    Write-Host "Пример события: $($firstEvent.eventId)" -ForegroundColor Yellow
    Write-Host ""
    
    # dateCreated (ISO формат)
    if ($firstEvent.dateCreated) {
        $dateCreated = [DateTime]::Parse($firstEvent.dateCreated)
        Write-Host "date_created (БД):" -ForegroundColor Gray
        Write-Host "  • ISO: $($firstEvent.dateCreated)" -ForegroundColor Cyan
        Write-Host "  • Локально: $($dateCreated.ToString('dd.MM.yyyy HH:mm:ss'))" -ForegroundColor Green
        Write-Host ""
    }
    
    # eventCreatedAt (Unix timestamp)
    if ($firstEvent.eventCreatedAt) {
        $eventDate = [DateTimeOffset]::FromUnixTimeSeconds($firstEvent.eventCreatedAt).DateTime.ToLocalTime()
        Write-Host "event_created_at (AmoCRM):" -ForegroundColor Gray
        Write-Host "  • Timestamp: $($firstEvent.eventCreatedAt)" -ForegroundColor Cyan
        Write-Host "  • Локально: $($eventDate.ToString('dd.MM.yyyy HH:mm:ss'))" -ForegroundColor Green
        Write-Host ""
    }
    
    # leadCreatedAt (Unix timestamp)
    if ($firstEvent.leadCreatedAt) {
        $leadCreated = [DateTimeOffset]::FromUnixTimeSeconds($firstEvent.leadCreatedAt).DateTime.ToLocalTime()
        Write-Host "lead_created_at (сделка создана):" -ForegroundColor Gray
        Write-Host "  • Timestamp: $($firstEvent.leadCreatedAt)" -ForegroundColor Cyan
        Write-Host "  • Локально: $($leadCreated.ToString('dd.MM.yyyy HH:mm:ss'))" -ForegroundColor Green
        Write-Host ""
    }
    
    # leadUpdatedAt (Unix timestamp)
    if ($firstEvent.leadUpdatedAt) {
        $leadUpdated = [DateTimeOffset]::FromUnixTimeSeconds($firstEvent.leadUpdatedAt).DateTime.ToLocalTime()
        Write-Host "lead_updated_at (сделка изменена):" -ForegroundColor Gray
        Write-Host "  • Timestamp: $($firstEvent.leadUpdatedAt)" -ForegroundColor Cyan
        Write-Host "  • Локально: $($leadUpdated.ToString('dd.MM.yyyy HH:mm:ss'))" -ForegroundColor Green
        Write-Host ""
    }
    
    # Ссылка на AmoCRM для проверки
    if ($firstEvent.leadId) {
        Write-Host "🔗 Проверьте в AmoCRM:" -ForegroundColor Yellow
        Write-Host "https://ibgpropertyhkt.amocrm.ru/leads/detail/$($firstEvent.leadId)" -ForegroundColor Blue
        Write-Host ""
    }
}

# Шаг 5: Проверка Frontend
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host "🎨 ШАГ 5: ПРОВЕРКА FRONTEND" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host ""

# Проверка запущен ли Frontend
try {
    $frontendResponse = Invoke-WebRequest -Uri "http://localhost:3001" -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop
    Write-Host "✅ Frontend работает на http://localhost:3001" -ForegroundColor Green
    Write-Host ""
    Write-Host "Откройте в браузере:" -ForegroundColor Yellow
    Write-Host "  • Главная: http://localhost:3001/all-data" -ForegroundColor Cyan
    Write-Host "  • События: http://localhost:3001/all-events" -ForegroundColor Cyan
    Write-Host "  • Аналитика: http://localhost:3001/events-analytics" -ForegroundColor Cyan
} catch {
    Write-Host "⚠️  Frontend НЕ работает" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Запустите вручную:" -ForegroundColor Yellow
    Write-Host "  cd frontend" -ForegroundColor Cyan
    Write-Host "  npm run dev" -ForegroundColor Cyan
}

Write-Host ""

# Итоговый отчет
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host "📋 ИТОГОВЫЙ ОТЧЕТ" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host ""

$checks = @()
$checks += @{Name="Backend"; Status=$backendRunning}
$checks += @{Name="База данных"; Status=($stats.totalEvents -gt 0)}
$checks += @{Name="Качество данных"; Status=($qualityScore -ge 70)}

$allPassed = $true
foreach ($check in $checks) {
    if ($check.Status) {
        Write-Host "✅ $($check.Name)" -ForegroundColor Green
    } else {
        Write-Host "❌ $($check.Name)" -ForegroundColor Red
        $allPassed = $false
    }
}

Write-Host ""

if ($allPassed) {
    Write-Host "🎉 ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Следующие шаги:" -ForegroundColor Yellow
    Write-Host "  1. Откройте http://localhost:3001/all-data" -ForegroundColor Cyan
    Write-Host "  2. Проверьте консоль браузера (F12) на ошибки" -ForegroundColor Cyan
    Write-Host "  3. Сравните даты с AmoCRM" -ForegroundColor Cyan
    Write-Host "  4. Если всё ОК - готовы к разработке новых функций!" -ForegroundColor Cyan
} else {
    Write-Host "⚠️  ТРЕБУЕТСЯ ВНИМАНИЕ" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Рекомендации:" -ForegroundColor Yellow
    Write-Host "  1. Исправьте ошибки выше" -ForegroundColor Cyan
    Write-Host "  2. Запустите синхронизацию если нужно" -ForegroundColor Cyan
    Write-Host "  3. Перезапустите скрипт" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host ""

# Открыть браузер автоматически
$openBrowser = Read-Host "Открыть браузер с платформой? (y/n)"
if ($openBrowser -eq "y") {
    Start-Process "http://localhost:3001/all-data"
}

