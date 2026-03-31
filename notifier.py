"""
WritersLab Bidding Agent - Notifications Module
Sends alerts via Telegram, WhatsApp (CallMeBot), and Gmail SMTP.
"""

import logging
import smtplib
import urllib.parse
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

from config import Config
import database as db

logger = logging.getLogger(__name__)


# ─── Message Formatters ───────────────────────────────────────────────────────

def _format_order_summary(order: dict, event: str) -> str:
    """Build a human-readable order summary for notifications."""
    order_id  = order.get('order_id', 'N/A')
    topic     = order.get('topic', 'N/A')
    discipline= order.get('discipline') or order.get('subject', 'N/A')
    level     = order.get('academic_level', 'N/A')
    pages     = order.get('pages', 'N/A')
    price     = order.get('price', 'N/A')
    deadline  = order.get('deadline', '')
    time_left = order.get('time_left', 'N/A')

    if isinstance(deadline, datetime):
        deadline_str = deadline.strftime('%Y-%m-%d %H:%M')
    else:
        deadline_str = str(deadline) if deadline else 'N/A'

    price_str = f"${price:.2f}" if isinstance(price, (int, float)) else str(price)

    lines = [
        f"{'='*40}",
        f"  WritersLab Agent — {event}",
        f"{'='*40}",
        f"  Order ID    : #{order_id}",
        f"  Topic       : {topic}",
        f"  Discipline  : {discipline}",
        f"  Level       : {level}",
        f"  Pages       : {pages}",
        f"  Price       : {price_str}",
        f"  Deadline    : {deadline_str}",
        f"  Time Left   : {time_left}",
        f"  Order URL   : https://writerslabs.com/order/{order_id}",
        f"{'='*40}",
        f"  Time        : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    ]
    return "\n".join(lines)


def _format_html_email(order: dict, event: str) -> str:
    """Build an HTML email body for order notifications."""
    order_id  = order.get('order_id', 'N/A')
    topic     = order.get('topic', 'N/A')
    discipline= order.get('discipline') or order.get('subject', 'N/A')
    level     = order.get('academic_level', 'N/A')
    pages     = order.get('pages', 'N/A')
    price     = order.get('price', 'N/A')
    deadline  = order.get('deadline', '')
    time_left = order.get('time_left', 'N/A')

    if isinstance(deadline, datetime):
        deadline_str = deadline.strftime('%Y-%m-%d %H:%M')
    else:
        deadline_str = str(deadline) if deadline else 'N/A'

    price_str = f"${price:.2f}" if isinstance(price, (int, float)) else str(price)
    order_url = f"https://writerslabs.com/order/{order_id}"

    return f"""
    <html>
    <body style="font-family: Arial, sans-serif; background: #f4f4f4; padding: 20px;">
      <div style="max-width: 600px; margin: 0 auto; background: #fff;
                  border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
        <div style="background: #2e7d32; color: #fff; padding: 20px 24px;">
          <h2 style="margin: 0;">WritersLab Bidding Agent</h2>
          <p style="margin: 4px 0 0; opacity: 0.85;">{event}</p>
        </div>
        <div style="padding: 24px;">
          <table style="width: 100%; border-collapse: collapse;">
            <tr style="background: #f9f9f9;">
              <td style="padding: 10px; font-weight: bold; width: 40%;">Order ID</td>
              <td style="padding: 10px;">
                <a href="{order_url}" style="color: #2e7d32;">#{order_id}</a>
              </td>
            </tr>
            <tr>
              <td style="padding: 10px; font-weight: bold;">Topic</td>
              <td style="padding: 10px;">{topic}</td>
            </tr>
            <tr style="background: #f9f9f9;">
              <td style="padding: 10px; font-weight: bold;">Discipline</td>
              <td style="padding: 10px;">{discipline}</td>
            </tr>
            <tr>
              <td style="padding: 10px; font-weight: bold;">Academic Level</td>
              <td style="padding: 10px;">{level}</td>
            </tr>
            <tr style="background: #f9f9f9;">
              <td style="padding: 10px; font-weight: bold;">Pages</td>
              <td style="padding: 10px;">{pages}</td>
            </tr>
            <tr>
              <td style="padding: 10px; font-weight: bold;">Price</td>
              <td style="padding: 10px; color: #2e7d32; font-weight: bold;">{price_str}</td>
            </tr>
            <tr style="background: #f9f9f9;">
              <td style="padding: 10px; font-weight: bold;">Deadline</td>
              <td style="padding: 10px;">{deadline_str}</td>
            </tr>
            <tr>
              <td style="padding: 10px; font-weight: bold;">Time Left</td>
              <td style="padding: 10px;">{time_left}</td>
            </tr>
          </table>
          <div style="margin-top: 20px; text-align: center;">
            <a href="{order_url}"
               style="background: #2e7d32; color: #fff; padding: 12px 28px;
                      border-radius: 4px; text-decoration: none; font-weight: bold;">
              View Order
            </a>
          </div>
        </div>
        <div style="background: #f4f4f4; padding: 12px 24px; text-align: center;
                    font-size: 12px; color: #888;">
          WritersLab Bidding Agent &bull; {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
      </div>
    </body>
    </html>
    """


# ─── Telegram ─────────────────────────────────────────────────────────────────

def send_telegram(order: dict, event: str, account_data: dict = None) -> bool:
    """Send a Telegram message via Bot API."""
    token = (account_data.get('telegram_bot_token') if account_data else None) or Config.TELEGRAM_BOT_TOKEN
    chat_id = (account_data.get('telegram_chat_id') if account_data else None) or Config.TELEGRAM_CHAT_ID

    if not token or token in ("YOUR_TELEGRAM_BOT_TOKEN", ""):
        logger.warning("Telegram bot token not configured.")
        return False

    message = _format_order_summary(order, event)
    url = f"https://api.telegram.org/bot{token}/sendMessage"

    try:
        response = requests.post(url, json={
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }, timeout=15)

        if response.status_code == 200 and response.json().get("ok"):
            logger.info(f"Telegram notification sent for order {order.get('order_id')}.")
            db.log_notification(order.get('order_id'), 'telegram', message, True)
            return True
        else:
            err = response.text
            logger.warning(f"Telegram send failed: {err}")
            db.log_notification(order.get('order_id'), 'telegram', message, False, err)
            return False

    except Exception as e:
        logger.error(f"Telegram error: {e}")
        db.log_notification(order.get('order_id'), 'telegram', message, False, str(e))
        return False


# ─── WhatsApp via CallMeBot ───────────────────────────────────────────────────

def send_whatsapp(order: dict, event: str, account_data: dict = None) -> bool:
    """
    Send a WhatsApp message via CallMeBot API.
    """
    phone   = (account_data.get('whatsapp_phone') if account_data else None) or Config.CALLMEBOT_PHONE
    api_key = (account_data.get('whatsapp_api_key') if account_data else None) or Config.CALLMEBOT_API_KEY

    if not api_key or api_key in ("YOUR_CALLMEBOT_API_KEY", ""):
        logger.warning("CallMeBot API key not configured. Skipping WhatsApp notification.")
        return False

    message = _format_order_summary(order, event)
    encoded_message = urllib.parse.quote(message)
    url = (
        f"https://api.callmebot.com/whatsapp.php"
        f"?phone={phone}&text={encoded_message}&apikey={api_key}"
    )

    try:
        response = requests.get(url, timeout=20)
        if response.status_code == 200 and "Message queued" in response.text:
            logger.info(f"WhatsApp notification sent for order {order.get('order_id')}.")
            db.log_notification(order.get('order_id'), 'whatsapp', message, True)
            return True
        else:
            err = response.text[:200]
            logger.warning(f"WhatsApp send failed: {err}")
            db.log_notification(order.get('order_id'), 'whatsapp', message, False, err)
            return False

    except Exception as e:
        logger.error(f"WhatsApp error: {e}")
        db.log_notification(order.get('order_id'), 'whatsapp', message, False, str(e))
        return False


# ─── Email ────────────────────────────────────────────────────────────────────

def send_email(order: dict, event: str) -> bool:
    """Send an HTML email notification via Gmail SMTP."""
    sender    = Config.EMAIL_SENDER
    password  = Config.EMAIL_PASSWORD
    recipient = Config.EMAIL_RECIPIENT

    if not password or password == "YOUR_GMAIL_APP_PASSWORD":
        logger.warning("Gmail app password not configured. Skipping email notification.")
        return False

    order_id = order.get('order_id', 'N/A')
    subject  = f"[WritersLab Agent] {event} — Order #{order_id}"
    html_body = _format_html_email(order, event)
    text_body = _format_order_summary(order, event)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = f"WritersLab Agent <{sender}>"
    msg["To"]      = recipient

    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(Config.EMAIL_SMTP_HOST, Config.EMAIL_SMTP_PORT, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.login(sender, password)
            server.sendmail(sender, recipient, msg.as_string())

        logger.info(f"Email notification sent for order {order_id}.")
        db.log_notification(order_id, 'email', text_body, True)
        return True

    except Exception as e:
        logger.error(f"Email error: {e}")
        db.log_notification(order_id, 'email', text_body, False, str(e))
        return False


# ─── Unified Notifier ─────────────────────────────────────────────────────────

def notify_bid_placed(order: dict, account_data: dict = None):
    """Send notifications when a bid is placed."""
    event = "BID PLACED"
    send_telegram(order, event, account_data)


def notify_confirmation_pending(order: dict, account_data: dict = None):
    """Send notifications when an order moves to Confirmation Pending."""
    event = "CONFIRMATION PENDING — Action Required"
    send_telegram(order, event, account_data)
    send_whatsapp(order, event, account_data)


def notify_order_confirmed(order: dict, account_data: dict = None):
    """Send all notifications when an order is confirmed and moved to Current Orders."""
    event = "ORDER CONFIRMED — Now in Current Orders"
    send_telegram(order, event, account_data)
    send_whatsapp(order, event, account_data)
    send_email(order, event)


def notify_agent_started():
    """Notify that the agent has started."""
    msg = {
        'order_id': 'N/A',
        'topic': 'Agent started',
        'discipline': 'System',
        'academic_level': 'N/A',
        'pages': 0,
        'price': 0,
        'deadline': None,
        'time_left': 'N/A',
    }
    send_telegram(msg, "AGENT STARTED — Monitoring WritersLabs")


def notify_agent_error(error_msg: str):
    """Notify about a critical agent error."""
    token = Config.TELEGRAM_BOT_TOKEN
    chat_id = Config.TELEGRAM_CHAT_ID
    if not token or token == "YOUR_TELEGRAM_BOT_TOKEN":
        return
    message = f"[WritersLab Agent] ERROR:\n{error_msg}\n\nTime: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    try:
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": message},
            timeout=10
        )
    except Exception:
        pass
