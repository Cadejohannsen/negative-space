@echo off
echo Starting MarketMag...
echo.

REM Start Backend
echo Starting Backend Server...
cd /d "%~dp0backend"
call venv\Scripts\activate.bat
start "MarketMag Backend" cmd /k "python -m app.main"

REM Wait a moment for backend to start
timeout /t 3 /nobreak >nul

REM Start Frontend
echo Starting Frontend Server...
cd /d "%~dp0frontend"
start "MarketMag Frontend" cmd /k "npm run dev"

REM Wait a moment for frontend to start
timeout /t 3 /nobreak >nul

REM Open browser
echo Opening browser...
start http://localhost:5173

echo.
echo MarketMag is starting!
echo - Backend: http://localhost:8000
echo - Frontend: http://localhost:5173
echo.
echo Press any key to close this window (servers will continue running)...
pause >nul
