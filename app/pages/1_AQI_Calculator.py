import pandas as pd
import plotly.express as px
import streamlit as st

import shared  # noqa: F401  (adds the project root to the import path)
from shared import CATEGORY_COLORS
from src.aqi.calculator import category, compute_aqi, sub_index

st.title("AQI Calculator")
st.write("CPCB method: each pollutant gets a sub-index and the overall AQI is the highest one. "
         "Enter 24-hour averages (8-hour averages for CO and O3). At least 3 pollutants are "
         "needed, and one must be PM2.5 or PM10.")

DEFAULTS = {"PM2.5": 60.0, "PM10": 110.0, "NO2": 30.0, "SO2": 10.0,
            "CO": 1.0, "O3": 40.0, "NH3": 20.0}

measured = st.multiselect("Pollutants available", list(DEFAULTS), default=list(DEFAULTS))
conc = {}
cols = st.columns(4)
for i, name in enumerate(measured):
    unit = "mg/m³" if name == "CO" else "µg/m³"
    conc[name] = cols[i % 4].number_input(
        f"{name} ({unit})", min_value=0.0, value=DEFAULTS[name],
        step=0.1 if name == "CO" else 1.0, key=f"in_{name}")

aqi, dominant = compute_aqi(conc)
if aqi is None:
    st.warning("Not enough data: CPCB needs at least 3 pollutants, including PM2.5 or PM10.")
else:
    cat = category(aqi)
    text = "#ffffff" if cat in ("Very Poor", "Severe") else "#000000"
    st.markdown(
        f"<div style='background:{CATEGORY_COLORS[cat]};color:{text};padding:16px;"
        f"border-radius:8px;font-size:1.4rem'><b>AQI {aqi}</b> · {cat} · "
        f"driven by {dominant}</div>", unsafe_allow_html=True)

    subs = pd.DataFrame({"pollutant": list(conc),
                         "sub_index": [sub_index(p, v) for p, v in conc.items()]}).dropna()
    subs["role"] = (subs["pollutant"] == dominant).map({True: "driver", False: "other"})
    fig = px.bar(subs, x="pollutant", y="sub_index", color="role",
                 color_discrete_map={"driver": "#d62728", "other": "#9aa5b1"},
                 category_orders={"pollutant": list(conc)},
                 labels={"sub_index": "Sub-index", "pollutant": ""})
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, width="stretch")

st.caption("Breakpoints are implemented in src/aqi/calculator.py. The top band of each "
           "pollutant is capped where the index reaches 500 (an assumption).")