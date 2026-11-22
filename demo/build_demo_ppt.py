"""
Build demo/Milestone.1.SDI.DWH.Demo.pptx using python-pptx.
Run inside the airflow container (which has python-pptx & Pillow) with assets staged in data/_ppt_assets/.
"""
import os
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ASSETS = "/opt/airflow/data/_ppt_assets"
OUT_PATH = "/opt/airflow/data/Milestone.1.SDI.DWH.Demo.pptx"

# Color palette — Pharma Cold-Chain Executive Theme
NAVY = RGBColor(11, 31, 58)        # #0B1F3A
NAVY_MID = RGBColor(20, 48, 86)    # #143056
TEAL = RGBColor(13, 148, 136)      # #0D9488
TEAL_LIGHT = RGBColor(230, 247, 245)
BLUE = RGBColor(29, 78, 216)       # #1D4ED8
BLUE_LIGHT = RGBColor(239, 246, 255)
GREEN = RGBColor(21, 128, 61)      # #15803D
GREEN_LIGHT = RGBColor(236, 253, 245)
AMBER = RGBColor(180, 83, 9)       # #B45309
AMBER_LIGHT = RGBColor(255, 251, 235)
SLATE_BG = RGBColor(246, 249, 252) # #F6F9FC
WHITE = RGBColor(255, 255, 255)
BORDER = RGBColor(203, 213, 225)   # #CBD5E1
TEXT_DARK = RGBColor(15, 23, 42)   # #0F172A
TEXT_BODY = RGBColor(51, 65, 85)   # #334155
TEXT_MUTED = RGBColor(100, 116, 139)

FONT_HEAD = "Segoe UI"
FONT_BODY = "Segoe UI"


def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title, subtitle, slide_num, total_slides=10):
    set_bg(slide, SLATE_BG)
    # Top navy bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.02))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    # Thin teal accent line under header
    acc = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.02), Inches(13.333), Inches(0.055))
    acc.fill.solid()
    acc.fill.fore_color.rgb = TEAL
    acc.line.fill.background()

    # Title text
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.14), Inches(11.3), Inches(0.48))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = FONT_HEAD
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = WHITE

    # Subtitle text
    sb = slide.shapes.add_textbox(Inches(0.55), Inches(0.62), Inches(11.3), Inches(0.32))
    stf = sb.text_frame
    stf.word_wrap = True
    stf.margin_left = stf.margin_right = stf.margin_top = stf.margin_bottom = 0
    sp = stf.paragraphs[0]
    sp.text = subtitle
    sp.font.name = FONT_BODY
    sp.font.size = Pt(12)
    sp.font.color.rgb = RGBColor(186, 230, 253)

    # Footer bar
    f_line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(7.12), Inches(12.23), Inches(0.015))
    f_line.fill.solid()
    f_line.fill.fore_color.rgb = BORDER
    f_line.line.fill.background()

    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.16), Inches(9.5), Inches(0.28))
    ftf = ft.text_frame
    ftf.margin_left = ftf.margin_right = ftf.margin_top = ftf.margin_bottom = 0
    fp = ftf.paragraphs[0]
    fp.text = "Pharma Cold Supply Chain  |  Phase 1 — Milestone 1: Automated SDI Data Warehouse (DE & Observability)"
    fp.font.name = FONT_BODY
    fp.font.size = Pt(9.5)
    fp.font.color.rgb = TEXT_MUTED

    pn = slide.shapes.add_textbox(Inches(11.5), Inches(7.16), Inches(1.28), Inches(0.28))
    ptf = pn.text_frame
    ptf.margin_left = ptf.margin_right = ptf.margin_top = ptf.margin_bottom = 0
    pp = ptf.paragraphs[0]
    pp.alignment = PP_ALIGN.RIGHT
    pp.text = f"{slide_num} / {total_slides}"
    pp.font.name = FONT_BODY
    pp.font.size = Pt(9.5)
    pp.font.bold = True
    pp.font.color.rgb = NAVY


def add_notes(slide, text):
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = text.strip()


def add_card(slide, left, top, width, height, fill=WHITE, border=BORDER, top_stripe=None):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = fill
    if border:
        card.line.color.rgb = border
        card.line.width = Pt(1)
    else:
        card.line.fill.background()
    if top_stripe:
        stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + 0.04), Inches(top), Inches(width - 0.08), Inches(0.07))
        stripe.fill.solid()
        stripe.fill.fore_color.rgb = top_stripe
        stripe.line.fill.background()
    return card


def add_kpi(slide, left, top, width, height, value, label, sub="", accent=TEAL, bg=WHITE):
    add_card(slide, left, top, width, height, fill=bg, border=BORDER, top_stripe=accent)
    tb = slide.shapes.add_textbox(Inches(left + 0.14), Inches(top + 0.14), Inches(width - 0.28), Inches(height - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p1 = tf.paragraphs[0]
    p1.text = value
    p1.font.name = FONT_HEAD
    p1.font.size = Pt(22)
    p1.font.bold = True
    p1.font.color.rgb = accent

    p2 = tf.add_paragraph()
    p2.text = label
    p2.font.name = FONT_BODY
    p2.font.size = Pt(10.5)
    p2.font.bold = True
    p2.font.color.rgb = TEXT_DARK
    p2.space_before = Pt(2)

    if sub:
        p3 = tf.add_paragraph()
        p3.text = sub
        p3.font.name = FONT_BODY
        p3.font.size = Pt(9)
        p3.font.color.rgb = TEXT_MUTED
        p3.space_before = Pt(1)


def add_bullets(slide, left, top, width, height, title, items, accent=NAVY, font_size=11.5):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    first = True
    if title:
        p = tf.paragraphs[0]
        p.text = title
        p.font.name = FONT_HEAD
        p.font.size = Pt(13.5)
        p.font.bold = True
        p.font.color.rgb = accent
        p.space_after = Pt(5)
        first = False

    for lead, rest in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(4)
        r0 = p.add_run()
        r0.text = "▸ "
        r0.font.name = FONT_BODY
        r0.font.size = Pt(font_size)
        r0.font.bold = True
        r0.font.color.rgb = TEAL
        if lead:
            r1 = p.add_run()
            r1.text = lead + " "
            r1.font.name = FONT_BODY
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = TEXT_DARK
        r2 = p.add_run()
        r2.text = rest
        r2.font.name = FONT_BODY
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = TEXT_BODY


def add_picture_fit(slide, img_name, left, top, max_w, max_h, border=True):
    path = os.path.join(ASSETS, img_name)
    im = Image.open(path)
    iw, ih = im.size
    ratio = iw / ih
    box_ratio = max_w / max_h
    if ratio >= box_ratio:
        w = max_w
        h = w / ratio
    else:
        h = max_h
        w = h * ratio
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    if border:
        frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x - 0.03), Inches(y - 0.03), Inches(w + 0.06), Inches(h + 0.06))
        frame.fill.solid()
        frame.fill.fore_color.rgb = WHITE
        frame.line.color.rgb = BORDER
        frame.line.width = Pt(1)
    slide.shapes.add_picture(path, Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def style_table(table, col_widths, header_bg=NAVY, font_size=10):
    for i, w in enumerate(col_widths):
        table.columns[i].width = Inches(w)
    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.05)
            cell.margin_bottom = Inches(0.05)
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = header_bg
            elif r_idx % 2 == 1:
                cell.fill.fore_color.rgb = WHITE
            else:
                cell.fill.fore_color.rgb = RGBColor(241, 245, 249)
            for p in cell.text_frame.paragraphs:
                p.font.name = FONT_BODY
                p.font.size = Pt(font_size)
                if r_idx == 0:
                    p.font.bold = True
                    p.font.color.rgb = WHITE
                else:
                    p.font.color.rgb = TEXT_DARK


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1 — TITLE SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)

    # Geometric accents
    band = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.32), Inches(7.5))
    band.fill.solid()
    band.fill.fore_color.rgb = TEAL
    band.line.fill.background()

    right_panel = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(9.2), Inches(0), Inches(4.133), Inches(7.5))
    right_panel.fill.solid()
    right_panel.fill.fore_color.rgb = NAVY_MID
    right_panel.line.fill.background()

    # Course badge
    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.85), Inches(0.85), Inches(6.4), Inches(0.44))
    badge.adjustments[0] = 0.45
    badge.fill.solid()
    badge.fill.fore_color.rgb = TEAL
    badge.line.fill.background()
    btf = badge.text_frame
    bp = btf.paragraphs[0]
    bp.alignment = PP_ALIGN.CENTER
    bp.text = "INTELLIGENT DATA ARCHITECTURES  •  PHASE 1 — MILESTONE 1"
    bp.font.name = FONT_HEAD
    bp.font.size = Pt(11)
    bp.font.bold = True
    bp.font.color.rgb = WHITE

    # Main Title
    tbox = s1.shapes.add_textbox(Inches(0.85), Inches(1.62), Inches(8.15), Inches(2.2))
    tf = tbox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Pharmaceutical Cold Supply Chain\nAutomated SDI Data Warehouse"
    p.font.name = FONT_HEAD
    p.font.size = Pt(33)
    p.font.bold = True
    p.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.space_before = Pt(14)
    p2.text = "End-to-End Sales & Demand Intelligence (SDI) Pipeline:\nOversampling → Ingestion → Star Schema → Optimization → DE Observability"
    p2.font.name = FONT_BODY
    p2.font.size = Pt(14)
    p2.font.color.rgb = RGBColor(186, 230, 253)

    # Scope clarification pill
    pill = add_card(s1, 0.85, 4.75, 7.85, 1.0, fill=NAVY_MID, border=TEAL)
    ptb = s1.shapes.add_textbox(Inches(1.05), Inches(4.88), Inches(7.45), Inches(0.8))
    ptf = ptb.text_frame
    ptf.word_wrap = True
    pp1 = ptf.paragraphs[0]
    pp1.text = "Milestone 1 Scope Clarification"
    pp1.font.name = FONT_HEAD
    pp1.font.size = Pt(12)
    pp1.font.bold = True
    pp1.font.color.rgb = RGBColor(94, 234, 212)
    pp2 = ptf.add_paragraph()
    pp2.text = "This demo showcases automated Data Engineering, Star Schema DWH, and Grafana DE Observability. Business BI dashboards belong to Phase 1 Milestone 2."
    pp2.font.name = FONT_BODY
    pp2.font.size = Pt(11)
    pp2.font.color.rgb = WHITE

    # Right summary stack
    stack_items = [
        ("8 Tasks", "Airflow DAG (0 */6 * * *)"),
        ("540,000+", "Validated Pharmacy Sales"),
        ("39 Months", "2023-01 to 2026-03 Coverage"),
        ("Up to 9.4×", "Verified Query Speedup"),
        ("20 Panels", "4-Row Grafana DE Monitor"),
    ]
    for idx, (big, desc) in enumerate(stack_items):
        y = 0.85 + idx * 1.18
        c = add_card(s1, 9.6, y, 3.25, 0.96, fill=NAVY, border=RGBColor(45, 80, 125))
        tb = s1.shapes.add_textbox(Inches(9.8), Inches(y + 0.12), Inches(2.9), Inches(0.76))
        ctf = tb.text_frame
        cp1 = ctf.paragraphs[0]
        cp1.text = big
        cp1.font.name = FONT_HEAD
        cp1.font.size = Pt(20)
        cp1.font.bold = True
        cp1.font.color.rgb = RGBColor(94, 234, 212)
        cp2 = ctf.add_paragraph()
        cp2.text = desc
        cp2.font.name = FONT_BODY
        cp2.font.size = Pt(10.5)
        cp2.font.color.rgb = RGBColor(203, 213, 225)

    # Repo footer
    rf = s1.shapes.add_textbox(Inches(0.85), Inches(6.55), Inches(8.0), Inches(0.5))
    rtf = rf.text_frame
    rp = rtf.paragraphs[0]
    rp.text = "GitHub: github.com/karnage4/Pharma-Cold-Chain-dwh-bi-pipeline   |   Stack: Docker • FastAPI • PostgreSQL 15 • DuckDB • Airflow 2.9 • Grafana 10.4"
    rp.font.name = FONT_BODY
    rp.font.size = Pt(10)
    rp.font.color.rgb = RGBColor(148, 163, 184)

    add_notes(s1, "0:00–0:10 — Introduce the project: Automated Sales & Demand Intelligence (SDI) Data Warehouse for Pharmaceutical Cold Supply Chain. Clarify upfront that Milestone 1 focuses on DE automation + Grafana DE observability; Business BI dashboards belong to Milestone 2.")

    # =========================================================================
    # SLIDE 2 — PURPOSE & END-TO-END ARCHITECTURE
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "Purpose & End-to-End Enterprise ODS Architecture",
               "7-domain raw ODS preserves enterprise lineage; Phase 1 SDI transforms strictly filter to Master, Pharmacy Sales & Hospital Demand", 2)

    # Architecture diagram on right
    add_card(s2, 4.45, 1.25, 8.35, 5.65, fill=WHITE, border=BORDER)
    add_picture_fit(s2, "phase1_sdi_pipeline_architecture.png", 4.55, 1.35, 8.15, 5.45, border=False)

    # Left 7-step summary card
    add_card(s2, 0.55, 1.25, 3.72, 5.65, fill=WHITE, border=BORDER, top_stripe=NAVY)
    add_bullets(s2, 0.72, 1.45, 3.4, 5.3, "7-Stage Automated Flow", [
        ("1. Generate:", "Python synthesizes 7 domains; originals stay read-only (:ro)."),
        ("2. Register:", "Watcher + FastAPI SHA-256 deduplication prevents duplicates."),
        ("3. Store Raw:", "Atomic 1-tx-per-file Postgres raw.* load with batch lineage."),
        ("4. Stream IoT:", "Live micro-batches via API; malformed rows rejected & logged."),
        ("5. Build SDI:", "Filters strictly to 01/05/06 → DuckDB 2 facts, 7 dims, 5 views."),
        ("6. Optimize:", "4 summary tables, 12 indexes & 43 Hive Parquet partitions."),
        ("7. Monitor:", "Postgres ops.* logs drive 20-panel Grafana DE dashboard."),
    ], accent=NAVY, font_size=10.5)

    add_notes(s2, "0:10–0:45 — Walk through the Enterprise ODS design: all 7 domains are generated and landed in Postgres raw.* for enterprise completeness & IoT streaming, while Phase 1 SDI transformations strictly filter to 01_master_data, 05_pharmacy_sales_data, and 06_hospital_demand_data per DWH_Template_KHR.xlsx.")

    # =========================================================================
    # SLIDE 3 — APACHE AIRFLOW ORCHESTRATION
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "Apache Airflow Orchestration — 8-Task Automated DAG",
               "dags/phase1_sdi_dag.py coordinates the entire pipeline every 6 hours (0 */6 * * *) with retries and 0 import errors", 3)

    # 8-step horizontal ribbon
    tasks = [
        ("1", "init_postgres\n_schemas", NAVY),
        ("2", "oversample\n_batch_data", TEAL),
        ("3", "watch_and\n_register_api", BLUE),
        ("4", "chunk_load\n_to_postgres", BLUE),
        ("5", "stream_iot\n_events", AMBER),
        ("6", "transform\n_star_schema", GREEN),
        ("7", "optimize\n_and_query", GREEN),
        ("8", "collect_storage\n_metrics", TEAL),
    ]
    x0 = 0.55
    bw = 1.33
    gap = 0.22
    for idx, (num, name, col) in enumerate(tasks):
        bx = x0 + idx * (bw + gap)
        box = add_card(s3, bx, 1.25, bw, 0.86, fill=col, border=None)
        tb = s3.shapes.add_textbox(Inches(bx + 0.04), Inches(1.31), Inches(bw - 0.08), Inches(0.74))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.alignment = PP_ALIGN.CENTER
        p1.text = f"Task {num}"
        p1.font.name = FONT_HEAD
        p1.font.size = Pt(9)
        p1.font.bold = True
        p1.font.color.rgb = RGBColor(203, 213, 225)
        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        p2.text = name
        p2.font.name = FONT_HEAD
        p2.font.size = Pt(9.2)
        p2.font.bold = True
        p2.font.color.rgb = WHITE
        if idx < 7:
            arr = s3.shapes.add_textbox(Inches(bx + bw), Inches(1.48), Inches(gap), Inches(0.4))
            ap = arr.text_frame.paragraphs[0]
            ap.alignment = PP_ALIGN.CENTER
            ap.text = "→"
            ap.font.size = Pt(12)
            ap.font.bold = True
            ap.font.color.rgb = TEXT_MUTED

    # Live Airflow Screenshot on left
    add_card(s3, 0.55, 2.28, 8.35, 4.65, fill=WHITE, border=BORDER)
    add_picture_fit(s3, "02_airflow_8task_grid_view.png", 0.65, 2.38, 8.15, 4.45, border=False)

    # Right highlights
    add_card(s3, 9.1, 2.28, 3.68, 4.65, fill=WHITE, border=BORDER, top_stripe=GREEN)
    add_bullets(s3, 9.28, 2.48, 3.32, 4.3, "Production DAG Highlights", [
        ("5 / 5 All-Green Runs:", "0 failed runs; Mean duration 3m 34s across all 8 PythonOperators."),
        ("Continuous Automation:", "Scheduled 0 */6 * * * (every 6h), catchup=False, retries=1 (20s delay)."),
        ("Lazy Imports:", "Zero DAG import errors; fast Scheduler heartbeat parsing."),
        ("Single-Writer Safe:", "Sequential ordering avoids DuckDB write-lock contention."),
        ("End-to-End Idempotency:", "Safe to re-run without duplicating rows in Postgres or DuckDB."),
    ], accent=GREEN, font_size=10.5)

    add_notes(s3, "0:45–1:25 — Explain the 8 sequential PythonOperator tasks and switch briefly to the live Airflow UI (localhost:8080) to show 5/5 green runs, 8 tasks, and the 0 */6 * * * schedule.")

    # =========================================================================
    # SLIDE 4 — DATA GENERATION & BATCH INGESTION (STEPS 1–3)
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "Steps 1–3: Oversampling, Checksum Registration & Atomic Raw Load",
               "Zero-defect 7-domain data generation paired with hardened FastAPI registration and single-transaction PostgreSQL ingestion", 4)

    # 3 vertical architectural columns
    cols = [
        ("Step 1 — Data Oversampling", TEAL, [
            ("Source Preservation:", "Original 7 datasets mounted read-only (:ro) — never mutated."),
            ("7-Domain Refresh Batches:", "Non-overlapping future windows: 2026-01, 2026-02, 2026-03."),
            ("Zero-Defect Audit:", "0 stale UTC timestamps, 0 post-expiry sales, 0 financial mismatches."),
            ("Exact Hospital Identity:", "Opening + Received − Dispensed − Wastage == Closing (0 errors)."),
            ("Audit Trail:", "Logs every generated file & row count to oversampled/generation_log.csv."),
        ]),
        ("Step 2 — Detect & Register (API)", BLUE, [
            ("File Watcher:", "src/file_watcher.py verifies file stability before computing SHA-256."),
            ("FastAPI Service (:8000):", "POST /ingestion/batches validates every incoming file."),
            ("Security Guards:", "Rejects path traversal (HTTP 403) and tampered size/hash (HTTP 422)."),
            ("Atomic Deduplication:", "INSERT ... ON CONFLICT (source_name, sha256) DO NOTHING."),
            ("Zero Duplicate Replays:", "Verified by automated idempotency test suite (6/6 passed)."),
        ]),
        ("Step 3 — Atomic Raw Storage", NAVY, [
            ("1 Transaction per File:", "src/raw_loader.py streams 25,000-row chunks into Postgres raw.*."),
            ("Full Batch Lineage:", "Every raw row carries batch_id & ingested_at; state history tracked."),
            ("Excel & CSV Support:", "Honors workbook sheet_name for multi-tab baseline files."),
            ("Archive & Quarantine:", "Succeeded → data/processed/<domain>/; Failed → data/failed/ + raises."),
            ("Live Telemetry:", "31 / 31 batches loaded (100% success), 598,635 raw rows persisted."),
        ]),
    ]
    for i, (title, col, bullets) in enumerate(cols):
        cx = 0.55 + i * 4.18
        add_card(s4, cx, 1.28, 3.88, 4.35, fill=WHITE, border=BORDER, top_stripe=col)
        add_bullets(s4, cx + 0.18, 1.48, 3.52, 4.05, title, bullets, accent=col, font_size=10.5)

    # Bottom KPI bar
    add_kpi(s4, 0.55, 5.82, 2.9, 1.12, "31 / 31", "Batches Loaded", "100% success rate in ops.batch_run", GREEN)
    add_kpi(s4, 3.65, 5.82, 2.9, 1.12, "598,635", "Raw Rows Persisted", "Across all 7 ODS domains", NAVY)
    add_kpi(s4, 6.75, 5.82, 2.9, 1.12, "0 Defects", "Oversampling Audit", "20k sales & 1,512 hospital audited", TEAL)
    add_kpi(s4, 9.85, 5.82, 2.93, 1.12, "6 / 6 PASS", "Ingestion Test Suite", "403, 422, replay & quarantine verified", BLUE)

    add_notes(s4, "1:25–1:55 — Cover Steps 1–3: read-only source isolation, zero-defect 7-domain oversampling, FastAPI SHA-256 deduplication + security guards, and single-transaction PostgreSQL loading with 31/31 batches (100% success).")

    # =========================================================================
    # SLIDE 5 — STEP 4: REAL-TIME IoT STREAMING SIMULATION
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "Step 4: Real-Time IoT Cold-Chain Streaming Simulation",
               "Micro-batches flow through FastAPI POST /ingestion/stream with live schema validation, quarantine & telemetry", 5)

    # Top flow diagram (4 boxes)
    s_flow = [
        ("IoT Micro-Batch Producer", "src/stream_ingest.py\nStreams cold-chain events\n(+1.5% fault injection)", NAVY),
        ("FastAPI Stream Endpoint", "POST /ingestion/stream\ntry/except schema & range\nvalidation guard", BLUE),
        ("Valid Events Storage", "PostgreSQL\nraw.raw_iot_streaming\n(6,013 valid events)", GREEN),
        ("Quarantine & Telemetry", "ops.rejected_rows (73)\nops.stream_metrics\n(42 live windows)", AMBER),
    ]
    for idx, (t, body, col) in enumerate(s_flow):
        sx = 0.55 + idx * 3.15
        add_card(s5, sx, 1.32, 2.78, 1.52, fill=WHITE, border=col, top_stripe=col)
        tb = s5.shapes.add_textbox(Inches(sx + 0.14), Inches(1.48), Inches(2.5), Inches(1.25))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = t
        p1.font.name = FONT_HEAD
        p1.font.size = Pt(11.5)
        p1.font.bold = True
        p1.font.color.rgb = col
        p2 = tf.add_paragraph()
        p2.space_before = Pt(4)
        p2.text = body
        p2.font.name = FONT_BODY
        p2.font.size = Pt(10)
        p2.font.color.rgb = TEXT_BODY
        if idx < 3:
            arr = s5.shapes.add_textbox(Inches(sx + 2.82), Inches(1.86), Inches(0.3), Inches(0.4))
            ap = arr.text_frame.paragraphs[0]
            ap.alignment = PP_ALIGN.CENTER
            ap.text = "➜"
            ap.font.size = Pt(16)
            ap.font.bold = True
            ap.font.color.rgb = TEAL

    # KPI Row
    add_kpi(s5, 0.55, 3.1, 2.32, 1.22, "2,389 ev/s", "Avg Throughput", "Peak >2,560 events/sec", TEAL)
    add_kpi(s5, 3.05, 3.1, 2.32, 1.22, "0.289 s", "Avg / P95 Latency", "Sub-second micro-batch API", BLUE)
    add_kpi(s5, 5.55, 3.1, 2.32, 1.22, "6,013", "Valid Events Stored", "raw.raw_iot_streaming", GREEN)
    add_kpi(s5, 8.05, 3.1, 2.32, 1.22, "73 Caught", "Malformed Rejected", "Logged to ops.rejected_rows", AMBER)
    add_kpi(s5, 10.55, 3.1, 2.23, 1.22, "42 Windows", "Logged Stream Runs", "Visible live in Grafana Row 2", NAVY)

    # Bottom detail card
    add_card(s5, 0.55, 4.56, 12.23, 2.36, fill=WHITE, border=BORDER, top_stripe=NAVY)
    add_bullets(s5, 0.78, 4.76, 5.7, 2.05, "Schema & Range Guard Checks (try/except)", [
        ("Required Identifiers:", "Rejects missing sensor_id, batch_id, or event_timestamp."),
        ("Physical Cold-Chain Bounds:", "Flags extreme/corrupt temperatures (outside -80°C to +60°C) & invalid humidity (0–100%)."),
        ("Non-Blocking Resilience:", "Bad records never crash the stream; valid events in the same window still commit cleanly."),
    ], accent=NAVY, font_size=10.5)
    add_bullets(s5, 6.75, 4.76, 5.8, 2.05, "Why Streaming Lives in the Enterprise ODS", [
        ("Cold-Chain Monitoring Ready:", "Captures IoT excursion telemetry in real time alongside batch sales."),
        ("Full Auditability:", "Every rejected payload & exact rejection reason is queryable in ops.rejected_rows."),
        ("Zero Phase-1 Bloat:", "Isolated in raw.raw_iot_streaming — does not pollute Phase 1 SDI DuckDB tables."),
    ], accent=TEAL, font_size=10.5)

    add_notes(s5, "1:55–2:20 — Explain Step 4: live IoT micro-batches via FastAPI POST /ingestion/stream, try/except schema & range guard catching 73 malformed records cleanly into ops.rejected_rows while sustaining ~2,389 events/sec and 0.289s latency.")

    # =========================================================================
    # SLIDE 6 — STEP 5: DIMENSIONAL DESIGN & VALIDATION (DUCKDB)
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "Step 5: SDI Star Schema, SCD 0/1/2 & 12-Rule Validation (DuckDB)",
               "Strictly filters to 01_master_data, 05_pharmacy_sales & 06_hospital_demand — 100% aligned to DWH_Template_KHR.xlsx", 6)

    # Left: Star schema inventory table
    add_card(s6, 0.55, 1.25, 7.15, 5.68, fill=WHITE, border=BORDER, top_stripe=NAVY)
    tb_lbl = s6.shapes.add_textbox(Inches(0.72), Inches(1.4), Inches(6.8), Inches(0.35))
    lp = tb_lbl.text_frame.paragraphs[0]
    lp.text = "DuckDB Analytical Warehouse (warehouse/sdi.duckdb) — 14 Schema Objects"
    lp.font.name = FONT_HEAD
    lp.font.size = Pt(12.5)
    lp.font.bold = True
    lp.font.color.rgb = NAVY

    rows_data = [
        ["Object", "Type", "Rows", "Key Design Highlights"],
        ["fact_pharmacy_sales", "Fact", "540,000", "Incremental load; 6 FKs; NSV, COGS, Margin"],
        ["fact_hospital_demand", "Fact", "30,240", "Incremental load; 5 FKs; Forecast, Stockout, Wastage"],
        ["dim_date", "Dim", "1,461", "2023–2026 calendar, week_of_year & epi season"],
        ["dim_medicine", "Dim", "75", "14-digit GTIN14 recovered; SCD 0 / 1 / 2"],
        ["dim_pharmacy", "Dim", "60", "Channel, chain & contact; SCD Type 1 / 2"],
        ["dim_hospital", "Dim", "12", "Tier, bed capacity, cold-chain flag; SCD 1 / 2"],
        ["dim_location", "Dim", "18", "Country, Region, City, Climate Zone; SCD 0 / 1"],
        ["dim_sales_junk", "Dim", "3,390", "11 low-cardinality sales/promo/return flags"],
        ["dim_demand_junk", "Dim", "4", "3 demand status & cold-chain alert flags"],
        ["5 Role-Playing Views", "View", "—", "sales_date, delivery_date, demand_month, 2× loc"],
    ]
    tbl_shape = s6.shapes.add_table(len(rows_data), 4, Inches(0.72), Inches(1.8), Inches(6.8), Inches(4.95))
    tbl = tbl_shape.table
    for r_i, r_vals in enumerate(rows_data):
        for c_i, val in enumerate(r_vals):
            tbl.cell(r_i, c_i).text = val
    style_table(tbl, [1.85, 0.7, 0.9, 3.35], header_bg=NAVY, font_size=9.5)

    # Right top: 12 Validation Gates
    add_card(s6, 7.9, 1.25, 4.88, 2.85, fill=WHITE, border=BORDER, top_stripe=GREEN)
    add_bullets(s6, 8.08, 1.43, 4.52, 2.55, "12 Automated Validation Gates (0 Rejected)", [
        ("Master (75/75):", "Non-null SKU/MedicineID, exact 14-digit GTIN14 regex, positive wholesale & retail prices."),
        ("Sales (540,000/540,000):", "Price > 0, qty > 0, 0 ≤ returned ≤ qty, delivery ≤ sale, valid dates (2023–2026)."),
        ("Hospital (30,240/30,240):", "Non-null keys, stockout_days 0–31, occupancy 0–100%, non-negative volumes."),
    ], accent=GREEN, font_size=10)

    # Right bottom: True SCD & Data Quality
    add_card(s6, 7.9, 4.28, 4.88, 2.65, fill=WHITE, border=BORDER, top_stripe=TEAL)
    add_bullets(s6, 8.08, 4.46, 4.52, 2.35, "True SCD Type 0 / 1 / 2 & GTIN14 Recovery", [
        ("SCD Type 0 (Fixed):", "Immutable attributes (GTIN14, SKU code) never overwritten."),
        ("SCD Type 1 (Overwrite):", "Operational corrections updated in place."),
        ("SCD Type 2 (History):", "Price/tier/regulatory changes expire old row (is_current=FALSE) & insert version."),
        ("GTIN14 Recovery:", "Recovers 69/69 exact 14-digit barcodes rounded in raw CSV."),
    ], accent=TEAL, font_size=10)

    add_notes(s6, "2:20–3:05 — Show the DuckDB Star Schema (2 facts, 7 dims, 5 role-playing views) strictly filtered to 01/05/06. Highlight the 12 validation gates logged to ops.validation_log (0 rejections), exact 14-digit GTIN14 recovery, and live-tested SCD Type 0/1/2.")

    # =========================================================================
    # SLIDE 7 — STEP 7: GRAFANA DE OBSERVABILITY DASHBOARDS
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "Step 7: Data Engineering Observability in Grafana (4 Rows, 20 Panels)",
               "Powered by PostgreSQL ops.* audit tables — monitors DE pipeline health (Business BI dashboards belong to Milestone 2)", 7)

    # Top-left image: Batch & Streaming
    add_card(s7, 0.55, 1.22, 7.55, 3.2, fill=WHITE, border=BORDER)
    add_picture_fit(s7, "01_grafana_batch_and_streaming.jpg", 0.63, 1.28, 7.39, 3.08, border=False)

    # Bottom-left image: Storage & Query stats
    add_card(s7, 0.55, 4.54, 7.55, 2.42, fill=WHITE, border=BORDER)
    add_picture_fit(s7, "02_grafana_storage_and_query_stats.png", 0.63, 4.6, 7.39, 2.3, border=False)

    # Right 4-row legend cards
    rows_info = [
        ("Row 1 — Batch Ingestion", GREEN, "Success rate (100%), batches loaded (31), rows/sec, load duration, and 7-domain raw volume donut."),
        ("Row 2 — Streaming Ingestion", BLUE, "Live throughput (~2,389 ev/s), latency (0.29s), valid vs dropped counts & ops.rejected_rows table."),
        ("Row 3 — Storage & Staging", TEAL, "Real disk MB via os.path.getsize() (Postgres 368 MB, DuckDB 91 MB, Parquet 11.7 MB) + 39-month span."),
        ("Row 4 — Analytical Queries", NAVY, "Queries logged, 0% error rate, avg latency, and side-by-side Raw vs Optimized speedup bars."),
    ]
    for i, (rt, col, desc) in enumerate(rows_info):
        ry = 1.22 + i * 1.46
        add_card(s7, 8.3, ry, 4.48, 1.32, fill=WHITE, border=BORDER, top_stripe=col)
        tb = s7.shapes.add_textbox(Inches(8.46), Inches(ry + 0.14), Inches(4.16), Inches(1.1))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = rt
        p1.font.name = FONT_HEAD
        p1.font.size = Pt(11.5)
        p1.font.bold = True
        p1.font.color.rgb = col
        p2 = tf.add_paragraph()
        p2.space_before = Pt(3)
        p2.text = desc
        p2.font.name = FONT_BODY
        p2.font.size = Pt(10)
        p2.font.color.rgb = TEXT_BODY

    add_notes(s7, "3:05–3:45 — Show the 4-row, 20-panel Grafana DE Observability dashboard and switch to live Grafana (localhost:3000) to scroll through Batch, Streaming, Storage, and Query panels. Re-emphasize that Business BI dashboards are Milestone 2.")

    # =========================================================================
    # SLIDE 8 — REFRESH EVIDENCE & END-TO-END RECONCILIATION
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "Automated Refresh Evidence & End-to-End Reconciliation",
               "Verified incremental growth from Baseline → Refresh 1 → Refresh 2 → Scheduled Run with $0.00 financial variance", 8)

    # Top KPI strip
    add_kpi(s8, 0.55, 1.25, 2.32, 1.18, "540,000", "Pharmacy Sales Rows", "510k baseline + 30k refreshed", NAVY)
    add_kpi(s8, 3.05, 1.25, 2.32, 1.18, "30,240", "Hospital Demand Rows", "27,216 baseline + 3,024 refreshed", TEAL)
    add_kpi(s8, 5.55, 1.25, 2.32, 1.18, "$6.45M", "Net Sales Value (NSV)", "$1.51M Gross Margin • 642k packs", BLUE)
    add_kpi(s8, 8.05, 1.25, 2.32, 1.18, "$0.00", "PG → DuckDB Variance", "Exact penny & pack reconciliation", GREEN)
    add_kpi(s8, 10.55, 1.25, 2.23, 1.18, "0 Orphans", "Referential Integrity", "Checked across all 11 FK joins", GREEN)

    # Progression table
    add_card(s8, 0.55, 2.62, 12.23, 2.65, fill=WHITE, border=BORDER, top_stripe=NAVY)
    pt = s8.shapes.add_textbox(Inches(0.72), Inches(2.76), Inches(11.8), Inches(0.32))
    pp = pt.text_frame.paragraphs[0]
    pp.text = "Verified Incremental Refresh Progression (2023-01-30 → 2026-03-31, 39 Consecutive Months)"
    pp.font.name = FONT_HEAD
    pp.font.size = Pt(12.5)
    pp.font.bold = True
    pp.font.color.rgb = NAVY

    prog_rows = [
        ["Pipeline Stage", "Period Covered", "Months", "Pharmacy Sales", "Hospital Demand", "Master SKUs", "Status"],
        ["Baseline (Original 7 Files)", "2023-01 → 2025-12", "36", "510,000", "27,216", "66", "Read-Only Source"],
        ["+ Refresh 1 (refresh_01)", "2026-01-01 → 2026-01-31", "37", "520,000 (+10k)", "27,972 (+756)", "69 (+3)", "Audited: 0 Defects"],
        ["+ Refresh 2 (refresh_02)", "2026-02-01 → 2026-02-28", "38", "530,000 (+10k)", "28,728 (+756)", "72 (+3)", "Audited: 0 Defects"],
        ["+ Scheduled Airflow Runs", "2026-03-01 → 2026-03-31", "39", "540,000 (+10k)", "30,240 (+1,512)", "75 (+3)", "5/5 Airflow Green"],
    ]
    ptbl_s = s8.shapes.add_table(len(prog_rows), 7, Inches(0.72), Inches(3.15), Inches(11.88), Inches(1.98))
    ptbl = ptbl_s.table
    for ri, rvals in enumerate(prog_rows):
        for ci, val in enumerate(rvals):
            ptbl.cell(ri, ci).text = val
    style_table(ptbl, [2.45, 2.35, 0.85, 1.75, 1.85, 1.15, 1.48], header_bg=NAVY, font_size=9.8)

    # Bottom 5 Automated Test Suites badge row
    add_card(s8, 0.55, 5.45, 12.23, 1.48, fill=GREEN_LIGHT, border=GREEN)
    tt = s8.shapes.add_textbox(Inches(0.75), Inches(5.55), Inches(11.8), Inches(0.32))
    tp = tt.text_frame.paragraphs[0]
    tp.text = "5 Automated Verification Suites — All Passing (tests/)"
    tp.font.name = FONT_HEAD
    tp.font.size = Pt(12)
    tp.font.bold = True
    tp.font.color.rgb = GREEN

    suites = [
        "✓ audit_oversampling.py\n0 date/expiry/stock defects",
        "✓ test_ingestion_layer.py\n6/6 PASS (API/replay/stream)",
        "✓ test_storage_layer.py\n5/5 PASS (views & sizes)",
        "✓ test_dimensional_model.py\n5/5 PASS ($0 var & SCD 0/1/2)",
        "✓ test_query_layer.py\n5/5 exact raw==opt parity",
    ]
    for i, s_txt in enumerate(suites):
        bx = 0.72 + i * 2.41
        c = add_card(s8, bx, 5.95, 2.28, 0.82, fill=WHITE, border=GREEN)
        tb = s8.shapes.add_textbox(Inches(bx + 0.08), Inches(6.02), Inches(2.12), Inches(0.68))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = s_txt
        p.font.name = FONT_BODY
        p.font.size = Pt(9.2)
        p.font.bold = True
        p.font.color.rgb = TEXT_DARK

    add_notes(s8, "3:45–4:20 — Present refresh evidence: clean progression from 510k to 540k sales and 27,216 to 30,240 hospital rows across 39 consecutive months, $6.45M NSV, $0.00 Postgres-to-DuckDB reconciliation variance, 0 orphan FKs, and all 5 automated test suites passing.")

    # =========================================================================
    # SLIDE 9 — STEP 6: QUERY OPTIMIZATION & BENCHMARKS
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "Step 6: Analytical Query Optimization & Speedup Benchmarks",
               "4 pre-aggregated summary tables, 12 OLAP indexes & 43 Hive-partitioned Parquet files — up to 9.4× faster with exact parity", 9)

    # Top optimization strategy cards
    opt_cards = [
        ("4 Summary Tables", TEAL, "agg_sales_region_channel_rx, agg_medicine_month, agg_coldchain_hospital_season, agg_city_month_unconstrained_demand"),
        ("12 OLAP Indexes", BLUE, "Composite FK & grain indexes aligned to Fact.Table in DWH_Template_KHR.xlsx for instant join filtering"),
        ("43 Parquet Partitions", NAVY, "Hive-partitioned by year/month (39 sales + 4 hospital) — only 11.67 MB vs 91.26 MB DuckDB (7.8× smaller)"),
    ]
    for i, (ot, col, desc) in enumerate(opt_cards):
        ox = 0.55 + i * 4.16
        add_card(s9, ox, 1.24, 3.9, 1.32, fill=WHITE, border=BORDER, top_stripe=col)
        tb = s9.shapes.add_textbox(Inches(ox + 0.16), Inches(1.4), Inches(3.58), Inches(1.08))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = ot
        p1.font.name = FONT_HEAD
        p1.font.size = Pt(12.5)
        p1.font.bold = True
        p1.font.color.rgb = col
        p2 = tf.add_paragraph()
        p2.space_before = Pt(3)
        p2.text = desc
        p2.font.name = FONT_BODY
        p2.font.size = Pt(9.5)
        p2.font.color.rgb = TEXT_BODY

    # Benchmark table on left
    add_card(s9, 0.55, 2.74, 7.15, 4.2, fill=WHITE, border=BORDER, top_stripe=GREEN)
    bt = s9.shapes.add_textbox(Inches(0.72), Inches(2.88), Inches(6.8), Inches(0.32))
    bp = bt.text_frame.paragraphs[0]
    bp.text = "5 Excel-Aligned Analytical Queries — Raw vs Optimized (Exact Row Parity)"
    bp.font.name = FONT_HEAD
    bp.font.size = Pt(12)
    bp.font.bold = True
    bp.font.color.rgb = GREEN

    q_rows = [
        ["Analytical Query", "Raw (ms)", "Opt (ms)", "Speedup", "Parity"],
        ["Q1: Regional Net Sales by Channel & Rx", "40.01", "4.24", "9.4×", "100% Exact"],
        ["Q2: Monthly Cold-Chain Sales Trend", "5.68", "3.38", "1.7×", "100% Exact"],
        ["Q3: Cross-Fact Demand vs Supply Gap", "28.63", "4.08", "7.0×", "100% Exact"],
        ["Q4: Top-10 Products by Net Sales", "4.51", "2.79", "1.6×", "100% Exact"],
        ["Q5: Margin & Return Rate by Channel", "6.34", "2.79", "2.3×", "100% Exact"],
    ]
    qt_s = s9.shapes.add_table(len(q_rows), 5, Inches(0.72), Inches(3.28), Inches(6.8), Inches(3.45))
    qt = qt_s.table
    for ri, rvals in enumerate(q_rows):
        for ci, val in enumerate(rvals):
            qt.cell(ri, ci).text = val
    style_table(qt, [3.15, 0.9, 0.9, 0.9, 0.95], header_bg=NAVY, font_size=9.8)

    # Right: Grafana speedup chart + highlight box
    add_card(s9, 7.9, 2.74, 4.88, 1.98, fill=WHITE, border=BORDER, top_stripe=NAVY)
    gt = s9.shapes.add_textbox(Inches(8.06), Inches(2.88), Inches(4.56), Inches(0.3))
    gp = gt.text_frame.paragraphs[0]
    gp.text = "Grafana Row 4 — Raw (Green) vs Optimized (Yellow)"
    gp.font.name = FONT_HEAD
    gp.font.size = Pt(11)
    gp.font.bold = True
    gp.font.color.rgb = NAVY
    add_picture_fit(s9, "03_grafana_query_optimization_bars.png", 8.0, 3.22, 4.68, 1.38, border=False)

    add_card(s9, 7.9, 4.88, 4.88, 2.06, fill=TEAL_LIGHT, border=TEAL)
    add_bullets(s9, 8.08, 5.02, 4.52, 1.82, "Verified Accuracy & Error Rate", [
        ("0.0% Query Error Rate:", "Every query benchmark logged to ops.query_log with status OK."),
        ("Zero Result Drift:", "test_query_layer.py asserts exact row-for-row raw == optimized equality."),
        ("BI-Ready Footprint:", "Pre-aggregated tables & Parquet partitions serve sub-5ms queries."),
    ], accent=TEAL, font_size=10)

    add_notes(s9, "4:20–4:45 — Highlight Step 6: 4 summary tables, 12 OLAP indexes, and 43 Hive-partitioned Parquet files (11.7 MB). Walk through the 9.4× speedup on Q1 and 7.0× speedup on the Q3 cross-fact query with 100% exact row parity and 0% error rate.")

    # =========================================================================
    # SLIDE 10 — CONCLUSION & MILESTONE 2 READINESS
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "Conclusion: Milestone 1 Complete & Milestone 2 Ready",
               "Fully automated, audited, and observable SDI Data Warehouse — ready for Business BI in Phase 1 Milestone 2", 10)

    # Left card: Milestone 1 Delivered
    add_card(s10, 0.55, 1.3, 6.0, 4.45, fill=WHITE, border=BORDER, top_stripe=GREEN)
    add_bullets(s10, 0.78, 1.52, 5.55, 4.1, "Milestone 1 — Delivered & Verified", [
        ("Pillar 1 — Oversampling:", "Coherent 7-domain refreshes (2026-01..03); 0 audit defects; read-only originals."),
        ("Pillar 2 — Ingestion & Streaming:", "FastAPI SHA-256 deduplication, atomic Postgres loader (31/31), live IoT stream (~2,389 ev/s)."),
        ("Pillar 3 — Storage & Staging:", "Typed staging.* views + live Postgres/DuckDB/Parquet footprint telemetry."),
        ("Pillar 4 — Star Schema DWH:", "2 Facts, 7 Dims, 5 Views, 12 validation gates, SCD 0/1/2, $0.00 variance."),
        ("Pillar 5 — Optimization & Ops:", "4 agg tables, 12 indexes, 43 Parquet files (up to 9.4×), 8-task Airflow DAG & 20-panel Grafana."),
    ], accent=GREEN, font_size=10.8)

    # Right card: Next Up — Milestone 2
    add_card(s10, 6.78, 1.3, 6.0, 4.45, fill=WHITE, border=BORDER, top_stripe=BLUE)
    add_bullets(s10, 7.0, 1.52, 5.55, 4.1, "Next: Phase 1 Milestone 2 — Business BI", [
        ("Executive Sales & Margin BI:", "Connect Power BI / Superset / Metabase directly to DuckDB agg_* tables & Parquet."),
        ("Hospital Stockout & Cold-Chain Analytics:", "Surface unfulfilled demand gaps, wastage ratios, and seasonal risk by city."),
        ("Live Scheduled Refreshes:", "Airflow 6-hour cadence automatically keeps downstream BI datasets fresh."),
        ("Phase 2/3 Expansion Ready:", "All 7 domains already land in Postgres raw.* for Manufacturing & Cold-Chain IoT marts."),
    ], accent=BLUE, font_size=10.8)

    # Bottom banner
    banner = add_card(s10, 0.55, 5.95, 12.23, 0.98, fill=NAVY, border=None)
    bt = s10.shapes.add_textbox(Inches(0.8), Inches(6.08), Inches(11.7), Inches(0.75))
    btf = bt.text_frame
    btf.word_wrap = True
    bp1 = btf.paragraphs[0]
    bp1.alignment = PP_ALIGN.CENTER
    bp1.text = "Thank You!   |   github.com/karnage4/Pharma-Cold-Chain-dwh-bi-pipeline"
    bp1.font.name = FONT_HEAD
    bp1.font.size = Pt(16)
    bp1.font.bold = True
    bp1.font.color.rgb = WHITE
    bp2 = btf.add_paragraph()
    bp2.alignment = PP_ALIGN.CENTER
    bp2.text = "Reproducible in one command: docker compose up -d   •   Airflow (:8080)   •   Grafana (:3000)   •   FastAPI (:8000)"
    bp2.font.name = FONT_BODY
    bp2.font.size = Pt(10.5)
    bp2.font.color.rgb = RGBColor(94, 234, 212)

    add_notes(s10, "4:45–5:00 — Summarize all 5 delivered Milestone 1 pillars, confirm 6-hour continuous automation, and close by explaining how our pre-aggregated DuckDB tables and Parquet lake power Milestone 2 Business BI dashboards.")

    prs.save(OUT_PATH)
    print(f"Saved {len(prs.slides)}-slide presentation to {OUT_PATH} ({os.path.getsize(OUT_PATH):,} bytes)")


if __name__ == "__main__":
    build()
