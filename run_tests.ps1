# Quick Test Script for Baby Activity Tracker
# Tests the integrated system after starting services

Write-Host "================================" -ForegroundColor Blue
Write-Host " Baby Activity Tracker - Quick Test" -ForegroundColor Blue
Write-Host "================================" -ForegroundColor Blue
Write-Host ""

# Check if services are running
Write-Host "Checking services..." -ForegroundColor Yellow

# Test Backend
Write-Host "Testing Backend (port 8000)..." -NoNewline
try {
    $backend = Invoke-RestMethod -Uri "http://localhost:8000/" -Method Get -ErrorAction Stop
    Write-Host " OK" -ForegroundColor Green
    Write-Host "  Response: $($backend.message)" -ForegroundColor Gray
} catch {
    Write-Host " FAILED" -ForegroundColor Red
    Write-Host "  Backend not running. Start with:" -ForegroundColor Yellow
    Write-Host "  cd backend && .\.venv\Scripts\uvicorn main:app --reload --port 8000" -ForegroundColor Gray
    exit 1
}

# Test Agent Service
Write-Host "Testing Agent Service (port 8002)..." -NoNewline
try {
    $agent = Invoke-RestMethod -Uri "http://localhost:8002/" -Method Get -ErrorAction Stop
    Write-Host " OK" -ForegroundColor Green
    Write-Host "  Response: $($agent.message)" -ForegroundColor Gray
} catch {
    Write-Host " FAILED" -ForegroundColor Red
    Write-Host "  Agent Service not running. Start with:" -ForegroundColor Yellow
    Write-Host "  cd agent-service && .\.venv\Scripts\uvicorn main:app --reload --port 8002" -ForegroundColor Gray
    exit 1
}

Write-Host ""
Write-Host "================================" -ForegroundColor Blue
Write-Host " Running Integration Tests" -ForegroundColor Blue
Write-Host "================================" -ForegroundColor Blue
Write-Host ""

# Test 1: Create a baby
Write-Host "Test 1: Creating a test baby..." -ForegroundColor Yellow
$babyData = @{
    name = "Tommy"
    dob = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ss")
} | ConvertTo-Json

try {
    $baby = Invoke-RestMethod -Uri "http://localhost:8000/babies/" -Method Post -Body $babyData -ContentType "application/json"
    Write-Host "  Created: $($baby.name) (ID: $($baby.id))" -ForegroundColor Green
    $babyId = $baby.id
} catch {
    Write-Host "  Failed to create baby" -ForegroundColor Red
    exit 1
}

# Test 2: Get all babies
Write-Host "Test 2: Getting all babies..." -ForegroundColor Yellow
try {
    $babies = Invoke-RestMethod -Uri "http://localhost:8000/babies/" -Method Get
    Write-Host "  Found $($babies.Count) babies" -ForegroundColor Green
} catch {
    Write-Host "  Failed to get babies" -ForegroundColor Red
}

# Test 3: Filter babies by name
Write-Host "Test 3: Filtering babies by name (name=tom)..." -ForegroundColor Yellow
try {
    $filtered = Invoke-RestMethod -Uri "http://localhost:8000/babies/?name=tom" -Method Get
    Write-Host "  Filtered results: $($filtered.Count) babies" -ForegroundColor Green
} catch {
    Write-Host "  Failed to filter babies" -ForegroundColor Red
}

# Test 4: Create activity
Write-Host "Test 4: Creating activity for baby..." -ForegroundColor Yellow
$activityData = @{
    type = "sleep"
    details = "Afternoon nap"
} | ConvertTo-Json

try {
    $activity = Invoke-RestMethod -Uri "http://localhost:8000/babies/$babyId/activities/" -Method Post -Body $activityData -ContentType "application/json"
    Write-Host "  Created activity: $($activity.type)" -ForegroundColor Green
} catch {
    Write-Host "  Failed to create activity" -ForegroundColor Red
}

# Test 5: Filter activities by baby
Write-Host "Test 5: Getting activities for baby $babyId..." -ForegroundColor Yellow
try {
    $activities = Invoke-RestMethod -Uri "http://localhost:8000/activities/?baby_id=$babyId" -Method Get
    Write-Host "  Found $($activities.Count) activities" -ForegroundColor Green
} catch {
    Write-Host "  Failed to get activities" -ForegroundColor Red
}

# Test 6: Chat with Agent (get babies)
Write-Host ""
Write-Host "Test 6: Testing Agent Service chat (get babies)..." -ForegroundColor Yellow
$chatRequest = @{
    messages = @(
        @{
            role = "user"
            content = "What babies are being tracked?"
        }
    )
} | ConvertTo-Json -Depth 10

try {
    $chatResponse = Invoke-RestMethod -Uri "http://localhost:8002/chat" -Method Post -Body $chatRequest -ContentType "application/json"
    Write-Host "  Agent response:" -ForegroundColor Green
    Write-Host "    $($chatResponse.content)" -ForegroundColor Gray
} catch {
    Write-Host "  Chat failed: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "  Check agent-service logs for details" -ForegroundColor Yellow
}

# Test 7: Chat with Agent (add activity)
Write-Host ""
Write-Host "Test 7: Testing Agent Service chat (add activity)..." -ForegroundColor Yellow
$chatRequest2 = @{
    messages = @(
        @{
            role = "user"
            content = "Log a feeding for Tommy"
        }
    )
} | ConvertTo-Json -Depth 10

try {
    $chatResponse2 = Invoke-RestMethod -Uri "http://localhost:8002/chat" -Method Post -Body $chatRequest2 -ContentType "application/json"
    Write-Host "  Agent response:" -ForegroundColor Green
    Write-Host "    $($chatResponse2.content)" -ForegroundColor Gray
} catch {
    Write-Host "  Chat failed: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""
Write-Host "================================" -ForegroundColor Blue
Write-Host " Tests Complete!" -ForegroundColor Green
Write-Host "================================" -ForegroundColor Blue
Write-Host ""
Write-Host "You can now use the frontend at http://localhost:3000" -ForegroundColor Cyan
Write-Host ""
