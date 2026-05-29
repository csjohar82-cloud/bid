#!/usr/bin/env python3
"""
Debug script — opens each portal and saves screenshot + page source
So we can see exactly what Chrome is seeing
"""

import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

def get_driver():
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=opts)
    driver.set_page_load_timeout(30)
    return driver

URLS = [
    ("GeM_search", "https://bidplus.gem.gov.in/advance-search?searchedText=garbage+tipper&bid_type=&page_no=1"),
    ("GeM_allbids", "https://bidplus.gem.gov.in/all-bids"),
    ("CPPP", "https://eprocure.gov.in/eprocure/app?_component=TENDERS&page=FrontEndAdvancedSearch&service=page&searchTitle=garbage+tipper"),
    ("TenderSniper", "https://www.tendersniper.com/tenders/search/?q=garbage+tipper"),
    ("BidAssist", "https://bidassist.in/tenders?q=garbage%20tipper"),
]

driver = get_driver()
os.makedirs("debug_output", exist_ok=True)

for name, url in URLS:
    print(f"\nLoading: {name}")
    print(f"URL: {url}")
    try:
        driver.get(url)
        time.sleep(6)

        # Save screenshot
        driver.save_screenshot(f"debug_output/{name}_screenshot.png")

        # Save page source snippet
        src = driver.page_source
        with open(f"debug_output/{name}_source.txt", "w", encoding="utf-8", errors="replace") as f:
            f.write(src[:5000])

        # Count all links
        links = driver.find_elements(By.TAG_NAME, "a")
        print(f"  Page title: {driver.title}")
        print(f"  Total links on page: {len(links)}")
        print(f"  Page source length: {len(src)} chars")

        # Show first 10 link texts
        print("  First 10 link texts:")
        for i, link in enumerate(links[:10]):
            txt = link.text.strip()
            href = link.get_attribute("href") or ""
            if txt:
                print(f"    [{i}] {txt[:80]} -> {href[:60]}")

        print(f"  Saved: debug_output/{name}_screenshot.png")

    except Exception as e:
        print(f"  ERROR: {e}")

driver.quit()
print("\nDone! Check the debug_output folder.")
