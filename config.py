"""
WritersLab Bidding Agent - Configuration Module
Loads all settings from environment variables / .env file.
"""

import os
from dotenv import load_dotenv

# Load .env file from the same directory as this script
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))


class Config:
    # ─── WritersLabs Credentials ─────────────────────────────────────────────
    WL_EMAIL    = os.getenv("WL_EMAIL", "michaelmugera@outlook.com")
    WL_PASSWORD = os.getenv("WL_PASSWORD", "")
    WL_URL      = os.getenv("WL_URL", "https://writerslabs.com")

    # ─── URLs (derived from WL_URL) ──────────────────────────────────────────
    ORDERS_URL              = f"{WL_URL}/orders"
    APPLIED_ORDERS_URL      = f"{WL_URL}/orders/taken?status=41"
    CONFIRMATION_PENDING_URL= f"{WL_URL}/orders/approve?status=42"
    CURRENT_ORDERS_URL      = f"{WL_URL}/orders/my?status=2"

    # ─── MySQL Database ───────────────────────────────────────────────────────
    DB_HOST     = os.getenv("DB_HOST", "localhost")
    DB_PORT     = int(os.getenv("DB_PORT", "3306"))
    DB_NAME     = os.getenv("DB_NAME", "writerslab_agent")
    DB_USER     = os.getenv("DB_USER", "wlagent")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "WLAgent2024x")

    # ─── Telegram ─────────────────────────────────────────────────────────────
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "254711652587")

    # ─── WhatsApp via CallMeBot ───────────────────────────────────────────────
    CALLMEBOT_PHONE   = os.getenv("CALLMEBOT_PHONE", "254711652587")
    CALLMEBOT_API_KEY = os.getenv("CALLMEBOT_API_KEY", "")

    # ─── Email (Gmail SMTP) ───────────────────────────────────────────────────
    EMAIL_SENDER    = os.getenv("EMAIL_SENDER", "unitysolutions04@gmail.com")
    EMAIL_PASSWORD  = os.getenv("EMAIL_PASSWORD", "")
    EMAIL_RECIPIENT = os.getenv("EMAIL_RECIPIENT", "unitysolutions04@gmail.com")
    EMAIL_SMTP_HOST = "smtp.gmail.com"
    EMAIL_SMTP_PORT = 587

    # ─── Agent Behaviour ──────────────────────────────────────────────────────
    CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "30"))   # seconds between order checks
    MAX_RETRIES    = int(os.getenv("MAX_RETRIES", "3"))
    HEADLESS       = os.getenv("HEADLESS", "true").lower() == "true"

    # ─── Bid Message Templates ────────────────────────────────────────────────
    BID_MESSAGES = [
        (
            "I have thoroughly reviewed this order and I am confident in my ability to deliver "
            "a high-quality, well-researched paper that meets all the specified requirements. "
            "I have extensive experience in this subject area and I am committed to adhering "
            "strictly to the deadline. I have access to all the required materials and academic "
            "databases necessary to complete this task to the highest standard. "
            "Please assign this order to me — you will not be disappointed."
        ),
        (
            "I am highly qualified to handle this assignment and I guarantee timely delivery "
            "with exceptional quality. My background in academic writing ensures that I will "
            "produce original, plagiarism-free work that follows all formatting guidelines. "
            "I have access to the required resources and I am ready to start immediately. "
            "I look forward to the opportunity to demonstrate my expertise on this task."
        ),
        (
            "This order aligns perfectly with my expertise and I am fully prepared to complete "
            "it within the given deadline. I will conduct thorough research, apply the correct "
            "citation style, and deliver a polished, well-structured paper. "
            "I have handled numerous similar assignments with excellent feedback from clients. "
            "I am ready to begin work immediately upon confirmation."
        ),
        (
            "I have carefully read the requirements for this order and I am confident I can "
            "deliver outstanding work. I possess the academic background, research skills, and "
            "writing proficiency needed to produce a top-quality paper on this topic. "
            "I will ensure proper formatting, thorough research, and on-time delivery. "
            "Please consider my application — I am committed to exceeding expectations."
        ),
        (
            "I am an experienced academic writer with a strong track record of delivering "
            "high-quality work on time. I have the necessary knowledge and resources to "
            "complete this assignment to the highest academic standards. "
            "I take pride in producing original, well-researched, and properly formatted papers. "
            "I am available to start immediately and I guarantee timely delivery."
        ),
    ]

    @classmethod
    def get_bid_message(cls, order_id: str = None) -> str:
        """Return a bid message, rotating through templates based on order_id."""
        import hashlib
        if order_id:
            idx = int(hashlib.md5(order_id.encode()).hexdigest(), 16) % len(cls.BID_MESSAGES)
        else:
            idx = 0
        return cls.BID_MESSAGES[idx]
