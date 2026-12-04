import pandas as pd
import plotly.express as px
import streamlit as st

import shared  # noqa: F401  (adds the project root to the import path)
from shared import load_master

LOCKDOWN_START = "2020-03-25"
VARS = {
    "wind_speed_mean": "Wind speed (m/s)",
    "temp_mean": "Temperature (°C)",
    "rh_mean": "Relative humidity (%)",
    "pressure_mean": "Surface pressure (hPa)",
    "precip_sum": "Rainfall (mm/day)",
}
SEASONS = ["winter", "pre-monsoon", "monsoon", "post-monsoon"]
SECTORS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]

st.title("Weather and Pollution")
st.write("How does daily PM2.5 move with weather? Weather comes from Open-Meteo reanalysis "
         "at each city's centre point, not from a station.")

df = load_master()
cities = sorted(df["city"].unique())
city = st.sidebar.selectbox("City", cities, index=cities.index("Delhi"))
var = st.sidebar.selectbox("Weather variable", list(VARS), format_func=VARS.get)
season = st.sidebar.selectbox("Season", ["All seasons"] + SEASONS)
no_lockdown = st.sidebar.checkbox("Exclude COVID-19 lockdown (from 25 Mar 2020)", value=True)

g = df[df["city"] == city].dropna(subset=["pm25"])
if no_lockdown:
    g = g[g["date"] < LOCKDOWN_START]
if season != "All seasons":
    g = g[g["season"] == season]
if len(g) < 60:
    st.warning("Too few days with these filters. Try another city or season.")
    st.stop()

rho = g["pm25"].rank().corr(g[var].rank())
c1, c2 = st.columns(2)
c1.metric("Days used", f"{len(g):,}")
c2.metric(f"Spearman correlation · PM2.5 vs {VARS[var]}", f"{rho:+.2f}")
if season == "All seasons":
    st.caption("Across all seasons, correlations mostly reflect the seasonal cycle "
               "(cold, high-pressure months are the polluted ones). Pick one season to "
               "see the relationship within it.")

st.subheader(f"PM2.5 across {VARS[var].lower()} (deciles)")
if g[var].nunique() < 5:
    st.info(f"{VARS[var]} barely varies in this selection, so no decile chart is shown.")
else:
    d = g.copy()
    d["bin"] = pd.qcut(d[var], 10, duplicates="drop")
    binned = d.groupby("bin", observed=True).agg(
        x=(var, "median"),
        pm25_median=("pm25", "median"),
        q25=("pm25", lambda s: s.quantile(0.25)),
        q75=("pm25", lambda s: s.quantile(0.75)),
    ).reset_index(drop=True)
    fig = px.line(binned, x="x", y="pm25_median", markers=True,
                  labels={"x": VARS[var], "pm25_median": "Median PM2.5 (µg/m³)"})
    fig.add_scatter(x=binned["x"], y=binned["q75"], mode="lines", line=dict(width=0),
                    showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=binned["x"], y=binned["q25"], mode="lines", line=dict(width=0),
                    fill="tonexty", fillcolor="rgba(120,150,250,0.25)",
                    name="Middle 50% of days", hoverinfo="skip")
    st.plotly_chart(fig, width="stretch")

st.subheader("Calm vs windy days")
w = g.copy()
w["wind_band"] = pd.qcut(w["wind_speed_mean"], 3,
                         labels=["calmest third", "middle third", "windiest third"])
bars = w.groupby("wind_band", observed=True)["pm25"].median().reset_index()
fig2 = px.bar(bars, x="wind_band", y="pm25", text_auto=".0f",
              labels={"wind_band": "", "pm25": "Median PM2.5 (µg/m³)"})
st.plotly_chart(fig2, width="stretch")

st.subheader("Rain days vs dry days")
r = g.assign(day_type=g["rain_day"].astype(bool).map(
    {True: "Rain day (2.5 mm or more)", False: "Dry day"}))
r = r.groupby(["season", "day_type"])["pm25"].agg(pm25="median", days="size").reset_index()
r = r[r["days"] >= 10]
if r.empty:
    st.info("Not enough rain days and dry days in this selection to compare.")
else:
    fig3 = px.bar(r, x="season", y="pm25", color="day_type", barmode="group",
                  category_orders={"season": SEASONS}, hover_data=["days"],
                  labels={"season": "", "pm25": "Median PM2.5 (µg/m³)", "day_type": ""})
    st.plotly_chart(fig3, width="stretch")
    st.caption("Groups with fewer than 10 days are left out.")

st.subheader("Pollution rose: median PM2.5 by wind direction")
p = g.dropna(subset=["wind_dir_mean"]).copy()
idx = (((p["wind_dir_mean"] + 22.5) // 45) % 8).astype(int)
p["sector"] = idx.map(dict(enumerate(SECTORS)))
rose = (p.groupby("sector")["pm25"].agg(pm25="median", days="size")
         .reindex(SECTORS).rename_axis("sector").reset_index())
rose = rose[rose["days"] >= 10]
fig4 = px.bar_polar(rose, r="pm25", theta="sector", hover_data=["days"],
                    category_orders={"sector": SECTORS}, labels={"pm25": "Median PM2.5"})
fig4.update_layout(polar=dict(angularaxis=dict(direction="clockwise", rotation=90)))
st.plotly_chart(fig4, width="stretch")
st.caption("Direction is where the wind blows FROM. Sectors with fewer than 10 days are left out.")

st.info("**What the analysis found (8 cities, up to 24 March 2020):** within a season, wind "
        "speed is the most consistent weather correlate of PM2.5, with calm days dirtier in "
        "every city. Rain days are cleaner than dry days in every city-season group with enough "
        "days. Correlations with temperature, pressure and humidity are mostly the seasonal "
        "cycle. These are associations, not proof of cause.")