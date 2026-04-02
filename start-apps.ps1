# PowerShell script to start StaySense AI backend and frontend

Write-Host "==================================" -ForegroundColor Cyan
Write-Host "StaySense AI - Startup Script" -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan

# Colors
$green = 'Green'
$yellow = 'Yellow'
$red = 'Red'

# Paths
$backendPath = "C:\Users\dell\stay-sense-ai\backend"
$frontendPath = "C:\Users\dell\stay-sense-ai\frontend"
$pythonExe = "C:\Users\dell\stay-sense-ai\.venv\Scripts\python.exe"

# Check if directory exists
if (-not (Test-Path $backendPath)) {
    Write-Host "ERROR: Backend directory not found!" -ForegroundColor $red
    exit 1
}

if (-not (Test-Path $frontendPath)) {
    Write-Host "ERROR: Frontend directory not found!" -ForegroundColor $red
    exit 1
}

# Start Backend in background
Write-Host "`nStarting Backend... (port 8000)" -ForegroundColor $yellow
try {
    $backendProcess = Start-Process -FilePath $pythonExe `
        -ArgumentList "-m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload" `
        -WorkingDirectory $backendPath `
        -NoNewWindow `
        -PassThru
    
    Write-Host "✓ Backend started (PID: $($backendProcess.Id))" -ForegroundColor $green
    Start-Sleep -Seconds 3
}
catch {
    Write-Host "✗ Failed to start backend: $_" -ForegroundColor $red
    exit 1
}

# Start Frontend in background
Write-Host "Starting Frontend... (port 5173)" -ForegroundColor $yellow
try {
    Set-Location $frontendPath
    $frontendProcess = Start-Process -FilePath "npm" `
        -ArgumentList "run dev" `
        -WorkingDirectory $frontendPath `
        -NoNewWindow `
        -PassThru
    
    Write-Host "✓ Frontend started (PID: $($frontendProcess.Id))" -ForegroundColor $green
}
catch {
    Write-Host "✗ Failed to start frontend: $_" -ForegroundColor $red
    Stop-Process -Id $backendProcess.Id -Force
    exit 1
}

# Display status
Write-Host "`n==================================" -ForegroundColor Cyan
Write-Host "✓ Both servers are running!" -ForegroundColor $green
Write-Host "==================================" -ForegroundColor Cyan
Write-Host "`nBackend API: http://127.0.0.1:8000" -ForegroundColor Cyan
Write-Host "Frontend:    http://127.0.0.1:5173" -ForegroundColor Cyan
Write-Host "`nPress Ctrl+C to stop both servers" -ForegroundColor Yellow
Write-Host "Logs: backend/logs/app.log`n" -ForegroundColor Cyan

# Wait for user to stop
try {
    while ($true) {
        Start-Sleep -Seconds 1
        if ($backendProcess.HasExited -or $frontendProcess.HasExited) {
            Write-Host "`nOne of the processes has exited!" -ForegroundColor $yellow
            break
        }
    }
}
finally {
    # Cleanup
    Write-Host "`nCleaning up..." -ForegroundColor $yellow
    
    if ($backendProcess -and -not $backendProcess.HasExited) {
        Stop-Process -Id $backendProcess.Id -Force -ErrorAction SilentlyContinue
        Write-Host "✓ Backend stopped" -ForegroundColor $green
    }
    
    if ($frontendProcess -and -not $frontendProcess.HasExited) {
        Stop-Process -Id $frontendProcess.Id -Force -ErrorAction SilentlyContinue
        Write-Host "✓ Frontend stopped" -ForegroundColor $green
    }
    
    Write-Host "`nShutdown complete!" -ForegroundColor $green
}
