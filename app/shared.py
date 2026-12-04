"""Shared helpers for the dashboard pages."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))  # lets pages import the project's src package

import pandas as pd
import streamlit as st

CATEGORY_ORDER = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]
CATEGORY_COLORS = {
    "Good": "#00b050", "Satisfactory": "#92d050", "Moderate": "#ffd966",
    "Poor": "#ff9900", "Very Poor": "#ff0000", "Severe": "#a50021",
}
POLLUTANT_LABELS = {
    "aqi_cpcb": "AQI (CPCB method)", "pm25": "PM2.5 (µg/m³)", "pm10": "PM10 (µg/m³)",
    "no2": "NO2 (µg/m³)", "so2": "SO2 (µg/m³)",
    "o3": "O3, 8-h max (µg/m³)", "co": "CO, 8-h max (mg/m³)",
}


@st.cache_data
def load_master() -> pd.DataFrame:
    path = ROOT / "data" / "processed" / "daily_master.csv"
    return pd.read_csv(path, parse_dates=["date"])