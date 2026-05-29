#!/usr/bin/env python3
"""
Debug GeM search — takes screenshot after each step to see exactly what happens
"""

import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from webdriver_manager.chrome import ChromeDriverManager

os.makedirs("debug_gem", exist_ok=True)

opts = Options()
opts.add_argument("--headless=new")
opts.add_argument("--no-sandbox")
opts.add_argument("--window-size=1920,1080")
opts.add_argument("--ignore-certificate-errors")
opts.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=opts)
driver.set_page_load_timeout(40)

print("Loading GeM all-bids page...")
driver.get("https://bidplus.gem.gov.in/all-bids")
time.sleep(5)
driver.save_screenshot("debug_gem/1_page_loaded.png")
print(f"Page title: {driver.title}")

# Find ALL inputs and print details
inputs = driver.find_elements(By.TAG_NAME, "input")
print(f"\nFound {len(inputs)} input elements:")
for i, inp in enumerate(inputs):
    print(f"  [{i}] type={inp.get_attribute('type')} "
          f"id={inp.get_attribute('id')} "
          f"name={inp.get_attribute('name')} "
          f"placeholder={inp.get_attribute('placeholder')} "
          f"visible={inp.is_displayed()} "
          f"enabled={inp.is_enabled()}")

# Find the keyword input
print("\nLooking for keyword input...")
search_el = None
for inp in inputs:
    ph = (inp.get_attribute("placeholder") or "").lower()
    if "keyword" in ph:
        search_el = inp
        print(f"Found keyword input: id={inp.get_attribute('id')}, displayed={inp.is_displayed()}")
        break

if search_el:
    # Try clicking it first
    try:
        driver.execute_script("arguments[0].scrollIntoView(true);", search_el)
        driver.execute_script("arguments[0].style.display='block'; arguments[0].style.visibility='visible';", search_el)
        time.sleep(1)
        search_el.click()
        time.sleep(1)
        driver.save_screenshot("debug_gem/2_after_click.png")
        print("Clicked search box")
        
        # Type the search term
        search_el.clear()
        search_el.send_keys("Hopper Tipper Dumper")
        time.sleep(1)
        driver.save_screenshot("debug_gem/3_after_typing.png")
        print(f"Typed search term, value now: {search_el.get_attribute('value')}")
        
        # Press Enter
        search_el.send_keys(Keys.RETURN)
        time.sleep(5)
        driver.save_screenshot("debug_gem/4_after_search.png")
        print("Pressed Enter")
        
        # Get results
        body_text = driver.find_element(By.TAG_NAME, "body").text
        print(f"\nPage text length: {len(body_text)}")
        print("First 500 chars of page:")
        print(body_text[:500])
        print("\nLast 500 chars:")
        print(body_text[-500:])
        
        with open("debug_gem/page_text.txt", "w", encoding="utf-8", errors="replace") as f:
            f.write(body_text)
        print("\nFull page text saved to debug_gem/page_text.txt")
        
    except Exception as e:
        print(f"Error: {e}")
        driver.save_screenshot("debug_gem/error.png")
else:
    print("Search input NOT FOUND!")
    # Try clicking search icon to open search box
    print("\nLooking for search icon/button...")
    btns = driver.find_elements(By.CSS_SELECTOR, "button, .fa-search, [class*='search']")
    for b in btns[:10]:
        print(f"  Button: text='{b.text[:30]}' class='{b.get_attribute('class')[:40]}'")

driver.quit()
print("\nDone! Check debug_gem/ folder for screenshots")
