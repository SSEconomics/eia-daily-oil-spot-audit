"""Check current FRED/EIA daily Brent & WTI spot series against the
last intact ALFRED vintage (2026-09-15), list missing dates, and export
clean stitched daily CSVs. No API key required.

Author:
    Stephen Snudden
    Written with Gemini Neon 4 and Claude Fable 5.2

Links:
    Website:     https://stephensnudden.com
    Data & Code: https://stephensnudden.com/data-code/
    GitHub:      https://github.com/SSEconomics
    Repository:  https://github.com/SSEconomics/eia-daily-oil-spot-audit

Usage:
    python check_eia_daily_vintages.py
    python check_eia_daily_vintages.py --eia-file PET_PRI_SPT_S1_D.xls
    python check_eia_daily_vintages.py --series all      # crude plus the nine product series
    python check_eia_daily_vintages.py --local FOLDER    # no internet: read saved CSV files

Expected on December 7, 2026: 890 missing days for Brent and 743 for WTI.
The run ends with one RESULT line per series.
"""

from __future__ import annotations

import argparse
import functools
import gzip
import http.client
import io
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

INTACT_VINTAGE = "2026-09-15"
# FRED id: (EIA source key, label, days missing from FRED when reported on December 7, 2026)
SERIES = {
    "DCOILBRENTEU": ("RBRTE", "Europe Brent Spot Price FOB (USD/bbl)", 890),
    "DCOILWTICO": ("RWTC", "WTI Cushing Spot Price FOB (USD/bbl)", 743),
    "DHOILNYH": ("EER_EPD2F_PF4_Y35NY_DPG", "New York Harbor No. 2 Heating Oil (USD/gal)", 1334),
    "DJFUELUSGULF": ("EER_EPJK_PF4_RGC_DPG", "Gulf Coast Kerosene-Type Jet Fuel (USD/gal)", 1118),
    "DGASNYH": ("EER_EPMRU_PF4_Y35NY_DPG", "New York Harbor Conventional Gasoline (USD/gal)", 985),
    "DDFUELLA": ("EER_EPD2DC_PF4_Y05LA_DPG", "Los Angeles CARB Diesel (USD/gal)", 924),
    "DGASUSGULF": ("EER_EPMRU_PF4_RGC_DPG", "Gulf Coast Conventional Gasoline (USD/gal)", 921),
    "DPROPANEMBTX": ("EER_EPLLPA_PF4_Y44MB_DPG", "Mont Belvieu Propane (USD/gal)", 457),
    "DDFUELUSGULF": ("EER_EPD2DXL0_PF4_RGC_DPG", "Gulf Coast Ultra-Low Sulfur Diesel (USD/gal)", 3),
    "DDFUELNYH": ("EER_EPD2DXL0_PF4_Y35NY_DPG", "New York Harbor Ultra-Low Sulfur Diesel (USD/gal)", 1),
    # FRED's series ends on September 9, 2026 and has not been updated since, so FRED still has every day.
    # The EIA file lost 291 days: check it with --eia-file.
    "DRGASLA": ("EER_EPMRR_PF4_Y05LA_DPG", "Los Angeles RBOB Regular Gasoline (USD/gal)", 0),
}
CRUDE = ["DCOILBRENTEU", "DCOILWTICO"]
USER_AGENT = os.environ.get(
    "HTTP_USER_AGENT",
    "EIA-Daily-Spot-Audit/1.1 (+https://github.com/SSEconomics/eia-daily-oil-spot-audit)",
)


class DataUnavailable(Exception):
    """A series could not be downloaded or read."""


def source(series_id: str, vintage_date: str | None = None) -> tuple[str, str]:
    """Public CSV address and local file name for one series."""
    if vintage_date:
        url = (
            f"https://alfred.stlouisfed.org/graph/alfredgraph.csv"
            f"?id={series_id}&vintage_date={vintage_date}"
        )
        return url, f"{series_id}_{vintage_date}.csv"
    return f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}", f"{series_id}_current.csv"


def _download(url: str, retries: int = 5) -> str:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept-Encoding": "gzip",
        "Connection": "close",
    }
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                    raw = gzip.decompress(raw)
                return raw.decode("utf-8-sig")
        except (urllib.error.URLError, http.client.HTTPException, OSError) as err:
            refused = isinstance(err, urllib.error.HTTPError) and err.code in (400, 401, 403, 404)
            if refused or attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise OSError("no download attempts were made")


def fetch_fred_csv(series_id: str, vintage_date: str | None = None, local: str | None = None) -> pd.Series:
    """Download a daily series from FRED or a historical vintage from ALFRED (no API key needed).

    With `local`, read the same CSV from that folder instead of downloading it.
    """
    url, name = source(series_id, vintage_date)
    try:
        text = (Path(local) / name).read_text(encoding="utf-8-sig") if local else _download(url)

        # One row per weekday, blank where there is no price. Check it is the file asked for.
        lines = text.strip().splitlines()
        header = lines[0] if lines else ""
        if "," not in header or header.lstrip().startswith("<"):
            raise ValueError("what came back is not a CSV file")
        if series_id not in header:
            raise ValueError(f"the file is not {series_id} (header: {header})")
        if vintage_date and vintage_date.replace("-", "") not in header:
            raise ValueError(f"the file is not the {vintage_date} vintage (header: {header})")

        df = pd.read_csv(io.StringIO(text)).iloc[:, :2]
        df.columns = ["date", "price"]
        df["date"] = pd.to_datetime(df["date"])
        df["price"] = pd.to_numeric(df["price"], errors="coerce")
        s = df.dropna().set_index("date")["price"].sort_index()
        if s.empty:
            raise ValueError("the file has no prices")
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as err:
        raise DataUnavailable(f"{name}: {type(err).__name__}: {err}") from err
    return s


@functools.lru_cache(maxsize=1)
def _read_workbook(path: str) -> dict:
    return pd.read_excel(path, sheet_name=None, header=None)


def load_eia_file(path: str, source_key: str) -> pd.Series:
    """Read one daily series from the 'Data' sheets of an EIA PET_PRI_SPT_S1_D workbook."""
    for sheet, d in _read_workbook(path).items():
        rows = d.index[d[0].astype(str).str.contains("Sourcekey", na=False)]
        if not str(sheet).startswith("Data") or not len(rows):
            continue
        row = rows[0]
        cols = [j for j in d.columns if str(d.iloc[row, j]).strip() == source_key]
        if not cols:
            continue
        s = pd.to_numeric(d.iloc[row + 2 :, cols[0]], errors="coerce").rename(source_key)
        s.index = pd.DatetimeIndex(pd.to_datetime(d.iloc[row + 2 :, 0], errors="coerce"), name="date")
        s = s[s.index.notna()].dropna().sort_index()
        if len(s) < 2 or (s.index[-1] - s.index[0]).days / len(s) > 5:
            raise ValueError("this is not the daily file (PET_PRI_SPT_S1_D)")
        return s
    raise ValueError(f"series {source_key} was not found: is this PET_PRI_SPT_S1_D?")


def report_diff(intact: pd.Series, other: pd.Series, label: str) -> pd.DatetimeIndex:
    intact = intact.loc[: other.index.max()]  # compare only over the dates both cover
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


def how_to_fix(err: Exception, series: list[str], vintage: str) -> str:
    """What to do when the data cannot be read, including the files to save by hand."""
    need = [source(seid, v) for seid in series for v in (vintage, None)]
    return "\n".join(
        [
            f"Could not read {err}",
            "With no internet access (common in AI sandboxes), open each address below in a browser,",
            "save the file under the name shown, put the files in one folder and run:",
            "    python check_eia_daily_vintages.py --local FOLDER",
        ]
        + [f"  {name}  <-  {url}" for url, name in need]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit EIA/FRED daily crude oil spot prices against ALFRED.")
    parser.add_argument("--series", nargs="+", default=CRUDE, metavar="ID",
                        help="FRED ids to check, or 'all' for crude plus the nine product series")
    parser.add_argument("--vintage", default=INTACT_VINTAGE, help="Intact ALFRED vintage date (YYYY-MM-DD)")
    parser.add_argument("--local", metavar="FOLDER", help="Read saved CSV files from FOLDER instead of downloading")
    parser.add_argument("--eia-file", help="Optional local EIA PET_PRI_SPT_S1_D .xls/.xlsx file to audit")
    parser.add_argument("--out", default="clean_eia_daily", help="Output directory for exported CSVs")
    args = parser.parse_args()
    series = list(SERIES) if "all" in args.series else args.series

    try:  # read everything first, so a failed download leaves nothing half written
        data = {
            seid: (fetch_fred_csv(seid, args.vintage, args.local), fetch_fred_csv(seid, None, args.local))
            for seid in series
        }
    except DataUnavailable as err:
        sys.exit(how_to_fix(err, series, args.vintage))

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for seid, (intact, current) in data.items():
        eia_key, label, reported = SERIES.get(seid, (None, seid, None))
        print(f"\n=== {label} ({seid} / {eia_key}) ===")
        print(f"Intact ({args.vintage}) obs: {len(intact):,} ({intact.index.min().date()} to {intact.index.max().date()})")
        missing = report_diff(intact, current, "Current FRED")

        if args.eia_file and eia_key:
            try:
                eia_s = load_eia_file(args.eia_file, eia_key)
            except (ImportError, OSError, ValueError, IndexError, KeyError) as err:
                sys.exit(f"Could not read {args.eia_file}: {type(err).__name__}: {err}")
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

        note = f"{len(missing):,} days in the {args.vintage} vintage are missing from current FRED"
        if args.vintage == INTACT_VINTAGE and reported is not None:
            note += f" ({reported:,} when reported on December 7, 2026)"
            note += ": the data appear to have been restored" if reported and not len(missing) else ""
        results.append(f"RESULT {seid}: {note}")
    print("\n" + "\n".join(results))


if __name__ == "__main__":
    main()
