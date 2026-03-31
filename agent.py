"""
WritersLab Bidding Agent - Main Runner (Multi-Account Support)
Always-online loop that monitors orders for all active accounts.
"""

import time
import logging
import signal
import sys
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from config import Config
from browser_agent import WritersLabAgent
import database as db
import notifier

# ─── Logging Setup ────────────────────────────────────────────────────────────

log_dir = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(log_dir, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s (%(threadName)s): %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(log_dir, 'agent.log')),
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger(__name__)


class AccountAgent:
    """Manages the bidding lifecycle for a single WritersLab account."""
    
    def __init__(self, account_data):
        self.account_data = account_data
        self.email = account_data['email']
        self.agent = WritersLabAgent(account_data)
        self.known_current_orders = set()
        self.known_pending_orders = set()
        self.consecutive_errors = 0

    def setup(self):
        """Initialize browser and login."""
        logger.info(f"[{self.email}] Starting account agent...")
        self.agent.start()
        if self.agent.is_logged_in:
            self.known_current_orders = set(self.agent.get_current_orders())
            self.known_pending_orders = set(self.agent.get_confirmation_pending_orders())
            return True
        return False

    def run_cycle(self):
        """Run a single check/bid/confirm cycle for this account."""
        try:
            if not self.agent.is_session_alive():
                logger.warning(f"[{self.email}] Session expired — restarting...")
                self.agent.restart()
                if not self.agent.is_logged_in:
                    return False

            # 1. Handle Pending
            pending = set(self.agent.get_confirmation_pending_orders())
            new_pending = pending - self.known_pending_orders
            for oid in new_pending:
                order = db.get_order(oid) or {'order_id': oid}
                db.update_order_status(oid, 'confirmation_pending', account_id=self.agent.account_id)
                notifier.notify_confirmation_pending(order, self.account_data)
            
            for oid in pending:
                if self.agent.confirm_order(oid):
                    order = db.get_order(oid) or {'order_id': oid}
                    notifier.notify_order_confirmed(order, self.account_data)
            self.known_pending_orders = pending

            # 2. Handle Current
            current = set(self.agent.get_current_orders())
            new_current = current - self.known_current_orders
            for oid in new_current:
                order = db.get_order(oid) or self.agent.get_order_details(oid) or {'order_id': oid}
                db.update_order_status(oid, 'current', account_id=self.agent.account_id)
                notifier.notify_order_confirmed(order, self.account_data)
            self.known_current_orders = current

            # 3. Handle Available
            orders = self.agent.get_available_orders()
            for o_sum in orders:
                oid = o_sum['order_id']
                if not db.order_exists(oid):
                    details = self.agent.get_order_details(oid) or o_sum
                    db.insert_order({**details, 'account_id': self.agent.account_id})
                    if self.agent.place_bid(oid):
                        notifier.notify_bid_placed(details, self.account_data)
                        time.sleep(1)

            self.consecutive_errors = 0
            return True

        except Exception as e:
            self.consecutive_errors += 1
            logger.error(f"[{self.email}] Cycle error: {e}")
            if self.consecutive_errors >= 3:
                self.agent.restart()
            return False

    def stop(self):
        self.agent.stop()


class MultiAccountRunner:
    """Orchestrates multiple AccountAgents."""

    def __init__(self):
        self.running = False
        self.account_agents = []
        signal.signal(signal.SIGINT, self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)

    def _shutdown(self, signum, frame):
        logger.info("Shutdown signal received...")
        self.running = False
        for aa in self.account_agents:
            aa.stop()
        sys.exit(0)

    def start(self):
        db.init_database()
        accounts = db.get_active_accounts()
        
        if not accounts:
            logger.error("No active accounts found in database. Use setup_accounts.py first.")
            return

        logger.info(f"Starting agent for {len(accounts)} accounts...")
        
        for acc in accounts:
            aa = AccountAgent(acc)
            if aa.setup():
                self.account_agents.append(aa)
            else:
                logger.error(f"Failed to initialize account: {acc['email']}")

        if not self.account_agents:
            logger.error("No accounts successfully logged in. Exiting.")
            return

        self.running = True
        notifier.notify_agent_started()
        
        while self.running:
            start_time = time.time()
            
            # Run cycles in parallel for speed
            with ThreadPoolExecutor(max_workers=len(self.account_agents)) as executor:
                executor.map(lambda aa: aa.run_cycle(), self.account_agents)
            
            elapsed = time.time() - start_time
            sleep_time = max(5, Config.CHECK_INTERVAL - elapsed)
            logger.info(f"All account cycles complete. Sleeping {sleep_time:.1f}s...")
            time.sleep(sleep_time)

if __name__ == "__main__":
    MultiAccountRunner().start()
