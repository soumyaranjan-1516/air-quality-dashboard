"""Daily fire features for the north-west India burning region (VIIRS, Indian time)."""
import pandas as pd

from src.config import PROCESSED_DIR, RAW_DIR

FIRE_DIR = RAW_DIR / "fires"
YEARS = range(2015, 2020)
FIRST_DAY, LAST_DAY = "09-16", "12-15"  # 15 Sep is dropped: its early-morning IST pass was not downloaded


def load_detections() -> pd.DataFrame:
    f = pd.concat([pd.read_csv(p) for p in sorted(FIRE_DIR.glob("viirs_snpp_*.csv"))],
                  ignore_index=True)
    print(f"Raw detections: {len(f):,}")
    print("Detection types:", f["type"].value_counts().to_dict())

    f = f[f["type"] == 0]                      # presumed vegetation fires only
    n_low = int((f["confidence"] == "l").sum())
    f = f[f["confidence"] != "l"]              # drop low-confidence detections
    print(f"Removed non-vegetation types and {n_low:,} low-confidence detections "
          f"-> {len(f):,} kept")

    # acq_date / acq_time are UTC; convert to Indian Standard Time (UTC+5:30)
    hhmm = f["acq_time"].astype(int).astype(str).str.zfill(4)
    utc = pd.to_datetime(f["acq_date"] + " " + hhmm.str[:2] + ":" + hhmm.str[2:])
    f = f.assign(date=(utc + pd.Timedelta(hours=5, minutes=30)).dt.normalize())
    shifted = (f["date"] != pd.to_datetime(f["acq_date"])).mean()
    print(f"{shifted:.1%} of detections fall on a different calendar day in IST than in UTC")
    return f


def daily_features(f: pd.DataFrame) -> pd.DataFrame:
    d = f.groupby("date").agg(fire_count=("frp", "size"), frp_sum=("frp", "sum"))
    days = pd.DatetimeIndex([])
    for y in YEARS:
        days = days.append(pd.date_range(f"{y}-{FIRST_DAY}", f"{y}-{LAST_DAY}"))
    d = d.reindex(days).fillna(0)              # days with no detections become explicit zeros
    d.index.name = "date"
    d = d.reset_index()
    d["fire_count"] = d["fire_count"].astype(int)
    d["frp_sum"] = d["frp_sum"].round(1)
    return d


def run() -> pd.DataFrame:
    d = daily_features(load_detections())
    print(f"\nDaily table: {len(d)} days "
          f"({d['date'].min().date()} to {d['date'].max().date()})\n")
    for year, g in d.groupby(d["date"].dt.year):
        peak = g.loc[g["fire_count"].idxmax()]
        zero = int(((g["fire_count"] == 0) & g["date"].dt.month.isin([10, 11])).sum())
        print(f"{year}: total {g['fire_count'].sum():,} | "
              f"peak day {peak['date'].date()} ({int(peak['fire_count']):,}) | "
              f"zero-fire days in Oct-Nov: {zero}")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    d.to_csv(PROCESSED_DIR / "fire_daily.csv", index=False)
    return d


if __name__ == "__main__":
    run()