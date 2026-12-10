# Data not included in this repository

This repository holds the code but not the datasets. **A fresh copy will not run
until the three processed files below are restored.**

## Processed files the website needs

| File in `data_processed/` | Rows | Used for |
|---|---|---|
| `county_scoring_inputs_2026-12-09.csv` | 1,366 | The seven scoring measures and monthly rent |
| `county_base_2026-12-09.csv` | 1,366 | Metro area, population and finance data status |
| `county_rent_monthly_long_2026-12-09.csv` | 95,471 | Rent charts and rent trends |

**Why they are excluded:** all three contain Zillow rent data or values derived from it,
and permission to redistribute that data is unresolved. Rent feeds the rent share
measure, so leaving the rent columns out would break the fit scores.

**How the app depends on them:** `arbitrage/data.py` loads all three.

- **Website:** without them, all six sections stop with a "No such file" error.
- **Tests:** most fail.

The app never reads `data_raw/`. Only the build scripts and some data tests do.

## Raw files

Everything in `data_raw/` is excluded except `manifest.csv`, which lists each file's
URL, download time, size, SHA-256 hash and row count.

| File in `data_raw/` | Source | Needed for |
|---|---|---|
| `zillow_zori_county_2026-11-03.csv` | Zillow Observed Rent Index | Rebuilding all three files. **Redistribution unresolved.** |
| `qcew_2025_annual_naics52_2026-12-09.csv` | Bureau of Labor Statistics | Finance pay and jobs |
| `co-est2024-alldata_2026-11-03.csv` | Census Bureau | Population and migration |
| `Unemployment2023_2026-11-03.xlsx` | USDA, from BLS | Unemployment |
| `list1_2023_2026-11-03.xlsx` | Census Bureau | Metro areas |
| `fema_disaster_declarations_2026-11-03.csv` | FEMA | Past disasters |
| `qcew_2025_annual_area05007_2026-12-09.csv` | Bureau of Labor Statistics | A one-time check of Benton County |
| `County_zori_uc_sfrcondomfr_sm_month_2026-10-26.csv` | Zillow Observed Rent Index | Not used. Identical to the Zillow file above. **Redistribution unresolved.** |
| The other five files in the manifest | Freddie Mac, FRED, HMDA | Not used by ARBITRAGE |

The other raw files are excluded because this project keeps all raw data out of the
repository. No redistribution problem is known for the government files.

## Restoring the data

**From a backup:** copy the `data_processed/` folder into the project.

**From the raw files:** put the first six files above in `data_raw/`, with the same names,
then run these in order:

```bash
python scripts/build_county_base.py
```
```bash
python scripts/build_rent_long.py
```
```bash
python scripts/build_scoring_inputs.py
```

On 2026-12-09 this reproduced all three processed files byte for byte. Publishers update
their files, so a new download may not match. Compare its hash with `manifest.csv`.

Then check the result. With every raw file in the manifest restored, all 116 tests should
pass:

```bash
python -m unittest
```

## Before making this repository public

Resolve Zillow's terms first. They affect more than the files above:

- The Market Screener's CSV download includes Zillow rents.
- `methodology.md` lists rents for 20 counties, and some tests quote individual rents.
- Git keeps old versions, so removing something later does not erase it from history.
