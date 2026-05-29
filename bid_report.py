#!/usr/bin/env python3
"""Excel report — with Qty, State, EMD, Estimated Budget columns"""

import io
from datetime import datetime
from typing import List, Dict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BLUE  = "1F5C8B"
GREEN = "1E8449"
WHITE = "FFFFFF"
GRAY  = "F2F3F4"
LIGHT_BLUE  = "EBF5FB"
LIGHT_GREEN = "D5F5E3"
ORANGE_BG   = "FAD7A0"
ORANGE_FG   = "784212"


def hfont(bold=True, color=WHITE, size=10):
    return Font(bold=bold, color=color, size=size, name="Calibri")

def fill(c):
    return PatternFill(start_color=c, end_color=c, fill_type="solid")

def bdr():
    s = Side(style="thin", color="CCCCCC")
    return Border(left=s, right=s, top=s, bottom=s)

def cal(h="left"):
    return Alignment(horizontal=h, vertical="center", wrap_text=True)


def generate_excel_report(new_bids, all_bids, report_date=None):
    report_date = report_date or datetime.now().strftime("%Y-%m-%d")
    wb = Workbook()
    wb.remove(wb.active)

    # ── Summary ───────────────────────────────────────────────────────────────
    ws = wb.create_sheet("Summary")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 20

    ws.merge_cells("A1:B1")
    c = ws["A1"]
    c.value = f"Waste Equipment Bid Report — {report_date}"
    c.font = Font(bold=True, size=13, color=WHITE, name="Calibri")
    c.fill = fill(BLUE); c.alignment = cal("center")
    ws.row_dimensions[1].height = 28

    from collections import Counter
    rows = [
        ("Metric", "Value"),
        ("New Bids Today", len(new_bids)),
        ("Total Bids (30 days)", len(all_bids)),
        ("States Covered", len({b.get("state","") for b in all_bids if b.get("state")})),
        ("Equipment Categories", len({b.get("equipment_category","") for b in all_bids})),
        ("Report Generated", datetime.now().strftime("%Y-%m-%d %H:%M")),
    ]
    for i, (label, value) in enumerate(rows, 3):
        c1 = ws.cell(row=i, column=1, value=label)
        c2 = ws.cell(row=i, column=2, value=value)
        if i == 3:
            c1.font = hfont(); c2.font = hfont()
            c1.fill = fill(BLUE); c2.fill = fill(BLUE)
        else:
            bg = GRAY if i % 2 == 0 else WHITE
            c1.font = Font(bold=True, name="Calibri", size=10)
            c2.font = Font(name="Calibri", size=10)
            c1.fill = fill(bg); c2.fill = fill(bg)
        for c in (c1, c2):
            c.border = bdr(); c.alignment = cal()
        ws.row_dimensions[i].height = 20

    if all_bids:
        states = Counter(b.get("state","Unknown") or "Unknown" for b in all_bids)
        cats   = Counter(b.get("equipment_category","Unknown") for b in all_bids)
        start  = len(rows) + 5

        ws.cell(row=start, column=1, value="By State").font  = hfont(color=BLUE)
        ws.cell(row=start, column=2, value="Bids").font      = hfont(color=BLUE)
        for i,(s,n) in enumerate(states.most_common(12), start+1):
            ws.cell(row=i,column=1,value=s).font = Font(name="Calibri",size=10)
            ws.cell(row=i,column=2,value=n).font = Font(name="Calibri",size=10)

        ws.column_dimensions["D"].width = 26
        ws.column_dimensions["E"].width = 10
        ws.cell(row=start, column=4, value="By Equipment").font = hfont(color=BLUE)
        ws.cell(row=start, column=5, value="Bids").font          = hfont(color=BLUE)
        for i,(cat,n) in enumerate(cats.most_common(), start+1):
            ws.cell(row=i,column=4,value=cat).font = Font(name="Calibri",size=10)
            ws.cell(row=i,column=5,value=n).font   = Font(name="Calibri",size=10)

    # ── Bid sheets ────────────────────────────────────────────────────────────
    ws2 = wb.create_sheet("New Today")
    _write_table(ws2, new_bids, f"New Bids — {report_date}", GREEN, LIGHT_GREEN)

    ws3 = wb.create_sheet("All Bids (30d)")
    _write_table(ws3, all_bids, "All Bids — Last 30 Days", BLUE, LIGHT_BLUE)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _write_table(ws, bids, title, hdr_color, alt_color):
    ws.sheet_view.showGridLines = False

    COLS = [
        ("Bid No / Title",        42),
        ("Equipment Type",        20),
        ("Organization",          28),
        ("State",                 16),
        ("Qty",                    7),
        ("Start Date",            13),
        ("End Date / Deadline",   16),
        ("EMD Mandatory",         14),
        ("EMD Amount (INR)",      16),
        ("Est. Bid Value (INR)",   18),
        ("Portal",                12),
        ("Link",                  42),
    ]

    for i,(name,width) in enumerate(COLS,1):
        ws.column_dimensions[get_column_letter(i)].width = width

    # Title row
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=len(COLS))
    t = ws.cell(row=1,column=1,value=title)
    t.font = Font(bold=True,size=13,color=WHITE,name="Calibri")
    t.fill = fill(hdr_color)
    t.alignment = cal("center")
    ws.row_dimensions[1].height = 28

    if not bids:
        ws.cell(row=3,column=1,value="No bids found.")
        return

    # Header row
    for j,(h,_) in enumerate(COLS,1):
        c = ws.cell(row=2,column=j,value=h)
        c.font = hfont(); c.fill = fill(hdr_color)
        c.alignment = cal("center"); c.border = bdr()
    ws.row_dimensions[2].height = 22

    # Data rows
    for i,bid in enumerate(bids,3):
        bg = alt_color if i%2==0 else WHITE
        pf = fill(bg)

        # Build title cell with bid number
        url   = bid.get("source_url","")
        b_no  = re.search(r'GEM/\S+', url)
        b_no  = b_no.group(0) if b_no else ""
        title_val = f"{bid.get('title','')}\n({b_no})" if b_no else bid.get('title','')

        row_data = [
            title_val,
            bid.get("equipment_category",""),
            bid.get("organization",""),
            bid.get("state",""),
            bid.get("quantity",""),
            bid.get("start_date",""),
            bid.get("submission_deadline",""),
            bid.get("emd_mandatory",""),
            bid.get("emd_amount",""),
            bid.get("estimated_budget",""),
            bid.get("source_portal",""),
            url,
        ]

        s = Side(style="thin",color="CCCCCC")
        bd = Border(left=s,right=s,top=s,bottom=s)

        for j,val in enumerate(row_data,1):
            c = ws.cell(row=i,column=j,value=val)
            c.font  = Font(name="Calibri",size=9)
            c.fill  = pf; c.border = bd
            c.alignment = cal()
            # Highlight EMD = Yes in orange
            if j==8 and str(val).lower()=="yes":
                c.fill = fill(ORANGE_BG)
                c.font = Font(name="Calibri",size=9,bold=True,color=ORANGE_FG)

        ws.row_dimensions[i].height = 36

    ws.freeze_panes = "A3"
    ws.auto_filter.ref = f"A2:{get_column_letter(len(COLS))}{len(bids)+2}"

import re

# Note: The above file already has the complete implementation
