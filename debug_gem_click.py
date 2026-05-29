#!/usr/bin/env python3
"""
Opens GeM all-bids, clicks on a specific bid number link,
captures whatever page loads.
"""

import time, os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

opts = Options()
# VISIBLE browser - do NOT use headless
opts.add_argument("--no-sandbox")
opts.add_argument("--window-size=1400,900")
opts.add_argument("--ignore-certificate-errors")
opts.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=opts)
driver.set_page_load_timeout(60)

os.makedirs("debug_detail", exist_ok=True)

print("Opening GeM bid listing page...")
driver.get("https://bidplus.gem.gov.in/all-bids")
time.sleep(4)

print("\nA Chrome window is open showing GeM bid listing.")
print("Please:")
print("  1. Find a Hopper Tipper or waste equipment bid")
print("  2. Click on its BID NO link (blue text like GEM/2026/B/XXXXXXX)")  
print("  3. Wait for the bid detail page to fully load")
print("  4. Come back here and press Enter")
print("\nIf GeM asks you to log in, log in first, then click the bid.")

input("\n>>> Press Enter after you can see full bid details on screen...")

# Capture whatever page is now showing
text = driver.find_element(By.TAG_NAME, "body").text
current_url = driver.current_url
driver.save_screenshot("debug_detail/after_click.png")

print(f"\nCurrent URL: {current_url}")
print(f"Page text length: {len(text)}")

with open("debug_detail/bid_clicked_text.txt", "w", encoding="utf-8", errors="replace") as f:
    f.write(f"URL: {current_url}\n\n")
    f.write(text)

print("\n--- PAGE TEXT (first 4000 chars) ---")
print(text[:4000])

# Also get all links on the page
links = driver.find_elements(By.TAG_NAME, "a")
print(f"\n\nAll links on page ({len(links)} total):")
for l in links[:30]:
    href = l.get_attribute("href") or ""
    txt = l.text.strip()[:50]
    if txt:
        print(f"  {txt} -> {href[:80]}")

driver.quit()
print("\n\nSaved to debug_detail/bid_clicked_text.txt — please upload that file!")
