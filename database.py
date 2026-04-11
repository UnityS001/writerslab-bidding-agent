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

    # Accounts table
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

    # Orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            account_id      INT,
            order_id        VARCHAR(50) NOT NULL,
            topic           TEXT,
            discipline      VARCHAR(255),
            academic_level  VARCHAR(100),
            pages           INT,
            price           DECIMAL(10,2),
            deadline        VARCHAR(255),
            status          VARCHAR(50) DEFAULT 'available',
            bid_time        DATETIME,
            confirmed_time  DATETIME,
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY idx_acc_order (account_id, order_id),
            FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    # Bid attempts log
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bid_attempts (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            order_id        VARCHAR(50) NOT NULL,
            account_id      INT,
            action          VARCHAR(50) NOT NULL,
            success         BOOLEAN DEFAULT FALSE,
            error_message   TEXT,
            attempt_time    DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    cursor.close()
    conn.close()
    logger.info("Database initialized successfully.")


def order_exists(order_id: str, account_id: int) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM orders WHERE order_id = %s AND account_id = %s", (order_id, account_id))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result is not None


def update_order_status(order_id: str, status: str, account_id: int, **kwargs):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Check if exists
        cursor.execute("SELECT id FROM orders WHERE order_id = %s AND account_id = %s", (order_id, account_id))
        exists = cursor.fetchone()

        if not exists:
            # Insert
            cols = ['order_id', 'account_id', 'status']
            vals = [order_id, account_id, status]
            for k, v in kwargs.items():
                cols.append(k)
                vals.append(v)
            
            placeholders = ", ".join(["%s"] * len(vals))
            columns = ", ".join(cols)
            cursor.execute(f"INSERT INTO orders ({columns}) VALUES ({placeholders})", tuple(vals))
        else:
            # Update
            updates = ["status = %s"]
            vals = [status]
            for k, v in kwargs.items():
                updates.append(f"{k} = %s")
                vals.append(v)
            vals.append(order_id)
            vals.append(account_id)
            
            update_str = ", ".join(updates)
            cursor.execute(f"UPDATE orders SET {update_str} WHERE order_id = %s AND account_id = %s", tuple(vals))
    except Exception as e:
        logger.error(f"Error updating order {order_id} for account {account_id}: {e}")
    finally:
        cursor.close()
        conn.close()


def log_bid_attempt(order_id: str, action: str, success: bool, error: str = None, account_id: int = None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO bid_attempts (order_id, account_id, action, success, error_message)
        VALUES (%s, %s, %s, %s, %s)
    """, (order_id, account_id, action, success, error))
    cursor.close()
    conn.close()


def get_active_accounts():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM accounts WHERE is_active = TRUE")
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results


def get_stats():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT COUNT(*) as active_accounts FROM accounts WHERE is_active = TRUE")
        active_accounts = cursor.fetchone()['active_accounts']
        
        cursor.execute("SELECT COUNT(*) as total_bids FROM bid_attempts WHERE action = 'bid' AND success = TRUE")
        total_bids = cursor.fetchone()['total_bids']
        
        cursor.execute("SELECT COUNT(*) as confirmed_orders FROM orders WHERE status = 'confirmed'")
        confirmed_orders = cursor.fetchone()['confirmed_orders']
        
        cursor.execute("SELECT SUM(price) as total_value FROM orders WHERE status = 'confirmed'")
        total_value = cursor.fetchone()['total_value'] or 0.0
        
        return {
            'active_accounts': active_accounts,
            'total_bids': total_bids,
            'confirmed_orders': confirmed_orders,
            'total_value': float(total_value)
        }
    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        return {'active_accounts': 0, 'total_bids': 0, 'confirmed_orders': 0, 'total_value': 0.0}
    finally:
        cursor.close()
        conn.close()
