# Check Timezone Correctness
# Compares dates from backend with AmoCRM timezone

Write-Host "=== CHECKING TIMEZONE CORRECTNESS ===" -ForegroundColor Cyan
Write-Host ""

try {
    # Get events from backend
    $response = Invoke-WebRequest -Uri "http://localhost:3000/amo-events?limit=5" -UseBasicParsing
    $data = $response.Content | ConvertFrom-Json
    
    Write-Host "Total events: $($data.total)" -ForegroundColor Green
    Write-Host ""
    Write-Host "=== TIMEZONE COMPARISON ===" -ForegroundColor Yellow
    Write-Host ""
    
    for($i = 0; $i -lt [Math]::Min(5, $data.events.Count); $i++) {
        $event = $data.events[$i]
        
        # Convert Unix timestamp to Moscow Time (UTC+3)
        $moscowTime = [System.TimeZoneInfo]::ConvertTimeFromUtc(
            [DateTimeOffset]::FromUnixTimeSeconds($event.eventCreatedAt).DateTime,
            [System.TimeZoneInfo]::FindSystemTimeZoneById("Russian Standard Time")
        )
        
        # Convert to local time for comparison
        $localTime = [DateTimeOffset]::FromUnixTimeSeconds($event.eventCreatedAt).LocalDateTime
        
        Write-Host "[$($i+1)] Lead ID: $($event.leadId) - $($event.leadName)" -ForegroundColor White
        Write-Host "    Moscow Time (AmoCRM): $($moscowTime.ToString('dd.MM.yyyy HH:mm:ss'))" -ForegroundColor Green
        Write-Host "    Local Time (Browser): $($localTime.ToString('dd.MM.yyyy HH:mm:ss'))" -ForegroundColor Yellow
        Write-Host "    Timestamp: $($event.eventCreatedAt)" -ForegroundColor Gray
        Write-Host "    AmoCRM URL: $($event.leadUrl)" -ForegroundColor Cyan
        Write-Host ""
    }
    
    Write-Host "=== VERIFICATION ===" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Frontend now uses: timeZone: 'Europe/Moscow'" -ForegroundColor Green
    Write-Host "All dates should match AmoCRM exactly!" -ForegroundColor Green
    Write-Host ""
    Write-Host "To verify:" -ForegroundColor Yellow
    Write-Host "1. Open AmoCRM and find one of the leads above" -ForegroundColor Gray
    Write-Host "2. Compare the date/time with 'Moscow Time' shown above" -ForegroundColor Gray
    Write-Host "3. Open http://localhost:3001/all-data" -ForegroundColor Gray
    Write-Host "4. Find the same lead and check the date matches" -ForegroundColor Gray
    Write-Host ""
    
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
    Write-Host ""
    Write-Host "Make sure backend is running: npm run start:dev" -ForegroundColor Yellow
}

Write-Host "=== DONE ===" -ForegroundColor Green

