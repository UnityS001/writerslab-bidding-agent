"""
WritersLab Bidding Agent - Main Runner
Manages multiple accounts and their bidding loops.
"""

import time
import logging
import threading
import sys
import os
from datetime import datetime
from browser_agent import WritersLabAgent
from config import Config
import database as db

# Configure logging
log_dir = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(log_dir, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] [%(threadName)s] %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(log_dir, "agent.log")),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class AccountRunner(threading.Thread):
    """Individual thread runner for a single account"""
    def __init__(self, account_data):
        super().__init__(name=f"Runner-{account_data['email']}")
        self.account_data = account_data
        self.agent = WritersLabAgent(account_data)
        self.running = True

    def run(self):
        logger.info(f"Starting runner for {self.account_data['email']}")
        try:
            self.agent.start()
            
            while self.running:
                try:
                    # 1. Ensure logged in
                    if not self.agent.ensure_logged_in():
                        logger.warning(f"Failed to ensure login for {self.account_data['email']}")
                        time.sleep(60)
                        continue

                    # 2. Check for confirmation pending
                    self.agent.check_and_confirm_pending()

                    # 3. Get available orders
                    orders = self.agent.get_available_orders()
                    
                    for order in orders:
                        order_id = order['order_id']
                        
                        # Check if we already bid on this
                        if not db.order_exists(order_id, self.account_data['id']):
                            # Place bid
                            success = self.agent.place_bid(order_id)
                            if success:
                                # Update DB with order info
                                db.update_order_status(
                                    order_id, 
                                    'bid_placed', 
                                    self.account_data['id'],
                                    topic=order['topic'],
                                    price=order['price'],
                                    deadline=order['deadline'],
                                    bid_time=datetime.now()
                                )
                                logger.info(f"Bid successfully placed on {order_id} for {self.account_data['email']}")
                                db.log_bid_attempt(order_id, 'bid', True, account_id=self.account_data['id'])
                            else:
                                # Log failed attempt so we don't spam it immediately
                                db.log_bid_attempt(order_id, 'bid', False, "Failed to place bid", account_id=self.account_data['id'])
                            
                            # Pause between bids
                            time.sleep(5)

                    # 4. Wait for next cycle
                    time.sleep(Config.SCAN_INTERVAL)

                except Exception as e:
                    logger.error(f"Error in account loop for {self.account_data['email']}: {e}")
                    time.sleep(30)

        except Exception as e:
            logger.critical(f"Fatal error for {self.account_data['email']}: {e}")
        finally:
            self.agent.stop()

    def stop(self):
        self.running = False

def main():
    logger.info("=== WritersLab Bidding Agent Started ===")
    db.init_database()
    
    active_runners = []
    
    try:
        while True:
            # Get latest active accounts from DB
            accounts = db.get_active_accounts()
            
            # Start runners for new accounts
            current_emails = [r.account_data['email'] for r in active_runners if r.is_alive()]
            for acc in accounts:
                if acc['email'] not in current_emails:
                    runner = AccountRunner(acc)
                    runner.start()
                    active_runners.append(runner)
                    logger.info(f"New account runner started: {acc['email']}")

            # Cleanup dead runners
            active_runners = [r for r in active_runners if r.is_alive()]
            
            if not active_runners:
                logger.warning("No active accounts found. Add accounts via setup_accounts.py")
            
            time.sleep(60) # Check for account updates every minute

    except KeyboardInterrupt:
        logger.info("Shutting down agent...")
        for runner in active_runners:
            runner.stop()
        for runner in active_runners:
            runner.join()
        logger.info("Shutdown complete.")

if __name__ == "__main__":
    main()
