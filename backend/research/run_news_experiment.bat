@echo off
REM Finishes the news experiment: fetches the remaining GDELT news, reruns the
REM news simulation and writes docs\simulation\news_comparison.json.
REM Takes 1-3 hours, mostly waiting on GDELT's rate limit. Safe to run again.
cd /d "%~dp0.."
venv\Scripts\python.exe research\news_experiment.py >> research\news_experiment.log 2>&1
echo Done. Results: docs\simulation\news_comparison.json  Log: backend\research\news_experiment.log
pause
