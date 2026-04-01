"""
faostat_data.py
Pulls real data from the FAOSTAT public API.
Falls back to curated estimates if the API is unavailable.

FAOSTAT API docs: https://fenixservices.fao.org/faostat/api/v1/en/
"""

import requests
import pandas as pd
import streamlit as st

# ── Country/ISO mapping ───────────────────────────────────────────────────────
COUNTRIES = {
    # country name : (FAOSTAT area code, ISO-3 code, region)
    "Ethiopia":    ("238", "ETH", "Sub-Saharan Africa"),
    "Kenya":       ("114", "KEN", "Sub-Saharan Africa"),
    "Nigeria":     ("159", "NGA", "Sub-Saharan Africa"),
    "Ghana":       ("81",  "GHA", "Sub-Saharan Africa"),
    "Tanzania":    ("215", "TZA", "Sub-Saharan Africa"),
    "Uganda":      ("226", "UGA", "Sub-Saharan Africa"),
    "Mozambique":  ("144", "MOZ", "Sub-Saharan Africa"),
    "Malawi":      ("130", "MWI", "Sub-Saharan Africa"),
    "Zambia":      ("251", "ZMB", "Sub-Saharan Africa"),
    "Zimbabwe":    ("181", "ZWE", "Sub-Saharan Africa"),
    "India":       ("100", "IND", "South Asia"),
    "Bangladesh":  ("16",  "BGD", "South Asia"),
    "Pakistan":    ("165", "PAK", "South Asia"),
    "Nepal":       ("149", "NPL", "South Asia"),
    "Sri Lanka":   ("124", "LKA", "South Asia"),
    "Indonesia":   ("101", "IDN", "Southeast Asia"),
    "Philippines": ("171", "PHL", "Southeast Asia"),
    "Vietnam":     ("237", "VNM", "Southeast Asia"),
    "Myanmar":     ("147", "MMR", "Southeast Asia"),
    "Cambodia":    ("40",  "KHM", "Southeast Asia"),
    "Brazil":      ("21",  "BRA", "Latin America"),
    "Colombia":    ("44",  "COL", "Latin America"),
    "Peru":        ("170", "PER", "Latin America"),
    "Guatemala":   ("89",  "GTM", "Latin America"),
    "Haiti":       ("93",  "HTI", "Latin America"),
    "Bolivia":     ("19",  "BOL", "Latin America"),
    "Honduras":    ("95",  "HND", "Latin America"),
    "Nicaragua":   ("157", "NIC", "Latin America"),
    "Egypt":       ("59",  "EGY", "North Africa & ME"),
    "Yemen":       ("249", "YEM", "North Africa & ME"),
    "Syria":       ("212", "SYR", "North Africa & ME"),
    "Sudan":       ("206", "SDN", "North Africa & ME"),
    "Morocco":     ("143", "MAR", "North Africa & ME"),
    "China":       ("351", "CHN", "East Asia"),
    "Mongolia":    ("141", "MNG", "East Asia"),
}

BASE_URL = "https://fenixservices.fao.org/faostat/api/v1/en/data"

# ── Fallback data (FAO/World Bank 2022-2024 published estimates) ──────────────
FALLBACK = {
    "Ethiopia":    {"un_pct": 19.8, "yield_kg": 2310, "price_vol": 74},
    "Kenya":       {"un_pct": 21.2, "yield_kg": 1850, "price_vol": 61},
    "Nigeria":     {"un_pct":  9.3, "yield_kg": 1620, "price_vol": 78},
    "Ghana":       {"un_pct":  5.5, "yield_kg": 2100, "price_vol": 55},
    "Tanzania":    {"un_pct": 26.0, "yield_kg": 1430, "price_vol": 63},
    "Uganda":      {"un_pct": 28.5, "yield_kg": 1580, "price_vol": 67},
    "Mozambique":  {"un_pct": 27.9, "yield_kg": 1120, "price_vol": 72},
    "Malawi":      {"un_pct": 17.8, "yield_kg": 1890, "price_vol": 69},
    "Zambia":      {"un_pct": 37.7, "yield_kg": 2450, "price_vol": 58},
    "Zimbabwe":    {"un_pct": 46.3, "yield_kg": 1050, "price_vol": 82},
    "India":       {"un_pct": 16.6, "yield_kg": 3190, "price_vol": 42},
    "Bangladesh":  {"un_pct": 11.9, "yield_kg": 4820, "price_vol": 48},
    "Pakistan":    {"un_pct": 19.5, "yield_kg": 2940, "price_vol": 66},
    "Nepal":       {"un_pct":  5.9, "yield_kg": 2780, "price_vol": 44},
    "Sri Lanka":   {"un_pct":  5.2, "yield_kg": 3850, "price_vol": 51},
    "Indonesia":   {"un_pct":  7.9, "yield_kg": 5120, "price_vol": 38},
    "Philippines": {"un_pct": 12.5, "yield_kg": 3960, "price_vol": 45},
    "Vietnam":     {"un_pct":  6.5, "yield_kg": 5610, "price_vol": 33},
    "Myanmar":     {"un_pct":  9.8, "yield_kg": 3740, "price_vol": 59},
    "Cambodia":    {"un_pct": 13.7, "yield_kg": 3210, "price_vol": 52},
    "Brazil":      {"un_pct":  4.9, "yield_kg": 5890, "price_vol": 41},
    "Colombia":    {"un_pct": 15.4, "yield_kg": 4120, "price_vol": 47},
    "Peru":        {"un_pct":  8.3, "yield_kg": 3670, "price_vol": 43},
    "Guatemala":   {"un_pct": 16.2, "yield_kg": 2560, "price_vol": 57},
    "Haiti":       {"un_pct": 46.8, "yield_kg":  980, "price_vol": 91},
    "Bolivia":     {"un_pct": 19.1, "yield_kg": 2230, "price_vol": 54},
    "Honduras":    {"un_pct": 17.6, "yield_kg": 2890, "price_vol": 62},
    "Nicaragua":   {"un_pct": 16.8, "yield_kg": 2710, "price_vol": 60},
    "Egypt":       {"un_pct":  4.0, "yield_kg": 7640, "price_vol": 49},
    "Yemen":       {"un_pct": 45.1, "yield_kg": 1050, "price_vol": 94},
    "Syria":       {"un_pct": 33.6, "yield_kg": 1320, "price_vol": 87},
    "Sudan":       {"un_pct": 31.7, "yield_kg": 1180, "price_vol": 85},
    "Morocco":     {"un_pct":  4.3, "yield_kg": 1890, "price_vol": 38},
    "China":       {"un_pct":  2.5, "yield_kg": 6320, "price_vol": 28},
    "Mongolia":    {"un_pct": 10.4, "yield_kg": 1640, "price_vol": 46},
}


def _fetch_faostat(domain, area_codes, element_code, year="2022"):
    """Generic FAOSTAT API fetch. Returns dict {area_code: value}."""
    areas = "|".join(area_codes)
    url = (
        f"{BASE_URL}/{domain}?"
        f"area={areas}&element={element_code}&year={year}"
        f"&output_type=json"
    )
    try:
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        data = r.json().get("data", [])
        return {str(row["Area Code"]): float(row["Value"]) for row in data if row.get("Value")}
    except Exception:
        return {}


@st.cache_data(ttl=3600, show_spinner=False)
def load_data():
    """
    Attempts to load real FAOSTAT data.
    Falls back to curated estimates if the API is unreachable.
    Returns: (DataFrame, data_source_label)
    """
    area_codes = [v[0] for v in COUNTRIES.values()]

    # 1. Undernourishment % — FAOSTAT domain: FS, element: 21010
    un_data = _fetch_faostat("FS", area_codes, "21010", "2022")

    # 2. Cereal yield kg/ha — FAOSTAT domain: QCL, element: 5419
    yield_data = _fetch_faostat("QCL", area_codes, "5419", "2022")

    api_ok = bool(un_data or yield_data)
    source_label = "FAOSTAT API (2022)" if api_ok else "FAO/World Bank estimates (2022–2024)"

    rows = []
    for country, (area_code, iso, region) in COUNTRIES.items():
        fb = FALLBACK.get(country, {})

        un_pct   = un_data.get(area_code,    fb.get("un_pct", 15.0))
        yield_kg = yield_data.get(area_code, fb.get("yield_kg", 2500))
        price_vol = fb.get("price_vol", 50)   # no live API for this — kept as estimate

        score = round(
            100 - (un_pct * 1.2) - (price_vol * 0.3) + (yield_kg / 200), 1
        )

        rows.append({
            "Country":               country,
            "Region":                region,
            "ISO":                   iso,
            "Undernourishment (%)":  round(un_pct, 1),
            "Cereal Yield (kg/ha)":  round(yield_kg, 0),
            "Food Price Volatility": price_vol,
            "Food Security Score":   score,
        })

    return pd.DataFrame(rows), source_label
