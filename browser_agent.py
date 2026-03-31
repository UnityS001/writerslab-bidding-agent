"""
WritersLab Bidding Agent - Browser Automation Module
Handles login, order detection, bidding, and confirmation via Selenium.
"""

import time
import logging
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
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
    Manages a persistent Chromium session, handles login/session renewal,
    scans available orders, places bids, and confirms assignments.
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

    # ─── Driver Management ────────────────────────────────────────────────────

    def _build_driver(self) -> webdriver.Chrome:
        """Build and return a configured Chrome WebDriver instance."""
        options = Options()
        if Config.HEADLESS:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--window-size=1366,768")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-infobars")
        options.add_argument("--log-level=3")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        driver = webdriver.Chrome(options=options)
        driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        return driver

    def start(self):
        """Start the browser and log in."""
        logger.info("Starting browser agent...")
        self.driver = self._build_driver()
        self.wait = WebDriverWait(self.driver, 20)
        self.login()

    def stop(self):
        """Gracefully close the browser."""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
        self.is_logged_in = False
        logger.info("Browser agent stopped.")

    def restart(self):
        """Restart the browser session."""
        logger.warning("Restarting browser session...")
        self.stop()
        time.sleep(3)
        self.start()

    # ─── Authentication ───────────────────────────────────────────────────────

    def login(self) -> bool:
        """Log in to WritersLabs.com and verify the session."""
        try:
            logger.info("Navigating to WritersLabs login page...")
            self.driver.get(Config.WL_URL)
            time.sleep(2)

            # Click Login button to open the modal
            login_btn = self.wait.until(
                EC.element_to_be_clickable((By.LINK_TEXT, "Login"))
            )
            login_btn.click()
            time.sleep(1)

            # Fill email
            email_field = self.wait.until(
                EC.visibility_of_element_located((By.ID, "login_email"))
            )
            email_field.clear()
            email_field.send_keys(self.email)

            # Fill password
            pass_field = self.driver.find_element(By.ID, "login_password")
            pass_field.clear()
            pass_field.send_keys(self.password)

            # Click LOGIN
            submit_btn = self.driver.find_element(By.ID, "login_Login")
            submit_btn.click()
            time.sleep(3)

            # Verify login by checking for the orders page
            if "/orders" in self.driver.current_url or "Available Orders" in self.driver.page_source:
                self.is_logged_in = True
                logger.info("Login successful.")
                db.log_agent_event("LOGIN", "Successfully logged in to WritersLabs.")
                return True
            else:
                logger.error("Login failed — unexpected page after login.")
                db.log_agent_event("LOGIN_FAILED", "Login failed — unexpected redirect.")
                return False

        except Exception as e:
            logger.error(f"Login error: {e}")
            db.log_agent_event("LOGIN_ERROR", str(e))
            return False

    def ensure_logged_in(self) -> bool:
        """Check session validity and re-login if needed."""
        try:
            self.driver.get(Config.ORDERS_URL)
            time.sleep(2)
            if "Login" in self.driver.page_source and "/orders" not in self.driver.current_url:
                logger.warning("Session expired, re-logging in...")
                self.is_logged_in = False
                return self.login()
            return True
        except WebDriverException:
            return self.login()

    # ─── Order Scanning ───────────────────────────────────────────────────────

    def refresh_available_orders(self):
        """Navigate to the Available Orders tab and refresh the page."""
        self.driver.get(Config.ORDERS_URL)
        time.sleep(2)

    def get_available_orders(self) -> list:
        """
        Scrape all available orders from the orders table.
        Returns a list of order dicts with basic metadata.
        """
        try:
            self.driver.get(Config.ORDERS_URL)
            time.sleep(2)

            # Check if there are any orders
            page_source = self.driver.page_source
            if "No any orders were found" in page_source:
                return []

            rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr")
            orders = []

            for row in rows:
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if len(cells) < 6:
                        continue

                    # Extract order link and ID
                    order_link_el = cells[0].find_elements(By.TAG_NAME, "a")
                    if not order_link_el:
                        continue

                    order_href = order_link_el[0].get_attribute("href") or ""
                    order_id_match = re.search(r'/order/(\d+)', order_href)
                    if not order_id_match:
                        # Try getting from text
                        raw_id = cells[0].text.strip().replace('#', '')
                        if not raw_id.isdigit():
                            continue
                        order_id = raw_id
                    else:
                        order_id = order_id_match.group(1)

                    topic = cells[1].text.strip() if len(cells) > 1 else "Writer's choice"
                    discipline = cells[2].text.strip() if len(cells) > 2 else ""
                    academic_level = cells[3].text.strip() if len(cells) > 3 else ""
                    pages_text = cells[4].text.strip() if len(cells) > 4 else "0"
                    deadline_text = cells[5].text.strip() if len(cells) > 5 else ""
                    price_text = cells[6].text.strip() if len(cells) > 6 else "0"

                    # Parse pages
                    pages = int(re.search(r'\d+', pages_text).group()) if re.search(r'\d+', pages_text) else 0

                    # Parse price
                    price_match = re.search(r'[\d.]+', price_text.replace(',', ''))
                    price = float(price_match.group()) if price_match else 0.0

                    orders.append({
                        'order_id': order_id,
                        'topic': topic,
                        'discipline': discipline,
                        'academic_level': academic_level,
                        'pages': pages,
                        'time_left': deadline_text,
                        'price': price,
                        'order_url': f"{Config.WL_URL}/order/{order_id}",
                    })

                except StaleElementReferenceException:
                    continue
                except Exception as e:
                    logger.debug(f"Error parsing order row: {e}")
                    continue

            logger.info(f"Found {len(orders)} available orders.")
            return orders

        except Exception as e:
            logger.error(f"Error fetching available orders: {e}")
            return []

    def get_order_details(self, order_id: str) -> dict:
        """
        Navigate to an individual order page and scrape full details.
        Returns a comprehensive order dict.
        """
        try:
            url = f"{Config.WL_URL}/order/{order_id}"
            self.driver.get(url)
            time.sleep(1.5)

            details = {
                'order_id': order_id,
                'order_type': '',
                'subject': '',
                'topic': "Writer's choice",
                'style': '',
                'pages': 0,
                'word_count': 0,
                'extra_features': '',
                'instructions': '',
                'price': 0.0,
                'deadline': None,
                'time_left': '',
                'academic_level': '',
                'discipline': '',
                'status': 'available',
            }

            source = self.driver.page_source

            # Parse the details table
            try:
                rows = self.driver.find_elements(By.CSS_SELECTOR, "table.order-details tr, .order-info tr")
                for row in rows:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if len(cells) >= 2:
                        label = cells[0].text.strip().rstrip(':').lower()
                        value = cells[1].text.strip()
                        if 'academic level' in label:
                            details['academic_level'] = value
                        elif 'type' in label:
                            details['order_type'] = value
                        elif 'subject' in label or 'discipline' in label:
                            details['subject'] = value
                            details['discipline'] = value
                        elif 'topic' in label:
                            details['topic'] = value
                        elif 'style' in label:
                            details['style'] = value
                        elif 'number of pages' in label or 'pages' in label:
                            pm = re.search(r'(\d+)\s*Pages?', value, re.IGNORECASE)
                            if pm:
                                details['pages'] = int(pm.group(1))
                            wm = re.search(r'(\d+)\s*Words?', value, re.IGNORECASE)
                            if wm:
                                details['word_count'] = int(wm.group(1))
                        elif 'extra' in label or 'feature' in label:
                            details['extra_features'] = value
            except Exception:
                pass

            # Parse price from CPP badge
            price_match = re.search(r'\$\s*([\d.]+)', source)
            if price_match:
                details['price'] = float(price_match.group(1))

            # Parse deadline
            deadline_match = re.search(r'Deadline[:\s]+([\d]{4}-[\d]{2}-[\d]{2}\s+[\d]{2}:[\d]{2})', source)
            if deadline_match:
                try:
                    details['deadline'] = datetime.strptime(deadline_match.group(1), '%Y-%m-%d %H:%M')
                except Exception:
                    pass

            # Parse time left
            time_left_match = re.search(r'(\d+d\s*\d+h\s*\d+m)', source)
            if time_left_match:
                details['time_left'] = time_left_match.group(1)

            # Parse instructions
            try:
                instr_el = self.driver.find_element(
                    By.XPATH,
                    "//h3[contains(text(),'Order instructions')]/following-sibling::*[1] | "
                    "//*[contains(@class,'order-instructions')]"
                )
                instr_text = instr_el.text.strip()
                if instr_text and 'not found' not in instr_text.lower():
                    details['instructions'] = instr_text
            except Exception:
                pass

            return details

        except Exception as e:
            logger.error(f"Error getting order details for {order_id}: {e}")
            return None

    # ─── Bidding ──────────────────────────────────────────────────────────────

    def place_bid(self, order_id: str) -> bool:
        """
        Place a bid on an available order.
        Opens the Take Order modal, fills in the bid message, and submits.
        Returns True on success.
        """
        try:
            url = f"{Config.WL_URL}/order/{order_id}"
            self.driver.get(url)
            time.sleep(1.5)

            # Check if already applied
            if "Your request is processing" in self.driver.page_source:
                logger.info(f"Order {order_id} — already applied.")
                return True

            # Check if Take Order button exists
            take_btns = self.driver.find_elements(
                By.CSS_SELECTOR, "a.modal-btn.green.alone, a[data-content='#modal-take']"
            )
            if not take_btns:
                logger.warning(f"Order {order_id} — no Take Order button found.")
                return False

            # Click Take Order button to open modal
            take_btns[0].click()
            time.sleep(1)

            # Fill bid message in the textarea
            try:
                textarea = self.wait.until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, "#modal-take textarea[name='text']"))
                )
                bid_message = Config.get_bid_message(order_id)
                textarea.clear()
                textarea.send_keys(bid_message)
                time.sleep(0.5)
            except TimeoutException:
                logger.warning(f"Order {order_id} — textarea not found in modal.")
                return False

            # Check the access_materials checkbox if present
            try:
                checkbox = self.driver.find_element(
                    By.CSS_SELECTOR, "#modal-take input[name='access_materials']"
                )
                if not checkbox.is_selected():
                    # Click the styled checkbox wrapper
                    styled = self.driver.find_element(
                        By.CSS_SELECTOR, "#modal-take .jq-checkbox"
                    )
                    styled.click()
                    time.sleep(0.3)
            except NoSuchElementException:
                pass

            # Submit the form
            submit_btn = self.driver.find_element(
                By.CSS_SELECTOR, "#modal-take input[type='submit'], #modal-take button[type='submit']"
            )
            submit_btn.click()
            time.sleep(2)

            # Verify bid was placed
            page_source = self.driver.page_source
            if ("Your request is processing" in page_source or
                    "Applied Orders" in page_source or
                    "wait for the confirmation" in page_source):
                logger.info(f"Bid placed successfully on order {order_id}.")
                self.bid_count += 1
                db.log_bid_attempt(order_id, 'bid', True)
                db.update_order_status(
                    order_id, 'bid_placed',
                    bid_message=bid_message,
                    bid_time=datetime.now(),
                    account_id=self.account_id
                )
                return True
            else:
                error_el = self.driver.find_elements(By.CSS_SELECTOR, ".modal-error, .alert-danger")
                error_msg = error_el[0].text.strip() if error_el else "Unknown error"
                logger.warning(f"Bid on {order_id} may have failed: {error_msg}")
                db.log_bid_attempt(order_id, 'bid', False, error_msg)
                return False

        except Exception as e:
            logger.error(f"Error placing bid on order {order_id}: {e}")
            db.log_bid_attempt(order_id, 'bid', False, str(e))
            return False

    # ─── Confirmation ─────────────────────────────────────────────────────────

    def get_confirmation_pending_orders(self) -> list:
        """
        Check the Confirmation Pending tab and return a list of order IDs
        that are awaiting writer confirmation.
        """
        try:
            self.driver.get(Config.CONFIRMATION_PENDING_URL)
            time.sleep(2)

            if "No any orders were found" in self.driver.page_source:
                return []

            rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr")
            pending = []

            for row in rows:
                try:
                    links = row.find_elements(By.TAG_NAME, "a")
                    for link in links:
                        href = link.get_attribute("href") or ""
                        m = re.search(r'/order/(\d+)', href)
                        if m:
                            pending.append(m.group(1))
                            break
                except Exception:
                    continue

            logger.info(f"Found {len(pending)} confirmation-pending orders.")
            return list(set(pending))

        except Exception as e:
            logger.error(f"Error checking confirmation pending: {e}")
            return []

    def confirm_order(self, order_id: str) -> bool:
        """
        Confirm an order that is in the Confirmation Pending state.
        Navigates to the order page and clicks the Confirm Order button.
        Returns True on success.
        """
        try:
            url = f"{Config.WL_URL}/order/{order_id}"
            self.driver.get(url)
            time.sleep(1.5)

            # Look for the Confirm Order button
            confirm_btns = self.driver.find_elements(
                By.CSS_SELECTOR,
                "a.order-confirm-btn, a[href*='/applicant/confirm/']"
            )

            if not confirm_btns:
                # Try direct URL
                confirm_url = f"{Config.WL_URL}/applicant/confirm/{order_id}"
                self.driver.get(confirm_url)
                time.sleep(2)
                if "confirmed" in self.driver.page_source.lower() or \
                   "current" in self.driver.current_url.lower():
                    logger.info(f"Order {order_id} confirmed via direct URL.")
                    self._post_confirm(order_id)
                    return True
                return False

            confirm_btns[0].click()
            time.sleep(2)

            # Verify confirmation
            page_source = self.driver.page_source
            current_url = self.driver.current_url
            if ("confirmed" in page_source.lower() or
                    "current" in current_url.lower() or
                    "status=2" in current_url):
                logger.info(f"Order {order_id} confirmed successfully.")
                self._post_confirm(order_id)
                return True
            else:
                logger.warning(f"Order {order_id} confirmation uncertain.")
                db.log_bid_attempt(order_id, 'confirm', False, "Confirmation uncertain")
                return False

        except Exception as e:
            logger.error(f"Error confirming order {order_id}: {e}")
            db.log_bid_attempt(order_id, 'confirm', False, str(e))
            return False

    def _post_confirm(self, order_id: str):
        """Update DB and log after successful confirmation."""
        db.log_bid_attempt(order_id, 'confirm', True)
        db.update_order_status(order_id, 'confirmed', confirmed_time=datetime.now(), account_id=self.account_id)
        self.confirm_count += 1

    # ─── Current Orders ───────────────────────────────────────────────────────

    def get_current_orders(self) -> list:
        """Return a list of order IDs currently in the Current Orders tab."""
        try:
            self.driver.get(Config.CURRENT_ORDERS_URL)
            time.sleep(2)

            if "No any orders were found" in self.driver.page_source:
                return []

            rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr")
            current = []

            for row in rows:
                try:
                    links = row.find_elements(By.TAG_NAME, "a")
                    for link in links:
                        href = link.get_attribute("href") or ""
                        m = re.search(r'/order/(\d+)', href)
                        if m:
                            current.append(m.group(1))
                            break
                except Exception:
                    continue

            return list(set(current))

        except Exception as e:
            logger.error(f"Error checking current orders: {e}")
            return []

    # ─── Session Health ───────────────────────────────────────────────────────

    def is_session_alive(self) -> bool:
        """Check if the browser session is still alive and logged in."""
        try:
            title = self.driver.title
            return bool(title) and "Login" not in title
        except Exception:
            return False

    def get_stats(self) -> dict:
        """Return agent runtime statistics."""
        return {
            'bids_placed': self.bid_count,
            'orders_confirmed': self.confirm_count,
            'session_alive': self.is_session_alive(),
        }
