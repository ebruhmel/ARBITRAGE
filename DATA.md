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
Checked 2026-12-10. This is a student's reading, not legal advice.

**Instructor approval**
The course instructor approved loading the data directly from the course's public
repository or from Zillow (December 2026). That settles the method for this assignment. It
is not permission from Zillow, which owns the data.

**Confirmed by reading Zillow's own pages**
- Its [Terms of Use](https://www.zillow.com/corporate/terms-of-use/), updated October 28,
  2025, let people use its "Aggregate Data" for purposes such as market analysis, and show
  and share works derived from it, such as graphs. Every page showing it must credit
  "Data Provided by Zillow Group", without logos or any suggestion of a partnership
  (section 4.C). The January 2021 version said the same.
- Its [developer page](https://www.zillowgroup.com/developers/api/public-data/real-estate-metrics/)
  says its downloadable research metrics are free for public use, including by academics,
  with clear credit and subject to those terms.

**Assumed**
- That this rent file is "Aggregate Data". The terms define that as data on Zillow's
  "Local-Info Pages" and don't mention research downloads. If it isn't, section 4.C would
  require Zillow's approval to show it. The developer page is why we think it is allowed.
- That fit scores, rankings, charts and tables count as derived works.

**Unresolved**
- **The course repository's copy.** It has no license file, so we don't know whether Zillow
  permits that copy. We don't treat its being public as evidence that it does.
- **Publishing a dataset.** The terms don't clearly allow it, so we don't publish one.
- **Automated reading.** Section 5 bans automated queries of Zillow's services. The site
  doesn't contact Zillow, but the file came from there.
- **Links.** Section 5 also limits which websites may link to Zillow. The website has no such
  links. These documents do, to cite sources.

**What we do about it**
- No Zillow dataset is in this repository. `methodology.md` and some tests quote a small
  number of rounded rents.
- Downloads leave out rent, rent share and rent history. Table exports and copying are off
  (`disableDataExport` in `.streamlit/config.toml`).
- Every page of the site credits Zillow, without logos.

**What that doesn't prevent**
- Rents shown on screen reach the visitor's browser, so a determined person could copy them.
- Fit scores depend on rent share. Giving rent share all the weight shows the *order* of
  counties by rent share, though not the rents.

If Zillow objects, take the site down, then remove rents from it.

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
