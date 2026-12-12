# ARBITRAGE data notes (written 2026-12-09, corrected 2026-12-09)

Tagline: "Where you live is an investment decision."
Scope: data preparation, scoring engine (see methodology.md) and website. The map's
county outlines load in the visitor's browser from Plotly's public datasets on GitHub.
They are not stored in this project.

## Files added on 2026-12-09
| File | Source URL | Pulled | Rows | Notes |
|---|---|---|---|---|
| data_raw/qcew_2025_annual_naics52_2026-12-09.csv | https://data.bls.gov/cew/data/api/2025/a/industry/52.csv | 2026-12-09 21:26 CST | 4,204 | BLS QCEW, 2025 annual averages, NAICS 52 Finance and Insurance, all areas. File last modified by BLS on 2026-08-21. |
| data_raw/qcew_2025_annual_area05007_2026-12-09.csv | https://data.bls.gov/cew/data/api/2025/a/area/05007.csv | 2026-12-09 21:26 CST | 1,626 | Same BLS survey, sliced by area instead of industry. Used only to cross-check Benton County, AR. |
| data/county_government_2026-12-09.csv | built by scripts/build_government_data.py | 2026-12-09 | 3,152 | Government data for every county. The website reads this file and loads rents separately; see DATA.md. |
| data_processed/county_base_2026-12-09.csv | built by scripts/build_county_base.py | 2026-12-09 | 1,366 | One row per Zillow county. Derived, not raw. |
| data_processed/county_rent_monthly_long_2026-12-09.csv | built by scripts/build_rent_long.py | 2026-12-09 | 95,471 | One row per county per month. Missing months are left out. |
| data_processed/county_scoring_inputs_2026-12-09.csv | built by scripts/build_scoring_inputs.py | 2026-12-09 | 1,366 | The original scoring inputs, with rent share as a factor (since 2026-12-11 the site scores monthly rent and shows rent share only for context). Adds domestic net migration (Census RDOMESTICMIG2024) and natural disasters without COVID-19. |

Why 2025: the 2026 annual file returns "not found" (HTTP 404). 2025 is the latest
complete annual year BLS has published. All rows are year 2025, quarter "A" (annual).

## What QCEW measures
Every establishment covered by state unemployment insurance reports employment and
wages. "Average annual pay" is total wages divided by average employment in the
industry and county. It is the average over everyone in the finance and insurance
industry, from tellers and claims clerks to senior executives and bonus earners.
It is NOT an entry-level salary and must not be labelled one.

QCEW counts jobs and wages by WORKPLACE location: the county where the
establishment operates, not where the worker lives and not where the employer is
registered. Commuters count in the county they work in, so high pay in a county
does not mean its residents earn that pay.

## Ownership categories (own_code)
1 = federal government, 2 = state government, 3 = local government, 5 = private.
The file has no "all ownerships" total row, so adding ownership categories is the
only way to double count. The prepared table uses private ownership (5) only:
- US finance and insurance employment, all ownerships: 6,352,920. Private is
  6,316,381 (99.4%); federal, state and local together are 36,539.
- The private county rows sum to 99.6% of the private state rows, so counties are not
  double counted. This is a rough check: both sums include suppressed rows shown as 0
  (for states: AK, DC, SD, VT, WY) and "undefined county" rows.

## Disclosure flags and missing values
- disclosure_code "N" means BLS hid the values to protect confidentiality. In the raw
  file those rows show 0 for employment and pay. A zero there is NOT a real zero.
  The prepared table blanks them and sets fin_status = "suppressed".
- 12 rows (government ownerships) have valid flags but zero employment or pay;
  they are excluded from the private-only table. No private rows had that problem.
- Area codes ending in 999 ("undefined county", 116 rows) and territories
  (PR, VI, GU, AS, MP: 85 rows) are not in the Zillow county list and are dropped
  by the join. The private 999 rows hold 733,673 jobs, 11.6% of US private finance
  employment, that BLS does not assign to any county.
- Nothing was imputed or filled in.

## Join results (Zillow county list = 1,366 counties)
- fin_status ok: 1,320. suppressed: 38. no QCEW row: 8 (all Connecticut).
- Connecticut (decision 2026-12-09: leave blank, flagged in the data_flag column): since 2022 the Census population file and BLS QCEW use nine planning
  regions (09110 to 09190). Zillow, FEMA and USDA still use the eight old counties
  (09001 to 09015). Those cannot be matched without a crosswalk, and splitting
  planning-region wages across old counties would be a guess. Left blank.
  USDA is mixed: unemployment is on the old counties, income and the metro code are on
  the planning regions. The metro list also uses planning regions, so Connecticut's
  metro fields are blank too. Blank there does not mean rural.
- For reference only, the highest average private finance pay in the raw QCEW file,
  $469,626, belongs to the Western Connecticut planning region (09190). It is not in
  the joined table.

## Ranking eligibility and Washington, DC
- A county needs data for every factor weighted above zero. With any finance factor
  weighted, at most 1,320 of 1,366 can be scored. The 38 suppressed counties and
  Connecticut's 8 are shown with the data they do have, and get an overall score only
  when the factors they lack are weighted zero. Nothing is estimated. (Before the
  2026-12-11 revision, all seven factors were required even at weight zero.)
- Washington, DC (11001; 702,250 people) is one of the 38. BLS reports 1,889 private
  finance establishments there but withholds jobs and pay, at both the county and the
  state level. DC therefore has no score while any finance factor is weighted, and is
  hidden whenever the finance-jobs minimum is above 0, because its job count can't be
  checked. The site must say BLS withheld the data, not that DC scored badly.
- DC's federal finance row (2,560 jobs) is published, but it is a different ownership
  category and must not stand in for private pay. No withheld value is estimated.

## Population coverage
All figures use 2024 Census estimates. Connecticut's 3,675,069 people are counted in
the Zillow total because its eight old counties cover the whole state.
| Measure | Numerator | Denominator | Share |
|---|---|---|---|
| Usable finance data, of Zillow counties | 305,192,774 (1,320 counties) | 312,414,784 (all 1,366 Zillow counties) | 97.7% |
| Usable finance data, of the US | 305,192,774 | 340,110,988 (50 states and DC) | 89.7% |
| Zillow counties, of the US | 312,414,784 | 340,110,988 | 91.9% |

## Benton County, Arkansas (FIPS 05007) verification
Pay, employment and establishments agree across the two
BLS slices; Zillow, Census, USDA and CBSA all identify 05007 as Benton County. HMDA
uses the code 05007 but has no county name.

## Limitations
1. Average pay, not entry-level pay. It is pulled up by senior roles and bonuses.
2. Some counties (38 here) are suppressed. Most are smaller (median population 50,742
   vs 86,816), but 11 have over 100,000 people, including Washington, DC. The missing
   values are not random.
3. Small employment counts give noisy averages: 41 counties have under 100
   finance workers and 9 have under 50.
4. Pay is counted by workplace location, not by where employees live. A headquarters
   or trading hub can raise a county's average far above what its residents earn.
5. Rent (Zillow, through 2026-09) is newer than income (2022), unemployment (2023)
   and population (2024). Mixed vintages.
6. Zillow covers 1,366 counties, 91.9% of the U.S. population. Rural counties
   are underrepresented. Only 600 of them have rent back to 2021-09.
7. Rent is for renting. There is no county home-price series yet; Zillow home values
   were deliberately not pulled.
8. FEMA counts declarations, not damage. The file's declarations run from 2015-01-07
   to 2026-10-17. The major-disaster (DR) declarations used in the county counts run
   from 2015-01-07 to 2026-10-07. Every county's count includes one COVID-19 declaration
   (so the minimum is 1, and 200 counties have no other). Statewide and tribal rows
   (county code 000) are left out.
9. Connecticut (8 counties) is missing the QCEW, population, income and metro values.
10. The joined table's migration columns are TOTAL net migration. Scoring uses domestic
    net migration instead: movement within the United States by all residents.
11. 307 of the 1,320 usable counties have under 12 months of rent history.

## Rent file provenance
The processed tables use data_raw/zillow_zori_county_2026-11-03.csv, pulled from the
GitHub URL in manifest.csv, and the website reads the same file from there. The
repository's README describes it as public data files for a University of Arkansas
course, and it has no license file. Its copy is not evidence that Zillow permits
redistribution; see DATA.md. The file has the same SHA-256 hash as the one pulled
directly from Zillow on 2026-10-26, so the publisher to cite is Zillow.

## Attribution
Bureau of Labor Statistics, Quarterly Census of Employment and Wages (public
domain; cite BLS). Zillow Observed Rent Index: "Data Provided by Zillow Group".
Census Bureau population estimates and CBSA delineation, USDA ERS unemployment and
income (LAUS and SAIPE), FEMA OpenFEMA disaster declarations: U.S. government data.
