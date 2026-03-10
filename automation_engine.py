"""
Powerful Non-Stop Message Sending Engine
Developer: Darkstar Boii Sahiil
Features: Auto-restart, Fault Tolerance, Multi-threading, Health Monitoring
"""

import time
import threading
import traceback
import signal
import sys
import os
import json
from datetime import datetime
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import (
    WebDriverException, 
    TimeoutException, 
    NoSuchElementException,
    SessionNotCreatedException,
    InvalidSessionIdException
)
import database as db

# Global state management
class AutomationEngine:
    """Powerful automation engine with auto-restart and fault tolerance"""
    
    def __init__(self, user_id):
        self.user_id = user_id
        self.running = False
        self.message_count = 0
        self.logs = []
        self.message_rotation_index = 0
        self.driver = None
        self.restart_count = 0
        self.max_restarts = 999999  # Unlimited restarts
        self.restart_delay = 5  # seconds between restarts
        self.health_check_interval = 30  # seconds
        self.last_message_time = None
        self.max_idle_time = 120  # Max seconds without successful message
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.config = None
        self.process_id = f"AUTO-{user_id}"
        self.browser_retry_count = 0
        self.max_browser_retries = 10
        
    def log(self, message, level="INFO"):
        """Thread-safe logging"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        formatted_msg = f"[{timestamp}] [{level}] {message}"
        with self.lock:
            self.logs.append(formatted_msg)
            # Keep only last 500 logs
            if len(self.logs) > 500:
                self.logs = self.logs[-500:]
        print(formatted_msg)
    
    def get_config(self):
        """Get user configuration from database"""
        try:
            self.config = db.get_user_config(self.user_id)
            return self.config
        except Exception as e:
            self.log(f"Failed to get config: {e}", "ERROR")
            return None
    
    def setup_browser(self):
        """Setup Chrome browser with multiple fallback options"""
        self.log("Setting up Chrome browser...")
        
        chrome_options = Options()
        chrome_options.add_argument('--headless=new')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-setuid-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--disable-extensions')
        chrome_options.add_argument('--disable-software-rasterizer')
        chrome_options.add_argument('--disable-web-security')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36')
        chrome_options.add_argument('--lang=en-US')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option('excludeSwitches', ['enable-automation'])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Find chromium binary
        chromium_paths = [
            '/usr/bin/chromium',
            '/usr/bin/chromium-browser',
            '/usr/bin/google-chrome',
            '/usr/bin/chrome',
            '/usr/local/bin/chromium'
        ]
        
        for path in chromium_paths:
            if Path(path).exists():
                chrome_options.binary_location = path
                self.log(f"Found Chromium at: {path}")
                break
        
        # Find chromedriver
        driver_paths = [
            '/usr/bin/chromedriver',
            '/usr/local/bin/chromedriver',
            '/usr/lib/chromium/chromedriver'
        ]
        
        driver = None
        for attempt in range(self.max_browser_retries):
            try:
                for driver_path in driver_paths:
                    if Path(driver_path).exists():
                        service = Service(executable_path=driver_path)
                        driver = webdriver.Chrome(service=service, options=chrome_options)
                        self.log(f"Chrome started with driver: {driver_path}")
                        break
                
                if not driver:
                    driver = webdriver.Chrome(options=chrome_options)
                    self.log("Chrome started with default driver")
                
                driver.set_window_size(1920, 1080)
                self.browser_retry_count = 0  # Reset retry count on success
                return driver
                
            except SessionNotCreatedException as e:
                self.log(f"Browser session creation failed (attempt {attempt + 1}): {e}", "WARNING")
                self.browser_retry_count += 1
                time.sleep(2)
            except WebDriverException as e:
                self.log(f"WebDriver error (attempt {attempt + 1}): {e}", "WARNING")
                self.browser_retry_count += 1
                time.sleep(2)
            except Exception as e:
                self.log(f"Unexpected browser error (attempt {attempt + 1}): {e}", "ERROR")
                self.browser_retry_count += 1
                time.sleep(2)
        
        self.log("Failed to setup browser after all attempts", "ERROR")
        return None
    
    def add_cookies(self, cookies_str):
        """Add cookies to the browser session"""
        if not cookies_str or not cookies_str.strip():
            return False
            
        self.log("Adding cookies...")
        cookie_array = cookies_str.split(';')
        added = 0
        
        for cookie in cookie_array:
            cookie_trimmed = cookie.strip()
            if cookie_trimmed:
                first_equal_index = cookie_trimmed.find('=')
                if first_equal_index > 0:
                    name = cookie_trimmed[:first_equal_index].strip()
                    value = cookie_trimmed[first_equal_index + 1:].strip()
                    try:
                        self.driver.add_cookie({
                            'name': name,
                            'value': value,
                            'domain': '.facebook.com',
                            'path': '/'
                        })
                        added += 1
                    except Exception as e:
                        self.log(f"Failed to add cookie {name}: {e}", "DEBUG")
        
        self.log(f"Added {added} cookies")
        return added > 0
    
    def find_message_input(self):
        """Find the message input field with multiple selectors"""
        self.log("Finding message input...")
        
        # Wait for page to load
        time.sleep(8)
        
        # Scroll to load any lazy elements
        try:
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(2)
        except:
            pass
        
        # Comprehensive selectors for message input
        selectors = [
            'div[contenteditable="true"][role="textbox"]',
            'div[contenteditable="true"][data-lexical-editor="true"]',
            'div[aria-label*="message" i][contenteditable="true"]',
            'div[aria-label*="Message" i][contenteditable="true"]',
            'div[contenteditable="true"][spellcheck="true"]',
            '[role="textbox"][contenteditable="true"]',
            'textarea[placeholder*="message" i]',
            'div[aria-placeholder*="message" i]',
            'div[data-placeholder*="message" i]',
            'div[contenteditable="true"]',
            'textarea',
        ]
        
        for idx, selector in enumerate(selectors):
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                
                for element in elements:
                    try:
                        # Check if element is visible and editable
                        is_displayed = element.is_displayed()
                        is_editable = self.driver.execute_script(
                            "return arguments[0].contentEditable === 'true' || arguments[0].tagName === 'TEXTAREA';",
                            element
                        )
                        
                        if is_displayed and is_editable:
                            # Try to focus
                            try:
                                element.click()
                                time.sleep(0.3)
                            except:
                                pass
                            
                            self.log(f"Found message input with selector #{idx + 1}")
                            return element
                            
                    except Exception:
                        continue
                        
            except Exception:
                continue
        
        self.log("Message input not found!", "WARNING")
        return None
    
    def send_message(self, message_input, message):
        """Send a single message with multiple fallback methods"""
        try:
            # Method 1: JavaScript injection
            self.driver.execute_script("""
                const element = arguments[0];
                const message = arguments[1];
                
                element.scrollIntoView({behavior: 'smooth', block: 'center'});
                element.focus();
                element.click();
                
                if (element.tagName === 'DIV') {
                    element.textContent = message;
                    element.innerHTML = message;
                } else {
                    element.value = message;
                }
                
                element.dispatchEvent(new Event('input', { bubbles: true }));
                element.dispatchEvent(new Event('change', { bubbles: true }));
                element.dispatchEvent(new InputEvent('input', { bubbles: true, data: message }));
            """, message_input, message)
            
            time.sleep(1)
            
            # Try to find and click send button
            send_buttons = self.driver.find_elements(By.CSS_SELECTOR, '[aria-label*="Send" i]:not([aria-label*="like" i])')
            button_clicked = False
            
            for btn in send_buttons:
                try:
                    if btn.is_displayed():
                        btn.click()
                        button_clicked = True
                        break
                except:
                    continue
            
            if not button_clicked:
                # Fallback: Press Enter key
                self.driver.execute_script("""
                    const element = arguments[0];
                    element.focus();
                    
                    const events = [
                        new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }),
                        new KeyboardEvent('keypress', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }),
                        new KeyboardEvent('keyup', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true })
                    ];
                    
                    events.forEach(event => element.dispatchEvent(event));
                """, message_input)
            
            return True
            
        except Exception as e:
            self.log(f"Send message error: {e}", "ERROR")
            return False
    
    def get_next_message(self, messages_list):
        """Get next message in rotation"""
        if not messages_list:
            return "Hello!"
        
        message = messages_list[self.message_rotation_index % len(messages_list)]
        self.message_rotation_index += 1
        return message
    
    def run_automation_cycle(self):
        """Run a single automation cycle"""
        self.driver = None
        
        try:
            # Get fresh config
            config = self.get_config()
            if not config:
                self.log("No configuration found!", "ERROR")
                return False
            
            if not config['chat_id']:
                self.log("No chat ID configured!", "ERROR")
                return False
            
            # Setup browser
            self.driver = self.setup_browser()
            if not self.driver:
                self.log("Failed to setup browser!", "ERROR")
                return False
            
            # Navigate to Facebook
            self.log("Navigating to Facebook...")
            self.driver.get('https://www.facebook.com/')
            time.sleep(8)
            
            # Add cookies
            if config['cookies']:
                self.add_cookies(config['cookies'])
            
            # Navigate to chat
            chat_id = config['chat_id'].strip()
            self.log(f"Opening conversation {chat_id}...")
            
            # Try e2ee URL first
            self.driver.get(f'https://www.facebook.com/messages/e2ee/t/{chat_id}')
            time.sleep(5)
            
            # Fallback to normal URL
            if '/messages/e2ee' not in self.driver.current_url and '/e2ee/t/' not in self.driver.current_url:
                self.driver.get(f'https://www.facebook.com/messages/t/{chat_id}')
            
            time.sleep(10)
            
            # Find message input
            message_input = self.find_message_input()
            if not message_input:
                self.log("Message input not found!", "ERROR")
                return False
            
            # Parse messages
            messages_list = [msg.strip() for msg in config['messages'].split('\n') if msg.strip()]
            if not messages_list:
                messages_list = ['Hello!']
            
            delay = int(config['delay'])
            self.log(f"Starting message loop with {len(messages_list)} messages, {delay}s delay")
            
            # Message sending loop
            while self.running and not self.stop_event.is_set():
                try:
                    # Get next message
                    base_message = self.get_next_message(messages_list)
                    
                    # Add prefix if configured
                    if config['name_prefix']:
                        message_to_send = f"{config['name_prefix']} {base_message}"
                    else:
                        message_to_send = base_message
                    
                    # Send message
                    if self.send_message(message_input, message_to_send):
                        self.message_count += 1
                        self.last_message_time = datetime.now()
                        self.log(f"✅ Message #{self.message_count} sent: &quot;{message_to_send[:40]}...&quot;")
                    else:
                        self.log("Failed to send message, will retry...", "WARNING")
                    
                    # Wait for delay
                    for _ in range(delay):
                        if not self.running or self.stop_event.is_set():
                            break
                        time.sleep(1)
                    
                    # Check if message input is still valid
                    try:
                        if not message_input.is_displayed():
                            self.log("Message input lost, refreshing...", "WARNING")
                            message_input = self.find_message_input()
                            if not message_input:
                                self.log("Could not recover message input!", "ERROR")
                                return False
                    except:
                        self.log("Message input stale, refreshing...", "WARNING")
                        message_input = self.find_message_input()
                        if not message_input:
                            self.log("Could not recover message input!", "ERROR")
                            return False
                            
                except InvalidSessionIdException:
                    self.log("Browser session lost!", "ERROR")
                    return False
                except Exception as e:
                    self.log(f"Message loop error: {e}", "ERROR")
                    time.sleep(5)
            
            return True
            
        except Exception as e:
            self.log(f"Automation cycle error: {e}", "ERROR")
            self.log(traceback.format_exc(), "DEBUG")
            return False
            
        finally:
            # Cleanup
            if self.driver:
                try:
                    self.driver.quit()
                    self.log("Browser closed")
                except:
                    pass
                self.driver = None
    
    def run(self):
        """Main run loop with auto-restart"""
        self.log("🚀 Automation engine started!")
        self.running = True
        db.set_automation_running(self.user_id, True)
        
        while self.running and not self.stop_event.is_set():
            try:
                self.log(f"Starting automation cycle (Restart #{self.restart_count})")
                
                success = self.run_automation_cycle()
                
                if not self.running or self.stop_event.is_set():
                    break
                
                if not success:
                    self.restart_count += 1
                    self.log(f"Cycle failed, restarting in {self.restart_delay}s... (Attempt #{self.restart_count})", "WARNING")
                else:
                    self.log("Cycle completed, restarting...", "INFO")
                    self.restart_count += 1
                
                # Wait before restart
                time.sleep(self.restart_delay)
                
            except KeyboardInterrupt:
                self.log("Keyboard interrupt received, stopping...")
                break
            except Exception as e:
                self.log(f"Unexpected error: {e}", "ERROR")
                self.restart_count += 1
                time.sleep(self.restart_delay)
        
        self.running = False
        db.set_automation_running(self.user_id, False)
        self.log(f"🛑 Automation engine stopped. Total messages: {self.message_count}")
    
    def stop(self):
        """Stop the automation"""
        self.log("Stop requested...")
        self.running = False
        self.stop_event.set()
        
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
    
    def get_status(self):
        """Get current status"""
        return {
            'running': self.running,
            'message_count': self.message_count,
            'restart_count': self.restart_count,
            'logs': self.logs[-50:],  # Last 50 logs
            'last_message_time': self.last_message_time.isoformat() if self.last_message_time else None
        }


# Global automation instances
_automation_instances = {}
_instance_lock = threading.Lock()


def start_automation(user_id):
    """Start automation for a user"""
    with _instance_lock:
        if user_id in _automation_instances and _automation_instances[user_id].running:
            return False, "Automation already running"
        
        engine = AutomationEngine(user_id)
        _automation_instances[user_id] = engine
        
        thread = threading.Thread(target=engine.run, daemon=True)
        thread.start()
        
        return True, "Automation started"


def stop_automation(user_id):
    """Stop automation for a user"""
    with _instance_lock:
        if user_id in _automation_instances:
            _automation_instances[user_id].stop()
            del _automation_instances[user_id]
            return True, "Automation stopped"
        return False, "No automation running"


def get_automation_status(user_id):
    """Get automation status for a user"""
    with _instance_lock:
        if user_id in _automation_instances:
            return _automation_instances[user_id].get_status()
        return None


def is_automation_running(user_id):
    """Check if automation is running for a user"""
    with _instance_lock:
        if user_id in _automation_instances:
            return _automation_instances[user_id].running
        return False


# Health check thread
def health_check_loop():
    """Background health check for all running automations"""
    while True:
        try:
            with _instance_lock:
                for user_id, engine in list(_automation_instances.items()):
                    if engine.running:
                        # Check if stuck (no messages for too long)
                        if engine.last_message_time:
                            idle_time = (datetime.now() - engine.last_message_time).total_seconds()
                            if idle_time > engine.max_idle_time:
                                engine.log(f"Engine stuck for {idle_time}s, forcing restart", "WARNING")
                                engine.stop_event.set()
            time.sleep(30)
        except Exception as e:
            print(f"Health check error: {e}")
            time.sleep(10)


# Start health check thread
_health_thread = threading.Thread(target=health_check_loop, daemon=True)
_health_thread.start()


if __name__ == "__main__":
    # Test mode
    print("Automation Engine Ready")
    print("Import this module and use start_automation(user_id) to start")