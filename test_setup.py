#!/usr/bin/env python3
"""
Quick setup verification for the Waste Equipment Bid Finder Agent
"""

import sys
import json
import sqlite3
from datetime import datetime


def check(label, fn):
    try:
        ok, msg = fn()
        icon = "✅" if ok else "❌"
        print(f"  {icon} {label}: {msg}")
        return ok
    except Exception as e:
        print(f"  ❌ {label}: Exception — {e}")
        return False


def test_python():
    v = sys.version_info
    ok = v.major == 3 and v.minor >= 8
    return ok, f"Python {v.major}.{v.minor}.{v.micro} {'(OK)' if ok else '(need 3.8+)'}"


def test_packages():
    pkgs = ["pandas", "openpyxl", "requests", "bs4", "schedule"]
    missing = []
    for p in pkgs:
        try:
            __import__(p)
        except ImportError:
            missing.append(p)
    if missing:
        return False, f"Missing: {', '.join(missing)}  →  pip install -r requirements.txt"
    return True, "All packages installed"


def test_config():
    try:
        with open("monitoring_config.json") as f:
            cfg = json.load(f)
        username = cfg.get("alerts", {}).get("email_username", "")
        if "your-gmail" in username or not username:
            return False, "Email not configured yet — edit monitoring_config.json"
        return True, f"Email configured: {username}"
    except FileNotFoundError:
        return False, "monitoring_config.json not found"


def test_database():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)")
    conn.execute("INSERT INTO t (v) VALUES (?)", ("ok",))
    row = conn.execute("SELECT v FROM t").fetchone()
    conn.close()
    return row and row[0] == "ok", "SQLite working"


def test_internet():
    try:
        import requests
        r = requests.get("https://www.google.com", timeout=8)
        return r.status_code == 200, f"HTTP {r.status_code}"
    except Exception as e:
        return False, str(e)


def test_scraper_import():
    try:
        from bid_scraper import run_all_scrapers
        return True, "bid_scraper.py importable"
    except ImportError as e:
        return False, str(e)


if __name__ == "__main__":
    print("=" * 58)
    print("  🧪 Waste Equipment Bid Finder — Setup Check")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 58)

    results = [
        check("Python version",   test_python),
        check("Python packages",  test_packages),
        check("Config file",      test_config),
        check("SQLite database",  test_database),
        check("Internet access",  test_internet),
        check("Scraper module",   test_scraper_import),
    ]

    passed = sum(results)
    total = len(results)
    print()
    print(f"  Result: {passed}/{total} checks passed")

    if passed == total:
        print("  🎉 All good! Run:  python run_agent.py")
    elif passed >= total - 1 and not results[2]:
        print("  ⚠️  Update your email in monitoring_config.json, then run:")
        print("       python run_agent.py")
    else:
        print("  🔧 Fix the issues above, then re-run this script.")
    print("=" * 58)
