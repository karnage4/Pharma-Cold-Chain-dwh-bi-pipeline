"""
Build concise, executive 8-slide 16:9 widescreen presentation:
  demo/Milestone.3.IER.DWH.BI.Demo.pptx
Aligned 1-to-1 with demo/Milestone_3_IER_Demo_Video_Script.md (5-min 3-speaker demo).
"""
import os
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ASSETS = "/tmp/m3_ppt_assets"
OUT_PATH = "/opt/airflow/warehouse/Milestone.3.IER.DWH.BI.Demo.pptx"

NAVY = RGBColor(11, 37, 69)        # #0B2545
NAVY_MID = RGBColor(19, 64, 116)   # #134074
TEAL = RGBColor(14, 124, 123)      # #0E7C7B
TEAL_BG = RGBColor(230, 247, 245)
RED = RGBColor(217, 45, 32)        # #D92D20
RED_BG = RGBColor(254, 242, 242)
AMBER = RGBColor(180, 83, 9)       # #B45309
AMBER_BG = RGBColor(255, 251, 235)
GREEN = RGBColor(15, 157, 88)      # #0F9D58
GREEN_BG = RGBColor(236, 253, 245)
BLUE = RGBColor(29, 78, 216)
SLATE_BG = RGBColor(244, 247, 250) # #F4F7FA
WHITE = RGBColor(255, 255, 255)
BORDER = RGBColor(203, 213, 225)
DARK = RGBColor(15, 23, 42)
BODY = RGBColor(51, 65, 85)
MUTED = RGBColor(100, 116, 139)

FONT = "Segoe UI"
TOTAL_SLIDES = 8


def set_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill_color, border_color=None, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    s = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill_color
    if border_color:
        s.line.color.rgb = border_color
        s.line.width = Pt(1.0)
    else:
        s.line.fill.background()
    if rounded and hasattr(s, "adjustments") and len(s.adjustments) > 0:
        s.adjustments[0] = 0.06
    return s


def add_text(slide, x, y, w, h, text, size=14, bold=False, color=DARK, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(4)
    tf.margin_right = Pt(4)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def add_bullets(slide, x, y, w, h, items, size=12.5, color=BODY, space_after=6):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(4)
    tf.margin_right = Pt(4)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        if isinstance(item, tuple):
            lead, rest = item
            r1 = p.add_run()
            r1.text = "• " + lead + " "
            r1.font.name = FONT
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.color.rgb = DARK
            r2 = p.add_run()
            r2.text = rest
            r2.font.name = FONT
            r2.font.size = Pt(size)
            r2.font.color.rgb = color
        else:
            r = p.add_run()
            r.text = "• " + item
            r.font.name = FONT
            r.font.size = Pt(size)
            r.font.color.rgb = color
    return tb


def add_header(slide, title, subtitle, num, speaker_badge):
    add_rect(slide, 0, 0, 13.333, 0.92, NAVY)
    add_rect(slide, 0, 0.92, 13.333, 0.05, TEAL)
    add_text(slide, 0.45, 0.10, 9.6, 0.44, title, size=21, bold=True, color=WHITE)
    add_text(slide, 0.45, 0.54, 9.6, 0.30, subtitle, size=11.5, color=RGBColor(203, 213, 225))
    # Speaker badge pill
    add_rect(slide, 10.30, 0.22, 2.65, 0.44, TEAL, rounded=True)
    add_text(slide, 10.30, 0.29, 2.65, 0.32, speaker_badge, size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    # Footer
    add_text(slide, 0.45, 7.12, 8.5, 0.28, "Pharma Cold Supply Chain DWH & BI  |  Milestone 3: Inventory, Expiry & Replenishment (IER)", size=9.5, color=MUTED)
    add_text(slide, 11.4, 7.12, 1.5, 0.28, f"Slide {num} / {TOTAL_SLIDES}", size=9.5, bold=True, color=NAVY, align=PP_ALIGN.RIGHT)


def add_picture_fit(slide, img_name, x, y, max_w, max_h, border=True):
    path = os.path.join(ASSETS, img_name)
    if not os.path.exists(path):
        add_rect(slide, x, y, max_w, max_h, WHITE, BORDER, rounded=True)
        add_text(slide, x, y + max_h / 2 - 0.2, max_w, 0.4, f"[Missing: {img_name}]", size=12, color=RED, align=PP_ALIGN.CENTER)
        return
    with Image.open(path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w, h = iw * ratio, ih * ratio
    px = x + (max_w - w) / 2
    py = y + (max_h - h) / 2
    if border:
        add_rect(slide, px - 0.03, py - 0.03, w + 0.06, h + 0.06, WHITE, BORDER)
    slide.shapes.add_picture(path, Inches(px), Inches(py), width=Inches(w), height=Inches(h))


def add_card(slide, x, y, w, h, accent, heading, body_lines, bg=WHITE, head_size=13, body_size=11.5):
    add_rect(slide, x, y, w, h, bg, BORDER, rounded=True)
    add_rect(slide, x + 0.05, y + 0.01, w - 0.10, 0.07, accent)
    add_text(slide, x + 0.14, y + 0.14, w - 0.28, 0.34, heading, size=head_size, bold=True, color=NAVY)
    if isinstance(body_lines, list):
        add_bullets(slide, x + 0.14, y + 0.48, w - 0.28, h - 0.56, body_lines, size=body_size, space_after=4)
    else:
        add_text(slide, x + 0.14, y + 0.48, w - 0.28, h - 0.56, body_lines, size=body_size, color=BODY)


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ==================== SLIDE 1: TITLE ====================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)
    add_rect(s1, 0, 0, 0.28, 7.5, TEAL)
    add_rect(s1, 0.80, 0.85, 3.60, 0.42, TEAL, rounded=True)
    add_text(s1, 0.80, 0.91, 3.60, 0.32, "MILESTONE 3  |  PHASE 2 IER DEMO", size=12, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

    add_text(s1, 0.80, 1.50, 11.8, 1.25, "Inventory, Expiry & Replenishment (IER)\nData Warehouse & Power BI Control Tower", size=34, bold=True, color=WHITE)
    add_text(s1, 0.80, 2.95, 11.5, 0.65, "Pharmaceutical Cold Supply Chain Automated Pipeline  —  PostgreSQL · DuckDB · Apache Airflow · Grafana · Power BI Desktop", size=14.5, color=RGBColor(203, 213, 225))

    # 4 Big Stat Pills
    stats = [
        ("126,184+", "Daily Warehouse Snapshots", TEAL),
        ("8 Dims × 3 Facts", "Kimball IER Star Schema", BLUE),
        ("7.4× Faster", "OLAP Summary Speedup", GREEN),
        ("Live 2× Refresh", "Airflow → Power BI (38→40m)", AMBER),
    ]
    for i, (val, lbl, col) in enumerate(stats):
        bx = 0.80 + i * 3.00
        add_rect(s1, bx, 3.90, 2.78, 1.22, NAVY_MID, col, rounded=True)
        add_rect(s1, bx + 0.06, 3.91, 2.66, 0.07, col)
        add_text(s1, bx + 0.14, 4.10, 2.50, 0.50, val, size=21, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        add_text(s1, bx + 0.14, 4.66, 2.50, 0.36, lbl, size=11, color=RGBColor(203, 213, 225), align=PP_ALIGN.CENTER)

    # Team bar
    add_rect(s1, 0.80, 5.65, 11.78, 1.15, RGBColor(15, 45, 82), BORDER, rounded=True)
    add_text(s1, 1.05, 5.76, 11.3, 0.32, "TEAM MEMBERS  —  INTELLIGENT DATA ARCHITECTURES (FALL 2026)", size=11, bold=True, color=RGBColor(94, 234, 212))
    add_text(s1, 1.05, 6.14, 11.3, 0.45, "Karam Hussain (27857)   •   Muhammad Ramz (28423)   •   Syed Hamza Ahsan (28903)", size=16, bold=True, color=WHITE)

    # ==================== SLIDE 2: PROBLEM STATEMENT & DATA SCOPE ====================
    s2 = prs.slides.add_slide(blank)
    set_bg(s2, SLATE_BG)
    add_header(s2, "Problem Statement & Upstream Dataset Scope", "Why disconnected factory, carrier, and warehouse data creates stockouts and cold-chain waste", 2, "Karam Hussain (0:00–1:35)")

    add_text(s2, 0.45, 1.12, 12.4, 0.35, "THE BUSINESS PROBLEM WE ARE SOLVING", size=12, bold=True, color=RED)
    add_card(s2, 0.45, 1.50, 3.98, 2.25, RED, "1. Blind Regional Stockouts", [
        ("Patient & Revenue Risk:", "718 → 906 zero-stock events across 6 hubs while sister hubs hold extra packs."),
        ("Late Detection:", "Spreadsheets spot shortages weeks after shelves are already empty."),
    ], bg=RED_BG)
    add_card(s2, 4.68, 1.50, 3.98, 2.25, AMBER, "2. Cold-Room Overstocking", [
        ("Bin Congestion:", "4,494 → 5,258 lot-days exceeding 85% bin capacity choke refrigerated airflow."),
        ("Hidden Imbalance:", "Slow-moving batches block space needed for fast-moving medicines."),
    ], bg=AMBER_BG)
    add_card(s2, 8.91, 1.50, 3.98, 2.25, RED, "3. Expensive Cold-Chain Expiry", [
        ("Disproportionate Loss:", "Cold-chain drugs (2–8 °C) are only 3.1% of lot records yet drive 21.4% of expiry risk."),
        ("Exposure Scale:", "$2.25M sitting inside the 90-day expiry window ($468.6K critical <30d)."),
    ], bg=RED_BG)

    add_text(s2, 0.45, 3.98, 12.4, 0.35, "4 UPSTREAM DATASETS UNIFIED IN PHASE 2 (BASELINE → REFRESH #4)", size=12, bold=True, color=TEAL)
    sources = [
        ("01 Master Catalog", "63 Active SKUs", "Conformed with Phase 1\nMedicine, disease, unit cost & 2–8 °C flag", TEAL),
        ("02 Manufacturing", "561 → 681 Batches", "4 Clarity Pharma plants\nBatch yield (97.2%), lead time & release dates", BLUE),
        ("03 Inbound Delivery", "999 → 1,239 Lines", "5 logistics carriers\nOn-Time In-Full (OTIF), freight $ & transit hrs", NAVY),
        ("04 Warehouse Stock", "112K → 126K Snapshots", "6 regional hubs, 84 zones\nDaily closing packs, FEFO % & 30/60/90d expiry", GREEN),
    ]
    for i, (t, num, desc, col) in enumerate(sources):
        sx = 0.45 + i * 3.15
        add_rect(s2, sx, 4.38, 2.98, 2.45, WHITE, BORDER, rounded=True)
        add_rect(s2, sx + 0.05, 4.39, 2.88, 0.07, col)
        add_text(s2, sx + 0.14, 4.55, 2.70, 0.35, t, size=13, bold=True, color=NAVY)
        add_text(s2, sx + 0.14, 4.95, 2.70, 0.42, num, size=16.5, bold=True, color=col)
        add_text(s2, sx + 0.14, 5.45, 2.70, 1.25, desc, size=11, color=BODY)

    # ==================== SLIDE 3: STAR SCHEMA ====================
    s3 = prs.slides.add_slide(blank)
    set_bg(s3, SLATE_BG)
    add_header(s3, "IER Star Schema Architecture (warehouse/ier.duckdb)", "3 Fact Tables × 8 Dimensions — cleanly conformed with Phase 1 SDI with zero orphan keys", 3, "Karam Hussain")

    add_picture_fit(s3, "ier_star_schema.png", 0.40, 1.12, 8.55, 5.82, border=True)

    add_card(s3, 9.15, 1.12, 3.78, 5.82, TEAL, "Key Schema Design Choices", [
        ("3 Fact Tables:", "Daily warehouse snapshots, inbound carrier deliveries, and factory production batches."),
        ("3 Shared Phase 1 Dims:", "dim_date (extended to 2029 for future expiry dates), dim_medicine, and dim_location."),
        ("5 New IER Dims:", "dim_warehouse, dim_plant, dim_carrier, dim_storage_zone, and dim_ier_junk (38 status combos)."),
        ("Smart Overstock Rule:", "Flagged >85% bin capacity so real cold-room crowding surfaces clearly."),
        ("No Double-Counting:", "Ending inventory uses Month-End snapshots ($5.44M) instead of summing daily rows."),
    ], head_size=14, body_size=11.5)

    # ==================== SLIDE 4: AIRFLOW, OPTIMIZATION & GRAFANA ====================
    s4 = prs.slides.add_slide(blank)
    set_bg(s4, SLATE_BG)
    add_header(s4, "Automated Airflow Pipeline, Optimization & Grafana Health", "8-step automated DAG, daily Parquet partitioning, sub-3ms queries & live DE monitoring", 4, "Muhammad Ramz (1:35–3:10)")

    add_picture_fit(s4, "04_ier_airflow_8task_graph.png", 0.42, 1.12, 6.20, 3.25, border=True)
    add_picture_fit(s4, "03_ier_airflow_grid_details.png", 6.76, 1.12, 6.15, 3.25, border=True)

    metrics = [
        ("7.4× Faster Queries", "Summary tables drop monthly stockout/FEFO queries from 17.7 ms → 2.4 ms.", TEAL),
        ("4.9× Smaller Storage", "Daily snapshots partitioned by SnapshotDate into Parquet (25.3 MB → 5.1 MB).", BLUE),
        ("Zero Errors & $0 Drift", "Automated tests confirm 0 orphan keys & $0.00 difference between DuckDB & Power BI.", GREEN),
        ("Grafana Live Health", "Tracks 194+ batches, 41K+ IoT packets (0.30s latency), storage & query speed.", NAVY),
    ]
    for i, (h, desc, col) in enumerate(metrics):
        mx = 0.42 + i * 3.16
        add_card(s4, mx, 4.56, 3.00, 2.35, col, h, desc, head_size=13, body_size=11.5)

    # ==================== SLIDE 5: POWER BI PAGE 1 ====================
    s5 = prs.slides.add_slide(blank)
    set_bg(s5, SLATE_BG)
    add_header(s5, "Power BI Page 1 — IER Overview (Executive Control Tower)", "Left synced checkbox filters + Time Slider, 5 live KPI cards & 4 interactive expiry/stock charts", 5, "3-Member Walkthrough")

    add_picture_fit(s5, "01_ier_powerbi_page1_overview.jpg", 0.42, 1.08, 8.95, 5.88, border=True)

    add_card(s5, 9.52, 1.08, 3.42, 1.84, TEAL, "Karam — Filters & Trend", [
        ("Left Filter Rail:", "Time slider + 4 tickbox filters synced across both pages."),
        ("Monthly Combo:", "Stockouts & overstocks vs. steady 96.3% FEFO line."),
    ], head_size=12, body_size=10.5)
    add_card(s5, 9.52, 3.04, 3.42, 2.15, BLUE, "Ramz — KPIs, Expiry & Hubs", [
        ("5 KPI Cards:", "True month-end stock ($5.44M) + inverse red arrows when risk rises."),
        ("30/60/90d & Hubs:", "Cold-chain drives 21% of risk; WH006 New England leads exposure."),
    ], head_size=12, body_size=10.5)
    add_card(s5, 9.52, 5.31, 3.42, 1.65, NAVY, "Hamza — Disease Risk", [
        ("Disease Treemap:", "Diabetes & Respiratory drive ~70% of expiry risk; 1-click cross-filter."),
    ], head_size=12, body_size=10.5)

    # ==================== SLIDE 6: POWER BI PAGE 2 ====================
    s6 = prs.slides.add_slide(blank)
    set_bg(s6, SLATE_BG)
    add_header(s6, "Power BI Page 2 — Action Queue (Operations & Dispatch)", "Operational KPIs, Carrier OTIF vs. Freight, Plant Yield & RAG-colored Action Workbench", 6, "3-Member Walkthrough")

    add_picture_fit(s6, "02_ier_powerbi_page2_action_queue.jpg", 0.42, 1.08, 8.95, 5.88, border=True)

    add_card(s6, 9.52, 1.08, 3.42, 1.72, BLUE, "Ramz — 4 Ops KPIs", [
        ("Warehouse Health:", "5,258 overstocks (4.17%), 47.5% bin util, 0.07h dock-to-stock, 97.22% yield."),
    ], head_size=12, body_size=10.5)
    add_card(s6, 9.52, 2.94, 3.42, 1.98, NAVY, "Hamza — Carriers & Plants", [
        ("Carrier SLA Gap:", "BlueLine Freight drops <85% OTIF vs. 90% target; NorthStar leads."),
        ("Plant Leader:", "South Plant leads yield at 97.85% (zoomed 94%–100%)."),
    ], head_size=12, body_size=10.5)
    add_card(s6, 9.52, 5.06, 3.42, 1.90, RED, "Karam — RAG Action Table", [
        ("Instant Dispatch:", "Color-coded FEFO, Stockouts & Action tags flag Empagliflozin, Bisoprolol & Sitagliptin."),
    ], head_size=12, body_size=10.5)

    # ==================== SLIDE 7: LIVE 2x REFRESH PROOF ====================
    s7 = prs.slides.add_slide(blank)
    set_bg(s7, SLATE_BG)
    add_header(s7, "Live 2× End-to-End Refresh Proof (38 → 40 Months)", "Every Airflow trigger adds +1 month across DWH, Parquet & PostgreSQL — Power BI updates in 2 seconds", 7, "Live Demo Proof")

    add_text(s7, 0.45, 1.08, 6.10, 0.30, "BEFORE: Refresh #2 | 38 Months (thru Feb 2026)", size=12, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_picture_fit(s7, "00_ier_powerbi_page1_prerefresh_r2.jpg", 0.42, 1.40, 6.18, 3.82, border=True)

    add_text(s7, 6.75, 1.08, 6.15, 0.30, "AFTER 2× LIVE REFRESH: Refresh #4 | 40 Months (thru Apr 2026)", size=12, bold=True, color=TEAL, align=PP_ALIGN.CENTER)
    add_picture_fit(s7, "01_ier_powerbi_page1_overview.jpg", 6.73, 1.40, 6.18, 3.82, border=True)

    deltas = [
        ("Time Coverage", "38 → 40 Months", "Slider extended to 1/04/2026", TEAL),
        ("Warehouse Lots", "119,184 → 126,184", "+7,000 daily snapshots added", BLUE),
        ("Ending Stock (EOM)", "$6.31M → $5.44M", "True semi-additive EOM shift", NAVY),
        ("90d Expiry Risk", "$1.86M → $2.25M", "+$387K tracked live ($0 drift)", RED),
        ("Stockout Events", "718 → 906", "+188 events surfaced instantly", AMBER),
    ]
    for i, (lbl, chg, sub, col) in enumerate(deltas):
        dx = 0.42 + i * 2.52
        add_rect(s7, dx, 5.42, 2.38, 1.50, WHITE, BORDER, rounded=True)
        add_rect(s7, dx + 0.05, 5.43, 2.28, 0.07, col)
        add_text(s7, dx + 0.10, 5.58, 2.18, 0.28, lbl, size=10.5, bold=True, color=MUTED, align=PP_ALIGN.CENTER)
        add_text(s7, dx + 0.10, 5.90, 2.18, 0.42, chg, size=14, bold=True, color=col, align=PP_ALIGN.CENTER)
        add_text(s7, dx + 0.10, 6.38, 2.18, 0.42, sub, size=9.5, color=BODY, align=PP_ALIGN.CENTER)

    # ==================== SLIDE 8: HOW THIS SOLVES THE PROBLEM ====================
    s8 = prs.slides.add_slide(blank)
    set_bg(s8, SLATE_BG)
    add_header(s8, "How This Dashboard Solves the Business Problem", "Turning 126,000+ raw rows into immediate 10-second decisions across warehouses, carriers & plants", 8, "Syed Hamza Ahsan (3:10–4:45)")

    wins = [
        ("1. Prevents Cold-Chain Expiry Loss", GREEN, GREEN_BG, [
            ("Immediate Target:", "Pinpoints WH006 New England Hub & Diabetes/Respiratory (~70% of risk)."),
            ("Action Taken:", "Teams move expiring Insulin & Sitagliptin ($178.5K) via FEFO transfer before write-off."),
        ]),
        ("2. Eliminates Stockouts & Overcrowding", TEAL, TEAL_BG, [
            ("Immediate Target:", "Surfaces urgent zero-stock SKUs (Empagliflozin 12, Bisoprolol 10) alongside >85% congested bins."),
            ("Action Taken:", "Rebalance surplus stock between regional hubs instead of emergency over-ordering."),
        ]),
        ("3. Fixes Carrier SLA Breaches", AMBER, AMBER_BG, [
            ("Immediate Target:", "Exposes BlueLine Freight dropping below 85% OTIF against our 90% contract SLA."),
            ("Action Taken:", "Shift road lanes to NorthStar Logistics (>90% OTIF) at virtually the same shipping cost."),
        ]),
        ("4. Cuts Reporting From Weeks to Seconds", BLUE, RGBColor(239, 246, 255), [
            ("Automated Pipeline:", "Airflow refreshes DWH + Parquet + Power BI end-to-end in under 1 minute."),
            ("100% Trustworthy:", "0 orphan keys, $0.00 variance, and live refresh badges eliminate spreadsheet guesswork."),
        ]),
    ]
    coords = [(0.45, 1.15), (6.78, 1.15), (0.45, 3.60), (6.78, 3.60)]
    for (x, y), (heading, col, bg, bullets) in zip(coords, wins):
        add_card(s8, x, y, 6.10, 2.25, col, heading, bullets, bg=bg, head_size=14, body_size=12)

    # Closing banner
    add_rect(s8, 0.45, 6.08, 12.43, 0.88, NAVY, rounded=True)
    add_text(s8, 0.70, 6.20, 11.9, 0.32, "Thank You!   —   Ready for Live Q&A & Phase 3 (Cold-Chain IoT Excursion Mart)", size=15, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(s8, 0.70, 6.55, 11.9, 0.28, "GitHub: github.com/karnage4/Pharma-Cold-Chain-dwh-bi-pipeline  (Branch: milestone/3-inventory)", size=11, color=RGBColor(94, 234, 212), align=PP_ALIGN.CENTER)

    prs.save(OUT_PATH)
    print(f"[PPT GENERATED] {OUT_PATH} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
