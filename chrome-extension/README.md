# WritersLab Bidding Agent - Chrome Extension

A lightweight Chrome extension that allows you to monitor and control your WritersLab Bidding Agent directly from your browser.

## Features

- **Real-Time Stats**: View active accounts, total bids, confirmed orders, and total value at a glance.
- **Account Status**: See which accounts are active and their current status.
- **Quick Access**: One-click access to the full dashboard and settings.
- **Badge Notifications**: The extension icon shows the number of active accounts.

## Installation

### 1. Enable Developer Mode
1. Open Chrome and go to `chrome://extensions/`
2. Toggle **"Developer mode"** (top right corner)

### 2. Load the Extension
1. Click **"Load unpacked"**
2. Navigate to the `chrome-extension` folder in your WritersLab Bidding Agent project
3. Click **"Select Folder"**

### 3. Pin the Extension
1. Click the puzzle icon in the top right of Chrome
2. Find "WritersLab Bidding Agent" and click the pin icon to add it to your toolbar

## Usage

### Popup View
Click the extension icon to see:
- **Status**: Whether the agent is online or offline
- **Statistics**: Active accounts, bids placed, orders confirmed, and total value
- **Accounts**: List of all configured accounts and their status
- **Actions**: Buttons to refresh stats, open the dashboard, or access settings

### Dashboard
Click **"Full Dashboard"** to open the web-based dashboard where you can:
- View detailed order history
- Monitor bid attempts
- Check notification logs
- Manage accounts

### Settings
Click **"Settings"** to:
- Add or update account credentials
- Configure notification preferences
- Adjust agent settings

## How It Works

The extension communicates with a local API server running on `http://localhost:8000`. The agent must be running with the API server enabled for the extension to work.

To enable the API server, ensure the `agent.py` script is running with the Flask/FastAPI server active.

## Troubleshooting

### Extension shows "Cannot connect to agent"
- Make sure the WritersLab Bidding Agent is running
- Check that the agent is running on `localhost:8000`
- Verify that the agent has the API server enabled

### Badge not updating
- The badge updates every 30 seconds
- Manually click the extension icon to refresh immediately

## Support

For issues or feature requests, refer to the main project README or GitHub repository.
