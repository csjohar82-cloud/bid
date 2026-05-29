#!/usr/bin/env python3
"""
Email sender — sends daily bid digest with Excel attachment
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


def build_html_body(new_bids: List[Dict], all_count: int, report_date: str) -> str:
    """Render a professional HTML email body."""

    def cat_icon(cat: str) -> str:
        icons = {
            "Garbage Tipper": "🚛",
            "Refuse Compactor": "🗜️",
            "Street Sweeper": "🧹",
            "Recycling Vehicle": "♻️",
            "Waste Collection Truck": "🚚",
            "General Waste Equipment": "🗑️",
        }
        return icons.get(cat, "🗑️")

    bid_rows = ""
    for bid in new_bids[:20]:  # cap at 20 in email body
        icon = cat_icon(bid.get("equipment_category", ""))
        url = bid.get("source_url", "#")
        title = bid.get("title", "Untitled")[:80]
        deadline = bid.get("submission_deadline", "—")
        country = bid.get("country", "—")
        cat = bid.get("equipment_category", "—")
        portal = bid.get("source_portal", "—")
        org = bid.get("organization", "—")[:50]

        bid_rows += f"""
        <tr>
          <td style="padding:10px 12px; border-bottom:1px solid #e8e8e8;">
            {icon} <a href="{url}" style="color:#1a73e8; text-decoration:none; font-weight:600;">{title}</a><br>
            <span style="color:#777; font-size:12px;">📍 {country} &nbsp;|&nbsp; 🏢 {org}</span>
          </td>
          <td style="padding:10px 12px; border-bottom:1px solid #e8e8e8; font-size:13px; color:#444;">{cat}</td>
          <td style="padding:10px 12px; border-bottom:1px solid #e8e8e8; font-size:13px; color:#444;">{portal}</td>
          <td style="padding:10px 12px; border-bottom:1px solid #e8e8e8; font-size:13px; color:{'#c0392b' if deadline else '#444'}; font-weight:{'bold' if deadline else 'normal'};">{deadline}</td>
        </tr>"""

    no_bids_msg = ""
    if not new_bids:
        no_bids_msg = """
        <div style="text-align:center; padding:40px; color:#777;">
          <p style="font-size:16px;">No new bids found today.</p>
          <p>The agent monitored all portals — check back tomorrow or review the 30-day data in the attachment.</p>
        </div>"""

    table = f"""
    <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;">
      <thead>
        <tr style="background:#1F5C8B; color:white;">
          <th style="padding:12px; text-align:left; font-size:13px;">Tender Title</th>
          <th style="padding:12px; text-align:left; font-size:13px;">Equipment Type</th>
          <th style="padding:12px; text-align:left; font-size:13px;">Portal</th>
          <th style="padding:12px; text-align:left; font-size:13px;">Deadline</th>
        </tr>
      </thead>
      <tbody>
        {bid_rows if new_bids else f'<tr><td colspan="4">{no_bids_msg}</td></tr>'}
      </tbody>
    </table>""" if new_bids else no_bids_msg

    more_note = ""
    if len(new_bids) > 20:
        more_note = f'<p style="color:#777; font-size:12px; text-align:center;">Showing 20 of {len(new_bids)} new bids. See the attached Excel for the full list.</p>'

    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="margin:0; padding:0; background:#f4f6f9; font-family:'Segoe UI', Arial, sans-serif;">

<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f6f9; padding:30px 0;">
<tr><td align="center">
<table width="680" cellpadding="0" cellspacing="0" style="background:#ffffff; border-radius:10px; overflow:hidden; box-shadow:0 2px 8px rgba(0,0,0,0.1);">

  <!-- Header -->
  <tr>
    <td style="background:linear-gradient(135deg, #1F5C8B 0%, #145080 100%); padding:32px 40px; text-align:center;">
      <h1 style="margin:0; color:white; font-size:26px;">🗑️ Waste Equipment Bid Finder</h1>
      <p style="margin:8px 0 0; color:#aecfe8; font-size:14px;">Daily Procurement Intelligence Report &mdash; {report_date}</p>
    </td>
  </tr>

  <!-- Stats banner -->
  <tr>
    <td style="background:#EBF5FB; padding:20px 40px;">
      <table width="100%" cellpadding="0" cellspacing="0">
        <tr>
          <td align="center" style="padding:10px;">
            <span style="font-size:32px; font-weight:700; color:#1F5C8B;">{len(new_bids)}</span><br>
            <span style="font-size:12px; color:#777; text-transform:uppercase;">New Bids Today</span>
          </td>
          <td align="center" style="padding:10px; border-left:1px solid #ccc;">
            <span style="font-size:32px; font-weight:700; color:#1E8449;">{all_count}</span><br>
            <span style="font-size:12px; color:#777; text-transform:uppercase;">Total (30 days)</span>
          </td>
          <td align="center" style="padding:10px; border-left:1px solid #ccc;">
            <span style="font-size:32px; font-weight:700; color:#CA6F1E;">6</span><br>
            <span style="font-size:12px; color:#777; text-transform:uppercase;">Portals Monitored</span>
          </td>
        </tr>
      </table>
    </td>
  </tr>

  <!-- Bid table -->
  <tr>
    <td style="padding:24px 40px 10px;">
      <h2 style="color:#1F5C8B; font-size:16px; margin:0 0 16px;">📋 New Tenders Found Today</h2>
      {table}
      {more_note}
    </td>
  </tr>

  <!-- Attachment note -->
  <tr>
    <td style="padding:16px 40px 24px;">
      <div style="background:#FEF9E7; border-left:4px solid #F39C12; padding:14px 16px; border-radius:4px;">
        <strong style="color:#784212;">📎 Excel Report Attached</strong><br>
        <span style="color:#7D6608; font-size:13px;">
          The attached Excel file contains all new bids, 30-day history, and breakdowns by country and equipment type.
        </span>
      </div>
    </td>
  </tr>

  <!-- Portals monitored -->
  <tr>
    <td style="padding:0 40px 24px;">
      <h3 style="color:#555; font-size:13px; margin:0 0 10px;">Portals Monitored:</h3>
      <p style="color:#777; font-size:12px; margin:0; line-height:1.8;">
        🇮🇳 India CPPP &nbsp;|&nbsp; 🛒 GeM India &nbsp;|&nbsp; 🇧🇩 Bangladesh e-GP &nbsp;|&nbsp;
        🌍 Africa Tenders Portal &nbsp;|&nbsp; 🌐 UNGM &nbsp;|&nbsp; 📡 TendersInfo
      </p>
    </td>
  </tr>

  <!-- Footer -->
  <tr>
    <td style="background:#2C3E50; padding:20px 40px; text-align:center;">
      <p style="color:#aaa; font-size:11px; margin:0;">
        Waste Equipment Bid Finder &mdash; Automated daily report &mdash; {datetime.now().strftime('%Y-%m-%d %H:%M')} IST<br>
        This email was generated automatically. Check log file for scraper details.
      </p>
    </td>
  </tr>

</table>
</td></tr>
</table>
</body>
</html>"""
    return html


def send_daily_report(
    config: dict,
    new_bids: List[Dict],
    all_bids: List[Dict],
    excel_bytes: bytes,
    report_date: str,
):
    """Send HTML email with Excel attachment."""
    alerts_cfg = config.get("alerts", {})
    smtp_server = alerts_cfg.get("smtp_server", "smtp.gmail.com")
    smtp_port = int(alerts_cfg.get("smtp_port", 587))
    username = alerts_cfg.get("email_username", "")
    password = alerts_cfg.get("email_password", "")
    recipients = alerts_cfg.get("email_recipients", [])

    if not username or not password:
        logger.warning("Email credentials not configured — skipping email send.")
        return False

    if not recipients:
        logger.warning("No email recipients configured.")
        return False

    subject = (
        f"🗑️ Bid Report {report_date} — {len(new_bids)} new waste equipment tenders found"
        if new_bids
        else f"🗑️ Bid Report {report_date} — No new tenders today"
    )

    msg = MIMEMultipart("alternative")
    msg["From"] = username
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject

    # HTML body
    html_body = build_html_body(new_bids, len(all_bids), report_date)
    msg.attach(MIMEText(html_body, "html"))

    # Excel attachment
    attachment = MIMEBase("application", "vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    attachment.set_payload(excel_bytes)
    encoders.encode_base64(attachment)
    filename = f"waste_bids_{report_date.replace('-', '')}.xlsx"
    attachment.add_header("Content-Disposition", f'attachment; filename="{filename}"')
    msg.attach(attachment)

    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.ehlo()
        server.starttls()
        server.login(username, password)
        server.sendmail(username, recipients, msg.as_string())
        server.quit()
        logger.info(f"✅ Email sent to {', '.join(recipients)}")
        return True
    except smtplib.SMTPAuthenticationError:
        logger.error("❌ SMTP Authentication failed. Check email/password in config.")
        return False
    except Exception as e:
        logger.error(f"❌ Failed to send email: {e}")
        return False
