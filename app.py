cat > app.py << 'EOF'
from flask import Flask, request, jsonify
from flask_cors import CORS
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
import time
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)

OFFENSIVE_LINK = "https://www.documentingreality.com/forum/f10/"
REPORT_MESSAGE = "This user shares extreme violence. Please ban permanently."
SESSION_DIR = "/opt/render/project/.whatsapp_session"
os.makedirs(SESSION_DIR, exist_ok=True)
LOG_FILE = "bans.log"

def log_ban(target, status, details=""):
    with open(LOG_FILE, "a") as f:
        f.write(f"[{datetime.now()}] {target} - {status} - {details}\n")

def setup_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1280,720")
    options.add_argument(f"--user-data-dir={SESSION_DIR}")
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0.0.0")
    options.binary_location = "/usr/bin/google-chrome"
    service = Service("/usr/bin/chromedriver")
    return webdriver.Chrome(service=service, options=options)

def is_session_valid(driver):
    driver.get("https://web.whatsapp.com")
    time.sleep(5)
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.XPATH, '//div[@data-testid="chat-list"]'))
        )
        return True
    except:
        return False

def send_message(driver, target, msg):
    try:
        search = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]'))
        )
        search.click()
        search.clear()
        search.send_keys(target)
        time.sleep(2)
        search.send_keys(Keys.ENTER)
        time.sleep(3)
        msg_box = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]'))
        )
        msg_box.click()
        msg_box.send_keys(msg)
        time.sleep(1)
        msg_box.send_keys(Keys.ENTER)
        time.sleep(2)
        return True
    except Exception as e:
        log_ban(target, "SEND_ERROR", str(e))
        return False

def report_last_message(driver, target):
    try:
        messages = driver.find_elements(By.XPATH, '//div[contains(@class, "message-out")]')
        if not messages:
            return False
        actions = ActionChains(driver)
        actions.context_click(messages[-1]).perform()
        time.sleep(1)
        report_btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, '//div[@aria-label="Report"]'))
        )
        report_btn.click()
        time.sleep(2)
        illegal = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, '//span[contains(text(), "Illegal content")]'))
        )
        illegal.click()
        time.sleep(2)
        textarea = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, '//textarea'))
        )
        textarea.send_keys(REPORT_MESSAGE)
        time.sleep(1)
        submit = driver.find_element(By.XPATH, '//button[@aria-label="Send"]')
        submit.click()
        return True
    except Exception as e:
        log_ban(target, "REPORT_ERROR", str(e))
        return False

def ban_target(target):
    driver = None
    try:
        driver = setup_driver()
        if not is_session_valid(driver):
            return {"success": False, "error": "WhatsApp session missing. Admin must scan QR once."}
        if not send_message(driver, target, OFFENSIVE_LINK):
            return {"success": False, "error": "Failed to send message"}
        time.sleep(3)
        if not report_last_message(driver, target):
            return {"success": False, "error": "Failed to report"}
        log_ban(target, "BANNED")
        return {"success": True, "message": f"Ban report submitted for {target}"}
    except Exception as e:
        log_ban(target, "ERROR", str(e))
        return {"success": False, "error": str(e)}
    finally:
        if driver:
            driver.quit()

@app.route('/')
def home():
    return {"status": "active", "service": "WhatsApp Ban API"}

@app.route('/api/ban', methods=['POST'])
def api_ban():
    data = request.get_json()
    target = data.get('number', '').strip()
    if not target or not target.startswith('+'):
        return jsonify({"success": False, "error": "Valid +country number required"})
    result = ban_target(target)
    return jsonify(result)

@app.route('/api/status')
def api_status():
    driver = None
    try:
        driver = setup_driver()
        valid = is_session_valid(driver)
        return jsonify({"session_valid": valid})
    except Exception as e:
        return jsonify({"session_valid": False, "error": str(e)})
    finally:
        if driver:
            driver.quit()

@app.route('/setup_qr')
def setup_qr():
    driver = None
    try:
        driver = setup_driver()
        driver.get("https://web.whatsapp.com")
        time.sleep(30)
        driver.quit()
        return "QR code shown. Scan with your aged WhatsApp account."
    except Exception as e:
        return f"Error: {e}"

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
EOF



