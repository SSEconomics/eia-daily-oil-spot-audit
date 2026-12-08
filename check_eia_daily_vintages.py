"""Check current FRED/EIA daily spot price series (Brent and WTI by default;
also nine petroleum products and Henry Hub natural gas) against the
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
    python check_eia_daily_vintages.py --series all      # all 12: crude, nine products, Henry Hub natural gas
    python check_eia_daily_vintages.py --series all --eia-file PET_PRI_SPT_S1_D.xls NG_PRI_FUT_S1_D.xls
    python check_eia_daily_vintages.py --local FOLDER    # no internet: read saved CSV files
    python check_eia_daily_vintages.py --chart           # also redraw the README chart (needs matplotlib)

Expected on December 8, 2026: 890 missing days for Brent, 743 for WTI,
and with --series all 1,768 for Henry Hub natural gas.
The run ends with one RESULT line per series.
"""

from __future__ import annotations

import argparse
import datetime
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
# The first 11 are in EIA's PET_PRI_SPT_S1_D file. Henry Hub is in NG_PRI_FUT_S1_D and was found on December 8, 2026.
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
    "DHHNGSP": ("RNGWHHD", "Henry Hub Natural Gas Spot Price (USD/MMBtu)", 1768),
}
WHEN = {"DHHNGSP": "found on December 8, 2026"}  # every other series: reported on December 7, 2026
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


@functools.lru_cache(maxsize=4)
def _read_workbook(path: str) -> dict:
    return pd.read_excel(path, sheet_name=None, header=None)


def load_eia_file(path: str, source_key: str) -> pd.Series | None:
    """Read one daily series from the 'Data' sheets of an EIA daily workbook; None if it is not in the file."""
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
            raise ValueError("this is not a daily file (PET_PRI_SPT_S1_D or NG_PRI_FUT_S1_D)")
        return s
    return None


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


def draw_chart(data: dict, path: str, as_of: datetime.date) -> None:
    """Draw the README chart for Brent and WTI: missing days per year, and the error in rebuilt monthly averages."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.lines import Line2D
        from matplotlib.patches import Patch
    except ImportError:
        sys.exit("--chart needs matplotlib: pip install matplotlib")

    def day(d) -> str:
        return f"{d:%B} {d.day}, {d.year}"

    names = {"Brent": "DCOILBRENTEU", "WTI": "DCOILWTICO"}
    color = {"Brent": "#257de0", "WTI": "#f47230"}
    ink, grey, rule = "#191919", "#666666", "#e7e7e7"
    stats = {}
    for name, seid in names.items():
        intact, current = data[seid]
        intact = intact.loc[: current.index.max()]
        kept = current.loc[: intact.index.max()]
        missing = intact.index.difference(kept.index)
        gap = (intact.groupby(intact.index.to_period("M")).mean() - kept.groupby(kept.index.to_period("M")).mean()).abs()
        stats[name] = (missing, gap.dropna())
    if not any(len(missing) for missing, _ in stats.values()):
        print("\nNo days are missing, so no chart was drawn.")
        return
    first = min(m.min() for m, _ in stats.values() if len(m)).year
    last_day = max(m.max() for m, _ in stats.values() if len(m))
    x0, x1 = first, last_day.year + 1

    width, height = 1000, 900  # layout in pixels, measured from the top left; saved at twice this size
    fig = plt.figure(figsize=(width / 100, height / 100), dpi=100, facecolor="white")

    def text(x, y, s, size, weight="normal", c=ink):
        fig.text(x / width, 1 - y / height, s, fontsize=size, fontweight=weight, color=c, ha="left", va="baseline")

    def panel(top, tall, ymax, yticks, ylabels):
        ax = fig.add_axes([70 / width, 1 - (top + tall) / height, 902 / width, tall / height])
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color("#c2c2c2")
        ax.tick_params(length=0, labelsize=11.5, labelcolor=grey, pad=6)
        ax.set_axisbelow(True)
        ax.yaxis.grid(True, color=rule, linewidth=0.8)
        ax.set_xlim(x0, x1)
        ax.set_ylim(0, ymax)
        ax.set_yticks(yticks)
        ax.set_yticklabels(ylabels)
        years = list(range(x0, x1, 2))
        ax.set_xticks([y + 0.5 for y in years])
        ax.set_xticklabels([str(y) for y in years])
        return ax

    text(24, 42, "Historical days missing from EIA and FRED daily crude oil spot prices", 14.5, "bold")
    text(24, 70, f"Since EIA's {day(pd.Timestamp(INTACT_VINTAGE) + pd.Timedelta(days=1))} update. "
                 "Prices on the days that remain are unchanged.", 10.5, c=grey)

    # Panel 1: missing trading days per year, Brent and WTI side by side.
    text(24, 118, "Missing trading days per year", 12, "bold")
    by_year = {name: pd.Series(1, index=m).groupby(m.year).sum() for name, (m, _) in stats.items()}
    top_count = max(int(c.max()) for c in by_year.values() if len(c))
    step = 50 if top_count > 60 else 10
    ax = panel(136, 250, top_count * 1.12, range(0, top_count + 1, step), [str(v) for v in range(0, top_count + 1, step)])
    for k, name in enumerate(names):
        counts = by_year[name]
        if not len(counts):
            continue
        ax.bar(counts.index + 0.5 + (k - 0.5) * 0.4, counts.values, width=0.36, color=color[name], zorder=3)
        peak = int(counts.idxmax())
        ax.text(peak + 0.5 + (k - 0.5) * 0.4, counts.max() + top_count * 0.02, str(int(counts.max())),
                ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=ink)
    ax.legend(handles=[Patch(color=color[n], label=f"{n}: {len(stats[n][0]):,} days") for n in names],
              loc="lower right", bbox_to_anchor=(1.005, 1.0), ncol=2, frameon=False, fontsize=11,
              handlelength=0.9, handleheight=0.9, columnspacing=1.6, labelcolor=ink)

    # Panel 2: error in the monthly average, Brent and WTI on one scale.
    text(24, 472, "Error in the monthly average when rebuilt from the current daily file", 12, "bold")
    text(24, 496, "Absolute difference from the average over the complete daily history, dollars per barrel", 10.5, c=grey)
    worst = max((float(g.max()) for _, g in stats.values() if len(g)), default=0.0)
    ticks = [0, 0.5, 1.0, 1.5, 2.0]
    ax = panel(520, 250, max(2.1, worst * 1.25), ticks, ["0"] + [f"\\${v:.2f}" for v in ticks[1:]])
    for name in names:
        _, gap = stats[name]
        ax.plot(gap.index.year + (gap.index.month - 0.5) / 12, gap.values, color=color[name], linewidth=1.6,
                solid_joinstyle="round", zorder=3)
        if len(gap) and gap.max() > 0:
            m = gap.idxmax()
            x = m.year + (m.month - 0.5) / 12
            near_edge = x > x0 + 0.75 * (x1 - x0)  # no room on the right: put the label on the left
            ax.text(x - 0.25 if near_edge else x + 0.25, gap.max(), f"\\${gap.max():.2f}, {m.strftime('%B %Y')}",
                    ha="right" if near_edge else "left", va="center", fontsize=10.5, fontweight="bold", color=ink)
    ax.legend(handles=[Line2D([], [], color=color[n], linewidth=2.5,
                              label=f"{n}: off by more than 5 cents in {int((stats[n][1] > 0.05).sum())} months")
                       for n in names],
              loc="upper left", bbox_to_anchor=(0.0, 0.98), frameon=False, fontsize=11, handlelength=1.4, labelcolor=ink)

    text(24, 840, "Source: EIA daily spot prices as mirrored by FRED (DCOILBRENTEU, DCOILWTICO), "
                  f"current file as of {day(as_of)}.", 9, c=grey)
    text(24, 860, f"Complete history from the St. Louis Fed's ALFRED archive, vintage {day(pd.Timestamp(INTACT_VINTAGE))}. "
                  f"No days are missing after {day(last_day)}.", 9, c=grey)
    text(24, 880, "github.com/SSEconomics/eia-daily-oil-spot-audit", 9, "bold", c=grey)
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
    print(f"\nChart written -> {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit EIA/FRED daily spot prices against ALFRED.")
    parser.add_argument("--series", nargs="+", default=CRUDE, metavar="ID",
                        help="FRED ids to check, or 'all' for crude, the nine product series and Henry Hub natural gas")
    parser.add_argument("--vintage", default=INTACT_VINTAGE, help="Intact ALFRED vintage date (YYYY-MM-DD)")
    parser.add_argument("--local", metavar="FOLDER", help="Read saved CSV files from FOLDER instead of downloading")
    parser.add_argument("--eia-file", nargs="+", metavar="FILE",
                        help="Optional local EIA daily files to audit: PET_PRI_SPT_S1_D and/or NG_PRI_FUT_S1_D (.xls/.xlsx)")
    parser.add_argument("--out", default="clean_eia_daily", help="Output directory for exported CSVs")
    parser.add_argument("--chart", nargs="?", const="eia_missing_daily_obs.png", metavar="FILE",
                        help="Also draw the Brent and WTI chart (needs matplotlib); default eia_missing_daily_obs.png")
    args = parser.parse_args()
    series = []
    for seid in args.series:  # 'all' expands in place; other ids are kept
        series += [s for s in (list(SERIES) if seid == "all" else [seid]) if s not in series]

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
            found = False
            for path in args.eia_file:
                try:
                    eia_s = load_eia_file(path, eia_key)
                except (ImportError, OSError, ValueError, IndexError, KeyError) as err:
                    sys.exit(f"Could not read {path}: {type(err).__name__}: {err}")
                if eia_s is not None:
                    report_diff(intact, eia_s, f"Local EIA ({path})")
                    found = True
            if not found:
                print(f"  Local EIA: series {eia_key} is not in {', '.join(args.eia_file)}")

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
            note += f" ({reported:,} when {WHEN.get(seid, 'reported on December 7, 2026')})"
            note += ": the data appear to have been restored" if reported and not len(missing) else ""
        results.append(f"RESULT {seid}: {note}")
    print("\n" + "\n".join(results))

    if args.chart:
        if not all(seid in data for seid in CRUDE):
            sys.exit("--chart needs both DCOILBRENTEU and DCOILWTICO in --series")
        if args.local:  # the saved files may be older than today
            saved = [os.path.getmtime(Path(args.local) / source(seid)[1]) for seid in CRUDE]
            as_of = datetime.date.fromtimestamp(max(saved))
        else:
            as_of = datetime.date.today()
        draw_chart(data, args.chart, as_of)


if __name__ == "__main__":
    main()
