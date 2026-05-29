#!/usr/bin/env python3
"""
Reset the bid database - clears all old bids so fresh ones are scraped
Run this once when upgrading to get clean data
"""
import sqlite3
import os
import shutil
from datetime import datetime

db_file = "bid_monitoring.db"

if os.path.exists(db_file):
    # Backup first
    backup = f"bid_monitoring_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    shutil.copy(db_file, backup)
    print(f"Backup saved: {backup}")
    
    # Clear bids table
    conn = sqlite3.connect(db_file)
    count = conn.execute("SELECT COUNT(*) FROM bids").fetchone()[0]
    conn.execute("DELETE FROM bids")
    conn.commit()
    conn.close()
    print(f"Cleared {count} old bids from database.")
    print("Database reset complete!")
else:
    print("No database found - will be created fresh on next run.")

print("\nNow run: python run_agent.py --run-now")
