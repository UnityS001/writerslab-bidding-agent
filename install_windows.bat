@echo off
REM WritersLab Bidding Agent - Windows Installer Batch Script
REM This script runs the PowerShell installer for easier use.

title WritersLab Bidding Agent - Installing

echo ============================================================
echo    WritersLab Bidding Agent — Windows Installer
echo ============================================================

REM Check if PowerShell is available
powershell -Command "Write-Host 'Starting PowerShell installer...'" -ForegroundColor Cyan
if %errorlevel% neq 0 (
    echo Error: PowerShell not found. Please install PowerShell and try again.
    pause
    exit /b
)

REM Run the PowerShell installer
powershell -ExecutionPolicy Bypass -File install_windows.ps1

echo.
echo ============================================================
echo    Installation Complete! Use 'run_agent.bat' to start.
echo ============================================================
pause
