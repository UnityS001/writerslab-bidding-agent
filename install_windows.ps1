# WritersLab Bidding Agent - Windows Installer Script
# This script automates the installation of Python, requirements, and project setup.

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "   WritersLab Bidding Agent — Windows Installer" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Check for Python
Write-Host "`n[1/4] Checking for Python..." -ForegroundColor Yellow
if (Get-Command python -ErrorAction SilentlyContinue) {
    Write-Host "Python is already installed." -ForegroundColor Green
} else {
    Write-Host "Python not found. Please install Python 3 from https://www.python.org/downloads/ and try again." -ForegroundColor Red
    Write-Host "Make sure to check 'Add Python to PATH' during installation." -ForegroundColor Red
    pause
    exit
}

# 2. Create Virtual Environment
Write-Host "`n[2/4] Creating Virtual Environment (venv)..." -ForegroundColor Yellow
if (-Not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "Virtual environment created." -ForegroundColor Green
} else {
    Write-Host "Virtual environment already exists." -ForegroundColor Green
}

# 3. Install Requirements
Write-Host "`n[3/4] Installing Requirements..." -ForegroundColor Yellow
& ".\venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\venv\Scripts\pip.exe" install -r requirements.txt
Write-Host "Requirements installed." -ForegroundColor Green

# 4. Create .env if missing
Write-Host "`n[4/4] Checking Configuration..." -ForegroundColor Yellow
if (-Not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host ".env file created from template. Please edit it with your credentials." -ForegroundColor Green
} else {
    Write-Host ".env file already exists." -ForegroundColor Green
}

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "   Installation Complete! Use 'run_agent.bat' to start." -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
pause
