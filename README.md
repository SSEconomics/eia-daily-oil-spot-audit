# Missing Historical Daily Observations in EIA / FRED Crude Oil Spot Prices (Sept 16, 2026)

**Status:**
- Reported to EIA (`eiainfopetroleum@eia.gov`, cc `infoctr@eia.gov`) on December 7, 2026.
- `infoctr@eia.gov` responded on December 7, 2026: "We receive our spot prices ... from Revinitiv, an LSEG Business. You will have to contact them directly regarding any issues with their spot prices."

Since EIA has not confirmed it will restore the missing historical observations itself, use the ALFRED recovery script below to obtain the complete daily series.

## What Happened

In its **September 16, 2026** Spot Prices update, the U.S. Energy Information Administration (EIA) lost **7,667 historical daily observations across all 11 spot price series** in `PET_PRI_SPT_S1_D.xls`. Because FRED mirrors EIA's daily crude oil files automatically, **`DCOILBRENTEU`** and **`DCOILWTICO`** reflect the exact same gaps. Prices on all surviving dates are unchanged to the penny (`$0.0000` max difference).

| Series | EIA Key | FRED ID | Last Intact Vintage | First Truncated Vintage | Missing Days | Peak Gap Years | Official Monthly Changed? |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| **Brent, Europe** | `RBRTE` | `DCOILBRENTEU` | `2026-09-15` | `2026-09-16` | **890** | 1995 (126), 1994 (114), 1999 (76) | **No** (`RBRTEm` unchanged) |
| **WTI, Cushing** | `RWTC` | `DCOILWTICO` | `2026-09-15` | `2026-09-16` | **743** | 2003 (111), 1999 (86), 2004 (64) | **No** (`RWTCm` unchanged) |

- **Crude oil gaps**: Mostly concentrated in **1993–2006**, plus **24 days in 1986** and **40 days in 2011** for WTI. For Brent, June 1994 fell from 22 to 7 daily observations, and January 1995 fell from 21 to 7.
- **Other petroleum spot series in `PET_PRI_SPT_S1_D.xls`**: New York No. 2 Heating Oil (`DHOILNYH`, 1,334), Gulf Coast Jet Fuel (`DJFUELUSGULF`, 1,118), New York Conventional Gasoline (`DGASNYH`, 985), Los Angeles CARB Diesel (`DDFUELLA`, 924), Gulf Coast Conventional Gasoline (`DGASUSGULF`, 921), Mont Belvieu Propane (`DPROPANEMBTX`, 457), Los Angeles RBOB (`DRGASLA`, 291), Gulf Coast ULSD (`DDFUELUSGULF`, 3), and New York ULSD (`DDFUELNYH`, 1). ALFRED dates the loss to the same September 16 update for eight of these, with the same counts. The exception is Los Angeles RBOB: FRED's `DRGASLA` ends on September 9, 2026 and has not been updated since, so it is still complete on FRED and truncated only in the EIA file.
- **Impact on monthly averages**: EIA's published monthly averages (`RBRTEm`, `RWTCm`) were not revised. Anyone computing monthly averages from the current daily files gets historical monthly averages off by more than `$0.05/bbl` in **104 months for Brent** (max **`$1.41/bbl`** in Sept 2001) and **104 months for WTI** (max **`$1.67/bbl`** in May 2011). End-of-month and mid-month series are affected as well.

### Quick Sanity Check
Count the daily observations in **1994–1995**: a complete file has **505** for Brent and **503** for WTI; a truncated file has **265** and **434**.

### See It in Two Links
Both links download Brent for June 1994 from ALFRED. Nothing to install.
- As published on September 15, 2026, all 22 daily prices: https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DCOILBRENTEU&vintage_date=2026-09-15&cosd=1994-06-01&coed=1994-06-30
- As published on September 16, 2026, 7 prices and 15 blanks: https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DCOILBRENTEU&vintage_date=2026-09-16&cosd=1994-06-01&coed=1994-06-30

![Missing daily observations by year and monthly average distortion](eia_missing_daily_obs.png)

## Quick Start (Recover Clean Daily Series via ALFRED)

Rather than redistributing third-party EIA/Refinitiv spot prices, `check_eia_daily_vintages.py` pulls the last intact official vintage directly from the St. Louis Fed's **ALFRED** archive (`vintage_date=2026-09-15`), appends all newer observations from FRED, reports the missing-day breakdown, and exports clean daily CSVs. **No FRED API key is required.**

```bash
pip install pandas
python check_eia_daily_vintages.py
```

The run ends with one line per series. On December 7, 2026 they read:

```
RESULT DCOILBRENTEU: 890 days in the 2026-09-15 vintage are missing from current FRED (890 when reported on December 7, 2026)
RESULT DCOILWTICO: 743 days in the 2026-09-15 vintage are missing from current FRED (743 when reported on December 7, 2026)
```

To recover the product series as well, pass their FRED ids, or `all` for all 11:

```bash
python check_eia_daily_vintages.py --series all
```

To also audit a local EIA `PET_PRI_SPT_S1_D.xls` file (requires `xlrd` or `openpyxl`):

```bash
python check_eia_daily_vintages.py --eia-file PET_PRI_SPT_S1_D.xls
```

With no internet access where the code runs, which is common when an AI assistant runs it in a sandbox, run the script once: the error message lists the addresses to open and the file name to save each one under. Then point the script at that folder:

```bash
python check_eia_daily_vintages.py --local FOLDER
```

Outputs are written to `clean_eia_daily/`:
- `DCOILBRENTEU_clean_daily.csv` and `DCOILBRENTEU_missing_dates.csv`
- `DCOILWTICO_clean_daily.csv` and `DCOILWTICO_missing_dates.csv`

Tested on Linux with Python 3.8 to 3.14 and pandas 1.3 to 3.0.

## Why daily prices matter

Daily prices are not a detail, even when the object of interest is a monthly average. Monthly averaging hides within-month price movements (Working, 1960). Using daily prices reduces forecast errors for the monthly real price of oil by nearly half compared with current practice (Benmoussa, Ellwanger and Snudden, 2026), and can halve the one-month-ahead mean-squared forecast error of the no-change benchmark (Ellwanger and Snudden, 2023). Monthly averaging also distorts forecast tests (Benyo, Ellwanger and Snudden, 2026; McCarthy and Snudden, 2026). Gaps in the public daily record feed straight into that work.

### Papers

- Benmoussa, A., R. Ellwanger, and S. Snudden (2026). Carpe Diem: Can daily oil prices improve model-based forecasts of the real price of crude oil? *International Journal of Forecasting*, 42(1), 281-295. https://doi.org/10.1016/j.ijforecast.2025.02.009
- Ellwanger, R., and S. Snudden (2023). Forecasts of the Real Price of Oil Revisited: Do they Beat the Random Walk? *Journal of Banking & Finance*, 154, 106962. https://doi.org/10.1016/j.jbankfin.2023.106962
- Ellwanger, R., and S. Snudden (2023). Futures Prices are Useful Predictors of the Spot Price of Crude Oil. *The Energy Journal*, 44(4), 65-82. https://doi.org/10.5547/01956574.44.4.rell
- Benyo, E., R. Ellwanger, and S. Snudden (2026). A Reappraisal of Real-time Forecasts of the Real Price of Oil. *Economic Inquiry*, 64(1), 167-176. https://doi.org/10.1111/ecin.70009
- McCarthy, M., and S. Snudden (2026). Predictable by Construction: Assessing Forecast Directional Accuracy of Temporal Aggregates. *Applied Economics*, 58(51), 11276-11291. https://doi.org/10.1080/00036846.2025.2564464

### Related data and code

- Real-time data vintages for the global crude oil market: https://github.com/SSEconomics/real-time-crude-oil-market-data
- Monthly average and end-of-month Brent and WTI prices backcasted to 1973: https://github.com/SSEconomics/backcasted-crude-oil-prices
- Mixed-frequency (MIDAS) commands for Stata: https://github.com/SSEconomics/bumidas-stata
- Full index of data and code: https://stephensnudden.com/data-code/

## Contact

Stephen Snudden, https://stephensnudden.com. To report other affected series, open an issue.
