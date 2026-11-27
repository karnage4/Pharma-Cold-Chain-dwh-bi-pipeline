"""
Pharma Cold Supply Chain — Phase 1 Milestone 2
Sales & Demand Intelligence (SDI) Executive Business BI Dashboard

F/Z-Pattern Layout aligned 100% with BI.Dynamics (DAWH.BI.Template.xlsx) & m2-instructions.txt:
  - Top Global Filter Bar (6 justified slicers + Refresh Live Data)
  - Layer 1: 5 Gestalt-Grouped Executive KPI Cards
  - Layer 2: 4 Core Diagnostic Plotly Charts (Monthly Trend, Channel Revenue & Margin,
             Hospital Forecast vs. Actual & Unfulfilled Demand, Top 10 Fast vs. Slow Cold-Chain)
  - Layer 3: Cross-Fact Operational Action Report Table (CSV Exportable)
  - Tab 2: Live Refresh Audit Trail (ops.bi_refresh_log — verifies >=2 live Airflow refreshes)
"""
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from sqlalchemy import create_engine, text

st.set_page_config(
    page_title="Pharma Cold Chain — SDI Executive BI",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

PG_HOST = os.getenv("POSTGRES_HOST", "postgres")
PG_PORT = os.getenv("POSTGRES_PORT", "5432")
PG_DB = os.getenv("POSTGRES_DB", "pharma_dwh")
PG_USER = os.getenv("POSTGRES_USER", "pharma")
PG_PASS = os.getenv("POSTGRES_PASSWORD", "pharma_pass")
PG_URL = f"postgresql+psycopg2://{PG_USER}:{PG_PASS}@{PG_HOST}:{PG_PORT}/{PG_DB}"

# Executive Pharma Cold-Chain CSS (Navy #0B1F3A + Medical Teal #0D9488 + Ice Slate #F1F5F9)
st.markdown(
    """
    <style>
      .stApp { background-color: #F1F5F9; }
      .block-container { padding-top: 1rem; padding-bottom: 1.5rem; max-width: 1520px; }
      .bi-banner {
        background: linear-gradient(90deg, #0B1F3A 0%, #143056 100%);
        color: #FFFFFF;
        padding: 16px 22px;
        border-radius: 10px;
        border-bottom: 4px solid #0D9488;
        margin-bottom: 12px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
      }
      .bi-banner h1 { margin: 0; font-size: 1.45rem; color: #FFFFFF; font-weight: 700; }
      .bi-banner p { margin: 3px 0 0 0; font-size: 0.84rem; color: #BAE6FD; }
      .bi-badge {
        background: #0F294A;
        border: 1.5px solid #0D9488;
        color: #5EEAD4;
        padding: 6px 14px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
      }
      .kpi-card {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-radius: 10px;
        padding: 13px 16px;
        box-shadow: 0 2px 6px rgba(15,23,42,0.06);
        height: 100%;
      }
      .kpi-card-alert {
        background: #FFFBEB;
        border: 1.5px solid #F59E0B;
        border-radius: 10px;
        padding: 13px 16px;
        box-shadow: 0 2px 6px rgba(180,83,9,0.08);
        height: 100%;
      }
      .kpi-top { height: 5px; border-radius: 4px; margin: -13px -16px 10px -16px; }
      .kpi-lbl { font-size: 0.72rem; font-weight: 700; color: #475569; letter-spacing: 0.4px; text-transform: uppercase; }
      .kpi-val { font-size: 1.75rem; font-weight: 800; color: #0B1F3A; margin: 4px 0 2px 0; line-height: 1.15; }
      .kpi-sub { font-size: 0.75rem; font-weight: 600; color: #334155; }
      .sec-hdr {
        font-size: 0.98rem;
        font-weight: 700;
        color: #0B1F3A;
        border-left: 4px solid #0D9488;
        padding-left: 10px;
        margin: 12px 0 8px 0;
      }
      .chart-wrap {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-radius: 10px;
        padding: 10px 12px 4px 12px;
        box-shadow: 0 2px 6px rgba(15,23,42,0.05);
      }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_engine():
    return create_engine(PG_URL, pool_pre_ping=True)


@st.cache_data(ttl=25, show_spinner=False)
def load_bi_data():
    eng = get_engine()
    with eng.connect() as c:
        sales = pd.read_sql("SELECT * FROM mart_sdi.sales_cube", c)
        hosp = pd.read_sql("SELECT * FROM mart_sdi.hospital_cube", c)
        vel = pd.read_sql("SELECT * FROM mart_sdi.coldchain_velocity", c)
        act = pd.read_sql("SELECT * FROM mart_sdi.city_sku_action", c)
        logs = pd.read_sql("SELECT * FROM ops.bi_refresh_log ORDER BY id DESC LIMIT 30", c)
    return sales, hosp, vel, act, logs


def fmt_usd(v: float) -> str:
    if abs(v) >= 1_000_000:
        return f"${v / 1_000_000:,.2f}M"
    if abs(v) >= 1_000:
        return f"${v / 1_000:,.1f}K"
    return f"${v:,.2f}"


def fmt_num(v: float) -> str:
    if abs(v) >= 1_000_000:
        return f"{v / 1_000_000:,.2f}M"
    if abs(v) >= 1_000:
        return f"{v:,.0f}"
    return f"{v:,.0f}"


def classify_action(row) -> str:
    if row["hosp_stockout_days"] >= 15:
        return "URGENT: Emergency Replenish"
    if row["near_expiry_pct"] >= 6.0:
        return "ROUTE FEFO: Cut Expiry Risk"
    if row["wape_pct"] >= 15.0 and row["hosp_consumed_packs"] > 0:
        return "ADJUST FORECAST (High WAPE)"
    if row["hosp_stockout_days"] >= 8 or row["store_otif_pct"] < 90.0:
        return "MONITOR: Replenishment Watch"
    return "HEALTHY: Standard Replenish"


# Load live data from PostgreSQL Gold BI Serving Layer
try:
    sales_df, hosp_df, vel_df, act_df, refresh_logs = load_bi_data()
except Exception as exc:
    st.error(
        f"Unable to load `mart_sdi.*` tables from PostgreSQL ({exc}). "
        "Run `python src/bi_publisher.py` or trigger Airflow DAG `phase1_sdi_pipeline` first."
    )
    st.stop()

latest_ref = refresh_logs.iloc[0] if not refresh_logs.empty else None
ref_count = len(refresh_logs)
ref_ts = str(latest_ref["refreshed_at_utc"])[:19] + " UTC" if latest_ref is not None else "N/A"
span_txt = (
    f"{latest_ref['min_date']} → {latest_ref['max_date']} ({int(latest_ref['distinct_months'])} Months)"
    if latest_ref is not None
    else "2023–2026"
)

# ==================== EXECUTIVE HEADER BANNER ====================
st.markdown(
    f"""
    <div class="bi-banner">
      <div>
        <h1>Pharma Cold Chain — Sales &amp; Demand Intelligence (SDI) Executive BI</h1>
        <p>Medallion Architecture: Bronze (Postgres raw.*) → Silver (staging.*) → Gold (DuckDB Star Schema + Parquet + mart_sdi.*) &nbsp;|&nbsp; Coverage: <b>{span_txt}</b></p>
      </div>
      <div class="bi-badge">Refresh #{ref_count} &bull; {ref_ts} &bull; Airflow 6h Cadence</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Top toolbar: Refresh button + Navigation Tabs
top_c1, top_c2 = st.columns([6, 1.4])
with top_c2:
    if st.button("🔄 Refresh Live Data", use_container_width=True, type="primary"):
        st.cache_data.clear()
        st.rerun()

tab_exec, tab_refresh = st.tabs(["📊 Executive SDI Dashboard (F/Z Pattern)", "🔄 Live DWH & BI Refresh Audit Trail"])

with tab_exec:
    # ==================== GLOBAL FILTER BAR (6 JUSTIFIED SLICERS) ====================
    with st.container(border=True):
        f1, f2, f3, f4, f5, f6 = st.columns(6)
        years_all = sorted(sales_df["year"].dropna().astype(int).unique().tolist())
        regions_all = sorted(sales_df["region"].dropna().unique().tolist())
        channels_all = sorted(sales_df["sales_channel"].dropna().unique().tolist())
        rx_all = sorted(sales_df["prescription_class"].dropna().unique().tolist())
        seasons_all = sorted(sales_df["season"].dropna().unique().tolist())

        sel_years = f1.multiselect("1. Year", years_all, default=years_all)
        sel_regions = f2.multiselect("2. US Region", regions_all, default=regions_all)
        sel_channels = f3.multiselect("3. Sales Channel", channels_all, default=channels_all)
        sel_cc = f4.selectbox("4. Cold-Chain (2–8°C)", ["All Medicines", "Cold-Chain Only (Y)", "Ambient Only (N)"])
        sel_rx = f5.multiselect("5. Prescription Class", rx_all, default=rx_all)
        sel_seasons = f6.multiselect("6. Epi Season", seasons_all, default=seasons_all)

    cc_vals = ["Y", "N"] if sel_cc == "All Medicines" else (["Y"] if "Y" in sel_cc else ["N"])

    # Apply global slicers across all 4 Gold BI tables
    sf = sales_df[
        sales_df["year"].isin(sel_years)
        & sales_df["region"].isin(sel_regions)
        & sales_df["sales_channel"].isin(sel_channels)
        & sales_df["cold_chain_flag"].isin(cc_vals)
        & sales_df["prescription_class"].isin(sel_rx)
        & sales_df["season"].isin(sel_seasons)
    ]
    hf = hosp_df[
        hosp_df["year"].isin(sel_years)
        & hosp_df["region"].isin(sel_regions)
        & hosp_df["cold_chain_flag"].isin(cc_vals)
        & hosp_df["prescription_class"].isin(sel_rx)
        & hosp_df["season"].isin(sel_seasons)
    ]
    vf = vel_df[
        vel_df["year"].isin(sel_years)
        & vel_df["region"].isin(sel_regions)
        & vel_df["cold_chain_flag"].isin(cc_vals)
        & vel_df["prescription_class"].isin(sel_rx)
        & vel_df["season"].isin(sel_seasons)
    ]
    af = act_df[
        act_df["year"].isin(sel_years)
        & act_df["region"].isin(sel_regions)
        & act_df["cold_chain_flag"].isin(cc_vals)
        & act_df["prescription_class"].isin(sel_rx)
        & act_df["season"].isin(sel_seasons)
    ]

    # ==================== LAYER 1: 5 GESTALT-GROUPED EXECUTIVE KPI CARDS ====================
    total_nsv = float(sf["net_sales"].sum())
    total_gsv = float(sf["gross_sales"].sum())
    total_disc = float(sf["discount_amount"].sum())
    total_gm = float(sf["gross_margin"].sum())
    total_packs = int(sf["packs_sold"].sum())
    total_ret = int(sf["returned_packs"].sum())
    total_txns = int(sf["distinct_txns"].sum())
    crit_exp = int(sf["critical_expiry_packs"].sum())
    tot_deliv = int(sf["total_deliveries"].sum())
    otif_deliv = int(sf["otif_deliveries"].sum())
    dwell_avg = float(sf["sum_dwell_days"].sum() / sf["dwell_cnt"].sum()) if sf["dwell_cnt"].sum() > 0 else 0.0

    gm_pct = (100.0 * total_gm / total_nsv) if total_nsv > 0 else 0.0
    atv = (total_nsv / total_txns) if total_txns > 0 else 0.0
    ret_pct = (100.0 * total_ret / total_packs) if total_packs > 0 else 0.0
    disc_leak_pct = (100.0 * total_disc / total_gsv) if total_gsv > 0 else 0.0
    otif_pct = (100.0 * otif_deliv / tot_deliv) if tot_deliv > 0 else 0.0
    near_exp_pct = (100.0 * crit_exp / total_packs) if total_packs > 0 else 0.0

    hosp_cons = int(hf["consumed_packs"].sum())
    hosp_unful = int(hf["unfulfilled_packs"].sum())
    hosp_stockouts = int(hf["stockout_days"].sum())
    hosp_abs_err = int(hf["abs_forecast_err"].sum())
    hosp_bed_days = float(hf["occupied_bed_days"].sum())
    wape_pct = (100.0 * hosp_abs_err / hosp_cons) if hosp_cons > 0 else 0.0
    clin_density = (hosp_cons / hosp_bed_days) if hosp_bed_days > 0 else 0.0
    unconstrained = total_packs + hosp_cons + hosp_unful

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        st.markdown(
            f"""
            <div class="kpi-card">
              <div class="kpi-top" style="background:#0D9488;"></div>
              <div class="kpi-lbl">Net Sales Value (NSV)</div>
              <div class="kpi-val">{fmt_usd(total_nsv)}</div>
              <div class="kpi-sub" style="color:#0F766E;">ATV: ${atv:,.2f} &bull; Disc Leakage: {disc_leak_pct:.1f}%</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k2:
        gm_color = "#15803D" if gm_pct >= 22.0 else "#B45309"
        st.markdown(
            f"""
            <div class="kpi-card">
              <div class="kpi-top" style="background:#1D4ED8;"></div>
              <div class="kpi-lbl">Gross Profit Margin (%)</div>
              <div class="kpi-val">{gm_pct:.1f}%</div>
              <div class="kpi-sub" style="color:{gm_color};">{fmt_usd(total_gm)} GM &bull; Target ≥ 22% &bull; Ret: {ret_pct:.2f}%</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f"""
            <div class="kpi-card">
              <div class="kpi-top" style="background:#4338CA;"></div>
              <div class="kpi-lbl">Unconstrained Demand</div>
              <div class="kpi-val">{fmt_num(unconstrained)} Packs</div>
              <div class="kpi-sub" style="color:#4338CA;">Retail {fmt_num(total_packs)} + Hosp {fmt_num(hosp_cons + hosp_unful)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f"""
            <div class="kpi-card-alert">
              <div class="kpi-top" style="background:#D97706;"></div>
              <div class="kpi-lbl" style="color:#92400E;">Hospital Stockouts &amp; WAPE</div>
              <div class="kpi-val" style="color:#B45309;">{hosp_stockouts:,} Days</div>
              <div class="kpi-sub" style="color:#B45309;">⚠ WAPE: {wape_pct:.1f}% &bull; Density: {clin_density:.2f}/bed-d</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k5:
        otif_color = "#15803D" if otif_pct >= 92.0 else "#B91C1C"
        st.markdown(
            f"""
            <div class="kpi-card">
              <div class="kpi-top" style="background:#047857;"></div>
              <div class="kpi-lbl">Store OTIF &amp; Expiry Risk</div>
              <div class="kpi-val">{otif_pct:.1f}% OTIF</div>
              <div class="kpi-sub" style="color:{otif_color};">Near-Expiry &lt;90d: {near_exp_pct:.1f}% &bull; Dwell: {dwell_avg:.1f}d</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div class="sec-hdr">Analytical Diagnostics — Commercial Trajectory, Channel Split, Hospital Forecast &amp; Cold-Chain Velocity</div>', unsafe_allow_html=True)

    # ==================== LAYER 2: 2x2 INTERACTIVE CHARTS BAND ====================
    row1_l, row1_r = st.columns([1.25, 1.0])

    # Chart 1: Monthly NSV ($) & Gross Margin % Trend (Highlights 2026 Automated Refreshes!)
    with row1_l:
        with st.container(border=True):
            st.markdown("**1. Monthly Net Sales Value ($) & Gross Margin % Trend (2023–2026)**")
            st.caption("Teal = 2023–2025 historical baseline; Vivid Blue = 2026 automated Airflow refreshes (new monthly bars appear on each live refresh)")
            if not sf.empty:
                m_df = (
                    sf.groupby(["year", "month_number", "year_month"], as_index=False)
                    .agg(net_sales=("net_sales", "sum"), gross_margin=("gross_margin", "sum"))
                    .sort_values(["year", "month_number"])
                )
                m_df["margin_pct"] = (100.0 * m_df["gross_margin"] / m_df["net_sales"].replace(0, pd.NA)).fillna(0)
                m_df["bar_color"] = m_df["year"].apply(lambda y: "#1D4ED8" if y >= 2026 else "#0D9488")

                fig1 = make_subplots(specs=[[{"secondary_y": True}]])
                fig1.add_trace(
                    go.Bar(
                        x=m_df["year_month"],
                        y=m_df["net_sales"],
                        name="Monthly NSV ($)",
                        marker_color=m_df["bar_color"],
                        hovertemplate="<b>%{x}</b><br>NSV: $%{y:,.2f}<extra></extra>",
                    ),
                    secondary_y=False,
                )
                fig1.add_trace(
                    go.Scatter(
                        x=m_df["year_month"],
                        y=m_df["margin_pct"],
                        name="Gross Margin %",
                        mode="lines+markers",
                        line=dict(color="#0B1F3A", width=2.4),
                        marker=dict(size=5),
                        hovertemplate="<b>%{x}</b><br>Margin: %{y:.1f}%<extra></extra>",
                    ),
                    secondary_y=True,
                )
                fig1.update_layout(
                    height=310,
                    margin=dict(l=10, r=10, t=10, b=10),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                    plot_bgcolor="#FFFFFF",
                    paper_bgcolor="#FFFFFF",
                    hovermode="x unified",
                )
                fig1.update_yaxes(title_text="Net Sales ($)", rangemode="tozero", secondary_y=False, gridcolor="#E2E8F0")
                fig1.update_yaxes(title_text="Margin (%)", range=[0, 35], secondary_y=True, showgrid=False)
                st.plotly_chart(fig1, use_container_width=True)
            else:
                st.info("No sales rows match the active filters.")

    # Chart 2: Channel Revenue Split & Gross Margin Comparison (Retail vs Hospital vs Online)
    with row1_r:
        with st.container(border=True):
            st.markdown("**2. Channel Revenue Split & Gross Margin by Region**")
            st.caption("Compares In-Store Retail, Hospital Dispensary & Online E-Commerce across US regions")
            if not sf.empty:
                ch_df = (
                    sf.groupby(["region", "sales_channel"], as_index=False)
                    .agg(
                        net_sales=("net_sales", "sum"),
                        gross_margin=("gross_margin", "sum"),
                        packs_sold=("packs_sold", "sum"),
                        returned_packs=("returned_packs", "sum"),
                    )
                )
                ch_df["margin_pct"] = (100.0 * ch_df["gross_margin"] / ch_df["net_sales"].replace(0, pd.NA)).fillna(0)
                reg_order = ch_df.groupby("region")["net_sales"].sum().sort_values(ascending=True).index.tolist()
                fig2 = px.bar(
                    ch_df,
                    y="region",
                    x="net_sales",
                    color="sales_channel",
                    orientation="h",
                    barmode="stack",
                    category_orders={"region": reg_order},
                    color_discrete_map={
                        "In-Store Retail": "#0B1F3A",
                        "Hospital Dispensary": "#0D9488",
                        "Online E-Commerce": "#3B82F6",
                    },
                    custom_data=["margin_pct", "packs_sold"],
                    labels={"net_sales": "Net Sales ($)", "region": "", "sales_channel": "Channel"},
                )
                fig2.update_traces(
                    hovertemplate="<b>%{y} — %{fullData.name}</b><br>NSV: $%{x:,.2f}<br>Margin: %{customdata[0]:.1f}%<br>Packs: %{customdata[1]:,}<extra></extra>"
                )
                fig2.update_layout(
                    height=310,
                    margin=dict(l=10, r=10, t=10, b=10),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                    plot_bgcolor="#FFFFFF",
                    paper_bgcolor="#FFFFFF",
                )
                fig2.update_xaxes(rangemode="tozero", gridcolor="#E2E8F0")
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("No channel data for current filters.")

    row2_l, row2_r = st.columns([1.1, 1.15])

    # Chart 3: Hospital Forecast vs. Actual Consumption & Unfulfilled Demand Analysis
    with row2_l:
        with st.container(border=True):
            hc1, hc2 = st.columns([3, 1.4])
            hc1.markdown("**3. Hospital Forecast vs. Actual Consumption & Unfulfilled Demand**")
            group_dim = hc2.radio("Group by", ["Therapeutic Class", "Hospital"], horizontal=True, label_visibility="collapsed")
            st.caption("Highlights supply shortfalls (unfulfilled demand) and forecast accuracy (WAPE %) across clinical groups")
            if not hf.empty:
                gcol = "therapeutic_class" if group_dim == "Therapeutic Class" else "hospital_name"
                h_agg = (
                    hf.groupby(gcol, as_index=False)
                    .agg(
                        forecast_packs=("forecast_packs", "sum"),
                        consumed_packs=("consumed_packs", "sum"),
                        unfulfilled_packs=("unfulfilled_packs", "sum"),
                        stockout_days=("stockout_days", "sum"),
                        abs_err=("abs_forecast_err", "sum"),
                    )
                    .sort_values("unfulfilled_packs", ascending=False)
                    .head(10)
                )
                h_agg["wape_pct"] = (100.0 * h_agg["abs_err"] / h_agg["consumed_packs"].replace(0, pd.NA)).fillna(0)
                fig3 = go.Figure()
                fig3.add_trace(go.Bar(name="Forecast Packs", x=h_agg[gcol], y=h_agg["forecast_packs"], marker_color="#94A3B8"))
                fig3.add_trace(go.Bar(name="Actual Consumed", x=h_agg[gcol], y=h_agg["consumed_packs"], marker_color="#0D9488"))
                fig3.add_trace(go.Bar(name="Unfulfilled Demand", x=h_agg[gcol], y=h_agg["unfulfilled_packs"], marker_color="#DC2626"))
                fig3.update_layout(
                    barmode="group",
                    height=310,
                    margin=dict(l=10, r=10, t=10, b=10),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                    plot_bgcolor="#FFFFFF",
                    paper_bgcolor="#FFFFFF",
                    yaxis=dict(title="Packs", rangemode="tozero", gridcolor="#E2E8F0"),
                    xaxis=dict(tickangle=-25),
                )
                st.plotly_chart(fig3, use_container_width=True)
            else:
                st.info("No hospital demand rows match the active filters.")

    # Chart 4: Top 10 Fast-Moving vs. Slow-Moving Cold-Chain Medicines by Therapeutic Class
    with row2_r:
        with st.container(border=True):
            vc1, vc2 = st.columns([2.6, 1.6])
            vc1.markdown("**4. Top 10 Fast-Moving vs. Slow-Moving Cold-Chain Medicines**")
            vel_mode = vc2.radio("Rank", ["Fast-Moving (Top 10)", "Slow-Moving (Bottom 10)"], horizontal=True, label_visibility="collapsed")
            st.caption("Cold-Chain (2–8°C) SKU velocity by therapeutic class (falls back to active Cold-Chain filter if Ambient selected)")
            v_src = vf[vf["cold_chain_flag"] == "Y"] if (vf["cold_chain_flag"] == "Y").any() else vf
            if not v_src.empty:
                v_agg = (
                    v_src.groupby(["med_name", "therapeutic_class"], as_index=False)
                    .agg(
                        retail_packs_sold=("retail_packs_sold", "sum"),
                        net_sales=("net_sales", "sum"),
                        gross_margin=("gross_margin", "sum"),
                        mrp_benchmark_value=("mrp_benchmark_value", "sum"),
                        stockout_days=("stockout_days", "sum"),
                    )
                )
                v_agg["price_var_pct"] = (
                    100.0 * (v_agg["net_sales"] - v_agg["mrp_benchmark_value"]) / v_agg["mrp_benchmark_value"].replace(0, pd.NA)
                ).fillna(0)
                asc = vel_mode.startswith("Slow")
                top_v = v_agg.sort_values("retail_packs_sold", ascending=asc).head(10).sort_values("retail_packs_sold", ascending=not asc)
                fig4 = px.bar(
                    top_v,
                    y="med_name",
                    x="retail_packs_sold",
                    color="therapeutic_class",
                    orientation="h",
                    custom_data=["net_sales", "price_var_pct", "stockout_days"],
                    labels={"retail_packs_sold": "Retail Packs Sold", "med_name": "", "therapeutic_class": "Class"},
                    color_discrete_sequence=["#0B1F3A", "#0D9488", "#1D4ED8", "#D97706", "#047857", "#6366F1"],
                )
                fig4.update_traces(
                    hovertemplate="<b>%{y}</b><br>Packs Sold: %{x:,}<br>NSV: $%{customdata[0]:,.2f}<br>Price Var vs MRP: %{customdata[1]:+.1f}%<br>Stockout Days: %{customdata[2]:,}<extra></extra>"
                )
                fig4.update_layout(
                    height=310,
                    margin=dict(l=10, r=10, t=10, b=10),
                    legend=dict(orientation="h", yanchor="bottom", y=-0.32, xanchor="left", x=0, font=dict(size=9.5)),
                    plot_bgcolor="#FFFFFF",
                    paper_bgcolor="#FFFFFF",
                )
                fig4.update_xaxes(rangemode="tozero", gridcolor="#E2E8F0")
                st.plotly_chart(fig4, use_container_width=True)
            else:
                st.info("No medicine velocity rows match the active filters.")

    # ==================== LAYER 3: BOTTOM OPERATIONAL ACTION REPORT TABLE ====================
    st.markdown('<div class="sec-hdr">Cross-Fact Operational Action Report — City × Medicine Demand, Expiry Risk &amp; Hospital Shortages</div>', unsafe_allow_html=True)
    with st.container(border=True):
        if not af.empty:
            rep = (
                af.groupby(["city", "region", "med_name", "cold_chain_flag", "therapeutic_class"], as_index=False)
                .agg(
                    unconstrained_demand_packs=("unconstrained_demand_packs", "sum"),
                    retail_packs_sold=("retail_packs_sold", "sum"),
                    retail_nsv_usd=("retail_nsv_usd", "sum"),
                    retail_margin_usd=("retail_margin_usd", "sum"),
                    hosp_consumed_packs=("hosp_consumed_packs", "sum"),
                    hosp_unfulfilled_packs=("hosp_unfulfilled_packs", "sum"),
                    hosp_stockout_days=("hosp_stockout_days", "sum"),
                    hosp_wastage_packs=("hosp_wastage_packs", "sum"),
                    critical_expiry_packs=("critical_expiry_packs", "sum"),
                    total_deliveries=("total_deliveries", "sum"),
                    otif_deliveries=("otif_deliveries", "sum"),
                    sum_dwell_days=("sum_dwell_days", "sum"),
                    dwell_cnt=("dwell_cnt", "sum"),
                    abs_forecast_err=("abs_forecast_err", "sum"),
                )
            )
            rep["margin_pct"] = (100.0 * rep["retail_margin_usd"] / rep["retail_nsv_usd"].replace(0, pd.NA)).fillna(0).round(1)
            rep["near_expiry_pct"] = (100.0 * rep["critical_expiry_packs"] / rep["retail_packs_sold"].replace(0, pd.NA)).fillna(0).round(1)
            rep["store_otif_pct"] = (100.0 * rep["otif_deliveries"] / rep["total_deliveries"].replace(0, pd.NA)).fillna(0).round(1)
            rep["avg_dwell_days"] = (rep["sum_dwell_days"] / rep["dwell_cnt"].replace(0, pd.NA)).fillna(0).round(1)
            rep["wape_pct"] = (100.0 * rep["abs_forecast_err"] / rep["hosp_consumed_packs"].replace(0, pd.NA)).fillna(0).round(1)
            rep["recommended_action"] = rep.apply(classify_action, axis=1)
            rep["cold_chain_label"] = rep["cold_chain_flag"].map({"Y": "2–8°C", "N": "Ambient"})

            tc1, tc2, tc3 = st.columns([2, 2, 1.3])
            act_filter = tc1.multiselect(
                "Filter Action Priority",
                sorted(rep["recommended_action"].unique().tolist()),
                default=sorted(rep["recommended_action"].unique().tolist()),
            )
            city_search = tc2.text_input("Search City or Medicine", placeholder="e.g., New York, Insulin, Metformin")
            rep_f = rep[rep["recommended_action"].isin(act_filter)]
            if city_search.strip():
                q = city_search.strip().lower()
                rep_f = rep_f[
                    rep_f["city"].str.lower().str.contains(q) | rep_f["med_name"].str.lower().str.contains(q)
                ]
            rep_f = rep_f.sort_values(["hosp_stockout_days", "unconstrained_demand_packs"], ascending=[False, False])

            disp_cols = {
                "city": "City",
                "region": "Region",
                "med_name": "Medicine",
                "cold_chain_label": "Storage",
                "unconstrained_demand_packs": "Unconstrained Packs",
                "retail_nsv_usd": "Retail NSV ($)",
                "margin_pct": "Margin %",
                "hosp_stockout_days": "Stockout Days",
                "near_expiry_pct": "Near-Expiry <90d (%)",
                "store_otif_pct": "Store OTIF %",
                "avg_dwell_days": "Shelf Dwell (d)",
                "recommended_action": "Recommended Action",
            }
            out_tbl = rep_f[list(disp_cols.keys())].rename(columns=disp_cols)
            with tc3:
                st.write("")
                st.download_button(
                    "⬇ Export CSV",
                    data=out_tbl.to_csv(index=False).encode("utf-8"),
                    file_name="sdi_operational_action_report.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

            st.dataframe(
                out_tbl.head(50),
                use_container_width=True,
                hide_index=True,
                height=340,
                column_config={
                    "Retail NSV ($)": st.column_config.NumberColumn(format="$%,.2f"),
                    "Unconstrained Packs": st.column_config.NumberColumn(format="%,d"),
                    "Margin %": st.column_config.NumberColumn(format="%.1f%%"),
                    "Near-Expiry <90d (%)": st.column_config.NumberColumn(format="%.1f%%"),
                    "Store OTIF %": st.column_config.NumberColumn(format="%.1f%%"),
                },
            )
            st.caption(f"Showing top {min(50, len(out_tbl))} of {len(out_tbl):,} City × Medicine rows matching current filters.")

with tab_refresh:
    st.markdown('<div class="sec-hdr">Automated DWH &amp; BI Refresh Progression (ops.bi_refresh_log)</div>', unsafe_allow_html=True)
    st.caption("Every Airflow DAG execution appends new monthly data without wiping history and logs a verified BI refresh snapshot below.")
    if not refresh_logs.empty:
        rl = refresh_logs.sort_values("id", ascending=True).copy()
        rl["nsv_delta_usd"] = rl["total_nsv_usd"].diff().fillna(0).round(2)
        rl["sales_rows_delta"] = rl["sales_rows"].diff().fillna(0).astype(int)

        r1, r2 = st.columns(2)
        with r1:
            fig_r1 = px.bar(
                rl,
                x="run_label",
                y="total_nsv_usd",
                text="distinct_months",
                title="Cumulative Warehouse Net Sales Value ($) Across Refreshes",
                color_discrete_sequence=["#0D9488"],
                labels={"run_label": "Refresh Run", "total_nsv_usd": "Total NSV ($)"},
            )
            fig_r1.update_traces(texttemplate="%{text} mo", textposition="outside")
            fig_r1.update_layout(height=280, plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_r1, use_container_width=True)
        with r2:
            fig_r2 = px.line(
                rl,
                x="run_label",
                y="sales_rows",
                markers=True,
                title="Cumulative Validated Pharmacy Sales Rows (History Retained)",
                color_discrete_sequence=["#1D4ED8"],
                labels={"run_label": "Refresh Run", "sales_rows": "Fact Sales Rows"},
            )
            fig_r2.update_layout(height=280, plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_r2, use_container_width=True)

        st.dataframe(
            rl.sort_values("id", ascending=False),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No refresh records logged yet.")
