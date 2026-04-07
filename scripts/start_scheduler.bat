@echo off
REM StakeBrain Data Collection Scheduler Startup Script
REM This script starts the automated data collection scheduler

echo Starting StakeBrain Data Collection Scheduler...
echo.

REM Change to project directory
cd /d "%~dp0\.."

REM Create logs directory if it doesn't exist
if not exist "logs" mkdir logs

REM Start the scheduler
echo [%date% %time%] Starting scheduler...
python data/collectors/scheduler.py --mode schedule

echo.
echo Scheduler stopped.
pause
