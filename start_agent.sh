#!/bin/bash
# WritersLab Bidding Agent — Startup Script
# This script starts the agent and auto-restarts it if it crashes.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="$SCRIPT_DIR/logs/startup.log"

mkdir -p "$SCRIPT_DIR/logs"

echo "[$(date)] Starting WritersLab Bidding Agent..." | tee -a "$LOG_FILE"

# Start MySQL if not running
sudo service mysql start 2>/dev/null || true

# Activate virtual environment if it exists
if [ -f "$SCRIPT_DIR/venv/bin/activate" ]; then
    source "$SCRIPT_DIR/venv/bin/activate"
fi

# Keep the agent running — restart on crash
while true; do
    echo "[$(date)] Launching API Server and Agent..." | tee -a "$LOG_FILE"
    python3 "$SCRIPT_DIR/api_server.py" &
    python3 "$SCRIPT_DIR/agent.py" 2>&1 | tee -a "$LOG_FILE"
    EXIT_CODE=$?
    echo "[$(date)] Agent exited with code $EXIT_CODE. Restarting in 10s..." | tee -a "$LOG_FILE"
    sleep 10
done
