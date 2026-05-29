#!/usr/bin/env python3
"""
Opens GeM, clicks a bid number, captures the downloaded PDF,
extracts all text so we can see exact field names.
"""

import time, os, glob
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

# Set download directory
DOWNLOAD_DIR = os.path.join(os.getcwd(), "debug_detail")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

opts = Options()
opts.add_argument("--no-sandbox")
opts.add_argument("--window-size=1400,900")
opts.add_argument("--ignore-certificate-errors")
opts.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")

# Auto-download PDFs without dialog
prefs = {
    "download.default_directory": DOWNLOAD_DIR,
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "plugins.always_open_pdf_externally": True,  # Download PDF instead of opening
}
opts.add_experimental_option("prefs", prefs)

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=opts)
driver.set_page_load_timeout(60)

print(f"PDFs will be saved to: {DOWNLOAD_DIR}")
print("\nOpening GeM bid listing...")
driver.get("https://bidplus.gem.gov.in/all-bids")
time.sleep(4)

print("\nChrome is open. Please:")
print("  1. Search 'Hopper Tipper' in keyword box")
print("  2. Click on a blue BID NO link (e.g. GEM/2026/B/7495645)")
print("  3. The PDF should download automatically to:", DOWNLOAD_DIR)
print("  4. Wait for download to complete")
print("  5. Press Enter here")

input("\n>>> Press Enter after PDF has downloaded...")

# Find downloaded PDFs
pdfs = glob.glob(os.path.join(DOWNLOAD_DIR, "*.pdf"))
print(f"\nFound {len(pdfs)} PDF(s):")
for pdf in pdfs:
    size = os.path.getsize(pdf)
    print(f"  {os.path.basename(pdf)} ({size:,} bytes)")

driver.quit()

# Extract text from PDF
if pdfs:
    try:
        import pdfplumber
        pdf_path = sorted(pdfs, key=os.path.getmtime)[-1]  # Most recent
        print(f"\nExtracting text from: {os.path.basename(pdf_path)}")
        
        with pdfplumber.open(pdf_path) as pdf:
            full_text = ""
            for page in pdf.pages:
                full_text += page.extract_text() or ""
                full_text += "\n--- PAGE BREAK ---\n"
        
        with open("debug_detail/pdf_text.txt", "w", encoding="utf-8", errors="replace") as f:
            f.write(full_text)
        
        print(f"Text extracted ({len(full_text)} chars)")
        print("\n--- FIRST 4000 CHARS ---")
        print(full_text[:4000])
        print("\nFull text saved to debug_detail/pdf_text.txt")
        print("Please upload that file!")
        
    except ImportError:
        print("\npdfplumber not installed. Installing...")
        os.system("pip install pdfplumber --break-system-packages -q")
        print("Re-run this script.")
    except Exception as e:
        print(f"\nPDF extraction error: {e}")
        print(f"Please manually open: {pdfs[-1]}")
else:
    print("\nNo PDF found. The bid may have opened in browser instead.")
    print("Check if a PDF was saved somewhere else on your computer.")
