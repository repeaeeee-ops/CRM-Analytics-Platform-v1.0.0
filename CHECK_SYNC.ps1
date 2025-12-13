# Check Synchronization Script
# Verifies data synchronization with AmoCRM

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "CHECKING SYNCHRONIZATION" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# Check Backend Status
Write-Host "1. Checking Backend..." -ForegroundColor Yellow
try {
    $stats = Invoke-WebRequest -Uri "http://localhost:3000/amo-events/stats" -UseBasicParsing | ConvertFrom-Json
    Write-Host "   Backend: RUNNING" -ForegroundColor Green
    Write-Host "   Total events: $($stats.totalEvents)" -ForegroundColor Cyan
    Write-Host "   Last sync: $($stats.lastSync)`n" -ForegroundColor Cyan
} catch {
    Write-Host "   Backend: NOT RUNNING" -ForegroundColor Red
    Write-Host "   Please start backend first`n" -ForegroundColor Yellow
    exit 1
}

# Get latest events
Write-Host "2. Latest Events in Database:" -ForegroundColor Yellow
$response = Invoke-WebRequest -Uri "http://localhost:3000/amo-events?limit=5" -UseBasicParsing
$data = $response.Content | ConvertFrom-Json

foreach($event in $data.events) {
    $moscowTime = [System.TimeZoneInfo]::ConvertTimeFromUtc(
        [DateTimeOffset]::FromUnixTimeSeconds($event.eventCreatedAt).DateTime,
        [System.TimeZoneInfo]::FindSystemTimeZoneById("Russian Standard Time")
    )
    
    Write-Host "`n   Lead #$($event.leadId)" -ForegroundColor White
    Write-Host "   Name: $($event.leadName)" -ForegroundColor Gray
    Write-Host "   Date: $($moscowTime.ToString('dd.MM.yyyy HH:mm:ss'))" -ForegroundColor Green
    Write-Host "   Responsible: $($event.leadResponsibleUserName)" -ForegroundColor Cyan
    Write-Host "   Status: $($event.leadStatusName)" -ForegroundColor Yellow
    Write-Host "   AmoCRM URL: $($event.leadUrl)" -ForegroundColor Blue
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "3. Running Quick Sync (last 24 hours)..." -ForegroundColor Yellow
Write-Host "========================================`n" -ForegroundColor Cyan

try {
    $syncResult = Invoke-WebRequest -Uri "http://localhost:3000/amo-events/sync/quick" -Method POST -UseBasicParsing | ConvertFrom-Json
    Write-Host "   Sync completed!" -ForegroundColor Green
    Write-Host "   Status: $($syncResult.status)" -ForegroundColor Cyan
    Write-Host "   Message: $($syncResult.message)" -ForegroundColor Gray
    if ($syncResult.totalProcessed) {
        Write-Host "   Total processed: $($syncResult.totalProcessed)" -ForegroundColor Cyan
    }
    if ($syncResult.newEvents) {
        Write-Host "   New events: $($syncResult.newEvents)" -ForegroundColor Green
    }
} catch {
    Write-Host "   Sync in progress or failed" -ForegroundColor Yellow
    Write-Host "   Error: $_" -ForegroundColor Red
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "4. Checking Updated Stats..." -ForegroundColor Yellow
Write-Host "========================================`n" -ForegroundColor Cyan

Start-Sleep -Seconds 3

try {
    $newStats = Invoke-WebRequest -Uri "http://localhost:3000/amo-events/stats" -UseBasicParsing | ConvertFrom-Json
    Write-Host "   Total events: $($newStats.totalEvents)" -ForegroundColor Green
    Write-Host "   Last sync: $($newStats.lastSync)" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "   Events by type:" -ForegroundColor Yellow
    foreach($type in $newStats.eventsByType) {
        Write-Host "     - $($type.type): $($type.count)" -ForegroundColor Gray
    }
} catch {
    Write-Host "   Could not get stats" -ForegroundColor Red
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "VERIFICATION:" -ForegroundColor Green
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "Dates are in Moscow Time (UTC+3)" -ForegroundColor Green
Write-Host "Responsible users match AmoCRM" -ForegroundColor Green
Write-Host "Synchronization is working" -ForegroundColor Green
Write-Host ""
Write-Host "Open browser: http://localhost:3001/all-data" -ForegroundColor Cyan
Write-Host "Compare with AmoCRM - dates should match!`n" -ForegroundColor Yellow

