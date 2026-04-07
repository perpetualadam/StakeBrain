@echo off
REM StakeBrain Manual Data Collection Script
REM This script runs a one-time data collection

echo StakeBrain Manual Data Collection
echo.

REM Change to project directory
cd /d "%~dp0\.."

REM Create logs directory if it doesn't exist
if not exist "logs" mkdir logs

echo Select collection type:
echo 1. Full collection (all sources)
echo 2. Soccer only
echo 3. Tennis only
echo.

set /p choice="Enter your choice (1-3): "

if "%choice%"=="1" (
    echo Running full data collection...
    python data/collectors/scheduler.py --mode manual
) else if "%choice%"=="2" (
    echo Running soccer data collection...
    python data/collectors/scheduler.py --mode soccer
) else if "%choice%"=="3" (
    echo Running tennis data collection...
    python data/collectors/scheduler.py --mode tennis
) else (
    echo Invalid choice. Exiting.
    goto end
)

echo.
echo Collection completed.

:end
pause
