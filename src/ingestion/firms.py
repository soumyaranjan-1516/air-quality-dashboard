"""Download NASA FIRMS VIIRS active-fire detections for the north-west India burning region."""
import io
import os
import sys
import time

import pandas as pd
import requests
from dotenv import load_dotenv

from src.config import RAW_DIR

load_dotenv()

BASE = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
SOURCE = "VIIRS_SNPP_SP"       # VIIRS 375 m, standard (archive) processing
BOX = "73.8,27.6,77.6,32.6"    # west,south,east,north
DAY_RANGE = 5                  # days per request (conservative)
YEARS = range(2015, 2020)
SEASON_START, SEASON_END = "09-15", "12-15"
FIRE_DIR = RAW_DIR / "fires"


def get_key() -> str:
    key = os.getenv("FIRMS_MAP_KEY", "").strip()
    if not key:
        sys.exit("FIRMS_MAP_KEY is empty. Put it in .env as FIRMS_MAP_KEY=yourkey "
                 "(no quotes, no spaces).")
    return key


def fetch(key: str, start: str, days: int) -> pd.DataFrame:
    url = f"{BASE}/{key}/{SOURCE}/{BOX}/{days}/{start}"
    for attempt in range(5):
        try:
            resp = requests.get(url, timeout=120)
        except requests.exceptions.RequestException as exc:
            wait = 10 * (attempt + 1)
            print(f"    network error ({type(exc).__name__}), retrying in {wait}s...")
            time.sleep(wait)
            continue
        text = resp.text.strip()
        if resp.status_code in (429, 500, 502, 503):
            print(f"    server busy (HTTP {resp.status_code}), waiting...")
            time.sleep(30 * (attempt + 1))
            continue
        if resp.status_code == 200 and text.startswith("latitude"):
            return pd.read_csv(io.StringIO(text))
        raise RuntimeError(f"FIRMS replied (HTTP {resp.status_code}): {text[:300]}")
    raise RuntimeError(f"Could not fetch {start} after several attempts")


def check() -> None:
    df = fetch(get_key(), "2018-11-01", 1)
    print(f"Key works. Test request (2018-11-01) returned {len(df)} detections.")
    print("Columns:", list(df.columns))
    print(df.head(3).to_string())


def summary() -> None:
    files = sorted(FIRE_DIR.glob("viirs_snpp_*.csv"))
    if not files:
        print("No downloaded files yet. Run: python -m src.ingestion.firms download")
        return
    f = pd.concat([pd.read_csv(p) for p in files])
    f["acq_date"] = pd.to_datetime(f["acq_date"])
    print("\nDetections per year (rows) and month (columns):")
    print(pd.crosstab(f["acq_date"].dt.year, f["acq_date"].dt.month))
    print("\nConfidence levels:")
    print(f["confidence"].value_counts())
    print(f"\nLatitude {f['latitude'].min():.2f} to {f['latitude'].max():.2f}, "
          f"longitude {f['longitude'].min():.2f} to {f['longitude'].max():.2f}")


def download() -> None:
    key = get_key()
    FIRE_DIR.mkdir(parents=True, exist_ok=True)
    for year in YEARS:
        path = FIRE_DIR / f"viirs_snpp_{year}.csv"
        if path.exists():
            print(f"{year}: already downloaded, skipping")
            continue
        starts = pd.date_range(f"{year}-{SEASON_START}", f"{year}-{SEASON_END}",
                               freq=f"{DAY_RANGE}D")
        parts = []
        for s in starts:
            print(f"  {year}: {s.date()} (+{DAY_RANGE} days)")
            parts.append(fetch(key, s.strftime("%Y-%m-%d"), DAY_RANGE))
            time.sleep(1)
        parts = [p for p in parts if not p.empty]
        df = pd.concat(parts, ignore_index=True).drop_duplicates() if parts else pd.DataFrame()
        df.to_csv(path, index=False)
        print(f"{year}: saved {len(df):,} detections")


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "check"
    if action == "check":
        check()
    elif action == "download":
        download()
        summary()
    elif action == "summary":
        summary()
    else:
        print("Use one of: check, download, summary")