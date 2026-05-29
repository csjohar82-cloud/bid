#!/usr/bin/env python3
"""
Waste Equipment Bid Scraper — GeM India
Finds bids on listing page, clicks each bid number link to download PDF,
extracts State, Qty, EMD, Estimated Bid Value from PDF.
"""

import time, hashlib, logging, re, os, glob, io
from typing import List, Dict

logger = logging.getLogger(__name__)

GEM_CATEGORIES = [
    "Hopper Tipper Dumper",
    "Hopper Tipper On Three Wheeler",
    "Hopper Tipper Dumper For Garbage",
    "E Cart For Garbage",
    "Road Sweeper",
    "Refuse Compactor",
    "Refuse Compactor V2",
    "Twin Bin Dumper Placer",
    "Fabricated Special Purpose Vehicle",
    "Truck Chassis Mounted Suction",
    "Truck Mounted Suction Machine",
    "Super Sucker Machine",
    "Garbage Tipper",
    "Waste Collection Vehicle",
    "Sanitation Vehicle",
]

REQUIRED_KEYWORDS = [
    "hopper tipper", "refuse compactor", "road sweeper",
    "e cart for garbage", "garbage tipper", "waste collection",
    "sanitation vehicle", "twin bin dumper", "truck chassis mounted",
    "truck mounted suction", "super sucker", "municipal sweeper",
    "tipper dumper", "compactor vehicle", "garbage collection",
    "waste management vehicle", "fabricated special purpose vehicle",
    "compactor truck", "sweeper vehicle", "conservancy vehicle",
    "fabricated special", "special purpose veh",
]

# These categories bypass the keyword filter — ALL bids included
ALWAYS_INCLUDE_CATEGORIES = [
    "Fabricated Special Purpose Vehicle",
    "E Cart For Garbage",
    "Twin Bin Dumper Placer",
    "Hopper Tipper Dumper For Garbage",
]

STATE_MAP = {
    "chhattisgarh": "Chhattisgarh", "uttar pradesh": "Uttar Pradesh",
    "madhya pradesh": "Madhya Pradesh", "rajasthan": "Rajasthan",
    "maharashtra": "Maharashtra", "gujarat": "Gujarat",
    "karnataka": "Karnataka", "kerala": "Kerala",
    "tamil nadu": "Tamil Nadu", "telangana": "Telangana",
    "andhra pradesh": "Andhra Pradesh", "bihar": "Bihar",
    "jharkhand": "Jharkhand", "odisha": "Odisha",
    "west bengal": "West Bengal", "assam": "Assam",
    "punjab": "Punjab", "haryana": "Haryana",
    "himachal pradesh": "Himachal Pradesh", "uttarakhand": "Uttarakhand",
    "delhi": "Delhi", "goa": "Goa", "chandigarh": "Chandigarh",
    "jammu": "J&K", "kashmir": "J&K", "manipur": "Manipur",
    "meghalaya": "Meghalaya", "mizoram": "Mizoram", "nagaland": "Nagaland",
    "tripura": "Tripura", "sikkim": "Sikkim", "arunachal": "Arunachal Pradesh",
    "puducherry": "Puducherry", "andaman": "Andaman & Nicobar",
    "naimisharanya": "Uttar Pradesh", "lucknow": "Uttar Pradesh",
    "bhopal": "Madhya Pradesh", "raipur": "Chhattisgarh",
    "patna": "Bihar", "jaipur": "Rajasthan", "ranchi": "Jharkhand",
    "bhubaneswar": "Odisha", "kolkata": "West Bengal",
    "mumbai": "Maharashtra", "pune": "Maharashtra",
    "ahmedabad": "Gujarat", "surat": "Gujarat",
    "bangalore": "Karnataka", "bengaluru": "Karnataka",
    "chennai": "Tamil Nadu", "hyderabad": "Telangana",
    "guwahati": "Assam", "dehradun": "Uttarakhand",
    "shimla": "Himachal Pradesh", "gandhinagar": "Gujarat",
}


def make_bid_id(source, title, url=""):
    return hashlib.md5(f"{source}:{title}:{url}".encode()).hexdigest()[:16]


def categorize(title):
    t = title.lower()
    if any(w in t for w in ["tipper", "dumper", "hopper"]):
        return "Garbage Tipper"
    if any(w in t for w in ["compactor"]):
        return "Refuse Compactor"
    if any(w in t for w in ["sweeper", "sweep"]):
        return "Street Sweeper"
    if any(w in t for w in ["e cart", "collection vehicle"]):
        return "Waste Collection Vehicle"
    if any(w in t for w in ["suction", "sucker"]):
        return "Suction Machine"
    return "Special Purpose Vehicle"


def is_relevant(title, category=""):
    """Check if bid title is relevant. Category whitelist bypasses keyword check."""
    if category in ALWAYS_INCLUDE_CATEGORIES:
        return True
    return any(kw in title.lower() for kw in REQUIRED_KEYWORDS)


def extract_state(text):
    t = text.lower()
    for k, v in STATE_MAP.items():
        if k in t:
            return v
    return ""


def extract_pdf_fields(pdf_bytes: bytes) -> dict:
    fields = {"state": "", "estimated_bid_value": "",
               "emd_mandatory": "", "emd_amount": "", "office_name": ""}
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            text = "\n".join(p.extract_text() or "" for p in pdf.pages)

        lines = [re.sub(r'\(cid:\d+\)', '', l).strip()
                 for l in text.split('\n') if l.strip()]
        emd_section = False

        for i, line in enumerate(lines):
            cl = line.lower()

            if "ministry/state name" in cl:
                m = re.search(r'ministry/state name\s*(.+)', line, re.I)
                if m:
                    fields["state"] = m.group(1).strip()

            elif "estimated bid value" in cl:
                m = re.search(r'estimated bid value\s*([\d,]+)', line, re.I)
                if m:
                    v = int(m.group(1).replace(',', ''))
                    if v >= 10000000:
                        fields["estimated_bid_value"] = f"Rs {v/10000000:.2f} Cr"
                    elif v >= 100000:
                        fields["estimated_bid_value"] = f"Rs {v/100000:.2f} L"
                    else:
                        fields["estimated_bid_value"] = f"Rs {v:,}"

            elif "emd detail" in cl:
                emd_section = True

            elif emd_section and "required" in cl:
                fields["emd_mandatory"] = "Yes" if "yes" in cl else "No"
                emd_section = False

            elif "emd amount" in cl:
                m = re.search(r'[\d,]+', line)
                if m:
                    fields["emd_amount"] = m.group(0).replace(',', '')

            elif "office name" in cl and len(cl) > 12:
                m = re.search(r'office name\s*(.+)', line, re.I)
                if m:
                    fields["office_name"] = m.group(1).strip()[:80]

    except Exception as e:
        logger.warning(f"  PDF parse error: {e}")
    return fields


def make_bid(bid_no, title, org, pdf_fields, qty, start_date, end_date, category):
    url = f"https://bidplus.gem.gov.in/bidlists/{bid_no}"
    state = pdf_fields.get("state", "") or extract_state(org)
    return {
        "bid_id": make_bid_id("GeM India", title, url),
        "title": title[:200],
        "description": f"Category: {category} | Office: {pdf_fields.get('office_name','')} | Bid: {bid_no}",
        "organization": org[:150],
        "state": state,
        "country": "India", "region": "India",
        "bid_value": "", "currency": "INR",
        "quantity": qty,
        "emd_mandatory": pdf_fields.get("emd_mandatory", ""),
        "emd_amount": pdf_fields.get("emd_amount", ""),
        "estimated_budget": pdf_fields.get("estimated_bid_value", ""),
        "start_date": start_date,
        "submission_deadline": end_date,
        "equipment_category": categorize(title),
        "source_portal": "GeM India",
        "source_url": url,
        "status": "active",
    }


def get_driver(download_dir=None):
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager
    import platform

    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--ignore-certificate-errors")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--remote-debugging-port=9222")
    opts.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    if download_dir:
        prefs = {
            "download.default_directory": download_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "plugins.always_open_pdf_externally": True,
            "safebrowsing.enabled": False,
        }
        opts.add_experimental_option("prefs", prefs)

    # On Linux (cloud), use system Chrome
    if platform.system() == "Linux":
        # Try common Chrome locations on cloud
        for chrome_path in [
            "/usr/bin/google-chrome",
            "/usr/bin/chromium-browser",
            "/usr/bin/chromium",
            "/opt/google/chrome/chrome",
        ]:
            import os as _os
            if _os.path.exists(chrome_path):
                opts.binary_location = chrome_path
                break
        # Try common chromedriver locations
        for driver_path in [
            "/usr/bin/chromedriver",
            "/usr/local/bin/chromedriver",
        ]:
            import os as _os
            if _os.path.exists(driver_path):
                try:
                    from selenium.webdriver.chrome.service import Service as CS
                    driver = webdriver.Chrome(service=CS(driver_path), options=opts)
                    return driver
                except Exception:
                    continue
        # Fallback to webdriver-manager
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=opts)
    else:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=opts)

    driver.set_page_load_timeout(40)
    return driver


def parse_listing(page_text, category, seen):
    bids = []
    # New GeM format: "Bid No.: GEM/... → RA NO: ..."
    # Split on either "BID NO:" or "Bid No.:"
    blocks = re.split(r'(?:BID NO|Bid No\.)[:\s]*', page_text, flags=re.I)

    for block in blocks[1:]:
        lines = [l.strip() for l in block.split('\n') if l.strip()]
        if not lines:
            continue

        # Extract bid number (ignore RA number after →)
        bid_no_line = lines[0]
        gem_match = re.search(r'GEM/\d{4}/[A-Z]/\d+', bid_no_line)
        if not gem_match:
            continue
        bid_no = gem_match.group(0)

        title, org_lines, qty, start_date, end_date = "", [], "", "", ""
        reading_org = False

        for line in lines:
            ll = line.lower()
            if ll.startswith("items:"):
                title = line[6:].strip(); reading_org = False
            elif ll.startswith("quantity:"):
                qty = line.split(":", 1)[1].strip(); reading_org = False
            elif "department name" in ll:
                reading_org = True
            elif ll.startswith("start date:"):
                m = re.search(r'\d{2}-\d{2}-\d{4}', line)
                start_date = m.group(0) if m else ""; reading_org = False
            elif ll.startswith("end date:"):
                m = re.search(r'\d{2}-\d{2}-\d{4}', line)
                end_date = m.group(0) if m else ""; reading_org = False
            elif reading_org and not any(
                    x in ll for x in ["start date", "end date", "quantity",
                                       "view corrigendum", "ra no"]):
                org_lines.append(line)

        if not title or not is_relevant(title, category):
            continue
        if bid_no in seen:
            continue
        seen.add(bid_no)

        org = " | ".join(org_lines[:2]) if org_lines else ""
        bids.append({
            "_bid_no": bid_no, "_category": category,
            "title": title, "org": org,
            "qty": qty, "start_date": start_date, "end_date": end_date,
        })
    return bids


def type_in_react_input(driver, selector, text):
    return driver.execute_script("""
        var el = document.querySelector(arguments[0]);
        if (!el) return 'not_found';
        var setter = Object.getOwnPropertyDescriptor(
            window.HTMLInputElement.prototype, 'value').set;
        setter.call(el, arguments[1]);
        el.dispatchEvent(new Event('input', {bubbles:true}));
        el.dispatchEvent(new Event('change', {bubbles:true}));
        return 'ok';
    """, selector, text)


def click_search(driver):
    driver.execute_script("""
        var el = document.querySelector("input[placeholder='Enter Keyword']");
        if (el) {
            ['keydown','keypress','keyup'].forEach(function(t) {
                el.dispatchEvent(new KeyboardEvent(t,
                    {key:'Enter',keyCode:13,which:13,bubbles:true}));
            });
        }
        var btns = document.querySelectorAll('button');
        for (var b of btns) {
            if (b.querySelector('.fa-search') ||
                (b.className||'').includes('search')) {
                b.click(); break;
            }
        }
    """)


def click_bid_and_wait_pdf(driver, bid_no, download_dir):
    """
    Navigate to all-bids, search for the bid number, 
    click the bid link which downloads the PDF.
    """
    from selenium.webdriver.common.by import By

    # Clear old PDFs
    for f in glob.glob(os.path.join(download_dir, "*.pdf")):
        try: os.remove(f)
        except: pass
    for f in glob.glob(os.path.join(download_dir, "*.crdownload")):
        try: os.remove(f)
        except: pass

    try:
        # Go to all-bids and search for this specific bid number
        driver.get("https://bidplus.gem.gov.in/all-bids")
        time.sleep(3)

        # Search for the specific bid number
        type_in_react_input(driver, "input[placeholder='Enter Keyword']", bid_no)
        time.sleep(1)
        click_search(driver)
        time.sleep(4)

        # Find the bid number link on the results page
        # Links show as "GEM/2026/B/7495645" in blue
        links = driver.find_elements(By.PARTIAL_LINK_TEXT, bid_no)
        if not links:
            # Try finding any link containing the bid number
            links = driver.find_elements(
                By.XPATH, f"//a[contains(text(), '{bid_no}')]")

        if links:
            logger.info(f"    Found link for {bid_no}, clicking...")
            # Click the link - this should trigger PDF download
            driver.execute_script("arguments[0].click();", links[0])
            time.sleep(10)  # Wait for PDF download

            # Check for PDF
            pdfs = glob.glob(os.path.join(download_dir, "*.pdf"))
            if pdfs:
                pdf_path = sorted(pdfs, key=os.path.getmtime)[-1]
                time.sleep(1)
                with open(pdf_path, 'rb') as f:
                    return f.read()

            # Check if still downloading
            for _ in range(10):
                crdownloads = glob.glob(os.path.join(download_dir, "*.crdownload"))
                if crdownloads:
                    time.sleep(2)
                    continue
                pdfs = glob.glob(os.path.join(download_dir, "*.pdf"))
                if pdfs:
                    pdf_path = sorted(pdfs, key=os.path.getmtime)[-1]
                    with open(pdf_path, 'rb') as f:
                        return f.read()
                break
        else:
            logger.warning(f"    No link found for {bid_no}")

    except Exception as e:
        logger.warning(f"    Click error for {bid_no}: {e}")

    return b""


def scrape_gem(driver, download_dir) -> List[Dict]:
    from selenium.webdriver.common.by import By

    # Step 1: Collect matching bids from listing pages
    partial_bids = []
    seen = set()

    for category in GEM_CATEGORIES:
        try:
            driver.get("https://bidplus.gem.gov.in/all-bids")
            time.sleep(4)
            type_in_react_input(driver,
                "input[placeholder='Enter Keyword']", category)
            time.sleep(1)
            click_search(driver)
            time.sleep(5)

            page_text = driver.find_element(By.TAG_NAME, "body").text
            m = re.search(
                r'Showing\s+\d+\s*-\s*\d+\s+records\s+of\s+(\d+)', page_text)
            total = int(m.group(1)) if m else 0
            logger.info(f"  '{category}': {total} records")

            found = parse_listing(page_text, category, seen)
            partial_bids.extend(found)

            if total > 10:
                for pg in range(2, min((total // 10) + 2, 6)):
                    try:
                        btn = driver.find_element(
                            By.XPATH, f"//a[normalize-space(text())='{pg}']")
                        driver.execute_script("arguments[0].click();", btn)
                        time.sleep(4)
                        pt = driver.find_element(By.TAG_NAME, "body").text
                        partial_bids.extend(parse_listing(pt, category, seen))
                    except Exception:
                        break

        except Exception as e:
            logger.warning(f"  Error '{category}': {e}")
        time.sleep(2)

    logger.info(f"Total matching bids: {len(partial_bids)} — downloading PDFs...")

    # Step 2: Click each bid link to download PDF
    bids = []
    for p in partial_bids:
        bid_no = p["_bid_no"]
        logger.info(f"  PDF for: {bid_no}")

        pdf_bytes = click_bid_and_wait_pdf(driver, bid_no, download_dir)
        pdf_fields = {}

        if pdf_bytes and len(pdf_bytes) > 1000:
            pdf_fields = extract_pdf_fields(pdf_bytes)
            logger.info(
                f"    State={pdf_fields.get('state','')} | "
                f"Value={pdf_fields.get('estimated_bid_value','')} | "
                f"EMD={pdf_fields.get('emd_mandatory','')}"
            )
        else:
            logger.warning(f"    No PDF for {bid_no}")

        bids.append(make_bid(
            bid_no, p["title"], p["org"], pdf_fields,
            p["qty"], p["start_date"], p["end_date"], p["_category"]
        ))

    return bids


SCRAPERS = [("GeM India", scrape_gem)]


def run_all_scrapers() -> List[Dict]:
    download_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "bid_pdfs")
    os.makedirs(download_dir, exist_ok=True)

    driver = None
    all_bids = []
    seen_ids = set()

    try:
        logger.info("Starting Chrome browser...")
        driver = get_driver(download_dir)
        logger.info("Chrome started")

        for name, fn in SCRAPERS:
            logger.info(f"Scraping: {name}")
            try:
                bids = fn(driver, download_dir)
                new = [b for b in bids if b["bid_id"] not in seen_ids]
                seen_ids.update(b["bid_id"] for b in new)
                all_bids.extend(new)
                logger.info(f"  Got {len(new)} bids from {name}")
            except Exception as e:
                logger.error(f"  Error in {name}: {e}")

    except Exception as e:
        logger.error(f"Browser error: {e}")
    finally:
        if driver:
            try: driver.quit()
            except: pass

    logger.info(f"Total bids: {len(all_bids)}")
    return all_bids
