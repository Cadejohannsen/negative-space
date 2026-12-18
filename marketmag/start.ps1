# MarketMag Launcher Script
# Requires: Python 3.11+, Node.js, npm

Write-Host "Starting MarketMag..." -ForegroundColor Green
Write-Host ""

# Get script directory
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path $scriptDir "backend"
$frontendDir = Join-Path $scriptDir "frontend"

# Start Backend
Write-Host "Starting Backend Server..." -ForegroundColor Cyan
$backendProcess = Start-Process -FilePath "cmd" -ArgumentList "/k cd /d `"$backendDir`" && venv\Scripts\activate.bat && python -m app.main" -WindowStyle Normal -PassThru

# Wait for backend to start
Start-Sleep -Seconds 3

# Start Frontend
Write-Host "Starting Frontend Server..." -ForegroundColor Cyan
$frontendProcess = Start-Process -FilePath "cmd" -ArgumentList "/k cd /d `"$frontendDir`" && npm run dev" -WindowStyle Normal -PassThru

# Wait for frontend to start
Start-Sleep -Seconds 3

# Open browser
Write-Host "Opening browser..." -ForegroundColor Cyan
Start-Process "http://localhost:5173"

Write-Host ""
Write-Host "MarketMag is running!" -ForegroundColor Green
Write-Host "- Backend: http://localhost:8000" -ForegroundColor White
Write-Host "- Frontend: http://localhost:5173" -ForegroundColor White
Write-Host ""
Write-Host "Press Enter to stop servers..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

# Stop processes
Write-Host "Stopping servers..." -ForegroundColor Yellow
Stop-Process -Id $backendProcess.Id -Force
Stop-Process -Id $frontendProcess.Id -Force
Write-Host "Servers stopped." -ForegroundColor Green
