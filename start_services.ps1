function Kill-Port {
    param([int]$port)
    $connections = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($connections) {
        Write-Host "Killing process on port $port..."
        foreach ($conn in $connections) {
            try {
                Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
            } catch {
                # Ignore errors if process is already gone or access denied
            }
        }
    }
}

Write-Host "Cleaning up existing processes..."
Kill-Port 8000 # Backend
Kill-Port 8002 # Agent Service
Kill-Port 3000 # Frontend

Write-Host "Starting Baby Activity Tracker Services..."

# Start Backend (FastAPI)
Write-Host "Starting Backend on port 8000..."
Start-Process -FilePath "uvicorn" -ArgumentList "backend.main:app", "--reload", "--port", "8000" -WorkingDirectory "backend" -WindowStyle Minimized

# Start Agent Service (FastAPI)
Write-Host "Starting Agent Service on port 8002..."
Start-Process -FilePath "agent-service\.venv\Scripts\uvicorn" -ArgumentList "agent-service.main:app", "--reload", "--port", "8002" -WorkingDirectory "agent-service" -WindowStyle Minimized

# Start Frontend (Next.js)
Write-Host "Starting Frontend on port 3000..."
Start-Process -FilePath "npm" -ArgumentList "run", "dev", "--prefix", "frontend" -WorkingDirectory "frontend" -WindowStyle Minimized

Write-Host "Services are running."
Write-Host "Frontend: http://localhost:3000"
Write-Host "Backend: http://localhost:8000"
Write-Host "Agent Service: http://localhost:8002"
