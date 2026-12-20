# Missing Historical Observations in EIA / FRED Daily Spot Prices (Sept 16, 2026)

[![Zenodo DOI for all versions](https://zenodo.org/badge/DOI/10.5281/zenodo.25465000.svg)](https://doi.org/10.5281/zenodo.25465000)

Since EIA's September 16, 2026 update, **9,000+ historical daily prices** are missing from EIA's daily spot price files. The petroleum file (`PET_PRI_SPT_S1_D.xls`) no longer includes **7,667 historical daily prices** across its 11 series, including **890 days for Brent** and **743 for WTI**. Natural gas is affected too: the Henry Hub spot price (`NG_PRI_FUT_S1_D.xls`) is missing **1,768 days**. The gaps run from 1986 to early 2015, mostly 1993 to 2006. FRED mirrors the files, so `DCOILBRENTEU`, `DCOILWTICO` and `DHHNGSP` have the same gaps. Prices on the remaining days are unchanged. EIA has confirmed the petroleum gaps and is looking into them, with no timeline (see Status).

**Does it matters for todays forecasts?** A short note ([PDF](EIA_dataloss_on_inflation_note_Dec2026.pdf)) runs a standard daily-data forecast of U.S. CPI inflation on the complete and the incomplete files. With the incomplete files, the November 2026 forecast is a third lower (-1.2% against -0.9%, month over month, annualized) and the **December 2026 inflation forecast changes sign**. Since 2000, the two forecasts are more than half a point apart in one month in six. 

## Why This Matters

EIA documents its weekly, monthly and annual spot prices as simple averages of the daily closing prices ([EIA notes](https://www.eia.gov/dnav/pet/TblDefs/pet_pri_spt_tbldef2.asp)). The published averages still reflect the complete history, so **the daily files no longer reproduce them**. Averages rebuilt from the current daily file differ from EIA's published series by more than 5 cents per barrel in:

| Frequency | Brent | WTI |
| :--- | :---: | :---: |
| Weekly | 312 weeks | 325 weeks |
| Monthly | 109 months (max $1.41, Sept 2001) | 105 months (max $1.67, May 2011) |
| Annual | 12 years (max $0.52) | 15 years (max $0.97) |

Measured against the complete daily history, which isolates the missing days, the monthly count is 104 for Brent and 104 for WTI. For Henry Hub, monthly averages rebuilt from the current daily file differ from EIA's published monthly series by more than 5 cents per million Btu in 66 months (max $1.64, February 2003).

The gaps also affect work that never uses an average:

- **End-of-period sampling.** The end-of-month price changes in 38 months for Brent and 38 for WTI, by up to $1.90/bbl, because the month's last trading day is among the missing days. Mid-month and end-of-week sampling are affected in the same way.
- **Daily changes and volatility.** More than 500 "daily" price changes in each of Brent and WTI now span more than one trading day, with up to eight consecutive days missing. Daily returns and volatility measures built from them are distorted.
- **Automatic aggregation.** Tools that average the daily series inherit the gaps. FRED's monthly aggregation of `DCOILBRENTEU` returns $24.21 for September 2001; EIA's monthly series (`MCOILBRENTEU`) reports $25.62.
- **Replication.** Results that use these daily series for 1986 to 2015 cannot be reproduced from a file downloaded after September 15, 2026. Two researchers who downloaded on different dates now hold different data.

**Not affected:** EIA's published weekly, monthly and annual averages, and daily prices after February 4, 2015.

**Status (updated December 8, 2026):**
- Reported to EIA on December 7, 2026. EIA replied within a day.
- EIA's confirmed and provided explanation: the spot prices come from an outside vendor. The period with the gaps was covered by an earlier agreement than the current one, which makes regenerating the full daily history difficult. EIA is looking into it and has not given a timeline.
- The Henry Hub gap was found on December 8, 2026, after EIA's reply. That reply concerned the petroleum file.
- As of December 8, 2026, the observations are still missing from the current FRED series.

Thanks to EIA's petroleum data team for the prompt and clear response, and to the St. Louis Fed: the ALFRED archive is why the complete history can still be recovered.

**Note: Confirmed independently.** DataHub documented the same Brent (890) and WTI (743) gaps on October 10, 2026 ([note](https://datahub.io/datapressr/oil-prices)), and restored the 1,768 Henry Hub days in its natural gas dataset on December 6, 2026 ([commit](https://github.com/datasets/natural-gas/commit/a9fdb17)).

**What to do** 
- Use the last complete vintage (September 15, 2026) from the St. Louis Fed's ALFRED archive. The script below retrieves it and appends newer data.
- In replication files, record the download or vintage date.
- While EIA spot data has always been consistent with Bloomberg data, this is no longer true. You may just want to get it directly from a ommercial source, such as Bloomberg.
- DataHub's note reports that EIA's API (v2, `petroleum/pri/spt`) still returned the missing days in October 2026, but that the daily data has appeared for a few days before disapperaring again, so use with caution. 

## What Happened

Since the **September 16, 2026** Spot Prices update of the U.S. Energy Information Administration (EIA), `PET_PRI_SPT_S1_D.xls` no longer includes **7,667 historical daily observations across all 11 spot price series**, and `NG_PRI_FUT_S1_D.xls` no longer includes **1,768 for Henry Hub natural gas**. Because FRED mirrors EIA's daily files automatically, **`DCOILBRENTEU`**, **`DCOILWTICO`** and **`DHHNGSP`** reflect the exact same gaps. Prices on all surviving dates are unchanged to the penny (`$0.0000` max difference).

| Series | EIA Key | FRED ID | Last Intact Vintage | First Truncated Vintage | Missing Days | Peak Gap Years | Official Monthly Changed? |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| **Brent, Europe** | `RBRTE` | `DCOILBRENTEU` | `2026-09-15` | `2026-09-16` | **890** | 1995 (126), 1994 (114), 1999 (76) | **No** (`RBRTEm` unchanged) |
| **WTI, Cushing** | `RWTC` | `DCOILWTICO` | `2026-09-15` | `2026-09-16` | **743** | 2003 (111), 1999 (86), 2004 (64) | **No** (`RWTCm` unchanged) |
| **Henry Hub natural gas** | `RNGWHHD` | `DHHNGSP` | `2026-09-15` | `2026-09-16` | **1,768** | 2006 (191), 2004 (190), 2002 and 2003 (184 each) | **No** (`MHHNGSP` matches the complete daily history) |

- **Crude oil gaps**: Mostly concentrated in **1993–2006**, plus **24 days in 1986** and **40 days in 2011** for WTI. For Brent, June 1994 fell from 22 to 7 daily observations, and January 1995 fell from 21 to 7.
- **Other petroleum spot series in `PET_PRI_SPT_S1_D.xls`**: New York No. 2 Heating Oil (`DHOILNYH`, 1,334), Gulf Coast Jet Fuel (`DJFUELUSGULF`, 1,118), New York Conventional Gasoline (`DGASNYH`, 985), Los Angeles CARB Diesel (`DDFUELLA`, 924), Gulf Coast Conventional Gasoline (`DGASUSGULF`, 921), Mont Belvieu Propane (`DPROPANEMBTX`, 457), Los Angeles RBOB (`DRGASLA`, 291), Gulf Coast ULSD (`DDFUELUSGULF`, 3), and New York ULSD (`DDFUELNYH`, 1). ALFRED dates the loss to the same September 16 update for eight of these, with the same counts. The exception is Los Angeles RBOB: FRED's `DRGASLA` ends on September 9, 2026 and has not been updated since, so it is still complete on FRED and truncated only in the EIA file.
- **Natural gas**: Henry Hub (`DHHNGSP`) is missing 1,768 days between January 22, 1997 and July 12, 2011, 96% of them in 1997 to 2006. It is the largest gap of the 12 series. EIA publishes it in a separate file (`NG_PRI_FUT_S1_D.xls`), and ALFRED dates the loss to the same September 16 update.
- **Impact on monthly averages**: EIA's published monthly averages (`RBRTEm`, `RWTCm`) were not revised. Anyone computing monthly averages from the current daily files gets historical monthly averages that are off, relative to the complete daily history, by more than `$0.05/bbl` in **104 months for Brent** (max **`$1.41/bbl`** in Sept 2001) and **104 months for WTI** (max **`$1.67/bbl`** in May 2011). For Henry Hub the count is **65 months** (max **`$1.64/MMBtu`** in Feb 2003). End-of-month and mid-month series are affected as well.

### See It in Two Links
Both links download Brent for June 1994 from ALFRED. Nothing to install.
- As published on September 15, 2026, all 22 daily prices: https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DCOILBRENTEU&vintage_date=2026-09-15&cosd=1994-06-01&coed=1994-06-30
- As published on September 16, 2026, 7 prices and 15 blanks: https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DCOILBRENTEU&vintage_date=2026-09-16&cosd=1994-06-01&coed=1994-06-30

![Missing daily observations by year and monthly average distortion](eia_missing_daily_obs.png)

## Futures Prices Are Also Affected

EIA's futures files (`PET_PRI_FUT_S1` and `NG_PRI_FUT_S1`) have changed too. The daily files no longer include **9,855 historical daily prices** across all 24 futures series. Unlike the spot prices, the monthly files are affected as well: **272 monthly observations** are gone across 22 series. The remaining prices are unchanged.

**Watch out:** the missing months fall inside the sample and shorten the continuous sample. A single missing month cuts it by 30% for Cushing, OK Crude Oil contract 1.

EIA stopped updating these series on April 5, 2024, so this mainly matters for replication. The futures are not on FRED, so ALFRED cannot restore them. The counts compare copies of EIA's files from May and July 2026 with December 2026 (see `FuturesData/`).

| Futures series | Missing days | Missing months | Monthly sample, May 2026 | Continuous from its end, now | Sample cut by |
| :--- | ---: | ---: | :--- | :--- | :--- |
| Cushing, OK Crude Oil (`RCLC1`) | 114 | 1 | 1983-04 to 2024-04 (493) | 1995-07 to 2024-04 (346) | 147 months (30%) |
| New York Harbor Reformulated RBOB Regular Gasoline (`EER_EPMRR_PE1_Y35NY_DPG`) | 36 | 3 | 2005-12 to 2024-04 (221) | 2013-03 to 2024-04 (134) | 87 months (39%) |
| New York Harbor No. 2 Heating Oil (`EER_EPD2F_PE1_Y35NY_DPG`) | 1,205 | 39 | 1980-01 to 2024-04 (532) | 2013-10 to 2024-04 (127) | 405 months (76%) |
| Natural Gas (`RNGC1`) | 96 | 0 | 1994-01 to 2024-04 (364) | 1994-01 to 2024-04 (364) | 0 months (0%) |

*First contract of each product. Futures that stopped trading earlier (New York Harbor Regular Gasoline in 2006 and Mont Belvieu, Tx Propane in 2009) are counted in the totals but not shown. The sample columns count back from the end of the May 2026 sample. `make_futures_section.py` reproduces the table.*

## Quick Start (Recover Clean Daily Series via ALFRED)

`check_eia_daily_vintages.py` pulls the last intact official vintage directly from the St. Louis Fed's **ALFRED** archive (`vintage_date=2026-09-15`), appends all newer observations from FRED, reports the missing-day breakdown, and exports clean daily CSVs. **No FRED API key is required.**

```bash
pip install pandas
python check_eia_daily_vintages.py
```

The run ends with one line per series. On December 7, 2026 they read:

```
RESULT DCOILBRENTEU: 890 days in the 2026-09-15 vintage are missing from current FRED (890 when reported on December 7, 2026)
RESULT DCOILWTICO: 743 days in the 2026-09-15 vintage are missing from current FRED (743 when reported on December 7, 2026)
```

To recover the other series as well, pass their FRED ids, or `all` for all 12 (the 11 petroleum series and Henry Hub natural gas):

```bash
python check_eia_daily_vintages.py --series all
```

To also audit local copies of EIA's files (requires `xlrd` or `openpyxl`):

```bash
python check_eia_daily_vintages.py --eia-file PET_PRI_SPT_S1_D.xls
python check_eia_daily_vintages.py --series all --eia-file PET_PRI_SPT_S1_D.xls NG_PRI_FUT_S1_D.xls
```

To redraw the chart above (requires `matplotlib`):

```bash
python check_eia_daily_vintages.py --chart
```

With no internet access where the code runs, which is common when an AI assistant runs it in a sandbox, run the script once: the error message lists the addresses to open and the file name to save each one under. Then point the script at that folder:

```bash
python check_eia_daily_vintages.py --local FOLDER
```

Outputs are written to `clean_eia_daily/`:
- `DCOILBRENTEU_clean_daily.csv` and `DCOILBRENTEU_missing_dates.csv`
- `DCOILWTICO_clean_daily.csv` and `DCOILWTICO_missing_dates.csv`
- the same two files for every other series requested

Tested on Linux with Python 3.8 to 3.14 and pandas 1.3 to 3.1.

## Why daily prices matter

This matters. Even when the object of interest is a monthly average, daily prices are not a detail: they are required for efficient estimates, forecasts and testing. Monthly averaging hides within-month price movements (Working, 1960). Using daily prices reduces forecast errors for the monthly real price of oil by nearly half compared with current practice (Benmoussa, Ellwanger and Snudden, 2026), and can halve the one-month-ahead mean-squared forecast error of the no-change benchmark (Ellwanger and Snudden, 2023). Without daily prices you cannot build the correct random walk null, so forecast tests find predictability that is not there (Benyo, Ellwanger and Snudden, 2026; McCarthy and Snudden, 2026). Without the days, you cannot get the months right.

- Benmoussa, A., R. Ellwanger, and S. Snudden (2026). Carpe Diem: Can daily oil prices improve model-based forecasts of the real price of crude oil? *International Journal of Forecasting*, 42(1), 281-295. https://doi.org/10.1016/j.ijforecast.2025.02.009
- Ellwanger, R., and S. Snudden (2023). Forecasts of the Real Price of Oil Revisited: Do they Beat the Random Walk? *Journal of Banking & Finance*, 154, 106962. https://doi.org/10.1016/j.jbankfin.2023.106962
- Ellwanger, R., and S. Snudden (2023). Futures Prices are Useful Predictors of the Spot Price of Crude Oil. *The Energy Journal*, 44(4), 65-82. https://doi.org/10.5547/01956574.44.4.rell
- Benyo, E., R. Ellwanger, and S. Snudden (2026). A Reappraisal of Real-time Forecasts of the Real Price of Oil. *Economic Inquiry*, 64(1), 167-176. https://doi.org/10.1111/ecin.70009
- McCarthy, M., and S. Snudden (2026). Predictable by Construction: Assessing Forecast Directional Accuracy of Temporal Aggregates. *Applied Economics*, 58(51), 11276-11291. https://doi.org/10.1080/00036846.2025.2564464

### Related data and code

- Complete end-of-month WTI, Brent, and RAC spot prices backcasted to 1973: https://github.com/SSEconomics/backcasted-crude-oil-prices
- Complete end-of-month spot prices and futures-based forecast curves for 17 primary commodities: https://github.com/SSEconomics/commodity-spot-and-futures-data
- Complete daily real WTI and Brent prices, with Stata and R code: https://github.com/SSEconomics/daily-cpi
- Mixed-frequency (MIDAS) commands for Stata: https://github.com/SSEconomics/bumidas-stata

## Contact

Stephen Snudden, https://stephensnudden.com. If you find other affected daily data, open an issue.

## Source & License

Snudden, S. (2026). *Audit and Recovery of Missing EIA and FRED Daily Spot Prices* ([v1.0.0](https://github.com/SSEconomics/eia-daily-oil-spot-audit/releases/tag/v1.0.0)) [Computer software]. Zenodo. <https://doi.org/10.5281/zenodo.25465001> · [Citation file](CITATION.cff)


**Source.** U.S. Energy Information Administration, *Spot Prices*: petroleum ([eia.gov/dnav/pet/pet_pri_spt_s1_d.htm](https://www.eia.gov/dnav/pet/pet_pri_spt_s1_d.htm)) and Henry Hub natural gas (`NG_PRI_FUT_S1_D.xls`), retrieved December 2026. Vintages are from the St. Louis Fed's [FRED](https://fred.stlouisfed.org) and [ALFRED](https://alfred.stlouisfed.org).

**Data.** EIA data are a U.S. Government work and in the public domain. EIA allows use and distribution, and asks for an acknowledgement that includes a publication date, e.g. "Source: U.S. Energy Information Administration (Dec 2026)" ([EIA reuse policy](https://www.eia.gov/about/copyrights_reuse.php)). FRED lists these series as "Public Domain: Citation Requested".

**Code and text.** The script and this README are released under the MIT License (see `LICENSE`).


