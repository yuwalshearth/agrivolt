"""
PDF report generator for agrivoltaics dashboard.
Produces a clean investor-ready PDF with key metrics and charts.
"""

import io
import plotly.graph_objects as go
import plotly.io as pio
from fpdf import FPDF
from data import FARMS, get_farm_df, get_impact

DARK_BG  = (15, 23, 42)
GREEN    = (34, 197, 94)
SLATE    = (148, 163, 184)
WHITE    = (241, 245, 249)
AMBER    = (245, 158, 11)
INDIGO   = (129, 140, 248)


def _fig_to_bytes(fig: go.Figure, width=700, height=280) -> bytes:
    fig.update_layout(
        paper_bgcolor="white",
        plot_bgcolor="#f8fafc",
        font=dict(color="#1e293b", size=11),
        margin=dict(t=30, b=30, l=40, r=40),
    )
    return pio.to_image(fig, format="png", width=width, height=height, scale=2)


class AgrivoltPDF(FPDF):
    def header(self):
        self.set_fill_color(*DARK_BG)
        self.rect(0, 0, 210, 18, "F")
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*GREEN)
        self.set_xy(10, 5)
        self.cell(60, 8, "EARTH SHERPA", ln=0)
        self.set_text_color(*SLATE)
        self.set_font("Helvetica", "", 8)
        self.cell(0, 8, "Agrivoltaics Analysis — Confidential", ln=1, align="R")
        self.ln(4)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "", 7)
        self.set_text_color(*SLATE)
        self.cell(0, 8, f"Page {self.page_no()} — Data based on published pilot results. Not financial advice.", align="C")

    def section_title(self, text: str):
        self.set_font("Helvetica", "B", 8)
        self.set_text_color(*SLATE)
        self.set_fill_color(241, 245, 249)
        self.cell(0, 7, text.upper(), ln=1, fill=True)
        self.ln(1)

    def metric_row(self, items: list[tuple[str, str]]):
        col_w = 190 / len(items)
        for label, value in items:
            x = self.get_x()
            y = self.get_y()
            self.set_font("Helvetica", "", 7)
            self.set_text_color(*SLATE)
            self.cell(col_w, 5, label, ln=0)
            self.set_xy(x, y + 5)
            self.set_font("Helvetica", "B", 13)
            self.set_text_color(*DARK_BG)
            self.cell(col_w, 8, value, ln=0)
            self.set_xy(x + col_w, y)
        self.ln(16)


def build_overview_pdf() -> bytes:
    pdf = AgrivoltPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    # Title
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(*DARK_BG)
    pdf.cell(0, 10, "Agrivoltaics Pilot Overview", ln=1)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*SLATE)
    pdf.multi_cell(0, 5,
        "Combining solar panels with active cropland consistently achieves a Land "
        "Equivalent Ratio above 1.0, meaning more combined output per hectare than "
        "either use alone.")
    pdf.ln(4)

    # Portfolio totals
    all_impacts = [get_impact(n) for n in FARMS]
    total_kwh = sum(i["total_kwh"] for i in all_impacts)
    total_co2 = sum(i["co2_tonnes"] for i in all_impacts)

    pdf.section_title("Portfolio Impact")
    pdf.metric_row([
        ("FARMS TRACKED", str(len(FARMS))),
        ("TOTAL ENERGY GENERATED", f"{total_kwh/1_000_000:.2f} GWh"),
        ("CO₂ AVOIDED", f"{total_co2:,.0f} t"),
    ])

    # LER bar chart
    pdf.section_title("Average Land Equivalent Ratio by Farm")
    farm_names, ler_vals, colors_bar = [], [], []
    for name in FARMS:
        df = get_farm_df(name).dropna(subset=["ler"])
        avg = df["ler"].mean()
        farm_names.append(name.split(",")[0])
        ler_vals.append(round(avg, 3))
        colors_bar.append("#22c55e" if avg >= 1.25 else "#f59e0b")

    fig_ler = go.Figure(go.Bar(
        x=ler_vals, y=farm_names, orientation="h",
        marker_color=colors_bar,
        text=[f"{v:.2f}" for v in ler_vals], textposition="outside",
    ))
    fig_ler.add_vline(x=1.0, line_dash="dash", line_color="#94a3b8",
                      annotation_text="Break-even")
    fig_ler.update_layout(xaxis=dict(range=[0.9, 1.55]), showlegend=False)

    img_bytes = _fig_to_bytes(fig_ler)
    pdf.image(io.BytesIO(img_bytes), x=10, w=190)
    pdf.ln(3)

    # Per-farm table
    pdf.section_title("Farm Summary")
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(*DARK_BG)
    headers = ["Farm", "Country", "Crop", "Area (ha)", "Avg LER", "Total kWh", "CO₂ (t)"]
    col_ws = [38, 24, 32, 18, 18, 28, 22]
    for h, w in zip(headers, col_ws):
        pdf.cell(w, 6, h, border="B")
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)
    for name, info in FARMS.items():
        impact = get_impact(name)
        df = get_farm_df(name)
        avg_ler = df["ler"].dropna().mean()
        row = [
            name.split(",")[0],
            info["country"],
            info["crop"][:18],
            str(info["area_ha"]),
            f"{avg_ler:.2f}",
            f"{impact['total_kwh']:,.0f}",
            f"{impact['co2_tonnes']:.1f}",
        ]
        pdf.set_text_color(*SLATE if info["status"] != "active" else DARK_BG)
        for val, w in zip(row, col_ws):
            pdf.cell(w, 6, val)
        pdf.ln()

    return bytes(pdf.output())


def build_farm_pdf(farm_name: str) -> bytes:
    info = FARMS[farm_name]
    df = get_farm_df(farm_name)
    impact = get_impact(farm_name)
    avg_ler = df["ler"].dropna().mean()
    avg_yield_delta = df["yield_delta_pct"].dropna().mean()

    pdf = AgrivoltPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(*DARK_BG)
    pdf.cell(0, 10, farm_name.split(",")[0], ln=1)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*SLATE)
    pdf.cell(0, 5,
        f"{info['country']} · {info['crop']} · {info['area_ha']} ha · "
        f"{info['panel_kwp']} kWp · Status: {info['status']}", ln=1)
    pdf.ln(4)

    pdf.section_title("Key Metrics")
    pdf.metric_row([
        ("AVG LER", f"{avg_ler:.2f}"),
        ("TOTAL ENERGY", f"{impact['total_kwh']:,.0f} kWh"),
        ("CO₂ AVOIDED", f"{impact['co2_tonnes']:.1f} t"),
        ("YIELD VS CONV.", f"{avg_yield_delta:+.1f}%"),
    ])

    # Yield chart
    pdf.section_title("Crop Yield — Agrivoltaic vs Conventional")
    df_y = df.dropna(subset=["agri_yield_t_ha", "conv_yield_t_ha"])
    fig_y = go.Figure()
    fig_y.add_trace(go.Scatter(x=df_y["month"], y=df_y["agri_yield_t_ha"],
                               mode="lines", name="Agrivoltaic",
                               line=dict(color="#22c55e", width=2)))
    fig_y.add_trace(go.Scatter(x=df_y["month"], y=df_y["conv_yield_t_ha"],
                               mode="lines", name="Conventional",
                               line=dict(color="#94a3b8", width=2, dash="dot")))
    pdf.image(io.BytesIO(_fig_to_bytes(fig_y)), x=10, w=190)
    pdf.ln(3)

    # LER chart
    pdf.section_title("Land Equivalent Ratio Over Time")
    df_l = df.dropna(subset=["ler"])
    fig_l = go.Figure()
    fig_l.add_trace(go.Scatter(x=df_l["month"], y=df_l["ler"],
                               mode="lines", name="LER",
                               line=dict(color="#818cf8", width=2),
                               fill="tozeroy", fillcolor="rgba(129,140,248,0.1)"))
    fig_l.add_hline(y=1.0, line_dash="dash", line_color="#94a3b8",
                    annotation_text="Break-even")
    pdf.image(io.BytesIO(_fig_to_bytes(fig_l)), x=10, w=190)

    return bytes(pdf.output())


def build_projection_pdf(params: dict) -> bytes:
    pdf = AgrivoltPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(*DARK_BG)
    pdf.cell(0, 10, "Investment Projection Report", ln=1)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*SLATE)
    pdf.cell(0, 5,
        f"{params['area_ha']} ha · {params['crop']} · {params['country']} · "
        f"{params['panel_density']} kWp/ha", ln=1)
    pdf.ln(4)

    pdf.section_title("Annual Output")
    pdf.metric_row([
        ("PANEL CAPACITY", f"{params['total_kwp']:,.0f} kWp"),
        ("ENERGY / YEAR", f"{params['annual_kwh']:,.0f} kWh"),
        ("CO₂ / YEAR", f"{params['annual_co2_t']:.1f} t"),
        ("TOTAL REVENUE / YEAR", f"¥{params['annual_revenue']:,.0f}"),
    ])

    pdf.section_title("Investment Summary")
    pdf.metric_row([
        ("INSTALLATION COST", f"¥{params['total_cost']/1e6:.1f}M"),
        ("PAYBACK PERIOD",
         f"{params['payback_yr']} years" if params['payback_yr'] else f">{params['loan_years']} yr"),
        (f"CO₂ AVOIDED ({params['loan_years']} YR)", f"{params['lifetime_co2_t']:,.0f} t"),
        (f"CARBON CREDITS ({params['loan_years']} YR)",
         f"¥{params['lifetime_co2_t']*params['carbon_price']/1e6:.1f}M"),
    ])

    # Revenue chart
    pdf.section_title("Cumulative Revenue vs Installation Cost")
    years = list(range(1, params["loan_years"] + 1))
    cumrev = [params["annual_revenue"] * y / 1e6 for y in years]
    cost_m = params["total_cost"] / 1e6

    fig_r = go.Figure()
    fig_r.add_trace(go.Scatter(x=years, y=cumrev, mode="lines",
                               name="Cumulative Revenue (M¥)",
                               line=dict(color="#818cf8", width=2.5),
                               fill="tozeroy", fillcolor="rgba(129,140,248,0.1)"))
    fig_r.add_hline(y=cost_m, line_dash="dash", line_color="#f87171",
                    annotation_text=f"Installation cost ¥{cost_m:.1f}M")
    if params["payback_yr"] and params["payback_yr"] <= params["loan_years"]:
        fig_r.add_vline(x=params["payback_yr"], line_dash="dot", line_color="#22c55e",
                        annotation_text=f"Payback yr {params['payback_yr']}")
    fig_r.update_layout(yaxis_title="M¥", xaxis_title="Year")
    pdf.image(io.BytesIO(_fig_to_bytes(fig_r, height=300)), x=10, w=190)

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 7)
    pdf.set_text_color(*SLATE)
    pdf.multi_cell(0, 4,
        "Projections based on averaged results from 6 tracked pilot farms across Europe and Japan. "
        "Actual output varies by location, panel type, crop variety, and local weather. "
        "Not financial advice.")

    return bytes(pdf.output())
