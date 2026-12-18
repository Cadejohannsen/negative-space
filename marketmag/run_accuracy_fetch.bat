@echo off
REM ─────────────────────────────────────────────────────────────────────────────
REM  StockSight — Daily Accuracy Fetch
REM  Appends today's accuracy snapshot to accuracy_log.txt
REM
REM  Runs every day at 6:00 PM from Windows Task Scheduler
REM  (task name: "StockSight Accuracy Fetch").
REM
REM  The snapshot is read from the backend on port 8000, so if the backend is
REM  not running this starts it (minimised) and gives its daily prediction job
REM  time to finish first. The backend is left running afterwards so the app
REM  keeps making and scoring predictions.
REM ─────────────────────────────────────────────────────────────────────────────

cd /d "%~dp0"

curl.exe -s -o nul http://localhost:8000/docs
if %errorlevel%==0 goto fetch

echo Backend not running - starting it...
start "MarketMag Backend" /min cmd /c "cd /d "%~dp0backend" && venv\Scripts\python.exe -m app.main"

REM Wait up to 2 minutes for the server to answer.
set /a tries=0
:wait
timeout /t 5 /nobreak >nul
curl.exe -s -o nul http://localhost:8000/docs
if %errorlevel%==0 goto started
set /a tries+=1
if %tries% lss 24 goto wait
echo Backend did not start - no snapshot written.
exit /b 1

:started
REM The daily prediction run starts a few seconds after the backend and takes
REM under a minute; wait for it so today's predictions are in the snapshot.
timeout /t 90 /nobreak >nul

:fetch
backend\venv\Scripts\python.exe fetch_accuracy.py
