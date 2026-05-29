#!/usr/bin/env python3
"""
Waste Equipment Bid Scraper - Windows-compatible, robust version
"""

import requests
from bs4 import BeautifulSoup
import re
import time
import hashlib
from datetime import datetime, timedelta
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

EQUIPMENT_KEYWORDS = [
    "garbage tipper", "refuse compactor", "waste collection truck",
    "recycling vehicle", "street sweeper", "sanitation truck",
    "compactor truck", "waste transport", "municipal vehicle",
    "solid waste", "waste management vehicle", "collection truck",
    "tipper truck", "garbage truck", "municipal sweeper",
    "dust cart", "waste hauler", "skip loader", "hook loader",
    "waste collection", "garbage collection", "refuse collection",
    "municipal solid waste", "msw vehicle", "sewage truck",
    "effluent truck", "tanker truck waste", "roll on roll off",
]

EXCLUDED_KEYWORDS = [
    "scrap", "disposal only", "maintenance only", "repair only", "spare parts only"
]


def make_bid_id(source: str, title: str, url: str = "") -> str:
    raw = f"{source}:{title}:{url}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]


def categorize(title: str) -> str:
    t = title.lower()
    if any(w in t for w in ["tipper", "tip truck", "dumper", "tipping"]):
        return "Garbage Tipper"
    if any(w in t for w in ["compactor", "compress", "packer"]):
        return "Refuse Compactor"
    if any(w in t for w in ["sweeper", "sweep", "road cleaning", "street cleaning"]):
        return "Street Sweeper"
    if any(w in t for w in ["recycl", "recycle"]):
        return "Recycling Vehicle"
    if any(w in t for w in ["collection", "collector", "garbage truck", "waste truck", "sanitation"]):
        return "Waste Collection Truck"
    return "General Waste Equipment"


def is_relevant(title: str, desc: str = "") -> bool:
    combined = (title + " " + desc).lower()
    if any(ex in combined for ex in EXCLUDED_KEYWORDS):
        return False
    return any(kw.lower() in combined for kw in EQUIPMENT_KEYWORDS)


def safe_get(url: str, timeout: int = 15, **kwargs):
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout, **kwargs)
        r.raise_for_status()
        return r
    except Exception as e:
        logger.warning(f"Failed GET {url}: {e}")
        return None


# ---------------------------------------------------------------------------
# PORTAL 1 — IndiaMART / TradeIndia (public search, no login)
# ---------------------------------------------------------------------------
def scrape_indiamart_leads() -> List[Dict]:
    """Search IndiaMART for waste equipment tenders/requirements"""
    bids = []
    search_terms = [
        "garbage tipper truck tender",
        "refuse compactor truck tender",
        "waste collection vehicle government",
        "street sweeper municipal tender",
        "sanitation truck procurement",
    ]
    for term in search_terms:
        try:
            url = f"https://dir.indiamart.com/search.mp?ss={requests.utils.quote(term)}"
            r = safe_get(url, timeout=15)
            if not r:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            cards = soup.select(".card, .prd-card, .lst-bx, .unitbx")
            for card in cards[:5]:
                title_el = card.select_one("h2, h3, .prd-name, .producttitle")
                title = title_el.get_text(strip=True) if title_el else ""
                if not title or not is_relevant(title):
                    continue
                org_el = card.select_one(".company-name, .sup-name, .cnt-inf")
                org = org_el.get_text(strip=True) if org_el else ""
                link_el = card.find("a", href=True)
                url_bid = link_el["href"] if link_el else url
                if not url_bid.startswith("http"):
                    url_bid = "https://dir.indiamart.com" + url_bid
                bids.append({
                    "bid_id": make_bid_id("IndiaMART", title, url_bid),
                    "title": title,
                    "description": f"Search: {term}",
                    "organization": org,
                    "country": "India",
                    "region": "India",
                    "bid_value": "",
                    "currency": "INR",
                    "submission_deadline": "",
                    "equipment_category": categorize(title),
                    "source_portal": "IndiaMART",
                    "source_url": url_bid,
                    "status": "active",
                })
        except Exception as e:
            logger.warning(f"IndiaMART error '{term}': {e}")
        time.sleep(1)
    return bids


# ---------------------------------------------------------------------------
# PORTAL 2 — Tender Tiger (major Indian tender aggregator)
# ---------------------------------------------------------------------------
def scrape_tendertiger() -> List[Dict]:
    bids = []
    keywords = [
        "garbage tipper", "refuse compactor", "waste collection truck",
        "street sweeper", "sanitation vehicle"
    ]
    for kw in keywords:
        try:
            url = "https://www.tendertiger.com/searchTender.html"
            params = {"keyword": kw, "country": "India"}
            r = safe_get(url, params=params, timeout=15)
            if not r:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            rows = soup.select(".tender-list-item, .tenderRow, table.tenders tr")
            for row in rows[:8]:
                title_el = row.select_one("a.tender-title, td.title a, .tenderTitle")
                if not title_el:
                    continue
                title = title_el.get_text(strip=True)
                if not is_relevant(title):
                    continue
                href = title_el.get("href", "")
                url_bid = href if href.startswith("http") else "https://www.tendertiger.com" + href
                org_el = row.select_one(".org, .department, td:nth-child(2)")
                org = org_el.get_text(strip=True) if org_el else ""
                date_el = row.select_one(".date, .deadline, td:nth-child(3)")
                deadline = date_el.get_text(strip=True) if date_el else ""
                country_el = row.select_one(".country, .location")
                country = country_el.get_text(strip=True) if country_el else "India"

                bids.append({
                    "bid_id": make_bid_id("TenderTiger", title, url_bid),
                    "title": title,
                    "description": f"Keyword: {kw}",
                    "organization": org,
                    "country": country,
                    "region": country,
                    "bid_value": "",
                    "currency": "INR",
                    "submission_deadline": deadline,
                    "equipment_category": categorize(title),
                    "source_portal": "Tender Tiger",
                    "source_url": url_bid,
                    "status": "active",
                })
        except Exception as e:
            logger.warning(f"TenderTiger error '{kw}': {e}")
        time.sleep(1)
    return bids


# ---------------------------------------------------------------------------
# PORTAL 3 — BidDetail.com (free tender aggregator, India + global)
# ---------------------------------------------------------------------------
def scrape_biddetail() -> List[Dict]:
    bids = []
    search_terms = [
        "garbage tipper", "refuse compactor", "waste collection",
        "street sweeper", "sanitation truck", "municipal vehicle"
    ]
    for term in search_terms:
        try:
            url = f"https://www.biddetail.com/tender/search?q={requests.utils.quote(term)}"
            r = safe_get(url, timeout=15)
            if not r:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            items = soup.select(".tender-item, .bid-item, article, .result-item")
            for item in items[:6]:
                title_el = item.select_one("h2 a, h3 a, .title a, a.tender-link")
                if not title_el:
                    continue
                title = title_el.get_text(strip=True)
                if not is_relevant(title):
                    continue
                href = title_el.get("href", "")
                url_bid = href if href.startswith("http") else "https://www.biddetail.com" + href
                org_el = item.select_one(".org, .dept, .authority")
                org = org_el.get_text(strip=True) if org_el else ""
                date_el = item.select_one(".date, .deadline, time")
                deadline = date_el.get_text(strip=True) if date_el else ""
                loc_el = item.select_one(".location, .state, .country")
                country = loc_el.get_text(strip=True) if loc_el else "India"

                bids.append({
                    "bid_id": make_bid_id("BidDetail", title, url_bid),
                    "title": title,
                    "description": f"Search: {term}",
                    "organization": org,
                    "country": country,
                    "region": country,
                    "bid_value": "",
                    "currency": "",
                    "submission_deadline": deadline,
                    "equipment_category": categorize(title),
                    "source_portal": "BidDetail",
                    "source_url": url_bid,
                    "status": "active",
                })
        except Exception as e:
            logger.warning(f"BidDetail error '{term}': {e}")
        time.sleep(1)
    return bids


# ---------------------------------------------------------------------------
# PORTAL 4 — Tender247 (India + South Asia)
# ---------------------------------------------------------------------------
def scrape_tender247() -> List[Dict]:
    bids = []
    try:
        urls = [
            "https://www.tender247.com/keyword/garbage+tipper+truck",
            "https://www.tender247.com/keyword/refuse+compactor",
            "https://www.tender247.com/keyword/waste+collection+vehicle",
            "https://www.tender247.com/keyword/street+sweeper",
        ]
        for url in urls:
            r = safe_get(url, timeout=15)
            if not r:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            rows = soup.select(".tender-row, .tenderlist li, table tr")
            for row in rows[:8]:
                title_el = row.select_one("a.title, td a, h3 a, .tender-title")
                if not title_el:
                    continue
                title = title_el.get_text(strip=True)
                if not is_relevant(title):
                    continue
                href = title_el.get("href", "")
                url_bid = href if href.startswith("http") else "https://www.tender247.com" + href
                org_el = row.select_one(".org, .dept, td:nth-child(2)")
                org = org_el.get_text(strip=True) if org_el else ""
                date_el = row.select_one(".date, td:nth-child(3), .deadline")
                deadline = date_el.get_text(strip=True) if date_el else ""

                bids.append({
                    "bid_id": make_bid_id("Tender247", title, url_bid),
                    "title": title,
                    "description": "India/South Asia tender",
                    "organization": org,
                    "country": "India",
                    "region": "India",
                    "bid_value": "",
                    "currency": "INR",
                    "submission_deadline": deadline,
                    "equipment_category": categorize(title),
                    "source_portal": "Tender247",
                    "source_url": url_bid,
                    "status": "active",
                })
            time.sleep(1)
    except Exception as e:
        logger.warning(f"Tender247 error: {e}")
    return bids


# ---------------------------------------------------------------------------
# PORTAL 5 — Tenderspage.com (global aggregator, free)
# ---------------------------------------------------------------------------
def scrape_tenderspage() -> List[Dict]:
    bids = []
    keywords = ["garbage tipper", "refuse compactor", "waste truck", "street sweeper"]
    for kw in keywords:
        try:
            url = f"https://www.tenderspage.com/search/?q={requests.utils.quote(kw)}"
            r = safe_get(url, timeout=15)
            if not r:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            items = soup.select(".tender-item, .result, article, .post")
            for item in items[:6]:
                title_el = item.select_one("h2 a, h3 a, .tender-title a, a")
                if not title_el:
                    continue
                title = title_el.get_text(strip=True)
                if not title or not is_relevant(title):
                    continue
                href = title_el.get("href", "")
                url_bid = href if href.startswith("http") else "https://www.tenderspage.com" + href
                country_el = item.select_one(".country, .location, .flag")
                country = country_el.get_text(strip=True) if country_el else "Global"
                date_el = item.select_one(".date, time, .deadline")
                deadline = date_el.get_text(strip=True) if date_el else ""

                bids.append({
                    "bid_id": make_bid_id("TendersPage", title, url_bid),
                    "title": title,
                    "description": f"Global tender: {kw}",
                    "organization": "",
                    "country": country,
                    "region": country,
                    "bid_value": "",
                    "currency": "",
                    "submission_deadline": deadline,
                    "equipment_category": categorize(title),
                    "source_portal": "TendersPage",
                    "source_url": url_bid,
                    "status": "active",
                })
        except Exception as e:
            logger.warning(f"TendersPage error '{kw}': {e}")
        time.sleep(1)
    return bids


# ---------------------------------------------------------------------------
# PORTAL 6 — UNGM (UN Global Marketplace — Africa/Nepal/Bangladesh UN projects)
# ---------------------------------------------------------------------------
def scrape_ungm() -> List[Dict]:
    bids = []
    try:
        url = "https://www.ungm.org/Public/Notice"
        params = {"k": "waste collection vehicle", "p": 1}
        r = safe_get(url, params=params, timeout=20)
        if not r:
            return bids
        soup = BeautifulSoup(r.text, "html.parser")
        items = soup.select(".notice-item, tr.odd, tr.even, table tbody tr")
        for item in items[:10]:
            title_el = item.select_one("a.noticeTitle, td a, h4 a")
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            if not is_relevant(title):
                continue
            href = title_el.get("href", "")
            url_bid = ("https://www.ungm.org" + href) if href.startswith("/") else href
            country_el = item.select_one(".country, td:nth-child(3)")
            country = country_el.get_text(strip=True) if country_el else "UN"
            deadline_el = item.select_one(".deadline, td:nth-child(4)")
            deadline = deadline_el.get_text(strip=True) if deadline_el else ""

            bids.append({
                "bid_id": make_bid_id("UNGM", title, url_bid),
                "title": title,
                "description": "UN procurement notice",
                "organization": "United Nations",
                "country": country,
                "region": country,
                "bid_value": "",
                "currency": "USD",
                "submission_deadline": deadline,
                "equipment_category": categorize(title),
                "source_portal": "UNGM",
                "source_url": url_bid,
                "status": "active",
            })
    except Exception as e:
        logger.warning(f"UNGM error: {e}")
    return bids


# ---------------------------------------------------------------------------
# MAIN RUNNER
# ---------------------------------------------------------------------------
SCRAPERS = [
    ("IndiaMART", scrape_indiamart_leads),
    ("TenderTiger", scrape_tendertiger),
    ("BidDetail", scrape_biddetail),
    ("Tender247", scrape_tender247),
    ("TendersPage", scrape_tenderspage),
    ("UNGM", scrape_ungm),
]


def run_all_scrapers() -> List[Dict]:
    all_bids = []
    seen_ids = set()

    for name, fn in SCRAPERS:
        logger.info(f"Scraping: {name}")
        try:
            bids = fn()
            new = [b for b in bids if b["bid_id"] not in seen_ids]
            seen_ids.update(b["bid_id"] for b in new)
            all_bids.extend(new)
            logger.info(f"  Got {len(new)} bids from {name}")
        except Exception as e:
            logger.error(f"  Error in {name}: {e}")
        time.sleep(2)

    logger.info(f"Total bids collected: {len(all_bids)}")
    return all_bids
