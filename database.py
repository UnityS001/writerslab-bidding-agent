"""
WritersLab Bidding Agent - Database Module
Handles MySQL database setup, connections, and all CRUD operations.
"""

import mysql.connector
import logging
from datetime import datetime
from config import Config

logger = logging.getLogger(__name__)


def get_connection():
    """Create and return a MySQL database connection."""
    return mysql.connector.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        database=Config.DB_NAME,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        autocommit=True,
        connection_timeout=30
    )


def init_database():
    """Initialize the database schema — creates all required tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()

    # Accounts table — stores WritersLab login credentials and notification settings
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            email           VARCHAR(255) UNIQUE NOT NULL,
            password        VARCHAR(255) NOT NULL,
            telegram_chat_id VARCHAR(50),
            telegram_bot_token VARCHAR(100),
            whatsapp_phone  VARCHAR(50),
            whatsapp_api_key VARCHAR(100),
            is_active       BOOLEAN DEFAULT TRUE,
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    # Orders table — stores all discovered and bid orders
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            account_id      INT,
            FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE,
            id              INT AUTO_INCREMENT PRIMARY KEY,
            order_id        VARCHAR(50) UNIQUE NOT NULL,
            topic           TEXT,
            discipline      VARCHAR(255),
            academic_level  VARCHAR(100),
            order_type      VARCHAR(100),
            subject         VARCHAR(255),
            style           VARCHAR(50),
            pages           INT,
            word_count      INT,
            extra_features  TEXT,
            instructions    TEXT,
            price           DECIMAL(10,2),
            deadline        DATETIME,
            time_left       VARCHAR(50),
            status          ENUM(
                                'available',
                                'bid_placed',
                                'confirmation_pending',
                                'confirmed',
                                'current',
                                'finished',
                                'cancelled',
                                'declined'
                            ) DEFAULT 'available',
            bid_message     TEXT,
            bid_time        DATETIME,
            confirmed_time  DATETIME,
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    # Bid attempts log — tracks every bid action taken
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bid_attempts (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            order_id        VARCHAR(50) NOT NULL,
            attempt_time    DATETIME DEFAULT CURRENT_TIMESTAMP,
            action          ENUM('bid', 'confirm', 'decline') NOT NULL,
            success         BOOLEAN DEFAULT FALSE,
            error_message   TEXT,
            response_code   INT,
            INDEX idx_order_id (order_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    # Notifications log — tracks all sent notifications
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            order_id        VARCHAR(50),
            channel         ENUM('telegram', 'whatsapp', 'email') NOT NULL,
            message         TEXT,
            sent_at         DATETIME DEFAULT CURRENT_TIMESTAMP,
            success         BOOLEAN DEFAULT FALSE,
            error_message   TEXT,
            INDEX idx_order_id (order_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    # Agent activity log — tracks agent health and loop cycles
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agent_log (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            event_type      VARCHAR(100),
            message         TEXT,
            logged_at       DATETIME DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    cursor.close()
    conn.close()
    logger.info("Database initialized successfully.")


# ─── Order Operations ────────────────────────────────────────────────────────

def order_exists(order_id: str) -> bool:
    """Check if an order already exists in the database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM orders WHERE order_id = %s", (order_id,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result is not None


def insert_order(order: dict) -> bool:
    """Insert a new order record into the database."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO orders (
                order_id, topic, discipline, academic_level, order_type,
                subject, style, pages, word_count, extra_features,
                instructions, price, deadline, time_left, status
            ) VALUES (
                %(order_id)s, %(topic)s, %(discipline)s, %(academic_level)s, %(order_type)s,
                %(subject)s, %(style)s, %(pages)s, %(word_count)s, %(extra_features)s,
                %(instructions)s, %(price)s, %(deadline)s, %(time_left)s, %(status)s
            )
        """, order)
        return True
    except mysql.connector.IntegrityError:
        return False  # Already exists
    except Exception as e:
        logger.error(f"Error inserting order {order.get('order_id')}: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def update_order_status(order_id: str, status: str, **kwargs):
    """Update the status of an order and any additional fields."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        set_clauses = ["status = %s"]
        values = [status]

        if 'bid_message' in kwargs:
            set_clauses.append("bid_message = %s")
            values.append(kwargs['bid_message'])
        if 'bid_time' in kwargs:
            set_clauses.append("bid_time = %s")
            values.append(kwargs['bid_time'])
        if 'confirmed_time' in kwargs:
            set_clauses.append("confirmed_time = %s")
            values.append(kwargs['confirmed_time'])
        if 'account_id' in kwargs:
            set_clauses.append("account_id = %s")
            values.append(kwargs['account_id'])

        values.append(order_id)
        sql = f"UPDATE orders SET {', '.join(set_clauses)} WHERE order_id = %s"
        cursor.execute(sql, values)
    except Exception as e:
        logger.error(f"Error updating order {order_id}: {e}")
    finally:
        cursor.close()
        conn.close()


def get_order(order_id: str) -> dict:
    """Retrieve a single order by its ID."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders WHERE order_id = %s", (order_id,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result


def get_orders_by_status(status: str) -> list:
    """Retrieve all orders with a given status."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders WHERE status = %s ORDER BY created_at DESC", (status,))
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results


def get_all_orders(limit: int = 100) -> list:
    """Retrieve all orders ordered by most recent."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT %s", (limit,))
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results


# ─── Bid Attempt Logging ─────────────────────────────────────────────────────

def log_bid_attempt(order_id: str, action: str, success: bool, error: str = None):
    """Log a bid or confirmation attempt."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO bid_attempts (order_id, action, success, error_message)
        VALUES (%s, %s, %s, %s)
    """, (order_id, action, success, error))
    cursor.close()
    conn.close()


# ─── Notification Logging ────────────────────────────────────────────────────

def log_notification(order_id: str, channel: str, message: str, success: bool, error: str = None):
    """Log a notification send attempt."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO notifications (order_id, channel, message, success, error_message)
        VALUES (%s, %s, %s, %s, %s)
    """, (order_id, channel, message, success, error))
    cursor.close()
    conn.close()


# ─── Agent Log ───────────────────────────────────────────────────────────────

def log_agent_event(event_type: str, message: str):
    """Log an agent lifecycle event."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO agent_log (event_type, message) VALUES (%s, %s)
    """, (event_type, message))
    cursor.close()
    conn.close()

# ─── Account Operations ──────────────────────────────────────────────────────

def add_account(email, password, telegram_chat_id=None, telegram_bot_token=None, whatsapp_phone=None, whatsapp_api_key=None):
    """Add a new WritersLab account to the database."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO accounts (email, password, telegram_chat_id, telegram_bot_token, whatsapp_phone, whatsapp_api_key)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE 
            password=%s, telegram_chat_id=%s, telegram_bot_token=%s, whatsapp_phone=%s, whatsapp_api_key=%s
        """, (email, password, telegram_chat_id, telegram_bot_token, whatsapp_phone, whatsapp_api_key,
              password, telegram_chat_id, telegram_bot_token, whatsapp_phone, whatsapp_api_key))
        return True
    except Exception as e:
        logger.error(f"Error adding account {email}: {e}")
        return False
    finally:
        cursor.close()
        conn.close()

def get_active_accounts():
    """Retrieve all active WritersLab accounts."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM accounts WHERE is_active = TRUE")
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results

def deactivate_account(email):
    """Deactivate a WritersLab account."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE accounts SET is_active = FALSE WHERE email = %s", (email,))
    cursor.close()
    conn.close()
