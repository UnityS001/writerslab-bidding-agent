"""
WritersLab Bidding Agent - Main Runner
Always-online loop that monitors orders, bids, confirms, and notifies.
"""

import time
import logging
import signal
import sys
import os
from datetime import datetime

from config import Config
from browser_agent import WritersLabAgent
import database as db
import notifier

# ─── Logging Setup ────────────────────────────────────────────────────────────

log_dir = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(log_dir, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(log_dir, 'agent.log')),
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger(__name__)


# ─── Agent Loop ───────────────────────────────────────────────────────────────

class AgentRunner:
    """
    Orchestrates the full bidding lifecycle:
    1. Continuously refresh Available Orders tab
    2. Detect new orders and bid on them immediately
    3. Monitor Confirmation Pending tab and confirm instantly
    4. Detect newly confirmed orders in Current Orders and send notifications
    5. Restart browser session on failure
    """

    def __init__(self):
        self.agent = WritersLabAgent()
        self.running = False
        self.cycle_count = 0
        self.last_restart = None
        self.known_current_orders = set()
        self.known_pending_orders = set()

        # Register graceful shutdown handlers
        signal.signal(signal.SIGINT, self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)

    def _shutdown(self, signum, frame):
        logger.info("Shutdown signal received. Stopping agent...")
        self.running = False
        self.agent.stop()
        db.log_agent_event("SHUTDOWN", "Agent stopped by signal.")
        sys.exit(0)

    def start(self):
        """Start the agent and enter the main loop."""
        logger.info("=" * 60)
        logger.info("  WritersLab Bidding Agent — Starting Up")
        logger.info("=" * 60)

        # Initialize database
        db.init_database()
        db.log_agent_event("START", "Agent starting up.")

        # Start browser
        self.agent.start()

        if not self.agent.is_logged_in:
            logger.error("Failed to log in. Exiting.")
            sys.exit(1)

        # Notify agent started
        notifier.notify_agent_started()

        # Load known current orders (to detect newly confirmed ones)
        self.known_current_orders = set(self.agent.get_current_orders())
        self.known_pending_orders = set(self.agent.get_confirmation_pending_orders())

        self.running = True
        logger.info(f"Agent running. Checking orders every {Config.CHECK_INTERVAL} seconds.")
        db.log_agent_event("RUNNING", f"Agent loop started. Interval: {Config.CHECK_INTERVAL}s")

        self._main_loop()

    def _main_loop(self):
        """The main infinite loop."""
        consecutive_errors = 0

        while self.running:
            try:
                self.cycle_count += 1
                cycle_start = datetime.now()
                logger.info(f"--- Cycle #{self.cycle_count} @ {cycle_start.strftime('%H:%M:%S')} ---")

                # Ensure session is alive
                if not self.agent.is_session_alive():
                    logger.warning("Session not alive — restarting browser...")
                    self.agent.restart()
                    if not self.agent.is_logged_in:
                        logger.error("Re-login failed. Waiting 60s before retry...")
                        time.sleep(60)
                        continue

                # ── Step 1: Check Confirmation Pending ────────────────────
                self._handle_confirmation_pending()

                # ── Step 2: Check for newly confirmed (Current) orders ────
                self._handle_newly_confirmed_orders()

                # ── Step 3: Scan and bid on Available Orders ──────────────
                self._handle_available_orders()

                # ── Cycle complete ────────────────────────────────────────
                elapsed = (datetime.now() - cycle_start).total_seconds()
                logger.info(
                    f"Cycle #{self.cycle_count} complete in {elapsed:.1f}s. "
                    f"Bids: {self.agent.bid_count} | Confirmed: {self.agent.confirm_count}"
                )
                consecutive_errors = 0

                # Wait before next cycle
                sleep_time = max(0, Config.CHECK_INTERVAL - elapsed)
                if sleep_time > 0:
                    time.sleep(sleep_time)

            except KeyboardInterrupt:
                break
            except Exception as e:
                consecutive_errors += 1
                logger.error(f"Cycle error #{consecutive_errors}: {e}", exc_info=True)
                db.log_agent_event("CYCLE_ERROR", str(e))
                notifier.notify_agent_error(str(e))

                if consecutive_errors >= 5:
                    logger.warning("5 consecutive errors — restarting browser session...")
                    self.agent.restart()
                    consecutive_errors = 0
                    time.sleep(30)
                else:
                    time.sleep(15)

    # ─── Step Handlers ────────────────────────────────────────────────────────

    def _handle_available_orders(self):
        """Scan available orders and bid on any new ones."""
        orders = self.agent.get_available_orders()

        if not orders:
            logger.info("No available orders at this time.")
            return

        logger.info(f"Processing {len(orders)} available order(s)...")

        for order_summary in orders:
            order_id = order_summary['order_id']

            # Skip if already bid on
            if db.order_exists(order_id):
                existing = db.get_order(order_id)
                if existing and existing['status'] not in ('available',):
                    continue

            # Get full order details
            details = self.agent.get_order_details(order_id)
            if not details:
                details = order_summary
                details.setdefault('status', 'available')

            # Save to database
            if not db.order_exists(order_id):
                db.insert_order(details)

            # Place bid immediately
            logger.info(f"Bidding on order #{order_id} — {details.get('topic', 'N/A')} — ${details.get('price', 0)}")
            success = self.agent.place_bid(order_id)

            if success:
                logger.info(f"Bid placed on #{order_id}.")
                notifier.notify_bid_placed(details)
                # Small delay between bids to avoid rate limiting
                time.sleep(1.5)
            else:
                logger.warning(f"Bid failed on #{order_id}.")

    def _handle_confirmation_pending(self):
        """Check Confirmation Pending tab and confirm all pending orders immediately."""
        pending = set(self.agent.get_confirmation_pending_orders())

        # Detect newly pending orders
        new_pending = pending - self.known_pending_orders
        for order_id in new_pending:
            logger.info(f"New confirmation pending: #{order_id}")
            order = db.get_order(order_id) or {'order_id': order_id}
            db.update_order_status(order_id, 'confirmation_pending')
            notifier.notify_confirmation_pending(order)

        # Confirm all pending orders
        for order_id in pending:
            logger.info(f"Confirming order #{order_id}...")
            success = self.agent.confirm_order(order_id)
            if success:
                logger.info(f"Order #{order_id} confirmed.")
                order = db.get_order(order_id) or {'order_id': order_id}
                notifier.notify_order_confirmed(order)
            else:
                logger.warning(f"Could not confirm order #{order_id} yet.")

        self.known_pending_orders = pending

    def _handle_newly_confirmed_orders(self):
        """
        Check Current Orders tab for newly confirmed orders and send full notifications.
        """
        current = set(self.agent.get_current_orders())
        new_current = current - self.known_current_orders

        for order_id in new_current:
            logger.info(f"Order #{order_id} is now in Current Orders!")
            order = db.get_order(order_id)
            if not order:
                # Fetch details if not in DB
                details = self.agent.get_order_details(order_id)
                if details:
                    db.insert_order(details)
                    order = details
                else:
                    order = {'order_id': order_id}

            db.update_order_status(order_id, 'current')
            notifier.notify_order_confirmed(order)

        self.known_current_orders = current


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    runner = AgentRunner()
    runner.start()
