# Data: what is here, what is not, and why

A fresh copy of this repository runs without adding any files. It needs an internet
connection, because rents load when the site starts.

## The two sources

| Source | Where it lives | Holds |
|---|---|---|
| Government data | `data/county_government_2026-12-09.csv`, in this repository | 3,152 counties: finance pay and jobs (BLS), unemployment (BLS via USDA), migration and population (Census), metro areas (Census), disasters (FEMA) |
| Zillow rents | Not in this repository. Read at startup from the course's public data repository | 1,366 counties, January 2015 to September 2026 |

Rent credit: **Data Provided by Zillow Group.**

`arbitrage/data.py` joins them by FIPS code. The site covers the 1,366 counties with
Zillow rent.

## How rents load
- **Pinned:** the address names one exact version (a Git commit), so later updates to the
  course repository don't change our numbers.
- **Verified:** the file's SHA-256 hash must match the one in `arbitrage/data.py`. If it
  doesn't, the site refuses the file. The hash also matches the copy we pulled from
  Zillow's own address on 2026-10-26.
- **Cached:** it downloads once and stays in memory. It is never saved to disk.
- **If it fails:** three tries, then a message with a Try again button. Rents are never
  estimated or replaced.

## Licensing: what we know and don't know
Checked 2026-12-09. This is a student's reading, not legal advice.

**Confirmed by reading Zillow's own pages**
- Its [developer page](https://www.zillowgroup.com/developers/api/public-data/real-estate-metrics/)
  says its downloadable research metrics are free for public use, including by academics,
  with clear credit and subject to its Terms of Use.
- Its [January 2021 Terms of Use](https://wp-tid.zillowstatic.com/bedrock/app/uploads/sites/21/2022/09/Zillow-Terms-of-Use-Jan-2021.pdf),
  section 4.C, allow showing and distributing works derived from its "Aggregate Data", such as
  graphs, with credit on every page and no logos. Section 5 bans automated queries of its
  services and general redistribution.

**Assumed**
- That the rent file counts as "Aggregate Data". The terms define that as data on Zillow's
  Local-Info Pages and don't mention this file.
- That the 2021 wording still applies. We could not read the
  [current terms](https://www.zillow.com/corporate/terms-of-use/), because Zillow's site
  blocks automated access. Someone should read them in a browser.
- That fit scores, rankings and charts count as derived works.

**Unresolved**
- **The course repository is not evidence of permission.** It holds a copy of Zillow's file
  and has no license file. Reading a file from there doesn't settle whether Zillow allows
  that copy, or our use of it.
- Whether Zillow allows publishing a joined dataset. We avoid this by not publishing one.
- Whether automated reading of the file is allowed. The ban covers Zillow's services, and we
  don't contact them, but the data is Zillow's.

**What we do about it**
- No Zillow dataset is in this repository. `methodology.md`, tests and code comments quote
  a small number of rents.
- Downloads leave out rent, rent share and rent history. Table exports and copying are off
  (`disableDataExport` in `.streamlit/config.toml`).
- Every page credits Zillow, without logos.

**What that doesn't prevent**
- Rents shown on screen reach the visitor's browser, so a determined person could copy them.
- Fit scores depend on rent share. Giving rent share all the weight shows the *order* of
  counties by rent share, though not the rents.

If Zillow or the instructor objects, take the site down, then remove rents from it.

## Files kept only on the author's computer

| Folder | Holds | Why it is excluded |
|---|---|---|
| `data_raw/` | Original downloads, listed in `manifest.csv` | Project rule: raw data stays out. Includes Zillow files |
| `data_processed/` | Three older processed files with rents | Contain Zillow data. The site no longer reads them |

## Rebuilding the government file
Needs these in `data_raw/`: the BLS `qcew_2025_annual_naics52`, Census `co-est2024-alldata`
and `list1_2023`, USDA `Unemployment2023` and FEMA `fema_disaster_declarations` files, named
as in `manifest.csv`. Publishers revise files, so check the hashes.

```bash
python -m scripts.build_government_data
```

The other scripts in `scripts/` built the three older processed files. Some tests use those
files to confirm nothing changed, and skip when they are absent.
