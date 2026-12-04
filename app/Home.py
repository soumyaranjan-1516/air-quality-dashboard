import plotly.express as px
import streamlit as st

from shared import CATEGORY_COLORS, CATEGORY_ORDER, load_master

st.set_page_config(page_title="Air Quality Dashboard", page_icon="🌫️", layout="wide")

st.title("Air Quality & Pollution Analysis Dashboard")
st.caption("India, 2015 to mid-2020 · CPCB-method AQI · weather: Open-Meteo · "
           "fires: NASA FIRMS (VIIRS)")

df = load_master()
valid = df.dropna(subset=["aqi_cpcb"])

c1, c2, c3, c4 = st.columns(4)
c1.metric("Cities", df["city"].nunique())
c2.metric("City-days", f"{len(df):,}")
c3.metric("First date", str(df["date"].min().date()))
c4.metric("Last date", str(df["date"].max().date()))

st.subheader("Share of days in each AQI category")
share = (valid.groupby("city")["aqi_category"].value_counts(normalize=True)
              .mul(100).rename("share").reset_index())
fig = px.bar(share, x="city", y="share", color="aqi_category",
             category_orders={"aqi_category": CATEGORY_ORDER},
             color_discrete_map=CATEGORY_COLORS,
             labels={"share": "% of days", "aqi_category": "Category", "city": ""})
st.plotly_chart(fig, width="stretch")

st.subheader("Data coverage")
coverage = df.groupby("city").agg(days=("date", "size"),
                                  first_date=("date", "min"),
                                  last_date=("date", "max"))
coverage["first_date"] = coverage["first_date"].dt.date
coverage["last_date"] = coverage["last_date"].dt.date
st.dataframe(coverage, width="stretch")
st.info("Each city covers a different period, so don't rank cities from the shares above. "
        "Lucknow, Chennai and Patna have little PM10 data, so their AQI may be understated.")