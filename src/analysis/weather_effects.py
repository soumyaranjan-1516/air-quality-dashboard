"""Weather vs pollution analysis (Module 4)."""
import pandas as pd

from src.config import PROCESSED_DIR

LOCKDOWN_START = "2020-03-25"  # India's COVID-19 lockdown; excluded as a confounder
WEATHER = ["temp_mean", "rh_mean", "pressure_mean", "precip_sum", "wind_speed_mean"]
SEASON_ORDER = ["winter", "pre-monsoon", "monsoon", "post-monsoon"]


def load() -> pd.DataFrame:
    df = pd.read_csv(PROCESSED_DIR / "daily_master.csv", parse_dates=["date"])
    n_all = len(df)
    df = df[df["date"] < LOCKDOWN_START].copy()
    print(f"Using {len(df):,} of {n_all:,} days "
          f"(excluded {n_all - len(df):,} lockdown-era days)\n")
    return df


def spearman_table(df: pd.DataFrame, target: str = "pm25") -> pd.DataFrame:
    rows = {}
    for city, g in df.groupby("city"):
        corr = g[[target] + WEATHER].corr(method="spearman")[target].drop(target)
        rows[city] = corr
    return pd.DataFrame(rows).T.round(2)


def wind_bands(df: pd.DataFrame) -> pd.DataFrame:
    d = df.dropna(subset=["pm25", "wind_speed_mean"]).copy()
    bins = d.groupby("city")["wind_speed_mean"].transform(
        lambda s: pd.qcut(s, 3, labels=False, duplicates="drop"))
    d["wind_band"] = bins.map({0: "low", 1: "mid", 2: "high"})
    table = d.pivot_table(index="city", columns="wind_band", values="pm25",
                          aggfunc="median", observed=True)
    return table[["low", "mid", "high"]].round(0)


def rain_effect(df: pd.DataFrame) -> pd.DataFrame:
    d = df.dropna(subset=["pm25"])
    med = (d.groupby(["city", "season", "rain_day"])["pm25"]
             .agg(["median", "size"]).reset_index())
    wet = med[med["rain_day"]].set_index(["city", "season"])
    dry = med[~med["rain_day"]].set_index(["city", "season"])
    wet, dry = wet[wet["size"] >= 10], dry[dry["size"] >= 10]
    ratio = (wet["median"] / dry["median"]).dropna().round(2).unstack("season")
    return ratio[[c for c in SEASON_ORDER if c in ratio.columns]]


if __name__ == "__main__":
    data = load()
    print("Spearman correlation with PM2.5, all seasons:")
    print(spearman_table(data))
    print("\nSpearman correlation with PM2.5, winter only (Dec-Feb):")
    print(spearman_table(data[data["season"] == "winter"]))
    print("\nMedian PM2.5 by wind-speed tercile (each city's own terciles):")
    print(wind_bands(data))
    print("\nRain effect: median PM2.5 on rain days / dry days "
          "(below 1 = rain days cleaner):")
    print(rain_effect(data))
    print("\nMedian PM2.5 by wind-speed tercile, winter only:")
    print(wind_bands(data[data["season"] == "winter"]))