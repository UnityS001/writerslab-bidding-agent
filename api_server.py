"""
WritersLab Bidding Agent - API Server
A lightweight Flask-based API that serves agent stats and account data to the Chrome extension.
"""

import logging
import os
from flask import Flask, jsonify
from flask_cors import CORS
import database as db

app = Flask(__name__)
CORS(app)  # Enable Cross-Origin Resource Sharing for the extension

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Fetch aggregate stats from the database."""
    try:
        conn = db.get_connection()
        cursor = conn.cursor(dictionary=True)

        # Count active accounts
        cursor.execute("SELECT COUNT(*) as count FROM accounts WHERE is_active = TRUE")
        active_accounts = cursor.fetchone()['count']

        # Count total successful bids
        cursor.execute("SELECT COUNT(*) as count FROM bid_attempts WHERE success = 1 AND action = 'bid'")
        total_bids = cursor.fetchone()['count']

        # Count total confirmed orders
        cursor.execute("SELECT COUNT(*) as count FROM orders WHERE status = 'confirmed'")
        confirmed_orders = cursor.fetchone()['count']

        # Calculate total confirmed value
        cursor.execute("SELECT SUM(price) as total_value FROM orders WHERE status = 'confirmed'")
        total_value = cursor.fetchone()['total_value'] or 0.0

        cursor.close()
        conn.close()

        return jsonify({
            "is_running": True,  # If the API server is responding, it's running
            "active_accounts": active_accounts,
            "total_bids": total_bids,
            "confirmed_orders": confirmed_orders,
            "total_value": float(total_value)
        })

    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/accounts', methods=['GET'])
def get_accounts():
    """Fetch all active accounts."""
    try:
        accounts = db.get_active_accounts()
        # Remove passwords for security
        for acc in accounts:
            if 'password' in acc:
                del acc['password']
        return jsonify(accounts)
    except Exception as e:
        logger.error(f"Error fetching accounts: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Initialize database if not already done
    db.init_database()
    # Start the server on localhost:8000
    app.run(host='0.0.0.0', port=8000)
