import plotly.express as px
import streamlit as st

import shared  # noqa: F401
from shared import CATEGORY_COLORS, CATEGORY_ORDER, POLLUTANT_LABELS, load_master

st.title("City History")
df = load_master()
cities = sorted(df["city"].unique())

city = st.sidebar.selectbox("City", cities, index=cities.index("Delhi"))
measure = st.sidebar.selectbox("Measure", list(POLLUTANT_LABELS),
                               format_func=POLLUTANT_LABELS.get)
g = df[df["city"] == city].sort_values("date")
first, last = g["date"].min().date(), g["date"].max().date()
start, end = st.sidebar.slider("Date range", min_value=first, max_value=last,
                               value=(first, last))
smooth = st.sidebar.checkbox("Show 30-day average", value=True)
g = g[(g["date"].dt.date >= start) & (g["date"].dt.date <= end)].copy()

pm10_missing = g["pm10"].isna().mean() * 100
if pm10_missing > 50:
    st.warning(f"PM10 is missing on {pm10_missing:.0f}% of days for {city}, so its AQI "
               "is built without it and may be understated.")

valid = g.dropna(subset=["aqi_cpcb"])
c1, c2, c3 = st.columns(3)
c1.metric("Days in range", f"{len(g):,}")
c2.metric("Mean AQI", f"{valid['aqi_cpcb'].mean():.0f}" if len(valid) else "n/a")
poor = valid["aqi_category"].isin(["Poor", "Very Poor", "Severe"]).mean() * 100 if len(valid) else 0
c3.metric("Days Poor or worse", f"{poor:.0f}%" if len(valid) else "n/a")

fig = px.line(g, x="date", y=measure, labels={measure: POLLUTANT_LABELS[measure], "date": ""})
fig.update_traces(name="Daily", showlegend=True, opacity=0.5)
if smooth:
    avg = g[measure].rolling(30, min_periods=15).mean()
    fig.add_scatter(x=g["date"], y=avg, name="30-day average", mode="lines",
                    line=dict(width=3))
st.plotly_chart(fig, width="stretch")
st.caption("Data from 25 March 2020 onward falls in India's COVID-19 lockdown, "
           "when pollution dropped sharply.")

st.subheader(f"Monthly average · {POLLUTANT_LABELS[measure]}")
heat = (g.assign(year=g["date"].dt.year, month=g["date"].dt.month)
          .pivot_table(index="year", columns="month", values=measure, aggfunc="mean").round(0))
fig2 = px.imshow(heat, aspect="auto", color_continuous_scale="YlOrRd", text_auto=True,
                 labels=dict(x="Month", y="Year", color="Mean"))
st.plotly_chart(fig2, width="stretch")

st.subheader("AQI categories (share of days)")
shares = (valid["aqi_category"].value_counts(normalize=True).mul(100)
          .reindex(CATEGORY_ORDER).fillna(0))
fig3 = px.bar(x=shares.index, y=shares.values, color=shares.index,
              color_discrete_map=CATEGORY_COLORS, labels={"x": "", "y": "% of days"})
fig3.update_layout(showlegend=False)
st.plotly_chart(fig3, width="stretch")