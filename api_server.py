from flask import Flask, jsonify
from flask_cors import CORS
import database as db
import logging
import sys
import os

# Configure logging
log_dir = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(log_dir, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(log_dir, "api.log")),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

@app.route('/api/stats', methods=['GET'])
def get_stats():
    try:
        stats = db.get_stats()
        stats['is_running'] = True
        return jsonify(stats)
    except Exception as e:
        logger.error(f"API Error: {e}")
        return jsonify({'error': str(e), 'is_running': False}), 500

@app.route('/api/accounts', methods=['GET'])
def get_accounts():
    try:
        accounts = db.get_active_accounts()
        # Remove passwords for security
        for acc in accounts:
            if 'password' in acc: del acc['password']
        return jsonify(accounts)
    except Exception as e:
        logger.error(f"API Error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'online'})

if __name__ == '__main__':
    logger.info("Starting API Server on port 8000...")
    db.init_database()
    app.run(host='0.0.0.0', port=8000)
