#!/usr/bin/env python3
"""
Debug: open one bid URL with visible Chrome and take screenshots every 2 seconds
to see exactly what happens during the PDF download process
"""
import time, os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
import glob

DOWNLOAD_DIR = os.path.join(os.getcwd(), "debug_pdf_timing")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Clear old files
for f in glob.glob(os.path.join(DOWNLOAD_DIR, "*")):
    os.remove(f)

opts = Options()
# VISIBLE - no headless so we can see what happens
opts.add_argument("--no-sandbox")
opts.add_argument("--window-size=1400,900")
opts.add_argument("--ignore-certificate-errors")
opts.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
prefs = {
    "download.default_directory": DOWNLOAD_DIR,
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "plugins.always_open_pdf_externally": True,
    "safebrowsing.enabled": False,
}
opts.add_experimental_option("prefs", prefs)
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=opts)
driver.set_page_load_timeout(60)

BID_URL = "https://bidplus.gem.gov.in/bidlists/GEM/2026/B/7495645"
print(f"Opening: {BID_URL}")
print(f"Download dir: {DOWNLOAD_DIR}")
print()

driver.get(BID_URL)

# Take screenshots every 2 seconds for 20 seconds
for i in range(10):
    time.sleep(2)
    files = os.listdir(DOWNLOAD_DIR)
    title = driver.title
    url = driver.current_url
    
    screenshot = os.path.join(DOWNLOAD_DIR, f"step_{i+1:02d}.png")
    driver.save_screenshot(screenshot)
    
    print(f"[{(i+1)*2}s] URL: {url[:80]}")
    print(f"       Title: {title}")
    print(f"       Files in download dir: {files}")
    
    if any(f.endswith('.pdf') for f in files):
        print(f"\n✅ PDF DOWNLOADED!")
        break
    if any(f.endswith('.crdownload') for f in files):
        print(f"   (Downloading in progress...)")

print(f"\nFinal files: {os.listdir(DOWNLOAD_DIR)}")
driver.quit()
print(f"\nCheck screenshots in: {DOWNLOAD_DIR}")
