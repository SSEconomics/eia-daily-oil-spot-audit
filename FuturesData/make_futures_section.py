"""Write the README section on EIA's futures price files.

Author:
    Stephen Snudden
    Written with Gemini Neon 4 and Claude Fable 5.2

Links:
    Website:     https://stephensnudden.com
    GitHub:      https://github.com/SSEconomics
    Repository:  https://github.com/SSEconomics/eia-daily-oil-spot-audit

Compares an earlier copy of each EIA futures file with the latest copy and
counts, for every futures series, the daily prices and the monthly
observations that are no longer in the file. It also reports how much the
continuous monthly sample is cut: counting back from the end of the sample in the
earlier copy, how many consecutive months the latest file still has.

Reads files named <FILE>_<YYYY>_<MM>.xls, for example PET_PRI_FUT_S1_D_2026_05.xls,
for these four EIA files:

    PET_PRI_FUT_S1_D   NG_PRI_FUT_S1_D    (daily)
    PET_PRI_FUT_S1_M   NG_PRI_FUT_S1_M    (monthly)

For each file the latest copy is compared with the latest earlier copy.
The table shows the first contract of each product. Products whose futures
stopped trading before the others (conventional gasoline in 2006, propane in
2009) are counted in the totals but left out of the table unless --all is given.

Usage:
    python make_futures_section.py                 # files in this script's folder
    python make_futures_section.py FOLDER
    python make_futures_section.py FOLDER --all    # table with every contract of every product
    python make_futures_section.py FOLDER --lists  # also write the missing dates, by series

Output: futures_section.md (Markdown, also printed). With --lists:
futures_missing_days.csv and futures_missing_months.csv (dates only, no prices).

Requires pandas, and xlrd to read .xls files.
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

FILES = ("PET_PRI_FUT_S1", "NG_PRI_FUT_S1")
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def read(path: Path) -> dict:
    """All series in the 'Data' sheets of an EIA workbook: {source key: (label, series)}."""
    out = {}
    for name, sheet in pd.read_excel(path, sheet_name=None, header=None).items():
        rows = sheet.index[sheet[0].astype(str).str.contains("Sourcekey", na=False)]
        if not str(name).startswith("Data") or not len(rows):
            continue
        row = rows[0]
        for col in sheet.columns[1:]:
            s = pd.to_numeric(sheet.iloc[row + 2:, col], errors="coerce")
            s.index = pd.to_datetime(sheet.iloc[row + 2:, 0], errors="coerce")
            s = s[s.index.notna()].dropna().sort_index()
            if len(s):
                label = re.sub(r"\s*\(.*\)\s*$", "", str(sheet.iloc[row + 1, col]).strip())
                out[str(sheet.iloc[row, col]).strip()] = (label, s)
    return out


def copies(folder: Path, stem: str) -> tuple:
    """(earlier copy, latest copy) of one EIA file, with their (year, month) stamps."""
    found = []
    for path in folder.glob(stem + "_*.xls*"):
        stamp = re.fullmatch(re.escape(stem) + r"_(\d{4})_(\d{2})", path.stem)
        if stamp:
            found.append(((int(stamp.group(1)), int(stamp.group(2))), path))
    found.sort()
    if len(found) < 2:
        sys.exit(f"Need at least two copies of {stem} in {folder}, named {stem}_YYYY_MM.xls")
    return found[-2], found[-1]


def month_year(stamp) -> str:
    return f"{MONTHS[stamp[1] - 1]} {stamp[0]}"


def day(d) -> str:
    return f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def longest_run(months: pd.PeriodIndex) -> tuple:
    """(first, last) month of the longest run of consecutive months: the sample of the series.
    This sets aside a stray month after the end of trading, such as April 2008 in the gasoline series."""
    best, start, prev = (months[0], months[0]), months[0], months[0]
    for m in list(months[1:]) + [None]:
        if m is None or m.ordinal != prev.ordinal + 1:
            if prev.ordinal - start.ordinal >= best[1].ordinal - best[0].ordinal:
                best = (start, prev)
            start = m
        prev = m
    return best


def sample_cut(old: pd.PeriodIndex, new: pd.PeriodIndex) -> tuple:
    """The sample in the earlier copy, what is left of it counting back from its end, and the cut."""
    first, last = longest_run(old)
    have, start = set(new), None
    m = last
    while m in have and m.ordinal >= first.ordinal:
        start, m = m, m - 1
    n_old = last.ordinal - first.ordinal + 1
    n_new = last.ordinal - start.ordinal + 1 if start is not None else 0
    left = f"{start} to {last} ({n_new:,})" if n_new else "none"
    return f"{first} to {last} ({n_old:,})", left, f"{n_old - n_new:,} months ({(n_old - n_new) / n_old:.0%})"


def main() -> None:
    parser = argparse.ArgumentParser(description="Write the README section on EIA's futures price files.")
    parser.add_argument("folder", nargs="?", default=Path(__file__).resolve().parent, type=Path)
    parser.add_argument("--all", action="store_true", help="show every contract of every product in the table")
    parser.add_argument("--lists", action="store_true", help="also write the missing days and months, by series")
    args = parser.parse_args()

    rows, gone_days, gone_months, stamps, last_obs = [], [], [], {}, []
    for stem in FILES:
        (d_old_stamp, d_old), (d_new_stamp, d_new) = copies(args.folder, stem + "_D")
        (m_old_stamp, m_old), (m_new_stamp, m_new) = copies(args.folder, stem + "_M")
        stamps[stem] = (d_old_stamp, d_new_stamp, m_old_stamp, m_new_stamp)
        daily_old, daily_new, monthly_old, monthly_new = read(d_old), read(d_new), read(m_old), read(m_new)
        for key, (label, old) in daily_old.items():
            if "Futur" not in label or key not in daily_new:
                continue  # the natural gas file also holds the Henry Hub spot price
            new = daily_new[key][1]
            end = min(old.index.max(), new.index.max())
            days = old.loc[:end].index.difference(new.index)
            if ((old.loc[:end].reindex(new.loc[:end].index) - new.loc[:end]).abs() > 1e-9).any():
                print(f"Note: some remaining daily prices differ for {key}", file=sys.stderr)
            m_o = monthly_old[key][1].index.to_period("M")
            m_n = monthly_new[key][1].index.to_period("M")
            months = m_o.difference(m_n)
            rows.append((label, key, len(days), len(months)) + sample_cut(m_o, m_n) + (old.index.max(),))
            gone_days += [(key, d.date()) for d in days]
            gone_months += [(key, str(m)) for m in months]
            last_obs.append(new.index.max())

    n_days, n_months = sum(r[2] for r in rows), sum(r[3] for r in rows)
    with_months = sum(1 for r in rows if r[3])
    pet, gas = stamps["PET_PRI_FUT_S1"], stamps["NG_PRI_FUT_S1"]
    last = max(last_obs)  # the petroleum and natural gas futures series end on the same day

    then = month_year(pet[2]) if pet[2] == gas[2] else "the earlier file"
    def product(label):
        return re.sub(r"\s+Futures? Contract \d$", "", label)

    first = [r for r in rows if r[0].endswith("Contract 1")]
    shown = rows if args.all else [r for r in first if r[7] == last]
    ended = [f"{product(r[0])} in {r[7].year}" for r in first if r[7] < last]
    early = month_year(pet[0]) if pet[0] == gas[0] else f"{MONTHS[pet[0][1] - 1]} and {month_year(gas[0])}"
    one = next((r for r in shown if r[3] == 1), None)  # a series that lost exactly one month
    example = f" A single missing month cuts it by {one[6].split('(')[1].rstrip(')')} for {product(one[0])} contract 1." if one else ""

    text = f"""## Futures Prices Are Also Affected

EIA's futures files (`PET_PRI_FUT_S1` and `NG_PRI_FUT_S1`) have changed too. The daily files no longer include **{n_days:,} historical daily prices** across {'all ' if all(r[2] for r in rows) else ''}{len(rows)} futures series. Unlike the spot prices, the monthly files are affected as well: **{n_months:,} monthly observations** are gone across {with_months} series. The remaining prices are unchanged.

**Watch out:** the missing months fall inside the sample and shorten the continuous sample.{example}

EIA stopped updating these series on {day(last)}, so this mainly matters for replication. The futures are not on FRED, so ALFRED cannot restore them. The counts compare copies of EIA's files from {early} with {month_year(pet[1])} (see `{args.folder.resolve().name}/`).

| Futures series | Missing days | Missing months | Monthly sample, {then} | Continuous from its end, now | Sample cut by |
| :--- | ---: | ---: | :--- | :--- | :--- |
"""
    for label, key, days, months, was, left, cut, _ in shown:
        name = label if args.all else product(label)
        text += f"| {name} (`{key}`) | {days:,} | {months:,} | {was} | {left} | {cut} |\n"
    if args.all:
        text += f"| **Total** | **{n_days:,}** | **{n_months:,}** | | | |\n"
    note = "Every contract." if args.all else "First contract of each product."
    if ended and not args.all:
        note += f" Futures that stopped trading earlier ({' and '.join(ended)}) are counted in the totals but not shown."
    text += f"\n*{note} The sample columns count back from the end of the {then} sample. `make_futures_section.py` reproduces the table.*\n"

    (args.folder / "futures_section.md").write_text(text, encoding="utf-8")
    print(text)
    if args.lists:
        pd.DataFrame(gone_days, columns=["eia_key", "missing_day"]).to_csv(args.folder / "futures_missing_days.csv", index=False)
        pd.DataFrame(gone_months, columns=["eia_key", "missing_month"]).to_csv(args.folder / "futures_missing_months.csv", index=False)


if __name__ == "__main__":
    main()
