#!/usr/bin/env python3
"""
Waste Equipment Bid Finder Agent — Main Runner
Runs daily, scrapes portals, saves to DB, sends email with Excel report
"""

import json
import logging
import os
import sys
import time
import argparse
from datetime import datetime

import schedule


# ─── Logging ──────────────────────────────────────────────────────────────────
import io as _io
_file_handler = logging.FileHandler("bid_monitoring.log", encoding="utf-8")
_file_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
_stream_handler = logging.StreamHandler(_io.TextIOWrapper(
    _io.open(sys.stdout.fileno(), "wb", closefd=False), encoding="utf-8", errors="replace"
) if hasattr(sys.stdout, "fileno") else sys.stdout)
_stream_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
logging.basicConfig(
    level=logging.INFO,
    handlers=[_file_handler, _stream_handler],
)
logger = logging.getLogger(__name__)


# ─── Config ───────────────────────────────────────────────────────────────────
DEFAULT_CONFIG = {
    "monitoring": {
        "send_time": "07:00",          # Daily email send time (24h, local time)
        "run_on_start": True,          # Run immediately on startup
    },
    "alerts": {
        "email_recipients": ["your-email@example.com"],
        "smtp_server": "smtp.gmail.com",
        "smtp_port": 587,
        "email_username": "your-gmail@gmail.com",
        "email_password": "your-app-password",
    },
    "filters": {
        "min_bid_value": 0,
        "excluded_keywords": ["scrap", "disposal only", "maintenance only", "repair only"],
        "priority_keywords": ["new", "purchase", "supply", "procurement", "acquisition"],
        "target_regions": ["india", "bangladesh", "nepal", "africa"],
        "equipment_types": [
            "Garbage Tippers", "Refuse Compactors", "Waste Collection Trucks",
            "Recycling Vehicles", "Street Sweepers",
        ],
    },
    "storage": {
        "database_file": "bid_monitoring.db",
    },
}


def load_config(path: str = "monitoring_config.json") -> dict:
    if not os.path.exists(path):
        with open(path, "w") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        logger.warning(f"Created default config at {path} — please update email credentials!")
        cfg = DEFAULT_CONFIG.copy()
    else:
        with open(path) as f:
            cfg = json.load(f)
        # Deep merge with defaults
        for k, v in DEFAULT_CONFIG.items():
            if k not in cfg:
                cfg[k] = v
            elif isinstance(v, dict):
                for kk, vv in v.items():
                    cfg[k].setdefault(kk, vv)

    # Override with environment variables if set (for cloud deployment)
    import os as _os
    if _os.environ.get("EMAIL_USERNAME"):
        cfg["alerts"]["email_username"] = _os.environ["EMAIL_USERNAME"]
    if _os.environ.get("EMAIL_PASSWORD"):
        cfg["alerts"]["email_password"] = _os.environ["EMAIL_PASSWORD"]
    if _os.environ.get("EMAIL_RECIPIENTS"):
        cfg["alerts"]["email_recipients"] = _os.environ["EMAIL_RECIPIENTS"].split(",")
    if _os.environ.get("SEND_TIME"):
        cfg["monitoring"]["send_time"] = _os.environ["SEND_TIME"]

    return cfg


# ─── Core cycle ───────────────────────────────────────────────────────────────
def run_cycle(config: dict):
    from bid_scraper import run_all_scrapers
    from bid_database import BidDatabase
    from bid_report import generate_excel_report
    from bid_emailer import send_daily_report

    report_date = datetime.now().strftime("%Y-%m-%d")
    logger.info(f"--- Starting bid cycle for {report_date} ━━━")

    db = BidDatabase(config["storage"]["database_file"])

    # 1. Scrape
    logger.info("Step 1/4 — Scraping procurement portals...")
    all_scraped = run_all_scrapers()
    logger.info(f"  Scraped {len(all_scraped)} relevant bids total")

    # 2. Save (dedup)
    logger.info("Step 2/4 — Saving to database...")
    new_bids = db.save_bids(all_scraped)
    logger.info(f"  {len(new_bids)} new bids (not seen before)")

    # 3. Generate Excel
    logger.info("Step 3/4 — Generating Excel report...")
    all_recent = db.get_all_bids(days=30)
    excel_bytes = generate_excel_report(new_bids, all_recent, report_date)
    logger.info(f"  Excel report ready ({len(excel_bytes)//1024} KB)")

    # 4. Send email
    logger.info("Step 4/4 — Sending email report...")
    sent = send_daily_report(config, new_bids, all_recent, excel_bytes, report_date)

    # Log run
    portals = list(set(b.get("source_portal", "") for b in all_scraped))
    db.log_run(
        bids_found=len(all_scraped),
        new_bids=len(new_bids),
        portals=portals,
        status="email_sent" if sent else "email_failed",
    )

    logger.info(f"--- Cycle complete: {len(new_bids)} new bids, email {'sent ✅' if sent else 'failed ❌'} ━━━")


# ─── Entry point ──────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Waste Equipment Bid Finder Agent")
    parser.add_argument("--run-now", action="store_true", help="Run immediately and exit")
    parser.add_argument("--config", default="monitoring_config.json", help="Config file path")
    parser.add_argument("--time", default=None, help="Override send time (HH:MM)")
    args = parser.parse_args()

    print("=" * 62)
    print("  🗑️  Waste Equipment Bid Finder Agent")
    print(f"  📅  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 62)

    config = load_config(args.config)

    send_time = args.time or config["monitoring"].get("send_time", "07:00")

    if args.run_now:
        run_cycle(config)
        sys.exit(0)

    # Run immediately on start if configured
    if config["monitoring"].get("run_on_start", True):
        logger.info("Running initial cycle on startup...")
        run_cycle(config)

    # Schedule daily run
    schedule.every().day.at(send_time).do(run_cycle, config=config)
    logger.info(f"[SCHEDULED] Daily run at {send_time} — agent is running.")
    logger.info("   Press Ctrl+C to stop.")

    try:
        while True:
            schedule.run_pending()
            time.sleep(30)
    except KeyboardInterrupt:
        logger.info("\n⏹️ Agent stopped by user.")


if __name__ == "__main__":
    main()
