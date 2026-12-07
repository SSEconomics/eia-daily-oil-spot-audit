# Missing Historical Daily Observations in EIA / FRED Crude Oil Spot Prices (Sept 16, 2026)

**Status:** Reported to EIA (`eiainfopetroleum@eia.gov`) on December 7, 2026. This page will be updated once EIA responds or restores the missing observations.

## What Happened

In its **September 16, 2026** Spot Prices update, the U.S. Energy Information Administration (EIA) lost **7,667 historical daily observations across all 11 spot price series** in `PET_PRI_SPT_S1_D.xls`. Because FRED mirrors EIA's daily crude oil files automatically, **`DCOILBRENTEU`** and **`DCOILWTICO`** reflect the exact same gaps. Prices on all surviving dates are unchanged to the penny (`$0.0000` max difference).

| Series | EIA Key | FRED ID | Last Intact Vintage | First Truncated Vintage | Missing Days | Peak Gap Years | Official Monthly Changed? |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| **Brent, Europe** | `RBRTE` | `DCOILBRENTEU` | `2026-09-15` | `2026-09-16` | **890** | 1995 (126), 1994 (114), 1999 (76) | **No** (`RBRTEm` unchanged) |
| **WTI, Cushing** | `RWTC` | `DCOILWTICO` | `2026-09-15` | `2026-09-16` | **743** | 2003 (111), 1999 (86), 2004 (64) | **No** (`RWTCm` unchanged) |

- **Crude oil gaps**: Mostly concentrated in **1993–2006**, plus **24 days in 1986** and **40 days in 2011** for WTI. For Brent, June 1994 fell from 22 to 7 daily observations, and January 1995 fell from 21 to 7.
- **Other petroleum spot series in `PET_PRI_SPT_S1_D.xls`**: New York No. 2 Heating Oil (1,334), Gulf Coast Jet Fuel (1,118), New York Conventional Gasoline (985), Los Angeles CARB Diesel (924), Gulf Coast Conventional Gasoline (921), Mont Belvieu Propane (457), Los Angeles RBOB (291), Gulf Coast ULSD (3), and New York ULSD (1).
- **Impact on monthly averages**: EIA's published monthly averages (`RBRTEm`, `RWTCm`) were not revised and still equal the mean of the complete daily series. Anyone computing monthly averages from the current daily files gets historical monthly averages off by more than `$0.05/bbl` in **109 months for Brent** (max **`$1.41/bbl`** in Sept 2001) and **105 months for WTI** (max **`$1.67/bbl`** in May 2011). End-of-month and mid-month series are affected as well.

### Quick Sanity Check
Count the daily observations in **1994–1995**: a complete file has **505** for Brent and **503** for WTI; a truncated file has **265** and **434**.

![Missing daily observations by year and monthly average distortion](eia_missing_daily_obs.png)

## Quick Start (Recover Clean Daily Series via ALFRED)

Rather than redistributing third-party EIA/Refinitiv spot prices, `check_eia_daily_vintages.py` pulls the last intact official vintage directly from the St. Louis Fed's **ALFRED** archive (`vintage_date=2026-09-15`), appends all newer observations from FRED, reports the missing-day breakdown, and exports clean daily CSVs. **No FRED API key is required.**

```bash
pip install pandas
python check_eia_daily_vintages.py
```

To also audit a local EIA `PET_PRI_SPT_S1_D.xls` file (requires `xlrd` or `openpyxl`):

```bash
python check_eia_daily_vintages.py --eia-file PET_PRI_SPT_S1_D.xls
```

Outputs are written to `clean_eia_daily/`:
- `DCOILBRENTEU_clean_daily.csv` and `DCOILBRENTEU_missing_dates.csv`
- `DCOILWTICO_clean_daily.csv` and `DCOILWTICO_missing_dates.csv`

## Why Getting Daily Oil Data Right Matters

Even when the target is a monthly average price, daily oil prices are not a minor detail. Recent work shows that forecast tests built only on monthly averages are distorted by temporal aggregation (Working, 1960), while properly incorporating daily prices enables valid forecast evaluation and can **nearly halve forecast errors** relative to standard monthly-average benchmarks. Silent historical gaps of 40 to 126 trading days per year in the standard public daily series distort end-of-month sampling, daily-to-monthly aggregation checks, and long-sample out-of-sample evaluations.

### Further Reading & Open Datasets

- **Daily prices & nearly halving oil forecast errors:** Benmoussa, A. A., R. Ellwanger, and S. Snudden (2026). *Carpe diem: Can daily oil prices improve model-based forecasts of the real price of crude oil?* International Journal of Forecasting, 42(1): 281–295. [DOI](https://doi.org/10.1016/j.ijforecast.2025.02.009) | [Open Access (Bank of Canada)](https://www.oar-rao.bank-banque-canada.ca/record/5641?ln=en).
- **End-of-month spot prices & testing the random walk:** Ellwanger, R. and S. Snudden (2023a). *Forecasts of the Real Price of Oil Revisited: Do they Beat the Random Walk?* Journal of Banking and Finance, 154(106962): 1–8.
- **Futures predictability with properly sampled spot prices:** Ellwanger, R. and S. Snudden (2023b). *Futures Prices are Useful Predictors of the Spot Price of Crude Oil.* The Energy Journal, 44(4): 45–62.
- **Mixed-frequency daily-to-monthly forecasting (`BUMIDAS`):** Lee, Q. and S. Snudden (2025). *Bottom-Up Mixed-Frequency Data Sampling (BUMIDAS).* [SSRN 5312038](https://ssrn.com/abstract=5312038) | [Code (`SSEconomics/bumidas-stata`)](https://github.com/SSEconomics/bumidas-stata).
- **Real-time crude oil market data & reappraisal:** Benyo, E., R. Ellwanger, and S. Snudden (2026). *A reappraisal of real-time forecasts of the real price of oil.* Economic Inquiry, 64(1): 167–176 | [Data (`SSEconomics/real-time-crude-oil-market-data`)](https://github.com/SSEconomics/real-time-crude-oil-market-data).
- **Backcasted 1973–present EoM & monthly oil prices:** [SSEconomics/backcasted-crude-oil-prices](https://github.com/SSEconomics/backcasted-crude-oil-prices) | Full data & code index: [stephensnudden.com/data-code](https://stephensnudden.com/data-code/).
