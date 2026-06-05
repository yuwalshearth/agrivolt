# agrivolt

Agrivoltaics data dashboard and pilot report generator for [Earth Sherpa](https://earthsherpa.org).

Tracks real-world agrivoltaic pilot farms — solar panels co-located with active cropland — and lets you model investment projections for new installations. Every view exports as a PDF report.

---

## What it does

**Overview** — portfolio-level summary across all tracked farms: total energy generated, CO₂ avoided, average Land Equivalent Ratio (LER) per farm, and annual energy output by year. LER > 1.0 means the combined agrivoltaic setup produces more per hectare than either solar or farming alone.

**Farm Detail** — drill into any single farm:
- Satellite map of the installation (Esri World Imagery)
- Climate & energy impact (total kWh, CO₂ avoided, per-hectare figures)
- Crop yield comparison — agrivoltaic vs. conventional side-by-side
- Monthly energy output and LER over time
- Live solar irradiance from the NASA POWER API (falls back to a latitude-based model if the API is unavailable)

**Projections** — investment calculator for a hypothetical new installation. Input farm area, crop type, country/grid, panel density, energy price, and loan horizon. Outputs annual energy revenue, carbon credit revenue (J-Credit scheme), payback period, and cumulative charts over time.

---

## Pilot farms tracked

| Farm | Country | Crop | Capacity | Status |
|---|---|---|---|---|
| Obstberg | Switzerland | Apples | 140 kWp | Active |
| Heggelbach | Germany | Clover / Potatoes | 194 kWp | Research concluded 2019 |
| Okayama Pilot | Japan | Tomatoes | 50 kWp | Active |
| Chiba Solar Sharing | Japan | Rice | 32 kWp | Active |
| Ibaraki Solar Sharing | Japan | Strawberries | 48 kWp | Active |
| Montpellier | France | Cabernet Sauvignon | 54 kWp | Active |

---

## Tech stack

| Tool | Purpose |
|---|---|
| Streamlit | App framework |
| Plotly | Interactive charts |
| Pandas | Data processing |
| Folium + streamlit-folium | Satellite farm maps |
| NASA POWER API | Live solar irradiance data |
| ReportLab | PDF export |

---

## Setup

```bash
pip install -r requirements.txt
streamlit run app.py
```

No API keys required — NASA POWER is a free public API. If it's unreachable, the app falls back to a synthetic irradiance estimate based on latitude.

---

## PDF export

Each page has an export button:

- **Overview report** — portfolio summary with all farm cards and impact numbers
- **Farm report** — per-farm detail with yield, energy, and LER charts
- **Projection report** — investment summary with your custom parameters and payback analysis
