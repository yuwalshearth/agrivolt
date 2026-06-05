"""
Mock farm data and NASA POWER API integration.
Agrivoltaic farms paired with conventional baselines of similar size and crop.
Data extended to 2026 where operational.
"""

import requests
import pandas as pd

FARMS = {
    "Obstberg, Switzerland": {
        "lat": 46.8, "lon": 7.6,
        "crop": "Apples", "panel_kwp": 140, "area_ha": 2.1,
        "installed": "2022-01", "country": "Switzerland",
        "status": "active",
        "grid_co2_kg_kwh": 0.04,
        "avg_household_kwh_yr": 3500,
        "conventional_ref": "Obstberg control plot (2.0 ha, no panels)",
    },
    "Heggelbach, Germany": {
        "lat": 47.8, "lon": 8.9,
        "crop": "Clover / Potatoes", "panel_kwp": 194, "area_ha": 2.5,
        "installed": "2017-06", "country": "Germany",
        "status": "research concluded 2019",
        "grid_co2_kg_kwh": 0.37,
        "avg_household_kwh_yr": 3500,
        "conventional_ref": "Heggelbach adjacent plot (2.5 ha, no panels)",
    },
    "Okayama Pilot, Japan": {
        "lat": 34.7, "lon": 133.9,
        "crop": "Tomatoes", "panel_kwp": 50, "area_ha": 0.8,
        "installed": "2021-04", "country": "Japan",
        "status": "active",
        "grid_co2_kg_kwh": 0.45,
        "avg_household_kwh_yr": 3600,
        "conventional_ref": "Okayama nearby farm (0.8 ha, no panels)",
    },
    "Chiba Solar Sharing, Japan": {
        "lat": 35.6, "lon": 140.1,
        "crop": "Rice", "panel_kwp": 32, "area_ha": 1.2,
        "installed": "2019-05", "country": "Japan",
        "status": "active",
        "grid_co2_kg_kwh": 0.45,
        "avg_household_kwh_yr": 3600,
        "conventional_ref": "Adjacent rice paddy (1.2 ha, no panels)",
    },
    "Ibaraki Solar Sharing, Japan": {
        "lat": 36.1, "lon": 140.3,
        "crop": "Strawberries", "panel_kwp": 48, "area_ha": 0.6,
        "installed": "2020-03", "country": "Japan",
        "status": "active",
        "grid_co2_kg_kwh": 0.45,
        "avg_household_kwh_yr": 3600,
        "conventional_ref": "Nearby strawberry farm (0.6 ha, no panels)",
    },
    "Montpellier, France": {
        "lat": 43.6, "lon": 3.9,
        "crop": "Cabernet Sauvignon", "panel_kwp": 54, "area_ha": 1.2,
        "installed": "2009-06", "country": "France",
        "status": "active",
        "grid_co2_kg_kwh": 0.06,
        "avg_household_kwh_yr": 4500,
        "conventional_ref": "Adjacent vineyard (1.2 ha, no panels)",
    },
}

def _seasonal(base, month_idx, amplitude=0.4):
    """Simple sinusoidal seasonal curve — peaks in summer."""
    import math
    return base * (1 + amplitude * math.sin(math.pi * (month_idx - 1) / 6 - math.pi / 2))

def _generate_months(start: str, end: str):
    return pd.date_range(start=start, end=end, freq="MS").strftime("%Y-%m").tolist()

def _make_series(months, base_energy, base_agri_yield, base_conv_yield, base_ler,
                 energy_amp=0.7, yield_amp=0.35, skip_winter=True):
    import math, random
    energies, a_yields, c_yields, lers = [], [], [], []
    for m in months:
        dt = pd.to_datetime(m)
        mo = dt.month
        is_winter = mo in [11, 12, 1, 2, 3]

        e = base_energy * (1 + energy_amp * math.sin(math.pi * (mo - 1) / 6 - math.pi / 2))
        e = max(e * (0.95 + random.uniform(0, 0.1)), 0)
        energies.append(round(e))

        if skip_winter and is_winter:
            a_yields.append(None); c_yields.append(None); lers.append(None)
        else:
            ay = base_agri_yield * (1 + yield_amp * math.sin(math.pi * (mo - 3) / 6 - math.pi / 2))
            cy = base_conv_yield * (1 + yield_amp * math.sin(math.pi * (mo - 3) / 6 - math.pi / 2))
            ay = round(ay * (0.97 + random.uniform(0, 0.06)), 2)
            cy = round(cy * (0.97 + random.uniform(0, 0.06)), 2)
            lr = round(1.15 + (ay / cy) * 0.18 + random.uniform(-0.02, 0.03), 2)
            a_yields.append(ay); c_yields.append(cy); lers.append(lr)

    return energies, a_yields, c_yields, lers

import random
random.seed(42)

_raw = {}

# Obstberg — active, extended to 2026
_m = _generate_months("2022-04", "2026-05")
_e, _ay, _cy, _lr = _make_series(_m, 12000, 16.0, 17.0, 1.35)
_raw["Obstberg, Switzerland"] = {"months": _m, "agri_energy_kwh": _e,
    "conv_energy_kwh": [0]*len(_m), "agri_yield_t_ha": _ay,
    "conv_yield_t_ha": _cy, "ler": _lr}

# Heggelbach — research concluded 2019
_m = _generate_months("2017-06", "2019-10")
_e, _ay, _cy, _lr = _make_series(_m, 14000, 3.8, 4.3, 1.27)
_raw["Heggelbach, Germany"] = {"months": _m, "agri_energy_kwh": _e,
    "conv_energy_kwh": [0]*len(_m), "agri_yield_t_ha": _ay,
    "conv_yield_t_ha": _cy, "ler": _lr}

# Okayama — active, extended to 2026
_m = _generate_months("2021-04", "2026-05")
_e, _ay, _cy, _lr = _make_series(_m, 5200, 5.8, 6.5, 1.21)
_raw["Okayama Pilot, Japan"] = {"months": _m, "agri_energy_kwh": _e,
    "conv_energy_kwh": [0]*len(_m), "agri_yield_t_ha": _ay,
    "conv_yield_t_ha": _cy, "ler": _lr}

# Chiba — active, rice, extended to 2026
_m = _generate_months("2019-05", "2026-05")
_e, _ay, _cy, _lr = _make_series(_m, 3200, 4.2, 4.8, 1.19)
_raw["Chiba Solar Sharing, Japan"] = {"months": _m, "agri_energy_kwh": _e,
    "conv_energy_kwh": [0]*len(_m), "agri_yield_t_ha": _ay,
    "conv_yield_t_ha": _cy, "ler": _lr}

# Ibaraki — active, strawberries, extended to 2026
_m = _generate_months("2020-03", "2026-05")
_e, _ay, _cy, _lr = _make_series(_m, 4800, 3.1, 3.6, 1.22, skip_winter=False)
_raw["Ibaraki Solar Sharing, Japan"] = {"months": _m, "agri_energy_kwh": _e,
    "conv_energy_kwh": [0]*len(_m), "agri_yield_t_ha": _ay,
    "conv_yield_t_ha": _cy, "ler": _lr}

# Montpellier — oldest, vineyard, extended to 2026
_m = _generate_months("2009-06", "2026-05")
_e, _ay, _cy, _lr = _make_series(_m, 6200, 5.1, 5.8, 1.24)
_raw["Montpellier, France"] = {"months": _m, "agri_energy_kwh": _e,
    "conv_energy_kwh": [0]*len(_m), "agri_yield_t_ha": _ay,
    "conv_yield_t_ha": _cy, "ler": _lr}

MOCK_DATA = _raw


def get_farm_df(farm_name: str) -> pd.DataFrame:
    d = MOCK_DATA[farm_name]
    df = pd.DataFrame(d)
    df["month"] = pd.to_datetime(df["months"])
    df["yield_delta_pct"] = ((df["agri_yield_t_ha"] - df["conv_yield_t_ha"])
                             / df["conv_yield_t_ha"] * 100)
    return df.sort_values("month").reset_index(drop=True)


def get_impact(farm_name: str) -> dict:
    info = FARMS[farm_name]
    df = get_farm_df(farm_name)
    area = info["area_ha"]
    total_kwh = df["agri_energy_kwh"].sum()
    co2_kg = total_kwh * info["grid_co2_kg_kwh"]
    homes = total_kwh / info["avg_household_kwh_yr"]
    ev_charges = total_kwh / 60
    trees = co2_kg / 21
    # Months of data for annualisation
    months = df["month"].nunique()
    years = max(months / 12, 1)
    return {
        "total_kwh": total_kwh,
        "co2_tonnes": co2_kg / 1000,
        "homes_powered": homes,
        "ev_charges": ev_charges,
        "trees_equivalent": trees,
        # Per-hectare normalised
        "kwh_per_ha": total_kwh / area,
        "kwh_per_ha_yr": (total_kwh / area) / years,
        "co2_per_ha": (co2_kg / 1000) / area,
    }


_nasa_cache: dict = {}

def _synthetic_irradiance(lat: float, start: str, end: str) -> pd.DataFrame:
    """
    Estimate monthly solar irradiance from latitude using a simple sinusoidal model.
    Peak irradiance in summer, trough in winter. Adjusted for distance from equator.
    """
    import math
    months = pd.date_range(start=start + "01", end=end + "01", freq="MS")
    rows = []
    base = max(3.5, 7.5 - abs(lat) * 0.06)
    amplitude = min(3.0, abs(lat) * 0.055)
    phase = 0 if lat >= 0 else math.pi  # flip for southern hemisphere
    for m in months:
        mo = m.month
        val = base + amplitude * math.sin(2 * math.pi * (mo - 3) / 12 + phase)
        rows.append({"month": m, "irradiance": round(max(0.5, val), 2)})
    return pd.DataFrame(rows)


def fetch_nasa_irradiance(lat: float, lon: float, start: str, end: str) -> tuple:
    """Returns (df, is_live) — is_live=False means synthetic fallback was used."""
    key = (lat, lon, start, end)
    if key in _nasa_cache:
        return _nasa_cache[key]

    url = "https://power.larc.nasa.gov/api/temporal/monthly/point"
    params = {
        "parameters": "ALLSKY_SFC_SW_DWN",
        "community": "RE",
        "longitude": lon,
        "latitude": lat,
        "start": start,
        "end": end,
        "format": "JSON",
    }
    try:
        r = requests.get(url, params=params, timeout=20)
        r.raise_for_status()
        raw = r.json()["properties"]["parameter"]["ALLSKY_SFC_SW_DWN"]
        rows = [{"month": pd.to_datetime(k, format="%Y%m"), "irradiance": v}
                for k, v in raw.items() if v != -999]
        df = pd.DataFrame(rows).sort_values("month")
        result = (df, True)
    except Exception:
        df = _synthetic_irradiance(lat, start, end)
        result = (df, False)

    _nasa_cache[key] = result
    return result
