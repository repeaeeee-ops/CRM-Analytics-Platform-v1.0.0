# 🔍 Скрипт проверки корректности данных
# Проверяет соответствие дат в БД и AmoCRM

Write-Host "🔍 ПРОВЕРКА КОРРЕКТНОСТИ ДАННЫХ" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

# Шаг 1: Проверка backend
Write-Host "📡 Шаг 1: Проверка backend..." -ForegroundColor Yellow
try {
    $healthCheck = Invoke-WebRequest -Uri "http://localhost:3000/health" -UseBasicParsing -ErrorAction Stop
    Write-Host "✅ Backend работает!" -ForegroundColor Green
} catch {
    Write-Host "❌ Backend НЕ РАБОТАЕТ!" -ForegroundColor Red
    Write-Host "Запустите: cd backend && npm run start:dev" -ForegroundColor Yellow
    exit 1
}

Write-Host ""

# Шаг 2: Получение статистики
Write-Host "📊 Шаг 2: Получение статистики событий..." -ForegroundColor Yellow
try {
    $stats = Invoke-WebRequest -Uri "http://localhost:3000/amo-events/stats" -UseBasicParsing | ConvertFrom-Json
    Write-Host "✅ Всего событий в БД: $($stats.totalEvents)" -ForegroundColor Green
    Write-Host "✅ Последняя синхронизация: $($stats.lastSync)" -ForegroundColor Green
} catch {
    Write-Host "❌ Ошибка получения статистики" -ForegroundColor Red
}

Write-Host ""

# Шаг 3: Получение 5 случайных событий для проверки
Write-Host "🔎 Шаг 3: Проверка случайных событий..." -ForegroundColor Yellow
try {
    $events = Invoke-WebRequest -Uri "http://localhost:3000/amo-events?limit=5" -UseBasicParsing | ConvertFrom-Json
    
    if ($events.events.Count -eq 0) {
        Write-Host "⚠️  Нет событий в БД. Запустите синхронизацию!" -ForegroundColor Yellow
        Write-Host "Команда: Invoke-WebRequest -Uri 'http://localhost:3000/amo-events/sync/quick' -Method POST" -ForegroundColor Cyan
        exit 0
    }
    
    Write-Host "✅ Получено событий для проверки: $($events.events.Count)" -ForegroundColor Green
    Write-Host ""
    
    # Проверка каждого события
    foreach ($event in $events.events) {
        Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
        Write-Host "🎯 Событие: $($event.eventId)" -ForegroundColor Cyan
        Write-Host ""
        
        # Проверка Lead ID
        if ($event.leadId) {
            Write-Host "  ✅ Lead ID: $($event.leadId)" -ForegroundColor Green
            Write-Host "  🔗 URL: $($event.leadUrl)" -ForegroundColor Blue
        } else {
            Write-Host "  ⚠️  Lead ID отсутствует" -ForegroundColor Yellow
        }
        
        # Проверка дат
        Write-Host ""
        Write-Host "  📅 ДАТЫ:" -ForegroundColor Yellow
        
        # date_created
        if ($event.dateCreated) {
            $dateCreated = [DateTime]::Parse($event.dateCreated)
            Write-Host "  ✅ date_created: $($dateCreated.ToString('dd.MM.yyyy HH:mm'))" -ForegroundColor Green
        } else {
            Write-Host "  ❌ date_created: ОТСУТСТВУЕТ" -ForegroundColor Red
        }
        
        # event_created_at (timestamp)
        if ($event.eventCreatedAt) {
            $eventDate = [DateTimeOffset]::FromUnixTimeSeconds($event.eventCreatedAt).DateTime.ToLocalTime()
            Write-Host "  ✅ event_created_at: $($eventDate.ToString('dd.MM.yyyy HH:mm')) (timestamp: $($event.eventCreatedAt))" -ForegroundColor Green
        } else {
            Write-Host "  ⚠️  event_created_at: ОТСУТСТВУЕТ" -ForegroundColor Yellow
        }
        
        # lead_created_at (timestamp)
        if ($event.leadCreatedAt) {
            $leadCreated = [DateTimeOffset]::FromUnixTimeSeconds($event.leadCreatedAt).DateTime.ToLocalTime()
            Write-Host "  ✅ lead_created_at: $($leadCreated.ToString('dd.MM.yyyy HH:mm')) (timestamp: $($event.leadCreatedAt))" -ForegroundColor Green
        } else {
            Write-Host "  ⚠️  lead_created_at: ОТСУТСТВУЕТ" -ForegroundColor Yellow
        }
        
        # lead_updated_at (timestamp)
        if ($event.leadUpdatedAt) {
            $leadUpdated = [DateTimeOffset]::FromUnixTimeSeconds($event.leadUpdatedAt).DateTime.ToLocalTime()
            Write-Host "  ✅ lead_updated_at: $($leadUpdated.ToString('dd.MM.yyyy HH:mm')) (timestamp: $($event.leadUpdatedAt))" -ForegroundColor Green
        } else {
            Write-Host "  ⚠️  lead_updated_at: ОТСУТСТВУЕТ" -ForegroundColor Yellow
        }
        
        # Проверка ключевых полей
        Write-Host ""
        Write-Host "  🔑 КЛЮЧЕВЫЕ ПОЛЯ:" -ForegroundColor Yellow
        Write-Host "  • Тип события: $($event.eventType)" -ForegroundColor Gray
        Write-Host "  • Ответственный: $($event.leadResponsibleUserName)" -ForegroundColor Gray
        Write-Host "  • Воронка: $($event.leadPipelineName)" -ForegroundColor Gray
        Write-Host "  • Статус: $($event.leadStatusName)" -ForegroundColor Gray
        
        # Проверка кастомных полей
        $customFieldsCount = 0
        if ($event.leadLeadSource) { $customFieldsCount++ }
        if ($event.leadRequestLocation) { $customFieldsCount++ }
        if ($event.leadCustomerCategory) { $customFieldsCount++ }
        if ($event.leadMarketRequest) { $customFieldsCount++ }
        if ($event.leadPropertyType) { $customFieldsCount++ }
        
        Write-Host ""
        Write-Host "  📋 КАСТОМНЫЕ ПОЛЯ:" -ForegroundColor Yellow
        Write-Host "  • Заполнено: $customFieldsCount из 5 основных" -ForegroundColor Gray
        if ($event.leadLeadSource) { Write-Host "    ✓ Lead Source: $($event.leadLeadSource)" -ForegroundColor Green }
        if ($event.leadRequestLocation) { Write-Host "    ✓ Request Location: $($event.leadRequestLocation)" -ForegroundColor Green }
        if ($event.leadCustomerCategory) { Write-Host "    ✓ Customer Category: $($event.leadCustomerCategory)" -ForegroundColor Green }
        if ($event.leadMarketRequest) { Write-Host "    ✓ Market Request: $($event.leadMarketRequest)" -ForegroundColor Green }
        if ($event.leadPropertyType) { Write-Host "    ✓ Property Type: $($event.leadPropertyType)" -ForegroundColor Green }
        
        Write-Host ""
    }
    
} catch {
    Write-Host "❌ Ошибка получения событий: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host ""

# Шаг 4: Сравнение с AmoCRM (если есть lead ID)
Write-Host "🔗 Шаг 4: Проверка соответствия с AmoCRM..." -ForegroundColor Yellow
Write-Host ""

if ($events.events.Count -gt 0 -and $events.events[0].leadId) {
    $leadId = $events.events[0].leadId
    Write-Host "Проверка Lead ID: $leadId" -ForegroundColor Cyan
    Write-Host "Откройте в браузере для ручной проверки:" -ForegroundColor Yellow
    Write-Host "https://ibgpropertyhkt.amocrm.ru/leads/detail/$leadId" -ForegroundColor Blue
    Write-Host ""
    Write-Host "Сравните даты:" -ForegroundColor Yellow
    Write-Host "1. Дата создания сделки в AmoCRM" -ForegroundColor Gray
    Write-Host "2. Дата изменения сделки в AmoCRM" -ForegroundColor Gray
    Write-Host "3. События в сделке" -ForegroundColor Gray
    Write-Host ""
    Write-Host "С датами в нашей БД (см. выше)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host ""

# Шаг 5: Итоговая оценка
Write-Host "📊 ИТОГОВАЯ ОЦЕНКА:" -ForegroundColor Cyan
Write-Host ""

$totalEvents = $stats.totalEvents
if ($totalEvents -eq 0) {
    Write-Host "❌ КРИТИЧНО: Нет данных в БД" -ForegroundColor Red
    Write-Host "   Действие: Запустите синхронизацию" -ForegroundColor Yellow
} elseif ($totalEvents -lt 100) {
    Write-Host "⚠️  МАЛО ДАННЫХ: Всего $totalEvents событий" -ForegroundColor Yellow
    Write-Host "   Рекомендация: Запустите полную синхронизацию" -ForegroundColor Yellow
} else {
    Write-Host "✅ ХОРОШО: $totalEvents событий в БД" -ForegroundColor Green
}

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host ""

# Шаг 6: Рекомендации
Write-Host "💡 РЕКОМЕНДАЦИИ:" -ForegroundColor Yellow
Write-Host ""
Write-Host "1. Проверка frontend:" -ForegroundColor Cyan
Write-Host "   Откройте: http://localhost:3001/all-data" -ForegroundColor Blue
Write-Host "   Проверьте консоль браузера (F12) на ошибки" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Проверка дат:" -ForegroundColor Cyan
Write-Host "   • Даты должны быть в локальном времени" -ForegroundColor Gray
Write-Host "   • Формат: ДД.ММ.ГГГГ ЧЧ:ММ" -ForegroundColor Gray
Write-Host "   • Timestamps должны конвертироваться правильно" -ForegroundColor Gray
Write-Host ""
Write-Host "3. Сравнение с AmoCRM:" -ForegroundColor Cyan
Write-Host "   • Откройте любую сделку из списка выше" -ForegroundColor Gray
Write-Host "   • Сравните даты создания/изменения" -ForegroundColor Gray
Write-Host "   • Проверьте кастомные поля" -ForegroundColor Gray
Write-Host ""
Write-Host "4. Если даты НЕ совпадают:" -ForegroundColor Cyan
Write-Host "   • Проверьте часовой пояс сервера" -ForegroundColor Gray
Write-Host "   • Пересинхронизируйте данные" -ForegroundColor Gray
Write-Host "   • Проверьте маппинг полей в backend" -ForegroundColor Gray
Write-Host ""

Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host ""
Write-Host "✅ Проверка завершена!" -ForegroundColor Green
Write-Host ""

