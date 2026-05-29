#!/usr/bin/env python3
"""
Open GeM bid page in NON-headless mode so you can see it and log in manually.
Then saves the full page text after you press Enter.
"""

import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
import os

# NON-headless so you can see the browser and log in
opts = Options()
# opts.add_argument("--headless=new")  # DISABLED - you can see the browser
opts.add_argument("--no-sandbox")
opts.add_argument("--window-size=1400,900")
opts.add_argument("--ignore-certificate-errors")
opts.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=opts)
driver.set_page_load_timeout(60)

os.makedirs("debug_detail", exist_ok=True)

# Open a real bid
BID_URL = "https://bidplus.gem.gov.in/bidlists/GEM/2026/B/7495645"
print(f"\nOpening: {BID_URL}")
print("A Chrome window will open.")
print("If you see a login page, log in to GeM.")
print("Once the bid details are visible, come back here and press Enter.")
driver.get(BID_URL)

input("\n>>> Press Enter after the bid details page has fully loaded...")

text = driver.find_element(By.TAG_NAME, "body").text
driver.save_screenshot("debug_detail/bid_detail_loggedin.png")

with open("debug_detail/bid_detail_full.txt", "w", encoding="utf-8", errors="replace") as f:
    f.write(text)

print(f"\nPage text saved ({len(text)} chars)")
print("\n--- FULL PAGE TEXT ---")
print(text[:5000])

driver.quit()
print("\nDone! Upload debug_detail/bid_detail_full.txt")
