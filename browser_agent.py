"""
WritersLab Bidding Agent - Browser Automation Module
Handles login, order detection, bidding, and confirmation via Selenium.
"""

import time
import logging
import re
import threading
import random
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
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-gpu")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36")
        
        driver = webdriver.Chrome(options=options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        return driver

    def start(self):
        """Start the browser and log in"""
        logger.info(f"Starting browser agent for {self.email}...")
        self.running = True
        self.driver = self._build_driver()
        self.wait = WebDriverWait(self.driver, 20)
        success = self.login()
        
        if success:
            logger.info(f"✅ Browser agent started successfully for {self.email}")
            # Start heartbeat thread to keep session alive
            self.heartbeat_thread = threading.Thread(target=self._keep_alive, daemon=True)
            self.heartbeat_thread.start()
        else:
            logger.error(f"❌ Failed to start browser agent for {self.email}")
        
        return success
    
    def _keep_alive(self):
        """Background thread to keep the browser session alive"""
        while self.running:
            time.sleep(60)
            try:
                if self.driver and self.is_logged_in:
                    # Simple ping to keep session alive
                    self.driver.execute_script("return true;")
                    logger.debug(f"💓 Heartbeat sent for {self.email}")
                elif self.driver and not self.is_logged_in:
                    logger.warning(f"Session lost for {self.email}, attempting relogin...")
                    self.login()
            except Exception as e:
                logger.debug(f"Heartbeat error: {e}")

    def stop(self):
        """Close the browser"""
        self.running = False
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
        self.is_logged_in = False
        logger.info(f"Browser agent stopped for {self.email}.")

    # --- Authentication -------------------------------------------------------

    def login(self) -> bool:
        """Log in to WritersLabs"""
        try:
            logger.info(f"Navigating to WritersLabs login page for {self.email}...")
            self.driver.get(Config.WL_URL)
            time.sleep(3)

            # Check if already logged in
            if "/orders" in self.driver.current_url:
                self.is_logged_in = True
                return True

            # Click Login button if present on landing page
            try:
                login_btn = self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "Login")))
                login_btn.click()
                time.sleep(2)
            except:
                pass

            # Fill email
            email_field = self.wait.until(EC.visibility_of_element_located((By.ID, "login_email")))
            email_field.clear()
            email_field.send_keys(self.email)

            # Fill password
            pass_field = self.driver.find_element(By.ID, "login_password")
            pass_field.clear()
            pass_field.send_keys(self.password)

            # Click LOGIN
            submit_btn = self.driver.find_element(By.ID, "login_Login")
            submit_btn.click()
            time.sleep(5)

            # Verify login
            if "/orders" in self.driver.current_url or "Available Orders" in self.driver.page_source:
                self.is_logged_in = True
                logger.info(f"✅ Login successful for {self.email}")
                return True
            else:
                logger.error(f"Login failed for {self.email}")
                return False

        except Exception as e:
            logger.error(f"Login error for {self.email}: {e}")
            return False

    def ensure_logged_in(self) -> bool:
        """Check and re-login if needed"""
        try:
            if not self.is_logged_in or "/orders" not in self.driver.current_url:
                return self.login()
            return True
        except:
            return self.login()

    # --- Order Scanning -------------------------------------------------------

    def get_available_orders(self) -> list:
        """Get available orders from the orders page with enhanced detection"""
        try:
            self.driver.get(Config.ORDERS_URL)
            time.sleep(3)
            
            # Click Available Orders tab
            try:
                available_tab = self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "Available Orders")))
                available_tab.click()
                time.sleep(2)
            except:
                pass
            
            # Click ALL button to show all available orders
            self._click_all_button()
            
            # Find all order rows
            rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr")
            orders = []
            
            for row in rows:
                try:
                    # Find order link/ID
                    order_link = None
                    links = row.find_elements(By.TAG_NAME, "a")
                    for link in links:
                        href = link.get_attribute("href") or ""
                        if "/order/" in href:
                            order_link = link
                            break
                    
                    if not order_link:
                        continue
                    
                    order_href = order_link.get_attribute("href")
                    order_id_match = re.search(r'/order/(\d+)', order_href)
                    if not order_id_match:
                        continue
                    
                    order_id = order_id_match.group(1)
                    
                    # Extract details from cells
                    cells = row.find_elements(By.TAG_NAME, "td")
                    price = 0.0
                    if len(cells) >= 7:
                        price_text = cells[6].text.strip()
                        price_match = re.search(r'[\d.]+', price_text.replace(',', ''))
                        price = float(price_match.group()) if price_match else 0.0
                    
                    discipline = cells[2].text.strip() if len(cells) >= 3 else ""
                    pages = 0
                    if len(cells) >= 5:
                        pages_match = re.search(r'(\d+)', cells[4].text)
                        pages = int(pages_match.group(1)) if pages_match else 0
                    
                    orders.append({
                        'order_id': order_id,
                        'price': price,
                        'discipline': discipline,
                        'pages': pages,
                        'topic': cells[1].text.strip() if len(cells) >= 2 else ""
                    })
                    
                except Exception as e:
                    continue
            
            return orders
            
        except Exception as e:
            logger.error(f"Error getting orders: {e}")
            return []

    def _click_all_button(self):
        """Helper to find and click the 'ALL' button for orders"""
        try:
            selectors = [
                "//button[contains(text(), 'ALL')]",
                "//a[contains(text(), 'ALL')]",
                ".all-btn",
                ".btn-all",
                "[data-filter='all']"
            ]
            for sel in selectors:
                try:
                    if sel.startswith("//"):
                        btn = self.driver.find_element(By.XPATH, sel)
                    else:
                        btn = self.driver.find_element(By.CSS_SELECTOR, sel)
                    
                    if btn and btn.is_displayed():
                        self.driver.execute_script("arguments[0].click();", btn)
                        time.sleep(2)
                        return
                except:
                    continue
        except:
            pass

    # --- Bidding Methods ------------------------------------------------------

    def place_bid(self, order_id: str) -> bool:
        """Place a bid on an order with robust UI interaction"""
        try:
            url = f"{Config.WL_URL}/order/{order_id}"
            logger.info(f"[{self.email}] Processing order #{order_id}...")
            self.driver.get(url)
            time.sleep(2)
            
            # 1. Check if already applied
            page_source = self.driver.page_source
            if any(msg in page_source for msg in ["Your request is processing", "You have already applied"]):
                logger.info(f"[{self.email}] Order {order_id} - already applied")
                return True
            
            # 2. Find "Take Order" / "Bid" button
            take_btn = self._find_take_button()
            if not take_btn:
                logger.warning(f"[{self.email}] No Take Order button found for order #{order_id}")
                return False
            
            # 3. Click to open modal
            self.driver.execute_script("arguments[0].scrollIntoView(true);", take_btn)
            time.sleep(0.5)
            self.driver.execute_script("arguments[0].click();", take_btn)
            logger.info(f"[{self.email}] Clicked Take Order button")
            
            # 4. Wait for Modal and Fill
            try:
                # Wait for textarea
                textarea = self.wait.until(EC.presence_of_element_located((
                    By.CSS_SELECTOR, "#take_message, #modal-take textarea, .modal textarea"
                )))
                
                # Write bid message
                bid_message = self._generate_bid_message(order_id)
                textarea.clear()
                textarea.send_keys(bid_message)
                time.sleep(0.5)
                
                # 5. Handle Agreement Checkbox (Crucial!)
                self._handle_agreement_checkbox()
                
                # 6. Submit
                submit_btn = self._find_submit_button()
                if submit_btn:
                    self.driver.execute_script("arguments[0].click();", submit_btn)
                    logger.info(f"[{self.email}] Submitted bid for #{order_id}")
                    time.sleep(3)
                    
                    # Verify
                    if "Your request is processing" in self.driver.page_source:
                        self.bid_count += 1
                        return True
                
            except TimeoutException:
                logger.error(f"[{self.email}] Timeout waiting for bid modal for #{order_id}")
            
            return False
                
        except Exception as e:
            logger.error(f"[{self.email}] Error placing bid on {order_id}: {e}")
            return False

    def _find_take_button(self):
        """Find the Take Order button using various selectors"""
        selectors = [
            (By.CSS_SELECTOR, "a[data-target='#modal-take']"),
            (By.CSS_SELECTOR, "a[data-content='#modal-take']"),
            (By.CSS_SELECTOR, "a.modal-btn.green"),
            (By.CSS_SELECTOR, "a.btn-success"),
            (By.XPATH, "//a[contains(text(), 'Take Order')]"),
            (By.XPATH, "//button[contains(text(), 'Take Order')]")
        ]
        for by, sel in selectors:
            try:
                btn = self.driver.find_element(by, sel)
                if btn and btn.is_displayed():
                    return btn
            except:
                continue
        return None

    def _handle_agreement_checkbox(self):
        """Find and check the agreement checkbox in the modal"""
        try:
            checkboxes = self.driver.find_elements(By.CSS_SELECTOR, "input[type='checkbox'][name='agreement'], #agreement, .modal input[type='checkbox']")
            for cb in checkboxes:
                if not cb.is_selected():
                    self.driver.execute_script("arguments[0].click();", cb)
                    # Trigger change event for reactive sites
                    self.driver.execute_script("arguments[0].dispatchEvent(new Event('change'));", cb)
        except:
            pass

    def _find_submit_button(self):
        """Find the submit button inside the modal"""
        selectors = [
            (By.CSS_SELECTOR, "#modal-take input[type='submit']"),
            (By.CSS_SELECTOR, "#modal-take button[type='submit']"),
            (By.CSS_SELECTOR, ".modal-footer .btn-success"),
            (By.XPATH, "//input[@value='Take Order']"),
            (By.XPATH, "//button[contains(text(), 'Submit')]")
        ]
        for by, sel in selectors:
            try:
                btn = self.driver.find_element(by, sel)
                if btn and btn.is_displayed():
                    return btn
            except:
                continue
        return None

    def _generate_bid_message(self, order_id):
        """Generate a creative and professional bid message"""
        templates = [
            "I am highly interested in this task. I have extensive experience in this field and can deliver high-quality work within the deadline.",
            "Ready to start immediately. I guarantee professional results, original content, and strict adherence to all instructions.",
            "I have handled similar tasks before with excellent results. I will ensure your requirements are met with precision and quality.",
            "Professional writer here. I am confident in my ability to deliver an outstanding piece for this order on time.",
            "I have the expertise needed for this discipline. Looking forward to providing you with high-quality, plagiarism-free work."
        ]
        return random.choice(templates)

    def check_and_confirm_pending(self):
        """Check for and confirm any pending orders"""
        try:
            self.driver.get(Config.CONFIRMATION_PENDING_URL)
            time.sleep(2)
            
            confirm_btns = self.driver.find_elements(By.CSS_SELECTOR, "a.btn-success[href*='/confirm/'], .confirm-btn")
            for btn in confirm_btns:
                try:
                    order_id = re.search(r'/confirm/(\d+)', btn.get_attribute("href")).group(1)
                    self.driver.execute_script("arguments[0].click();", btn)
                    # Handle potential JS confirmation
                    try:
                        self.driver.switch_to.alert.accept()
                    except:
                        pass
                    
                    logger.info(f"[{self.email}] Confirmed order #{order_id}")
                    db.update_order_status(order_id, 'confirmed', self.account_id, confirmed_time=datetime.now())
                    self.confirm_count += 1
                except:
                    continue
        except Exception as e:
            logger.error(f"[{self.email}] Error in confirmation check: {e}")

    def is_session_alive(self) -> bool:
        try:
            self.driver.current_url
            return True
        except:
            return False
