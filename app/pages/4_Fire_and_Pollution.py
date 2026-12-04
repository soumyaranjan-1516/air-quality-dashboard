import pandas as pd
import plotly.express as px
import streamlit as st
from plotly.subplots import make_subplots

import shared  # noqa: F401  (adds the project root to the import path)
from shared import ROOT, load_master
from src.analysis import fire_effects as fe

st.title("Fire and Pollution")
st.write("NASA FIRMS (VIIRS, 375 m) satellite fire detections over a box covering Punjab, "
         "Haryana and neighbouring areas (it includes part of Pakistan), 16 September to "
         "15 December, 2015 to 2019. Fire counts are a proxy for burning activity, not a "
         "measure of smoke.")


@st.cache_data
def load_fire() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / "processed" / "fire_daily.csv", parse_dates=["date"])


@st.cache_data
def adjusted_lags() -> pd.DataFrame:
    data = fe.load()
    return fe.lag_table(data[~data["diwali_window"]], adjusted=True)


@st.cache_data
def season_table(city: str, lag: int) -> pd.DataFrame:
    return fe.per_year(fe.load(), city=city, lag=lag)


master = load_master()
fire = load_fire()
cities = sorted(master["city"].unique())
years = [int(y) for y in sorted(fire["date"].dt.year.unique())]

city = st.sidebar.selectbox("City", cities, index=cities.index("Delhi"))
season = st.sidebar.selectbox("Burning season (timeline)", years, index=years.index(2016))
lag = st.sidebar.slider("Fire lag for the per-season table (days)", 0, 5, 1)

d = fire.merge(master.loc[master["city"] == city, ["date", "pm25"]], on="date", how="left")
d = d[d["date"].dt.year == season]
if d["pm25"].notna().sum() == 0:
    st.warning(f"No PM2.5 data for {city} in {season}. Try another city or season.")

st.subheader(f"{city}: PM2.5 and fire detections, {season}")
fig = make_subplots(specs=[[{"secondary_y": True}]])
fig.add_bar(x=d["date"], y=d["fire_count"], name="Fire detections per day (region)",
            opacity=0.45, secondary_y=False)
fig.add_scatter(x=d["date"], y=d["pm25"], name=f"PM2.5 in {city}", mode="lines",
                secondary_y=True)
fig.update_yaxes(title_text="Fire detections per day", secondary_y=False)
fig.update_yaxes(title_text="PM2.5 (µg/m³)", secondary_y=True)
for dstr in fe.DIWALI:
    if pd.Timestamp(dstr).year == season:
        fig.add_shape(type="line", x0=dstr, x1=dstr, y0=0, y1=1, yref="paper",
                      line=dict(dash="dot", width=1.5))
        fig.add_annotation(x=dstr, y=1.04, yref="paper", text="Diwali", showarrow=False)
st.plotly_chart(fig, width="stretch")

st.subheader("Does PM2.5 follow fires? Correlation by city and lag")
tbl = adjusted_lags().drop(index="Mumbai", errors="ignore")
tbl.columns = [c.replace("lag", "") for c in tbl.columns]
fig2 = px.imshow(tbl, text_auto=True, aspect="auto", color_continuous_scale="RdBu_r",
                 zmin=-0.4, zmax=0.4,
                 labels=dict(x="Fire lag (days)", y="", color="Adjusted correlation"))
st.plotly_chart(fig2, width="stretch")
st.caption("Correlation of log PM2.5 with the log fire count k days earlier, after removing "
           "temperature, humidity, wind, rain, season shape and year, with the Diwali window "
           "excluded. Bengaluru, Chennai and Hyderabad, far from the burning region, act as "
           "controls. Mumbai is omitted (one season of data).")

st.subheader(f"{city}: the same correlation, season by season (lag {lag} days)")
try:
    st.dataframe(season_table(city, lag), width="stretch")
except Exception:
    st.info("Not enough burning-season days for this city.")

st.info("**What the analysis found:** after adjustment, northern cities show weak-to-moderate "
        "positive associations with fires 1 to 3 days earlier (Delhi about 0.12 to 0.13, "
        "Amritsar 0.28 to 0.32), and southern control cities are near zero. Excluding "
        "Diwali barely changes this. With 1 to 5 seasons per city, autocorrelated data and no "
        "significance tests, this is an association, not proof of smoke transport.")