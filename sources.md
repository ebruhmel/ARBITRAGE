# Sources considered at the start

This is early research, and the website does not use every source here. See
[DATA.md](DATA.md) for the ones it does.

Research question: where in the United States is a home still affordable on a
finance salary, and what does it cost to live there?

Checked on 2026-10-26. Some sites block automated access: Zillow's pages, BLS's
pages, and HUD's pages either refused the request or returned an empty page, so
for those I checked the details through search results or through the files
themselves, as noted below. Confirm each source in a browser before relying on
it.

## Pay (what a finance worker earns)

### 1. Occupational Employment and Wage Statistics (OEWS)
- **Publisher:** U.S. Bureau of Labor Statistics
- **One row:** one occupation in one area (nation, state, or metro/nonmetro
  area), with employment and wage percentiles. Finance occupations include
  financial and investment analysts and financial managers.
- **Years:** annual May estimates from 2003 to 2025 (metro areas only for
  2003–2005), plus older national files for 1997–2002.
- **Link:** https://www.bls.gov/oes/tables.htm (metro file for May 2025:
  oesm25ma.zip)
- **License / terms:** public domain; BLS asks to be cited as the source
  (https://www.bls.gov/opub/copyright-information.htm).

### 2. Quarterly Census of Employment and Wages (QCEW)
- **Publisher:** U.S. Bureau of Labor Statistics
- **One row:** one area × industry (NAICS) × ownership × period, with
  establishments, employment, and average pay. NAICS 52 is finance and
  insurance.
- **Years:** quarterly files 1990–2026; annual averages 1990–2025.
- **Link:** https://www.bls.gov/cew/downloadable-data-files.htm
- **License / terms:** public domain; cite BLS (same policy as above).

## Home prices and rents

### 3. Zillow Home Value Index (ZHVI)
- **Publisher:** Zillow Research
- **One row:** one region (state, metro, county, city, ZIP code, or
  neighborhood), with one column per month holding the typical home value.
- **Years:** January 2000 to present, monthly (start confirmed from the county
  file's header).
- **Link:** https://www.zillow.com/research/data/ (example file:
  https://files.zillowstatic.com/research/public_csvs/zhvi/County_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv)
- **License / terms:** Zillow Terms of Use
  (https://www.zillow.com/corporate/terms-of-use/). Aggregate data may be used for non-personal purposes such as market
  analysis, and every page that shows it must cite Zillow ("Data Provided by
  Zillow Group") without using Zillow logos. [DATA.md](DATA.md) explains
  what is still unclear.

### 4. Zillow Observed Rent Index (ZORI)
- **Publisher:** Zillow Research
- **One row:** one region, with one column per month holding the typical
  market asking rent.
- **Years:** January 2015 to present, monthly (start confirmed from the county
  file's header).
- **Link:** https://www.zillow.com/research/data/ (example file:
  https://files.zillowstatic.com/research/public_csvs/zori/County_zori_uc_sfrcondomfr_sm_month.csv)
- **License / terms:** same Zillow Terms of Use as ZHVI.

### 5. FHFA House Price Index (HPI)
- **Publisher:** Federal Housing Finance Agency
- **One row:** one geography × period (U.S., census division, state, metro,
  county, 3- or 5-digit ZIP code, or census tract), with an index value.
- **Years:** U.S. expanded-data index from 1975 Q1; monthly purchase-only
  indexes from January 1991; annual county, ZIP, and tract files. FHFA's
  datasets page does not list start years for each file.
- **Link:** https://www.fhfa.gov/data/hpi/datasets
- **License / terms:** U.S. government work, so not under copyright. The
  page has no separate license.

### 6. American Community Survey (ACS) 5-year estimates
- **Publisher:** U.S. Census Bureau
- **One row:** one geography (state, county, place, ZIP Code Tabulation Area,
  or tract), with estimates such as median home value (table B25077), median
  gross rent (B25064), and median real estate taxes (B25103).
- **Years:** 5-year releases from 2005–2009 through 2020–2024.
- **Link:** https://www.census.gov/programs-surveys/acs/data.html (example
  table: https://data.census.gov/table/ACSDT5Y2024.B25077)
- **License / terms:** U.S. government work, so not under copyright. Users
  of the API must show "This product uses the Census Bureau Data API but is
  not endorsed or certified by the Census Bureau"
  (https://www.census.gov/data/developers/about/terms-of-service.html).

### 7. Fair Market Rents (FMR)
- **Publisher:** U.S. Department of Housing and Urban Development (HUD
  USER)
- **One row:** one FMR area or county, with rents for units from studio
  through four bedrooms (Small Area FMRs give one row per ZIP code).
- **Years:** history file covers FY1983 to present; FMRs are set at the
  40th percentile of rents since 1995 and the 45th before that.
- **Link:** https://www.huduser.gov/portal/datasets/fmr.html
- **License / terms:** U.S. government work, so not under copyright. HUD
  returned an empty page to automated requests, so I could not read the
  current fiscal-year list or any terms text.

## Cost of borrowing and cost of living

### 8. Primary Mortgage Market Survey (PMMS)
- **Publisher:** Freddie Mac
- **One row:** one week, with the average 30-year fixed rate (and the 15-year
  fixed rate from 1991).
- **Years:** April 1971 to present, weekly.
- **Link:** https://www.freddiemac.com/pmms (download: "Download Rates Since
  1971," historicalweeklydata.xlsx)
- **License / terms:** the page says the information "may be used with
  proper attribution" and must not be altered. Freddie Mac's general Terms of
  Use also apply.

### 9. Regional Price Parities (RPP)
- **Publisher:** U.S. Bureau of Economic Analysis
- **One row:** one state or metro area × year, with price levels relative to
  the U.S. average (100), overall and for housing (rents) and goods.
- **Years:** the latest release (February 19, 2026) covers data through 2024;
  BEA's page does not state the first year.
- **Link:** https://www.bea.gov/data/prices-inflation/regional-price-parities-state-and-metro-area
  (bulk files: https://apps.bea.gov/regional/downloadzip.htm)
- **License / terms:** U.S. government work, so not under copyright. BEA asks
  for a citation (https://www.bea.gov/help/guidelines-for-citing-bea).

### 10. Consumer Price Index (CPI-U), metro areas
- **Publisher:** U.S. Bureau of Labor Statistics
- **One row:** one series × year × period (month, or every other month for most
  metros), with an index value. The series list, `cu.series`, maps each ID to
  its area and item, including shelter.
- **Years:** start dates vary by series (listed in `cu.series`); updated
  monthly.
- **Link:** https://www.bls.gov/cpi/data.htm (bulk files:
  https://download.bls.gov/pub/time.series/cu/)
- **License / terms:** public domain; cite BLS.
- **Note:** metro CPIs show how prices change over time inside one place.
  They cannot be used to compare price levels between places. Use RPP (item 9)
  for that.
