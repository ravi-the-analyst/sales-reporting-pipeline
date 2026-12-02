@echo off
cd /d "%~dp0"
echo ===== %date% %time% ===== >> logs\task_scheduler.log
".venv\Scripts\python.exe" -u etl\daily_job.py >> logs\task_scheduler.log 2>&1
if errorlevel 1 echo FAILED with exit code %errorlevel% >> logs\task_scheduler.log
