"""
Day 1: Live NAV Fetching via mfapi.in
Bluestock Mutual Fund Capstone Project

Fetches live historical NAV JSON from https://api.mfapi.in/mf/{amfi_code}
for:
  - HDFC Top 100 Direct (125497)
  - SBI Bluechip (119551)
  - ICICI Bluechip (120503)
  - Nippon Large Cap (118632)
  - Axis Bluechip (119092)
  - Kotak Bluechip (120841)

Parses the JSON responses and saves each scheme as a raw CSV in data/raw/,
plus a combined CSV data/raw/live_nav_key_schemes_combined.csv.
"""

from pathlib import Path
from typing import Dict, List
import re
import time
import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
API_BASE_URL = "https://api.mfapi.in/mf"

PRIMARY_SCHEME = {125497: "HDFC Top 100 Direct"}

KEY_SCHEMES: Dict[int, str] = {
    119551: "SBI Bluechip",
    120503: "ICICI Bluechip",
    118632: "Nippon Large Cap",
    119092: "Axis Bluechip",
    120841: "Kotak Bluechip",
}


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def fetch_scheme_nav(amfi_code: int, timeout: int = 20, retries: int = 3) -> pd.DataFrame:
    """Fetch NAV JSON for a single AMFI code and return a parsed DataFrame."""
    url = f"{API_BASE_URL}/{amfi_code}"
    last_error = None

    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, timeout=timeout)
            response.raise_for_status()
            payload = response.json()

            meta = payload.get("meta", {})
            data = payload.get("data", [])

            if not data:
                raise ValueError(f"Empty NAV data returned for AMFI code {amfi_code}")

            df = pd.DataFrame(data)
            df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce")
            df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
            df["amfi_code"] = meta.get("scheme_code", amfi_code)
            df["fund_house"] = meta.get("fund_house", "")
            df["scheme_name"] = meta.get("scheme_name", "")
            df["scheme_category"] = meta.get("scheme_category", "")
            df["scheme_type"] = meta.get("scheme_type", "")

            df = df[
                [
                    "amfi_code",
                    "fund_house",
                    "scheme_name",
                    "scheme_category",
                    "scheme_type",
                    "date",
                    "nav",
                ]
            ].sort_values("date")
            df["date"] = df["date"].dt.strftime("%Y-%m-%d")
            return df.reset_index(drop=True)

        except Exception as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(1.5 * attempt)

    raise RuntimeError(f"Failed to fetch NAV for {amfi_code} after {retries} attempts: {last_error}")


def main() -> None:
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    all_schemes = {**PRIMARY_SCHEME, **KEY_SCHEMES}
    combined_frames: List[pd.DataFrame] = []

    print("=" * 80)
    print("FETCHING LIVE NAV DATA FROM MFAPI.IN")
    print("=" * 80)

    for code, label in all_schemes.items():
        print(f"\nFetching {label} ({code}) -> {API_BASE_URL}/{code}")
        try:
            df = fetch_scheme_nav(code)
            out_path = RAW_DATA_DIR / f"live_nav_{code}_{slugify(label)}.csv"
            df.to_csv(out_path, index=False)
            combined_frames.append(df)

            latest = df.iloc[-1]
            print(f"  Scheme Name : {latest['scheme_name']}")
            print(f"  Fund House  : {latest['fund_house']}")
            print(f"  Records     : {len(df):,} ({df['date'].min()} to {df['date'].max()})")
            print(f"  Latest NAV  : {latest['nav']} on {latest['date']}")
            print(f"  Saved CSV   : {out_path.name}")
        except Exception as exc:
            print(f"  ERROR: {exc}")

    if combined_frames:
        combined_df = pd.concat(combined_frames, ignore_index=True)
        combined_path = RAW_DATA_DIR / "live_nav_key_schemes_combined.csv"
        combined_df.to_csv(combined_path, index=False)
        print(f"\nSaved combined live NAV file: {combined_path.name} ({len(combined_df):,} total rows)")


if __name__ == "__main__":
    main()
