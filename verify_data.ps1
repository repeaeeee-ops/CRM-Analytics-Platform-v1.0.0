# Data Verification Script
Write-Host "=== CHECKING DATA FROM BACKEND ===" -ForegroundColor Cyan
Write-Host ""

# Get events
$response = Invoke-WebRequest -Uri "http://localhost:3000/amo-events?limit=10" -UseBasicParsing
$data = $response.Content | ConvertFrom-Json

Write-Host "Total events in response: $($data.total)" -ForegroundColor Green
Write-Host "Events returned: $($data.events.Count)" -ForegroundColor Green
Write-Host ""

# Display first 5 events
Write-Host "=== LAST 5 EVENTS ===" -ForegroundColor Yellow
Write-Host ""

for($i = 0; $i -lt 5; $i++) {
    $event = $data.events[$i]
    
    # Convert Unix timestamp to date
    $eventDate = [DateTimeOffset]::FromUnixTimeSeconds($event.eventCreatedAt).DateTime
    
    Write-Host "[$($i+1)] Lead ID: $($event.leadId)" -ForegroundColor White
    Write-Host "    Name: $($event.leadName)" -ForegroundColor Gray
    Write-Host "    Date: $($eventDate.ToString('yyyy-MM-dd HH:mm:ss'))" -ForegroundColor Green
    Write-Host "    Type: $($event.eventType)" -ForegroundColor Gray
    Write-Host "    Status: $($event.leadStatusName)" -ForegroundColor Gray
    Write-Host "    Responsible: $($event.leadResponsibleUserName)" -ForegroundColor Gray
    Write-Host "    Source: $($event.leadLeadSource)" -ForegroundColor Gray
    Write-Host "    AmoCRM URL: $($event.leadUrl)" -ForegroundColor Cyan
    Write-Host ""
}

Write-Host "=== STATISTICS ===" -ForegroundColor Cyan
$stats = Invoke-WebRequest -Uri "http://localhost:3000/amo-events/stats" -UseBasicParsing | ConvertFrom-Json
Write-Host "Total Events: $($stats.totalEvents)" -ForegroundColor Green
Write-Host "Last Sync: $($stats.lastSync)" -ForegroundColor Yellow
Write-Host ""
Write-Host "Events by type:" -ForegroundColor Yellow
foreach($type in $stats.eventsByType) {
    Write-Host "  - $($type.type): $($type.count)" -ForegroundColor Gray
}

Write-Host ""
Write-Host "=== VERIFICATION COMPLETE ===" -ForegroundColor Green
Write-Host ""
Write-Host "Frontend is running at: http://localhost:3001" -ForegroundColor Cyan
Write-Host "Backend API is at: http://localhost:3000" -ForegroundColor Cyan

