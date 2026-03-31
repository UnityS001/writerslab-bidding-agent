# WritersLab Bidding Agent

An always-online automated AI bidding agent for [WritersLabs.com](https://writerslabs.com) that monitors available orders, places bids instantly, confirms assignments, and sends real-time notifications via Telegram, WhatsApp, and Email.

---

## Features

- **Always Online** — Runs 24/7 with automatic browser session recovery and crash restart
- **Instant Bidding** — Detects new orders the moment they appear and bids immediately with a creative, rotating bid message
- **Auto-Confirmation** — Monitors the Confirmation Pending tab and confirms orders instantly
- **Multi-Channel Notifications**
  - **Telegram** — Bid placed, confirmation pending, order confirmed
  - **WhatsApp** (via CallMeBot) — Confirmation pending, order confirmed
  - **Email** (Gmail SMTP) — Order confirmed (full HTML email)
- **MySQL Database** — All order details, bid attempts, notifications, and agent logs are stored persistently
- **Dashboard** — CLI dashboard for real-time status and statistics

---

## Project Structure

```
writerslab-bidding-agent/
├── agent.py              # Main runner — always-online loop
├── browser_agent.py      # Selenium browser automation (login, bid, confirm)
├── notifier.py           # Telegram, WhatsApp, Email notifications
├── database.py           # MySQL database operations
├── config.py             # Configuration loader
├── dashboard.py          # CLI status dashboard
├── start_agent.sh        # Startup script with auto-restart
├── writerslab-agent.service  # systemd service unit
├── requirements.txt      # Python dependencies
├── .env                  # Environment variables (credentials)
└── logs/                 # Log files directory
    ├── agent.log
    ├── startup.log
    └── service.log
```

---

## Setup (Windows)

### 1. One-Click Installer
If you're on Windows, you can easily set up the agent by double-clicking:
1.  **`install_windows.bat`**: This will automatically create a virtual environment, install Python requirements, and set up your `.env` configuration file.
2.  **`run_agent.bat`**: Once installed, use this to start the agent anytime.

---

## Setup (macOS/Linux)

### 1. Unified Installer
On macOS or Linux, you can easily set up the agent by running:
```bash
chmod +x install.sh
./install.sh
```
This will:
1.  **Check for Python 3**.
2.  **Create a virtual environment (`venv`)**.
3.  **Install all required libraries**.
4.  **Create your `.env` configuration file**.

---

## Setup (Android - Termux)

### 1. Installation
To run the agent on your Android phone:
1.  **Install Termux** from F-Droid or the Google Play Store.
2.  **Run the installer**:
    ```bash
    pkg install curl -y
    curl -O https://raw.githubusercontent.com/UnityS001/writerslab-bidding-agent/main/install_android_termux.sh
    chmod +x install_android_termux.sh
    ./install_android_termux.sh
    ```

---

## Chrome Extension (Remote Monitoring)

### 1. Installation
Monitor your agent directly from your browser:
1.  Open Chrome and go to `chrome://extensions/`.
2.  Enable **"Developer mode"** (top right).
3.  Click **"Load unpacked"** and select the `chrome-extension` folder in this project.
4.  **Pin the extension** to your toolbar for quick access to real-time stats and account status.

---

## Setup (Manual)

### 1. Install Dependencies

```bash
pip3 install -r requirements.txt
```

### 2. Configure Environment Variables

Edit the `.env` file and fill in all required values:

```env
# WritersLabs Credentials
WL_EMAIL=your@email.com
WL_PASSWORD=yourpassword

# MySQL Database
DB_HOST=localhost
DB_NAME=writerslab_agent
DB_USER=wlagent
DB_PASSWORD=yourdbpassword

# Telegram Bot
TELEGRAM_BOT_TOKEN=your_bot_token_from_BotFather
TELEGRAM_CHAT_ID=your_chat_id

# WhatsApp via CallMeBot
CALLMEBOT_PHONE=254711652587
CALLMEBOT_API_KEY=your_callmebot_api_key

# Email (Gmail App Password)
EMAIL_SENDER=your@gmail.com
EMAIL_PASSWORD=your_app_password
EMAIL_RECIPIENT=recipient@email.com
```

### 3. Set Up Telegram Bot

1. Open Telegram and search for **@BotFather**
2. Send `/newbot` and follow the prompts
3. Copy the bot token into `TELEGRAM_BOT_TOKEN` in `.env`
4. Start a conversation with your bot, then visit:
   `https://api.telegram.org/bot<TOKEN>/getUpdates`
   to find your `chat_id`

### 4. Set Up WhatsApp (CallMeBot)

1. Add the number **+34 644 59 72 87** to your WhatsApp contacts
2. Send the message: `I allow callmebot to send me messages`
3. You will receive an API key — add it to `CALLMEBOT_API_KEY` in `.env`

### 5. Set Up Gmail App Password

1. Enable 2-Factor Authentication on your Google account
2. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
3. Create an App Password for "Mail"
4. Add it to `EMAIL_PASSWORD` in `.env`

### 6. Set Up MySQL Database

```bash
sudo service mysql start
sudo mysql -e "
  CREATE DATABASE IF NOT EXISTS writerslab_agent;
  CREATE USER IF NOT EXISTS 'wlagent'@'localhost' IDENTIFIED BY 'WLAgent2024x';
  GRANT ALL PRIVILEGES ON writerslab_agent.* TO 'wlagent'@'localhost';
  FLUSH PRIVILEGES;
"
```

---

## Running the Agent

### Manual Start

```bash
python3 agent.py
```

### With Auto-Restart Script

```bash
chmod +x start_agent.sh
./start_agent.sh
```

### As a systemd Service (Linux)

```bash
sudo cp writerslab-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable writerslab-agent
sudo systemctl start writerslab-agent
sudo systemctl status writerslab-agent
```

### View Logs

```bash
tail -f logs/agent.log
```

---

## Dashboard

```bash
python3 dashboard.py
```

Displays:
- Order statistics by status
- Recent orders with details
- Recent notifications sent
- Agent activity log

---

## How It Works

```
Every 30 seconds:
  1. Check Confirmation Pending tab
     → Confirm any pending orders immediately
     → Send Telegram + WhatsApp notification
  2. Check Current Orders tab
     → Detect newly confirmed orders
     → Send Telegram + WhatsApp + Email notification
  3. Check Available Orders tab
     → For each new order:
         a. Fetch full order details
         b. Save to MySQL database
         c. Place bid with creative message
         d. Send Telegram notification
```

---

## Database Schema

| Table | Purpose |
|---|---|
| `orders` | All order details (topic, discipline, price, deadline, status) |
| `bid_attempts` | Log of every bid and confirmation action |
| `notifications` | Log of all sent notifications per channel |
| `agent_log` | Agent lifecycle events and errors |

---

## Configuration

| Variable | Description | Default |
|---|---|---|
| `CHECK_INTERVAL` | Seconds between order scans | `30` |
| `MAX_RETRIES` | Max retries on failure | `3` |
| `HEADLESS` | Run browser in headless mode | `true` |

---

## License

MIT License — Free to use and modify.
