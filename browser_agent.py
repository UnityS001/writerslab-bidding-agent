"""
WritersLab Bidding Agent - Browser Automation Module
Handles login, order detection, bidding, and confirmation via Selenium.
"""

import time
import logging
import re
import threading
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import (
    TimeoutException, NoSuchElementException, WebDriverException,
    StaleElementReferenceException
)

from config import Config
import database as db

logger = logging.getLogger(__name__)


class WritersLabAgent:
    """
    Core browser automation agent for WritersLabs.com.
    """

    def __init__(self, account_data):
        self.account_data = account_data
        self.driver = None
        self.wait = None
        self.is_logged_in = False
        self.bid_count = 0
        self.confirm_count = 0
        self.account_id = account_data['id']
        self.email = account_data['email']
        self.password = account_data['password']
        self.heartbeat_thread = None
        self.running = True

    # --- Heartbeat & Session Management ----------------------------------------

    def keep_alive_heartbeat(self):
        """Send heartbeat to keep session alive"""
        while self.running:
            time.sleep(60)
            try:
                if self.driver and self.is_logged_in:
                    # Execute a simple script to keep the session active
                    self.driver.execute_script("return true;")
                    logger.debug(f"[HEARTBEAT] Signal sent for {self.email}")
                elif self.driver and not self.is_logged_in:
                    logger.warning(f"[HEARTBEAT] Session dead, attempting relogin")
                    self.login()
            except Exception as e:
                logger.warning(f"[HEARTBEAT] Failed: {e}")

    # --- Driver Management ----------------------------------------------------

    def _build_driver(self):
        """Build Chrome WebDriver"""
        options = Options()
        if Config.HEADLESS:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--window-size=1366,768")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        driver = webdriver.Chrome(options=options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        return driver

    def start(self):
        """Start the browser and log in"""
        logger.info(f"Starting browser agent for {self.email}...")
        self.running = True
        self.driver = self._build_driver()
        self.wait = WebDriverWait(self.driver, 20)
        self.login()
        
        # Start heartbeat
        self.heartbeat_thread = threading.Thread(target=self.keep_alive_heartbeat, daemon=True)
        self.heartbeat_thread.start()

    def stop(self):
        """Close the browser"""
        self.running = False
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
        self.is_logged_in = False
        logger.info(f"Browser agent for {self.email} stopped.")

    # --- Authentication -------------------------------------------------------

    def login(self) -> bool:
        """Log in to WritersLabs"""
        try:
            logger.info(f"Logging in {self.email}...")
            self.driver.get(Config.WL_URL)
            time.sleep(2)

            # Check if already logged in
            if "/orders" in self.driver.current_url:
                self.is_logged_in = True
                return True

            # Click Login button if present
            try:
                login_btn = self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "Login")))
                login_btn.click()
                time.sleep(1)
            except:
                pass

            email_field = self.wait.until(EC.visibility_of_element_located((By.ID, "login_email")))
            email_field.clear()
            email_field.send_keys(self.email)

            pass_field = self.driver.find_element(By.ID, "login_password")
            pass_field.clear()
            pass_field.send_keys(self.password)

            submit_btn = self.driver.find_element(By.ID, "login_Login")
            submit_btn.click()
            time.sleep(3)

            if "/orders" in self.driver.current_url or "Available Orders" in self.driver.page_source:
                self.is_logged_in = True
                logger.info(f"Login successful for {self.email}.")
                return True
            else:
                logger.error(f"Login failed for {self.email}")
                return False

        except Exception as e:
            logger.error(f"Login error for {self.email}: {e}")
            return False

    def ensure_logged_in(self) -> bool:
        """Check session validity and re-login if needed"""
        try:
            if "Login" in self.driver.page_source and "/orders" not in self.driver.current_url:
                logger.warning(f"Session expired for {self.email}, re-logging in...")
                return self.login()
            return True
        except:
            return self.login()

    # --- Order Scanning -------------------------------------------------------

    def get_available_orders(self) -> list:
        """Scrape available orders from the dashboard"""
        try:
            self.driver.get(Config.ORDERS_URL)
            time.sleep(3)
            
            # Click "Available Orders" tab
            try:
                tabs = self.driver.find_elements(By.CSS_SELECTOR, "ul.nav-tabs li a")
                for tab in tabs:
                    if "Available" in tab.text:
                        tab.click()
                        time.sleep(2)
                        break
            except:
                pass

            # Click "ALL" button to show all orders
            try:
                all_btn = self.driver.find_element(By.XPATH, "//a[contains(text(), 'ALL')]")
                self.driver.execute_script("arguments[0].click();", all_btn)
                time.sleep(2)
            except:
                pass

            rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr")
            orders = []
            
            for row in rows:
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if len(cells) < 3: continue
                    
                    order_link = row.find_element(By.CSS_SELECTOR, "a[href*='/order/']")
                    order_id = re.search(r'/order/(\d+)', order_link.get_attribute("href")).group(1)
                    
                    orders.append({
                        'order_id': order_id,
                        'topic': order_link.text.strip(),
                        'price': cells[3].text.strip() if len(cells) > 3 else "N/A",
                        'deadline': cells[4].text.strip() if len(cells) > 4 else "N/A"
                    })
                except:
                    continue
            
            return orders
        except Exception as e:
            logger.error(f"Error scanning orders: {e}")
            return []

    # --- Bidding --------------------------------------------------------------

    def place_bid(self, order_id: str) -> bool:
        """Place a bid on an order"""
        try:
            logger.info(f"Attempting to bid on order {order_id}...")
            self.driver.get(f"{Config.WL_URL}/order/{order_id}")
            time.sleep(2)

            # Check if already applied
            if "You have already applied" in self.driver.page_source:
                logger.info(f"Already applied to order {order_id}")
                return True

            # Robust Take Order button detection
            take_btn = None
            selectors = [
                "a[data-target='#modal-take']",
                "a.modal-btn.green",
                "a.btn-success",
                "//a[contains(text(), 'Take Order')]"
            ]
            
            for sel in selectors:
                try:
                    if sel.startswith("//"):
                        take_btn = self.driver.find_element(By.XPATH, sel)
                    else:
                        take_btn = self.driver.find_element(By.CSS_SELECTOR, sel)
                    if take_btn and take_btn.is_displayed(): break
                except:
                    continue

            if not take_btn:
                logger.warning(f"Take Order button not found for {order_id}")
                return False

            self.driver.execute_script("arguments[0].click();", take_btn)
            time.sleep(2)

            # Fill bid message
            try:
                textarea = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "textarea[name='content'], #modal-take textarea")))
                msg = Config.get_bid_message(order_id)
                textarea.clear()
                textarea.send_keys(msg)
                
                # Check agreement checkbox
                try:
                    checkbox = self.driver.find_element(By.CSS_SELECTOR, "input[type='checkbox'], #agreement")
                    if not checkbox.is_selected():
                        self.driver.execute_script("arguments[0].click();", checkbox)
                except:
                    pass
                
                # Submit
                submit_btn = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit'], input[type='submit']")
                submit_btn.click()
                time.sleep(3)
                
                if "Your request is processing" in self.driver.page_source or "Applied" in self.driver.page_source:
                    logger.info(f"SUCCESS: Bid placed on {order_id}")
                    self.bid_count += 1
                    db.log_bid_attempt(order_id, 'bid', True, account_id=self.account_id)
                    return True
                
            except Exception as e:
                logger.error(f"Form filling error for {order_id}: {e}")
            
            return False
        except Exception as e:
            logger.error(f"Bidding error for {order_id}: {e}")
            return False

    # --- Confirmation ---------------------------------------------------------

    def check_and_confirm_pending(self):
        """Check for orders in Confirmation Pending tab"""
        try:
            self.driver.get(f"{Config.WL_URL}/orders/taken?status=41")
            time.sleep(2)
            
            confirm_btns = self.driver.find_elements(By.XPATH, "//a[contains(text(), 'Confirm')]")
            for btn in confirm_btns:
                try:
                    order_id = re.search(r'/confirm/(\d+)', btn.get_attribute("href")).group(1)
                    btn.click()
                    time.sleep(2)
                    logger.info(f"Order {order_id} confirmed!")
                    self.confirm_count += 1
                    db.update_order_status(order_id, 'confirmed', confirmed_time=datetime.now(), account_id=self.account_id)
                except:
                    continue
        except Exception as e:
            logger.error(f"Confirmation check error: {e}")

    def get_stats(self) -> dict:
        """Return statistics for this account"""
        return {
            'email': self.email,
            'bids_placed': self.bid_count,
            'orders_confirmed': self.confirm_count,
            'is_alive': self.is_logged_in
        }
