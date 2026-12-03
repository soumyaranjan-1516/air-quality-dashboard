"""Build the master daily table: CPCB-method pollution + AQI + daily weather features."""
import numpy as np
import pandas as pd

from src.aqi.calculator import category
from src.config import CITIES, INTERIM_DIR, PROCESSED_DIR, RAW_DIR

WEATHER_DIR = RAW_DIR / "weather"
RAIN_DAY_MM = 2.5  # a common "rainy day" threshold; adjustable
POLLUTANTS = ["pm25", "pm10", "no2", "so2", "nh3", "co", "o3"]
SEASONS = {12: "winter", 1: "winter", 2: "winter",
           3: "pre-monsoon", 4: "pre-monsoon", 5: "pre-monsoon",
           6: "monsoon", 7: "monsoon", 8: "monsoon", 9: "monsoon",
           10: "post-monsoon", 11: "post-monsoon"}
CATEGORY_ORDER = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]


def weather_daily() -> pd.DataFrame:
    frames = [pd.read_csv(p, parse_dates=["datetime"])
              for p in sorted(WEATHER_DIR.glob("*_hourly.csv"))]
    w = pd.concat(frames, ignore_index=True)

    # Wind direction is where the wind comes FROM; convert to u (east) / v (north) components
    rad = np.radians(w["wind_direction_10m"])
    w["u"] = -w["wind_speed_10m"] * np.sin(rad)
    w["v"] = -w["wind_speed_10m"] * np.cos(rad)
    w["date"] = w["datetime"].dt.normalize()

    d = w.groupby(["city", "date"]).agg(
        temp_mean=("temperature_2m", "mean"),
        temp_min=("temperature_2m", "min"),
        temp_max=("temperature_2m", "max"),
        rh_mean=("relative_humidity_2m", "mean"),
        pressure_mean=("surface_pressure", "mean"),
        precip_sum=("precipitation", "sum"),
        wind_speed_mean=("wind_speed_10m", "mean"),
        wind_u=("u", "mean"),
        wind_v=("v", "mean"),
    ).reset_index()
    d["wind_dir_mean"] = np.degrees(np.arctan2(-d["wind_u"], -d["wind_v"])) % 360
    d["rain_day"] = d["precip_sum"] >= RAIN_DAY_MM
    return d


def build() -> pd.DataFrame:
    cpcb = pd.read_csv(INTERIM_DIR / "city_day_cpcb.csv", parse_dates=["date"])
    keep = pd.Series(False, index=cpcb.index)
    for city, cfg in CITIES.items():
        keep |= (cpcb["city"] == city) & (cpcb["date"] >= cfg["start"])
    cpcb = cpcb[keep]

    ref = pd.read_csv(INTERIM_DIR / "city_day_stage3.csv", parse_dates=["date"])
    ref = ref[["city", "date", "aqi_reported"]]

    df = cpcb.merge(weather_daily(), on=["city", "date"], how="left")
    df = df.merge(ref, on=["city", "date"], how="left")

    df["aqi_category"] = df["aqi_cpcb"].apply(lambda x: category(x) if pd.notna(x) else None)
    df["pm_inconsistent"] = df["pm25"] > df["pm10"]
    df["month"] = df["date"].dt.month
    df["season"] = df["month"].map(SEASONS)
    df = df.sort_values(["city", "date"]).reset_index(drop=True)

    assert not df.duplicated(["city", "date"]).any(), "duplicate city-date rows"

    print(f"Master table: {len(df):,} rows, {df['city'].nunique()} cities, {df.shape[1]} columns")
    print("\nPer-city summary:")
    print(df.groupby("city").agg(
        rows=("date", "size"),
        first=("date", "min"),
        last=("date", "max"),
        aqi_missing_pct=("aqi_cpcb", lambda s: round(s.isna().mean() * 100, 1)),
        weather_missing_pct=("temp_mean", lambda s: round(s.isna().mean() * 100, 1)),
    ))
    print("\nNegative pollutant values (should all be 0):")
    print((df[POLLUTANTS] < 0).sum().to_string())
    print(f"\nRows with PM2.5 > PM10: {int(df['pm_inconsistent'].sum())}")

    ct = pd.crosstab(df["city"], df["aqi_category"], normalize="index").mul(100).round(0)
    print("\nShare of days in each AQI category (% of days with an AQI):")
    print(ct.reindex(columns=[c for c in CATEGORY_ORDER if c in ct.columns]))

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED_DIR / "daily_master.csv", index=False)
    return df


if __name__ == "__main__":
    build()