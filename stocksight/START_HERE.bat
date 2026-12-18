@echo off
title MarketMag Launcher
color 0A

echo ====================================
echo     MarketMag Stock Prediction
echo ====================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.11 or 3.12 from https://python.org
    echo.
    pause
    exit /b 1
)

REM Check Python version (must be 3.11 or 3.12, not 3.14+ due to package compatibility)
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo Detected Python version: %PYTHON_VERSION%
echo NOTE: Python 3.11 or 3.12 is recommended. Python 3.14 may have compatibility issues.
echo.

REM Check if Node.js is installed
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Node.js is not installed or not in PATH
    echo Please install Node.js from https://nodejs.org
    echo.
    pause
    exit /b 1
)

REM Check if backend venv exists
if not exist "backend\venv" (
    echo Creating Python virtual environment...
    python -m venv backend\venv
    echo.
    echo Installing backend dependencies...
    call backend\venv\Scripts\activate.bat
    pip install -r backend\requirements.txt
    echo.
)

REM Check if node_modules exists
if not exist "frontend\node_modules" (
    echo Installing frontend dependencies...
    cd frontend
    call npm install
    cd ..
    echo.
)

echo Starting MarketMag...
echo.

REM Start Backend in new window
start "MarketMag Backend" cmd /k "cd /d %~dp0backend && venv\Scripts\activate.bat && python -m app.main"

REM Wait for backend
timeout /t 5 /nobreak >nul

REM Start Frontend in new window
start "MarketMag Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

REM Wait for frontend
timeout /t 5 /nobreak >nul

REM Open browser
start http://localhost:5173

echo.
echo ====================================
echo MarketMag is now running!
echo ====================================
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:5173
echo.
echo Two command windows have opened.
echo Close them to stop the servers.
echo.
echo Press any key to close this launcher window...
pause >nul
