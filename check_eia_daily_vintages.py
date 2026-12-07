"""Check current FRED/EIA daily Brent & WTI spot series against the
last intact ALFRED vintage (2026-09-15), list missing dates, and export
clean stitched daily CSVs. No API key required.

Authors:
    Stephen Snudden & Gemini Neon 4 (reviewed by Claude Fable 5.2)

Links:
    Website:     https://stephensnudden.com
    Data & Code: https://stephensnudden.com/data-code/
    GitHub:      https://github.com/SSEconomics
    Repository:  https://github.com/SSEconomics/eia-daily-oil-spot-audit

Usage:
    python check_eia_daily_vintages.py
    python check_eia_daily_vintages.py --eia-file PET_PRI_SPT_S1_D.xls
"""

from __future__ import annotations

import argparse
import gzip
import http.client
import io
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

INTACT_VINTAGE = "2026-09-15"
SERIES = {
    "DCOILBRENTEU": ("RBRTE", "Europe Brent Spot Price FOB (USD/bbl)"),
    "DCOILWTICO": ("RWTC", "WTI Cushing Spot Price FOB (USD/bbl)"),
}
USER_AGENT = os.environ.get(
    "HTTP_USER_AGENT",
    "EIA-Daily-Spot-Audit/1.0 (+https://github.com/SSEconomics/eia-daily-oil-spot-audit)",
)


def fetch_fred_csv(series_id: str, vintage_date: str | None = None, retries: int = 5) -> pd.Series:
    """Download a daily series from FRED or a historical vintage from ALFRED (no API key needed)."""
    if vintage_date:
        url = (
            f"https://alfred.stlouisfed.org/graph/alfredgraph.csv"
            f"?id={series_id}&vintage_date={vintage_date}"
        )
    else:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"

    headers = {
        "User-Agent": USER_AGENT,
        "Accept-Encoding": "gzip",
        "Connection": "close",
    }

    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                    raw = gzip.decompress(raw)
                text = raw.decode("utf-8")
            break
        except (
            urllib.error.HTTPError,
            urllib.error.URLError,
            http.client.HTTPException,
            TimeoutError,
            OSError,
        ) as err:
            last_err = err
            if attempt < retries - 1:
                time.sleep(1.5 * (attempt + 1))
            else:
                raise last_err

    df = pd.read_csv(io.StringIO(text))
    df.columns = ["date", "price"]
    df["date"] = pd.to_datetime(df["date"])
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    return df.dropna().set_index("date")["price"].sort_index()


def load_eia_file(path: str, source_key: str) -> pd.Series:
    """Read one daily series from the 'Data 1' sheet of an EIA PET_PRI_SPT_S1_D workbook."""
    d = pd.read_excel(path, sheet_name="Data 1", header=None)
    row = d.index[d[0].astype(str).str.contains("Sourcekey", na=False)][0]
    col = [j for j in d.columns if str(d.iloc[row, j]).strip() == source_key][0]
    s = pd.to_numeric(d.iloc[row + 2 :, col], errors="coerce")
    s.index = pd.DatetimeIndex(pd.to_datetime(d.iloc[row + 2 :, 0], errors="coerce"), name="date")
    return s[s.index.notna()].dropna().sort_index()


def report_diff(intact: pd.Series, other: pd.Series, label: str) -> pd.DatetimeIndex:
    cutoff = intact.index.max()
    overlap = other.loc[:cutoff]
    missing = intact.index.difference(overlap.index)
    common = intact.index.intersection(overlap.index)
    max_diff = (intact.loc[common] - overlap.loc[common]).abs().max()

    m_intact = intact.groupby([intact.index.year, intact.index.month]).mean()
    m_other = overlap.groupby([overlap.index.year, overlap.index.month]).mean()
    m_gap = (m_intact - m_other).abs().dropna()

    print(f"  {label}: {len(missing):,} missing days | max price diff on common dates = ${max_diff:.4f}")
    print(f"    rebuilt monthly avg off >$0.05 in {int((m_gap > 0.05).sum())} months (max ${m_gap.max():.2f})")
    if len(missing) > 0:
        by_year = pd.Series(1, index=missing).groupby(missing.year).sum()
        print("    missing by year: " + " ".join(f"{yr}:{cnt}" for yr, cnt in by_year.items()))
    return missing


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit EIA/FRED daily crude oil spot prices against ALFRED.")
    parser.add_argument("--vintage", default=INTACT_VINTAGE, help="Intact ALFRED vintage date (YYYY-MM-DD)")
    parser.add_argument("--eia-file", help="Optional local EIA PET_PRI_SPT_S1_D .xls/.xlsx file to audit")
    parser.add_argument("--out", default="clean_eia_daily", help="Output directory for exported CSVs")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    for seid, (eia_key, label) in SERIES.items():
        print(f"\n=== {label} ({seid} / {eia_key}) ===")
        intact = fetch_fred_csv(seid, vintage_date=args.vintage)
        current = fetch_fred_csv(seid)

        print(f"Intact ({args.vintage}) obs: {len(intact):,} ({intact.index.min().date()} to {intact.index.max().date()})")
        missing = report_diff(intact, current, "Current FRED")

        if args.eia_file:
            eia_s = load_eia_file(args.eia_file, eia_key)
            report_diff(intact, eia_s, f"Local EIA ({args.eia_file})")

        post_cutoff = current.loc[current.index > intact.index.max()]
        clean = pd.concat([intact, post_cutoff]).sort_index()
        clean = clean[~clean.index.duplicated(keep="last")]

        clean_path = out_dir / f"{seid}_clean_daily.csv"
        miss_path = out_dir / f"{seid}_missing_dates.csv"
        clean.rename(seid).to_csv(clean_path, index_label="observation_date")
        pd.Series(missing.date, name="missing_date").to_csv(miss_path, index=False)
        print(f"  Exported clean series ({len(clean):,} obs) -> {clean_path}")
        print(f"  Exported missing dates ({len(missing):,} rows) -> {miss_path}")


if __name__ == "__main__":
    main()
