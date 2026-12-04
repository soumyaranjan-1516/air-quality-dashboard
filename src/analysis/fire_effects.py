"""Fire vs PM2.5 analysis (Module 6): lagged associations, adjusted for weather and season."""
import numpy as np
import pandas as pd

from src.config import PROCESSED_DIR

# Diwali dates (please verify). Fireworks smoke overlaps with farm-fire smoke,
# so a window around Diwali is excluded in the careful analysis.
DIWALI = ["2015-11-11", "2016-10-30", "2017-10-19", "2018-11-07", "2019-10-27"]
DIWALI_WINDOW = (-1, 3)  # days relative to Diwali that are excluded
LAGS = range(0, 6)
CONTROLS = ["temp_mean", "rh_mean", "wind_speed_mean", "precip_sum"]


def load() -> pd.DataFrame:
    master = pd.read_csv(PROCESSED_DIR / "daily_master.csv", parse_dates=["date"])
    fire = pd.read_csv(PROCESSED_DIR / "fire_daily.csv", parse_dates=["date"])
    fire_s = fire.set_index("date")["fire_count"]

    df = master[master["date"].isin(fire["date"])].copy()  # burning-season days only
    for k in LAGS:
        # fires k calendar days earlier (NaN if that day is outside the downloaded seasons)
        shifted = fire_s.reindex(df["date"] - pd.Timedelta(days=k)).to_numpy()
        df[f"fire_lag{k}"] = np.log1p(shifted)

    df["log_pm25"] = np.log(df["pm25"].where(df["pm25"] > 0))
    doy = df["date"].dt.day_of_year
    df["t"] = (doy - doy.mean()) / 30
    df["t2"] = df["t"] ** 2

    excluded = {pd.Timestamp(d) + pd.Timedelta(days=o)
                for d in DIWALI for o in range(DIWALI_WINDOW[0], DIWALI_WINDOW[1] + 1)}
    df["diwali_window"] = df["date"].isin(list(excluded))
    return df


def residualize(y: np.ndarray, X: np.ndarray) -> np.ndarray:
    X = np.column_stack([np.ones(len(X)), X])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return y - X @ beta


def partial_corr(g: pd.DataFrame, lag: int) -> tuple:
    """Correlation of log PM2.5 and lagged log fire count after removing weather, season and year."""
    cols = ["log_pm25", f"fire_lag{lag}"] + CONTROLS + ["t", "t2"]
    d = g.dropna(subset=cols)
    if len(d) < 60:
        return np.nan, len(d)
    years = pd.get_dummies(d["date"].dt.year, drop_first=True, dtype=float).to_numpy()
    X = np.column_stack([d[CONTROLS + ["t", "t2"]].to_numpy(float), years])
    ry = residualize(d["log_pm25"].to_numpy(float), X)
    rx = residualize(d[f"fire_lag{lag}"].to_numpy(float), X)
    return float(np.corrcoef(ry, rx)[0, 1]), len(d)


def raw_corr(g: pd.DataFrame, lag: int) -> float:
    d = g.dropna(subset=["log_pm25", f"fire_lag{lag}"])
    return d["log_pm25"].rank().corr(d[f"fire_lag{lag}"].rank())


def lag_table(df: pd.DataFrame, adjusted: bool) -> pd.DataFrame:
    rows = {}
    for city, g in df.groupby("city"):
        rows[city] = {f"lag{k}": (partial_corr(g, k)[0] if adjusted else raw_corr(g, k))
                      for k in LAGS}
    return pd.DataFrame(rows).T.round(2)


def wind_fire_table(df: pd.DataFrame, city: str = "Delhi", lag: int = 1) -> pd.DataFrame:
    g = df[(df["city"] == city) & ~df["diwali_window"]]
    g = g.dropna(subset=["pm25", f"fire_lag{lag}", "wind_dir_mean"]).copy()
    g["fire_level"] = np.where(g[f"fire_lag{lag}"] >= g[f"fire_lag{lag}"].median(),
                               "high fire", "low fire")
    g["wind"] = np.where(g["wind_dir_mean"] >= 270, "NW wind (270-360)", "other wind")
    return g.pivot_table(index="fire_level", columns="wind", values="pm25",
                         aggfunc=["median", "count"]).round(0)


def per_year(df: pd.DataFrame, city: str = "Delhi", lag: int = 1) -> pd.DataFrame:
    sub = df[(df["city"] == city) & ~df["diwali_window"]]
    out = {year: partial_corr(g, lag) for year, g in sub.groupby(sub["date"].dt.year)}
    result = pd.DataFrame(out, index=["adjusted_corr", "days"]).T
    result["adjusted_corr"] = result["adjusted_corr"].round(2)
    result["days"] = result["days"].astype(int)
    return result


if __name__ == "__main__":
    data = load()
    careful = data[~data["diwali_window"]]
    print(f"Burning-season city-days: {len(data):,} "
          f"({int(data['diwali_window'].sum())} inside the Diwali window)")
    print("\nDays per city (Diwali excluded):")
    print(careful.groupby("city").size().to_string())

    print("\n1. Raw Spearman correlation of PM2.5 with the fire count k days earlier:")
    print(lag_table(data, adjusted=False))
    print("\n2. Adjusted for weather, season shape and year (Diwali days included):")
    print(lag_table(data, adjusted=True))
    print("\n3. Adjusted, Diwali window excluded (the careful version):")
    print(lag_table(careful, adjusted=True))
    print("\n4. Delhi: median PM2.5 by yesterday's fire level and wind direction (Diwali excluded):")
    print(wind_fire_table(data))
    print("\n5. Delhi: adjusted lag-1 correlation, each year separately (Diwali excluded):")
    print(per_year(data))