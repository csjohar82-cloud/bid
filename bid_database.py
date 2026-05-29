#!/usr/bin/env python3
"""SQLite database — with qty, state, emd, estimated_budget, start_date"""

import sqlite3, logging, json
from datetime import datetime, timedelta
from typing import List, Dict

logger = logging.getLogger(__name__)

class BidDatabase:
    def __init__(self, db_file="bid_monitoring.db"):
        self.db_file = db_file
        self.conn = sqlite3.connect(db_file, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._setup()

    def _setup(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS bids (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                bid_id              TEXT UNIQUE NOT NULL,
                title               TEXT,
                description         TEXT,
                organization        TEXT,
                state               TEXT DEFAULT '',
                country             TEXT,
                region              TEXT,
                bid_value           TEXT,
                currency            TEXT,
                quantity            TEXT DEFAULT '',
                emd_mandatory       TEXT DEFAULT '',
                emd_amount          TEXT DEFAULT '',
                estimated_budget    TEXT DEFAULT '',
                start_date          TEXT DEFAULT '',
                submission_deadline TEXT,
                equipment_category  TEXT,
                source_portal       TEXT,
                source_url          TEXT,
                status              TEXT DEFAULT 'active',
                created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS run_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                bids_found INTEGER, new_bids INTEGER,
                portals TEXT, status TEXT
            );
        """)
        for col, defn in [
            ("state", "TEXT DEFAULT ''"),
            ("quantity", "TEXT DEFAULT ''"),
            ("emd_mandatory", "TEXT DEFAULT ''"),
            ("emd_amount", "TEXT DEFAULT ''"),
            ("estimated_budget", "TEXT DEFAULT ''"),
            ("start_date", "TEXT DEFAULT ''"),
        ]:
            try:
                self.conn.execute(f"ALTER TABLE bids ADD COLUMN {col} {defn}")
            except sqlite3.OperationalError:
                pass
        self.conn.commit()

    def save_bids(self, bids):
        new_bids = []
        for bid in bids:
            try:
                cur = self.conn.execute(
                    """INSERT OR IGNORE INTO bids
                       (bid_id,title,description,organization,state,
                        country,region,bid_value,currency,
                        quantity,emd_mandatory,emd_amount,estimated_budget,
                        start_date,submission_deadline,
                        equipment_category,source_portal,source_url,status)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (bid["bid_id"], bid["title"], bid.get("description",""),
                     bid.get("organization",""), bid.get("state",""),
                     bid.get("country",""), bid.get("region",""),
                     bid.get("bid_value",""), bid.get("currency",""),
                     bid.get("quantity",""), bid.get("emd_mandatory",""),
                     bid.get("emd_amount",""), bid.get("estimated_budget",""),
                     bid.get("start_date",""), bid.get("submission_deadline",""),
                     bid.get("equipment_category",""), bid.get("source_portal",""),
                     bid.get("source_url",""), bid.get("status","active")))
                if cur.rowcount > 0:
                    new_bids.append(bid)
            except sqlite3.Error as e:
                logger.error(f"DB error: {e}")
        self.conn.commit()
        return new_bids

    def get_recent_bids(self, days=1):
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        rows = self.conn.execute(
            "SELECT * FROM bids WHERE created_at >= ? ORDER BY created_at DESC",
            (cutoff,)).fetchall()
        return [dict(r) for r in rows]

    def get_all_bids(self, days=30):
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        rows = self.conn.execute(
            "SELECT * FROM bids WHERE created_at >= ? ORDER BY created_at DESC",
            (cutoff,)).fetchall()
        return [dict(r) for r in rows]

    def log_run(self, bids_found, new_bids, portals, status):
        self.conn.execute(
            "INSERT INTO run_log (bids_found,new_bids,portals,status) VALUES (?,?,?,?)",
            (bids_found, new_bids, json.dumps(portals), status))
        self.conn.commit()
