"""
Agrivoltaics Data Dashboard
Earth Sherpa — Pilot Report Generator

Run with:
    python -m streamlit run app.py
"""

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import folium
from streamlit_folium import st_folium
from data import FARMS, MOCK_DATA, get_farm_df, get_impact, fetch_nasa_irradiance
from pdf_export import build_overview_pdf, build_farm_pdf, build_projection_pdf

st.set_page_config(
    page_title="Agrivoltaics | Earth Sherpa",
    page_icon="☀️",
    layout="wide",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────

st.markdown("""
<style>
  .metric-card {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 20px 24px;
    margin-bottom: 12px;
  }
  .metric-label {
    font-size: 11px;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 4px;
  }
  .metric-value {
    font-size: 24px;
    font-weight: 700;
    color: #f1f5f9;
  }
  .metric-sub {
    font-size: 12px;
    color: #64748b;
    margin-top: 2px;
  }
  .pill {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 99px;
    font-size: 11px;
    font-weight: 600;
    margin-right: 4px;
  }
  .pill-green { background: #14532d; color: #86efac; }
  .pill-blue  { background: #1e3a5f; color: #93c5fd; }
  .pill-amber { background: #451a03; color: #fcd34d; }
  .section-header {
    font-size: 13px;
    font-weight: 700;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin: 28px 0 12px;
    border-bottom: 1px solid #1e293b;
    padding-bottom: 8px;
  }
  .farm-card {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 20px;
  }
  .farm-name {
    font-size: 16px;
    font-weight: 700;
    color: #f1f5f9;
    margin-bottom: 4px;
  }
  .farm-sub {
    font-size: 12px;
    color: #64748b;
    margin-bottom: 12px;
  }
  .modebar {
    opacity: 0 !important;
    transition: opacity 0.2s ease !important;
  }
  .plotly-graph-div:hover .modebar {
    opacity: 1 !important;
  }
</style>
""", unsafe_allow_html=True)

COLORS = {
    "agri":  "#22c55e",
    "conv":  "#94a3b8",
    "energy":"#f59e0b",
    "ler":   "#818cf8",
    "nasa":  "#f97316",
}

PLOTLY_CONFIG = {
    "displayModeBar": False,
    "displaylogo": False,
    "scrollZoom": False,
}


PLOT_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#94a3b8", size=12),
    xaxis=dict(gridcolor="#1e293b", linecolor="#334155", fixedrange=True),
    yaxis=dict(gridcolor="#1e293b", linecolor="#334155", fixedrange=True),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, bgcolor="rgba(0,0,0,0)"),
    margin=dict(t=40, b=20, l=10, r=10),
)

# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("### ☀️ Earth Sherpa")
    st.markdown("**Agrivoltaics Analysis**")
    st.markdown("---")
    page = st.radio("", ["Overview", "Farm Detail", "Projections"],
                    label_visibility="collapsed")
    st.markdown("---")
    st.caption("Data sources: Published pilot reports, NASA POWER API")

# ── Overview ──────────────────────────────────────────────────────────────────

if page == "Overview":
    with st.spinner("Loading overview..."):
        pass
    col_title, col_btn = st.columns([5, 1])
    with col_title:
        st.markdown("# Agrivoltaics Pilot Overview")
        st.markdown(
            "Combining solar panels with active cropland consistently achieves a "
            "Land Equivalent Ratio above 1.0 — more combined output per hectare "
            "than either use alone. Below is a summary of tracked pilot installations."
        )
    with col_btn:
        st.markdown("<div style='margin-top:28px'></div>", unsafe_allow_html=True)
        if st.button("⬇ Export PDF", key="export_overview"):
            with st.spinner("Generating PDF..."):
                pdf_bytes = build_overview_pdf()
            st.download_button("Download Report", pdf_bytes,
                               file_name="earthsherpa_agrivolt_overview.pdf",
                               mime="application/pdf", key="dl_overview")

    # ── Portfolio headline numbers ────────────────────────────────────────────
    all_impacts = [get_impact(n) for n in FARMS]
    total_kwh = sum(i["total_kwh"] for i in all_impacts)
    total_co2 = sum(i["co2_tonnes"] for i in all_impacts)

    st.markdown('<div class="section-header">Portfolio Impact</div>', unsafe_allow_html=True)
    h1, h2, h3 = st.columns(3)
    h1.metric("Farms Tracked", len(FARMS))
    h2.metric("Total Energy Generated", f"{total_kwh/1_000_000:.2f} GWh")
    h3.metric("CO₂ Avoided", f"{total_co2:,.0f} tonnes")

    st.markdown("---")

    # ── Two charts side by side ───────────────────────────────────────────────
    left, right = st.columns(2)

    # LEFT: horizontal bar — avg LER per farm
    with left:
        st.markdown('<div class="section-header">Average Land Equivalent Ratio by Farm</div>',
                    unsafe_allow_html=True)
        st.caption("LER > 1.0 means more combined output per hectare than single use")

        farm_names, ler_vals, colors_bar = [], [], []
        for name in FARMS:
            df = get_farm_df(name).dropna(subset=["ler"])
            avg = df["ler"].mean()
            farm_names.append(name.split(",")[0])
            ler_vals.append(round(avg, 3))
            colors_bar.append("#22c55e" if avg >= 1.25 else "#f59e0b")

        fig_bar = go.Figure(go.Bar(
            x=ler_vals,
            y=farm_names,
            orientation="h",
            marker_color=colors_bar,
            text=[f"{v:.2f}" for v in ler_vals],
            textposition="outside",
        ))
        fig_bar.add_vline(x=1.0, line_dash="dash", line_color="#475569",
                          annotation_text="Break-even",
                          annotation_font_color="#64748b")
        fig_bar.update_layout(
            **{**PLOT_LAYOUT,
               "xaxis": {**PLOT_LAYOUT["xaxis"], "range": [0.9, 1.55]},
               "height": 340,
               "margin": dict(t=20, b=20, l=10, r=60),
               "showlegend": False,
            }
        )
        st.plotly_chart(fig_bar, use_container_width=True, config=PLOTLY_CONFIG)

    # RIGHT: grouped bar — annual energy output per farm
    with right:
        st.markdown('<div class="section-header">Annual Energy Output by Farm (kWh)</div>',
                    unsafe_allow_html=True)
        st.caption("Active farms only — shows solar generation per calendar year")

        fig_energy = go.Figure()
        for name in FARMS:
            if "concluded" in FARMS[name]["status"]:
                continue
            import datetime
            current_year = datetime.datetime.now().year
            df = get_farm_df(name)
            df["year"] = df["month"].dt.year
            annual = df.groupby("year")["agri_energy_kwh"].sum().reset_index()
            annual = annual[(annual["year"] >= 2020) & (annual["year"] < current_year)]
            fig_energy.add_trace(go.Bar(
                x=annual["year"].astype(str),
                y=annual["agri_energy_kwh"],
                name=name.split(",")[0],
            ))
        fig_energy.update_layout(
            **{**PLOT_LAYOUT,
               "barmode": "group",
               "height": 340,
               "margin": dict(t=20, b=20, l=10, r=10),
               "xaxis_title": "Year",
               "yaxis_title": "kWh",
            }
        )
        st.plotly_chart(fig_energy, use_container_width=True, config=PLOTLY_CONFIG)

    # ── Farm cards ────────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">Pilot Farms</div>', unsafe_allow_html=True)

    farm_list = list(FARMS.items())
    for row_start in range(0, len(farm_list), 2):
        row_farms = farm_list[row_start:row_start + 2]
        cols = st.columns(2)
        for col, (name, info) in zip(cols, row_farms):
            df = get_farm_df(name)
            avg_ler = df["ler"].dropna().mean()
            total_kwh_f = df["agri_energy_kwh"].sum()
            avg_yield_delta = df["yield_delta_pct"].dropna().mean()
            impact = get_impact(name)
            short = name.split(",")[0]
            status_badge = ("" if info["status"] == "active"
                            else '<span class="pill pill-amber">Research concluded</span>')
            with col:
                st.markdown(f"""
                <div class="farm-card">
                  <div class="farm-name">{short} &nbsp;{status_badge}</div>
                  <div class="farm-sub">{info['country']} · {info['crop']} · {info['area_ha']} ha · {info['panel_kwp']} kWp</div>
                  <span class="pill pill-green">LER {avg_ler:.2f}</span>
                  <span class="pill pill-amber">{total_kwh_f:,.0f} kWh total</span>
                  <span class="pill pill-blue">Yield {avg_yield_delta:+.1f}% vs conv.</span>
                  <span class="pill pill-blue">{impact['co2_tonnes']:.0f}t CO₂ avoided</span>
                </div>
                """, unsafe_allow_html=True)
        st.markdown("<div style='margin-bottom:8px'></div>", unsafe_allow_html=True)

# ── Farm Detail ───────────────────────────────────────────────────────────────

elif page == "Farm Detail":
    with st.spinner("Loading farm data..."):
        pass

    col_title, col_btn = st.columns([5, 1])
    with col_title:
        st.markdown("# Farm Detail")
    farm_name = st.selectbox("", list(FARMS.keys()), label_visibility="collapsed")
    with col_btn:
        st.markdown("<div style='margin-top:12px'></div>", unsafe_allow_html=True)
        if st.button("⬇ Export PDF", key="export_farm"):
            with st.spinner("Generating PDF..."):
                pdf_bytes = build_farm_pdf(farm_name)
            st.download_button("Download Report", pdf_bytes,
                               file_name=f"earthsherpa_{farm_name.split(',')[0].lower().replace(' ', '_')}.pdf",
                               mime="application/pdf", key="dl_farm")
    info = FARMS[farm_name]
    df = get_farm_df(farm_name)

    avg_ler = df["ler"].dropna().mean()
    total_kwh = df["agri_energy_kwh"].sum()
    avg_yield_delta = df["yield_delta_pct"].dropna().mean()

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Country", info["country"])
    c2.metric("Crop", info["crop"])
    c3.metric("Capacity", f"{info['panel_kwp']} kWp")
    c4.metric("Avg LER", f"{avg_ler:.2f}")
    c5.metric("Yield vs Conventional", f"{avg_yield_delta:+.1f}%")

    if info["status"] != "active":
        st.warning(f"⚠️ Research status: {info['status']}. Data shown covers the active study period only.")

    # ── Satellite map + Impact side by side ───────────────────────────────────
    map_col, impact_col = st.columns([1, 1])

    with map_col:
        st.markdown('<div class="section-header">Farm Location</div>', unsafe_allow_html=True)
        m = folium.Map(
            location=[info["lat"], info["lon"]],
            zoom_start=14,
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Imagery",
        )
        folium.Marker(
            location=[info["lat"], info["lon"]],
            popup=farm_name,
            tooltip=farm_name.split(",")[0],
            icon=folium.Icon(color="green", icon="leaf"),
        ).add_to(m)
        st_folium(m, height=280, use_container_width=True)

    with impact_col:
        st.markdown('<div class="section-header">Climate & Energy Impact</div>',
                    unsafe_allow_html=True)
        impact = get_impact(farm_name)

        # Gross row
        g1, g2 = st.columns(2)
        g1.metric("Total Energy", f"{impact['total_kwh']:,.0f} kWh")
        g2.metric("CO₂ Avoided", f"{impact['co2_tonnes']:.1f} t",
                  help=f"{info['grid_co2_kg_kwh']} kg/kWh grid factor")

        st.markdown("<div style='margin:8px 0 4px;font-size:11px;color:#64748b;text-transform:uppercase;letter-spacing:0.08em'>Per Hectare</div>", unsafe_allow_html=True)

        # Per-hectare row
        p1, p2, p3 = st.columns(3)
        p1.metric("Energy / ha", f"{impact['kwh_per_ha']:,.0f} kWh",
                  help="Total energy divided by farm area")
        p2.metric("Energy / ha / yr", f"{impact['kwh_per_ha_yr']:,.0f} kWh",
                  help="Annualised energy per hectare")
        p3.metric("CO₂ avoided / ha", f"{impact['co2_per_ha']:.1f} t",
                  help="Total CO₂ avoided per hectare")


    st.markdown('<div class="section-header">Crop Yield — Agrivoltaic vs Conventional</div>',
                unsafe_allow_html=True)
    st.caption(f"Conventional reference: {info['conventional_ref']}")

    df_y = df.dropna(subset=["agri_yield_t_ha", "conv_yield_t_ha"])
    fig_y = go.Figure()
    fig_y.add_trace(go.Scatter(
        x=df_y["month"], y=df_y["agri_yield_t_ha"],
        mode="lines+markers", name="Agrivoltaic",
        line=dict(color=COLORS["agri"], width=2.5),
    ))
    fig_y.add_trace(go.Scatter(
        x=df_y["month"], y=df_y["conv_yield_t_ha"],
        mode="lines+markers", name="Conventional",
        line=dict(color=COLORS["conv"], width=2, dash="dot"),
    ))
    fig_y.update_layout(**PLOT_LAYOUT, yaxis_title="Yield (t/ha)", height=320)
    st.plotly_chart(fig_y, use_container_width=True, config=PLOTLY_CONFIG)

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown('<div class="section-header">Energy Output (kWh/month)</div>',
                    unsafe_allow_html=True)
        fig_e = go.Figure()
        fig_e.add_trace(go.Scatter(
            x=df["month"], y=df["agri_energy_kwh"],
            mode="lines+markers", name="Solar Output",
            line=dict(color=COLORS["energy"], width=2.5),
            fill="tozeroy", fillcolor="rgba(245,158,11,0.08)",
        ))
        fig_e.add_trace(go.Scatter(
            x=df["month"], y=df["conv_energy_kwh"],
            mode="lines", name="Conventional (no solar)",
            line=dict(color=COLORS["conv"], width=1.5, dash="dot"),
        ))
        fig_e.update_layout(**PLOT_LAYOUT, yaxis_title="kWh", height=300)
        st.plotly_chart(fig_e, use_container_width=True, config=PLOTLY_CONFIG)

    with col_b:
        st.markdown('<div class="section-header">Land Equivalent Ratio</div>',
                    unsafe_allow_html=True)
        df_l = df.dropna(subset=["ler"])
        fig_l = go.Figure()
        fig_l.add_trace(go.Scatter(
            x=df_l["month"], y=df_l["ler"],
            mode="lines+markers", name="LER",
            line=dict(color=COLORS["ler"], width=2.5),
            fill="tozeroy", fillcolor="rgba(129,140,248,0.08)",
        ))
        fig_l.add_hline(y=1.0, line_dash="dash", line_color="#475569",
                        annotation_text="Break-even", annotation_font_color="#64748b")
        fig_l.update_layout(**PLOT_LAYOUT, yaxis_title="LER", height=300)
        st.plotly_chart(fig_l, use_container_width=True, config=PLOTLY_CONFIG)

    st.markdown('<div class="section-header">Solar Irradiance — NASA POWER</div>',
                unsafe_allow_html=True)
    st.caption(f"Monthly surface solar irradiance · {info['lat']}°N, {info['lon']}°E")

    with st.spinner("Fetching solar irradiance data..."):
        irr_df, is_live = fetch_nasa_irradiance(info["lat"], info["lon"], "202001", "202412")

    if not is_live:
        st.caption("🛰️ NASA POWER API unavailable — showing latitude-based estimate")

    fig_i = go.Figure()
    fig_i.add_trace(go.Scatter(
        x=irr_df["month"], y=irr_df["irradiance"],
        mode="lines", name="Irradiance (kWh/m²/day)",
        line=dict(color=COLORS["nasa"], width=2,
                  dash="solid" if is_live else "dot"),
        fill="tozeroy", fillcolor="rgba(249,115,22,0.08)",
    ))
    fig_i.update_layout(**PLOT_LAYOUT, yaxis_title="kWh/m²/day", height=260)
    st.plotly_chart(fig_i, use_container_width=True, config=PLOTLY_CONFIG)

# ── Projections ───────────────────────────────────────────────────────────────

elif page == "Projections":
    with st.spinner("Loading projections..."):
        pass
    import math

    st.markdown("# Investment Projections")
    st.markdown(
        "Estimate the energy output, crop impact, and financial return of an "
        "agrivoltaic installation on your land. Figures are based on averaged "
        "results from tracked pilot farms."
    )

    st.markdown('<div class="section-header">Farm Parameters</div>', unsafe_allow_html=True)

    col_a, col_b, col_c, col_d = st.columns(4)
    with col_a:
        area_ha = st.number_input("Farm area (ha)", min_value=0.1, max_value=500.0,
                                  value=2.0, step=0.1)
        crop = st.selectbox("Primary crop", [
            "Rice", "Wheat", "Tomatoes", "Apples", "Grapes / Vineyard",
            "Strawberries", "Potatoes", "Leafy Greens", "Other",
        ])
    with col_b:
        country = st.selectbox("Country / Grid", [
            "Japan", "Germany", "Switzerland", "France",
            "Netherlands", "South Korea", "USA", "Other",
        ])
        panel_density = st.slider("Panel density (kWp/ha)", min_value=20, max_value=120,
                                  value=60, step=5,
                                  help="Typical agrivoltaic installations: 30–80 kWp/ha")
    with col_c:
        energy_price = st.number_input("Energy sale price (¥/kWh)", min_value=1,
                                       max_value=50, value=17,
                                       help="Japan FIT rate is ~17 ¥/kWh for solar")
        loan_years = st.slider("Loan / payback horizon (years)", 5, 25, 15)
    with col_d:
        installation_cost = st.number_input("Installation cost (¥M/ha)", min_value=1.0,
                                            max_value=50.0, value=12.0, step=0.5,
                                            help="Typical Japan agrivoltaic: ¥10–15M/ha")
        carbon_price = st.number_input("Carbon credit price (¥/t CO₂)", min_value=0,
                                       max_value=20000, value=3500,
                                       help="Japan J-Credit scheme: ~¥3,000–5,000/t")

    # ── Calculations ──────────────────────────────────────────────────────────
    grid_co2 = {"Japan": 0.45, "Germany": 0.37, "Switzerland": 0.04,
                 "France": 0.06, "Netherlands": 0.28, "South Korea": 0.40,
                 "USA": 0.38, "Other": 0.35}.get(country, 0.35)

    total_kwp = area_ha * panel_density
    avg_ler = 1.32
    yield_retention = 0.93
    annual_kwh = total_kwp * 1100
    annual_co2_t = annual_kwh * grid_co2 / 1000
    annual_energy_revenue = annual_kwh * energy_price
    annual_carbon_revenue = annual_co2_t * carbon_price
    annual_revenue = annual_energy_revenue + annual_carbon_revenue
    total_cost = installation_cost * 1_000_000 * area_ha
    lifetime_kwh = annual_kwh * loan_years
    lifetime_co2_t = annual_co2_t * loan_years

    # Payback period — year when cumulative revenue first exceeds installation cost
    payback_yr = None
    for y in range(1, 51):
        if annual_revenue * y >= total_cost:
            payback_yr = y
            break

    st.markdown("---")
    st.markdown('<div class="section-header">Projected Annual Output</div>',
                unsafe_allow_html=True)

    m1, m2, m3, m4, m5, m6 = st.columns(6)
    m1.metric("Panel Capacity", f"{total_kwp:,.0f} kWp")
    m2.metric("Energy / Year", f"{annual_kwh:,.0f} kWh")
    m3.metric("CO₂ Avoided / Year", f"{annual_co2_t:.1f} t")
    m4.metric("Energy Revenue / Year", f"¥{annual_energy_revenue:,.0f}")
    m5.metric("Carbon Credit Revenue / Year", f"¥{annual_carbon_revenue:,.0f}",
              help=f"Based on {annual_co2_t:.1f}t CO₂ × ¥{carbon_price:,}/t (J-Credit)")
    m6.metric("Total Revenue / Year", f"¥{annual_revenue:,.0f}")

    st.markdown('<div class="section-header">Land Efficiency — Based on Pilot Averages</div>',
                unsafe_allow_html=True)
    st.caption("These are fixed averages from tracked pilot farms and do not change with inputs. Energy, revenue, and CO₂ figures above do update with your parameters.")
    l1, l2, l3 = st.columns(3)
    l1.metric("Land Equivalent Ratio (LER)", f"{avg_ler:.2f}",
              help="1 ha of agrivoltaic land produces the same as 1.32 ha of single-use land — you get 32% more combined output from the same space. Based on pilot farm averages.")
    l2.metric("Crop Yield Retention", f"{yield_retention*100:.0f}%",
              help="Crops under panels yield ~93% of what they would on open farmland with no solar. Slight reduction from partial shading.")
    l3.metric("Energy / ha / Year", f"{annual_kwh/area_ha:,.0f} kWh")

    # ── Projection charts ─────────────────────────────────────────────────────
    st.markdown('<div class="section-header">Projections Over Time</div>',
                unsafe_allow_html=True)

    years = list(range(1, loan_years + 1))
    cumulative_kwh = [annual_kwh * y for y in years]
    cumulative_co2 = [annual_co2_t * y for y in years]
    cumulative_rev = [annual_revenue * y for y in years]

    left, right = st.columns(2)

    with left:
        fig_p = go.Figure()
        fig_p.add_trace(go.Scatter(
            x=years, y=[kwh / 1_000_000 for kwh in cumulative_kwh],
            mode="lines", name="Cumulative Energy (GWh)",
            line=dict(color=COLORS["energy"], width=3),
            fill="tozeroy", fillcolor="rgba(245,158,11,0.12)",
        ))
        fig_p.update_layout(
            **{**PLOT_LAYOUT,
               "height": 320, "xaxis_title": "Year",
               "yaxis_title": "Cumulative Energy (GWh)",
               "showlegend": False,
               "xaxis": {**PLOT_LAYOUT["xaxis"], "range": [1, loan_years], "fixedrange": True},
               "yaxis": {**PLOT_LAYOUT["yaxis"], "rangemode": "tozero", "fixedrange": True},
            }
        )
        st.plotly_chart(fig_p, use_container_width=True, config=PLOTLY_CONFIG)

    with right:
        cost_m = total_cost / 1_000_000
        fig_r = go.Figure()
        # Cumulative revenue curve
        fig_r.add_trace(go.Scatter(
            x=years, y=[r / 1_000_000 for r in cumulative_rev],
            mode="lines", name="Cumulative Revenue",
            line=dict(color=COLORS["ler"], width=3),
            fill="tozeroy", fillcolor="rgba(129,140,248,0.12)",
        ))
        # Installation cost flat line
        fig_r.add_hline(
            y=cost_m, line_dash="dash", line_color="#f87171",
            annotation_text=f"Installation cost ¥{cost_m:.1f}M",
            annotation_font_color="#f87171",
        )
        # Payback marker
        if payback_yr and payback_yr <= loan_years:
            fig_r.add_vline(
                x=payback_yr, line_dash="dot", line_color="#22c55e",
                annotation_text=f"Payback yr {payback_yr}",
                annotation_font_color="#22c55e",
            )
        fig_r.update_layout(
            **{**PLOT_LAYOUT,
               "height": 320, "xaxis_title": "Year",
               "yaxis_title": "M¥",
               "showlegend": False,
               "xaxis": {**PLOT_LAYOUT["xaxis"], "range": [1, loan_years], "fixedrange": True},
               "yaxis": {**PLOT_LAYOUT["yaxis"], "rangemode": "tozero", "fixedrange": True},
            }
        )
        st.plotly_chart(fig_r, use_container_width=True, config=PLOTLY_CONFIG)

    st.markdown('<div class="section-header">Investment Summary</div>',
                unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Installation Cost", f"¥{total_cost/1_000_000:.1f}M")
    c2.metric("Payback Period",
              f"{payback_yr} years" if payback_yr else f">{loan_years} years",
              help="Years until cumulative revenue covers installation cost")
    c3.metric(f"CO₂ Avoided ({loan_years} yr)", f"{lifetime_co2_t:,.0f} t")
    c4.metric(f"Carbon Credit Value ({loan_years} yr)",
              f"¥{lifetime_co2_t * carbon_price / 1_000_000:.1f}M")

    st.info(
        "Projections are based on averaged results from 6 tracked pilot farms across "
        "Europe and Japan. Actual output varies by location, panel type, crop variety, "
        "and local weather. Consult an agrivoltaic engineer for site-specific estimates.",
        icon="ℹ️",
    )

    if st.button("⬇ Export Projection as PDF", key="export_proj"):
        with st.spinner("Generating PDF..."):
            pdf_bytes = build_projection_pdf({
                "area_ha": area_ha, "crop": crop, "country": country,
                "panel_density": panel_density, "total_kwp": total_kwp,
                "annual_kwh": annual_kwh, "annual_co2_t": annual_co2_t,
                "annual_revenue": annual_revenue, "total_cost": total_cost,
                "loan_years": loan_years, "payback_yr": payback_yr,
                "lifetime_co2_t": lifetime_co2_t, "carbon_price": carbon_price,
            })
        st.download_button("Download Projection Report", pdf_bytes,
                           file_name="earthsherpa_projection.pdf",
                           mime="application/pdf", key="dl_proj")

