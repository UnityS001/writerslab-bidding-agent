@echo off
REM WritersLab Bidding Agent - Windows Runner Script
REM This script activates the virtual environment and starts the agent.

title WritersLab Bidding Agent - Running

echo ============================================================
echo    WritersLab Bidding Agent — Starting Up
echo ============================================================

REM 1. Check for Virtual Environment
if not exist "venv" (
    echo Error: Virtual environment (venv) not found.
    echo Please run 'install_windows.ps1' first to install requirements.
    pause
    exit /b
)

REM 2. Activate Virtual Environment and Run Agent
echo [1/2] Activating virtual environment...
call venv\Scripts\activate

echo [2/2] Launching API Server and Agent...
start /b python api_server.py
python agent.py

echo.
echo ============================================================
echo    Agent stopped. Exiting...
echo ============================================================
pause
