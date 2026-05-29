# 🗑️ Waste Equipment Bid Finder Agent

Automated agent that scrapes procurement portals across **India, Bangladesh, Nepal & Africa**
every day and emails you a digest with an Excel report.

---

## ⚡ Quick Start (5 minutes)

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure your email
Edit `monitoring_config.json`:
```json
{
  "alerts": {
    "email_recipients": ["you@youremail.com"],
    "email_username":   "yourgmail@gmail.com",
    "email_password":   "xxxx xxxx xxxx xxxx"
  },
  "monitoring": {
    "send_time": "07:00"
  }
}
```

> **Gmail users:** You need an **App Password**, not your regular password.
> Go to → Google Account → Security → 2-Step Verification → App Passwords → Create one for "Mail".

### 3. Test setup
```bash
python test_setup.py
```

### 4. Run the agent
```bash
python run_agent.py
```
- Runs a scrape immediately on startup
- Then sends the email report every day at 07:00 (configurable)
- Keeps running — use `Ctrl+C` to stop

### One-off manual run
```bash
python run_agent.py --run-now
```

---

## 📁 Files

| File | Purpose |
|------|---------|
| `run_agent.py` | **Main entry point** — start here |
| `bid_scraper.py` | Scrapes 6 procurement portals |
| `bid_database.py` | SQLite storage & deduplication |
| `bid_report.py` | Generates styled Excel workbook |
| `bid_emailer.py` | Sends HTML email + Excel attachment |
| `monitoring_config.json` | Your settings |
| `test_setup.py` | Verifies everything works |

---

## 🌐 Portals Monitored

| Portal | Region | Equipment Focus |
|--------|--------|----------------|
| India CPPP (eprocure.gov.in) | India | All categories |
| GeM India (gem.gov.in) | India | New procurement |
| Bangladesh e-GP | Bangladesh | All categories |
| UNGM | Global/Africa | UN agencies |
| Africa Tenders Portal | Africa | All categories |
| TendersInfo | Global | Aggregated |

---

## 🚛 Equipment Types Tracked

- Garbage Tippers
- Refuse Compactors
- Waste Collection Trucks
- Street Sweepers
- Recycling Vehicles
- General Waste Equipment

---

## 📧 What the Email Looks Like

- **Subject:** `🗑️ Bid Report 2025-05-24 — 12 new waste equipment tenders found`
- **Body:** HTML email with stats banner + table of new bids with links
- **Attachment:** Excel with 3 sheets:
  - 📊 Summary (stats + country & category breakdown)
  - 🆕 New Today (today's new bids)
  - 📋 All Bids 30d (full 30-day history)

---

## 🛠️ Configuration Options

```json
{
  "monitoring": {
    "send_time": "07:00",       ← When to send the daily email (24h local time)
    "run_on_start": true        ← Run a cycle immediately when agent starts
  },
  "alerts": {
    "email_recipients": ["..."],
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "email_username": "...",
    "email_password": "..."
  },
  "filters": {
    "excluded_keywords": ["scrap", "repair only"],
    "equipment_types": ["Garbage Tippers", ...]
  }
}
```

---

## 🔍 Logs & Data

- `bid_monitoring.log` — Full activity log
- `bid_monitoring.db` — SQLite database (all bids, deduplication history)

---

## ⚙️ Run as a Background Service (optional)

**Linux/Mac — using nohup:**
```bash
nohup python run_agent.py > agent.out 2>&1 &
```

**Windows — using pythonw:**
```bash
start /b pythonw run_agent.py
```
