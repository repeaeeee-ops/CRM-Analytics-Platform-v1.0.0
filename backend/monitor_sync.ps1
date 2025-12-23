# Мониторинг синхронизации в реальном времени
Write-Host "=== МОНИТОРИНГ СИНХРОНИЗАЦИИ ===" -ForegroundColor Green
Write-Host "Проверка прогресса каждые 30 секунд..."
Write-Host ""

$initialEvents = 0
$initialLeads = 0

# Получить начальные значения
try {
    $dbPath = "C:\Users\Desctop\Desktop\crm-analytics-platform\backend\crm_analytics.db"
    $conn = New-Object System.Data.SQLite.SQLiteConnection("Data Source=$dbPath")
    $conn.Open()
    $cmd = $conn.CreateCommand()
    $cmd.CommandText = "SELECT COUNT(*) FROM amo_events"
    $initialEvents = [int]$cmd.ExecuteScalar()
    $cmd.CommandText = "SELECT COUNT(DISTINCT lead_id) FROM amo_events WHERE lead_id IS NOT NULL"
    $initialLeads = [int]$cmd.ExecuteScalar()
    $conn.Close()
    Write-Host "Начальное состояние: Events=$initialEvents, Leads=$initialLeads" -ForegroundColor Yellow
} catch {
    Write-Host "Не удалось получить начальные значения, продолжаем..." -ForegroundColor Yellow
}

$checkCount = 0
while ($true) {
    $checkCount++
    Start-Sleep -Seconds 30
    
    try {
        $conn = New-Object System.Data.SQLite.SQLiteConnection("Data Source=$dbPath")
        $conn.Open()
        $cmd = $conn.CreateCommand()
        $cmd.CommandText = "SELECT COUNT(*) FROM amo_events"
        $currentEvents = [int]$cmd.ExecuteScalar()
        $cmd.CommandText = "SELECT COUNT(DISTINCT lead_id) FROM amo_events WHERE lead_id IS NOT NULL"
        $currentLeads = [int]$cmd.ExecuteScalar()
        $conn.Close()
        
        $eventsGrowth = $currentEvents - $initialEvents
        $leadsGrowth = $currentLeads - $initialLeads
        
        $timestamp = Get-Date -Format "HH:mm:ss"
        Write-Host "[$timestamp] Проверка #$checkCount" -ForegroundColor Cyan
        Write-Host "  Events: $currentEvents (+$eventsGrowth)" -ForegroundColor White
        Write-Host "  Leads: $currentLeads (+$leadsGrowth)" -ForegroundColor White
        
        if ($eventsGrowth -gt 0) {
            Write-Host "  ✅ Данные загружаются!" -ForegroundColor Green
        } else {
            Write-Host "  ⚠️  Роста данных нет" -ForegroundColor Yellow
        }
        Write-Host ""
        
    } catch {
        Write-Host "Ошибка при проверке: $_" -ForegroundColor Red
    }
}







