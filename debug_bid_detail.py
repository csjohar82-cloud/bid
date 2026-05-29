#!/usr/bin/env python3
"""
Debug script - opens a real GeM bid detail page and prints ALL text
So we can see exactly what fields are available (EMD, Qty, State, Budget etc)
"""

import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
import os

opts = Options()
opts.add_argument("--headless=new")
opts.add_argument("--no-sandbox")
opts.add_argument("--window-size=1920,1080")
opts.add_argument("--ignore-certificate-errors")
opts.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=opts)
driver.set_page_load_timeout(30)

os.makedirs("debug_detail", exist_ok=True)

# Use a real bid URL from your Excel
BID_URLS = [
    "https://bidplus.gem.gov.in/bidlists/GEM/2026/B/7495645",
    "https://bidplus.gem.gov.in/bidlists/GEM/2026/B/7544028",
    "https://bidplus.gem.gov.in/bidlists/GEM/2026/B/7497726",
]

for i, url in enumerate(BID_URLS):
    print(f"\n{'='*60}")
    print(f"BID {i+1}: {url}")
    print('='*60)
    
    try:
        driver.get(url)
        time.sleep(5)
        
        driver.save_screenshot(f"debug_detail/bid_{i+1}.png")
        
        text = driver.find_element(By.TAG_NAME, "body").text
        
        # Save full text
        with open(f"debug_detail/bid_{i+1}_text.txt", "w", 
                  encoding="utf-8", errors="replace") as f:
            f.write(text)
        
        print(f"Page title: {driver.title}")
        print(f"Text length: {len(text)} chars")
        print("\n--- FULL PAGE TEXT ---")
        print(text[:3000])
        
    except Exception as e:
        print(f"Error: {e}")

driver.quit()
print("\n\nDone! Check debug_detail/ folder")
