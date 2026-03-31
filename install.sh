#!/bin/bash
# WritersLab Bidding Agent - macOS/Linux Installer Script
# This script automates the installation of Python, requirements, and project setup.

set -e

# 1. Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

echo -e "${CYAN}============================================================${NC}"
echo -e "${CYAN}   WritersLab Bidding Agent — macOS/Linux Installer         ${NC}"
echo -e "${CYAN}============================================================${NC}"

# 2. Check for Python
echo -e "\n${YELLOW}[1/4] Checking for Python...${NC}"
if command -v python3 &>/dev/null; then
    echo -e "${GREEN}Python 3 is already installed.${NC}"
else
    echo -e "${RED}Python 3 not found. Please install it using your package manager.${NC}"
    echo -e "${RED}On macOS: brew install python${NC}"
    echo -e "${RED}On Linux: sudo apt update && sudo apt install python3 python3-pip python3-venv${NC}"
    exit 1
fi

# 3. Create Virtual Environment
echo -e "\n${YELLOW}[2/4] Creating Virtual Environment (venv)...${NC}"
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo -e "${GREEN}Virtual environment created.${NC}"
else
    echo -e "${GREEN}Virtual environment already exists.${NC}"
fi

# 4. Install Requirements
echo -e "\n${YELLOW}[3/4] Installing Requirements...${NC}"
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
echo -e "${GREEN}Requirements installed.${NC}"

# 5. Create .env if missing
echo -e "\n${YELLOW}[4/4] Checking Configuration...${NC}"
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo -e "${GREEN}.env file created from template. Please edit it with your credentials.${NC}"
else
    echo -e "${GREEN}.env file already exists.${NC}"
fi

echo -e "\n${CYAN}============================================================${NC}"
echo -e "${CYAN}   Installation Complete! Use './start_agent.sh' to start.  ${NC}"
echo -e "${CYAN}============================================================${NC}"
chmod +x start_agent.sh
