# ARBITRAGE methodology

**Where you live is an investment decision.**

Approved 2026-12-09. Code: `arbitrage/scoring.py`. Data limits: `data_notes.md`.

## In plain language (text for the website)

> We evaluate each county against a reference population of 1,320 counties,
> including itself, on seven measures. Each measure becomes a score from 0 to 100:
> the closer to 100, the better the county ranks. We combine the seven using your
> priorities to get a fit score.
>
> Pay is the average for everyone in private finance and insurance, including
> executives. **It is not a starting salary.** It is counted where people work, not
> where they live. About 11.6% of U.S. private finance jobs are not assigned to any
> county, so local job counts may be low.
>
> Migration is net movement within the United States. Disaster counts show
> historical exposure and do not predict future risk. Some places, including
> Washington, DC, are not ranked because key data is unavailable. You can still
> look them up.

## The seven factors

| Factor | Default weight | Better | Meaning | Source and date | Counties with data |
|---|---|---|---|---|---|
| Average finance industry pay | 25 | Higher | Average annual pay across all private finance and insurance jobs, including senior staff and bonuses. Not a starting salary. | BLS QCEW, 2025 annual | 1,320 |
| Rent as a share of average finance pay | 25 | Lower | A year of typical asking rent divided by average finance pay. Not based on a starting salary. | Zillow ZORI, September 2026; BLS QCEW, 2025 annual | 1,320 |
| Finance employment | 20 | Higher | Average private finance and insurance jobs, counted where people work rather than where they live. | BLS QCEW, 2025 annual | 1,320 |
| Finance employment location quotient | 10 | Higher | Finance's share of local jobs divided by its share of U.S. jobs. Above 1.0 means finance is more concentrated here. | BLS QCEW, 2025 annual | 1,320 |
| Unemployment rate | 10 | Lower | Unemployed people as a percentage of the labor force. | BLS LAUS via USDA ERS, 2023 | 1,366 |
| Domestic net migration rate | 5 | Higher | Net movement of residents to and from other places in the United States, per 1,000 residents. It covers all residents, whatever their citizenship, and excludes international moves. | Census Vintage 2024, July 2023 to June 2024 | 1,358 |
| Historical natural disaster declarations | 5 | Lower | Federal major disaster declarations naming the county. This is historical exposure, not a prediction of future risk. | FEMA, January 7, 2015 to October 7, 2026 | 1,366 |

## Formulas

**Rent share** = monthly rent x 12 / average annual finance pay.

**Percentile** = (B + T / 2) / (N - 1) x 100
- N = 1,320, the counties with all seven measures, including the county itself.
- B = reference counties with a strictly worse value.
- T = other reference counties with the same value.

"Worse" is lower for pay, jobs, location quotient and migration, and higher for rent
share, unemployment and disasters.

**Fit score** = sum of (weight x percentile) / sum of weights.

## Rules
- **Fixed reference population.** Always the same 1,320 counties. Filters change which
  counties are listed, never a score. Changing weights does change scores.
- **Minimum finance jobs.** 250 by default, adjustable, and inclusive. It leaves
  1,088 counties. Smaller ones stay in the data.
- **Missing or withheld data.** A county needs all seven measures to be scored, even if
  a weight is zero. Nothing is estimated. 46 counties are not ranked: 38 where BLS
  withholds finance data (including DC) and Connecticut's 8.
- **Ties.** Equal values share a percentile and equal scores share a rank. Scores are
  compared at 9 decimals.
- **Weights.** Must be zero or more, and are scaled to total 100%. If all are zero, no
  score is shown.
- **Short rent history.** Flagged under 12 months: 148 of the 1,088 listed counties.
- **Own salary.** Rent against a visitor's own expected salary is for the Wealth Lab
  only and never enters the fit score.

## Natural disaster criteria
Count distinct FEMA disaster numbers where all of these hold:
1. The declaration type is DR (major disaster). EM and FM declarations do not count.
2. It names a specific county (county code is not 000).
3. The incident type is not "Biological" (COVID-19).

Included types: Coastal Storm, Dam/Levee Break, Earthquake, Fire, Flood, Hurricane,
Mud/Landslide, Other, Severe Ice Storm, Severe Storm, Snowstorm, Straight-Line Winds,
Tornado, Tropical Depression, Tropical Storm, Typhoon, Volcanic Eruption, Winter Storm.
"Dam/Levee Break" and "Other" are one declaration each (4547 and 4608), and their FEMA
titles describe storms, flooding and wind. Counted declarations run from 2015-01-07 to
2026-10-07. Another 61 disasters were recorded only under statewide or tribal codes
and cannot be assigned to a county. A new incident type stops the data build.

## Worked example: Benton County, Arkansas (05007)

Rent: Data Provided by Zillow Group.

| Factor | Raw value | Percentile | Weight | Points |
|---|---|---|---|---|
| Average finance industry pay | $96,387 | 71.3 | 25% | 17.83 |
| Rent as a share of average finance pay | 20.0% (monthly rent $1,607) | 55.5 | 25% | 13.87 |
| Finance employment | 3,056 | 80.4 | 20% | 16.07 |
| Finance employment location quotient | 0.50 | 43.4 | 10% | 4.34 |
| Unemployment rate | 2.4% | 91.5 | 10% | 9.15 |
| Domestic net migration rate | +18.0 per 1,000 | 91.4 | 5% | 4.57 |
| Historical natural disaster declarations | 3 | 41.5 | 5% | 2.08 |
| **Fit score** | | | | **67.9** |

Rank: 255 of 1,088.

## Preliminary top 20 (default weights, 250-job minimum)

Rent: Data Provided by Zillow Group.

| Rank | FIPS | County | Score | Avg. finance pay | Monthly rent | Rent share | Domestic migration per 1,000 |
|---|---|---|---|---|---|---|---|
| 1 | 27053 | Hennepin County, MN | 91.2 | $167,551 | $1,784 | 12.8% | -3.6 |
| 2 | 37119 | Mecklenburg County, NC | 89.4 | $173,895 | $1,732 | 12.0% | +2.0 |
| 3 | 19049 | Dallas County, IA | 89.1 | $129,124 | $1,563 | 14.5% | +18.3 |
| 4 | 42091 | Montgomery County, PA | 88.7 | $173,848 | $2,073 | 14.3% | +1.3 |
| 5 | 01073 | Jefferson County, AL | 88.5 | $129,360 | $1,339 | 12.4% | -2.9 |
| 6 | 42029 | Chester County, PA | 88.1 | $176,624 | $2,242 | 15.2% | -0.4 |
| 7 | 08031 | Denver County, CO | 87.9 | $185,543 | $1,867 | 12.1% | -2.9 |
| 8 | 37183 | Wake County, NC | 87.7 | $134,895 | $1,659 | 14.8% | +8.1 |
| 9 | 39041 | Delaware County, OH | 87.5 | $136,638 | $1,656 | 14.5% | +11.9 |
| 10 | 25025 | Suffolk County, MA | 87.1 | $316,648 | $3,190 | 12.1% | -13.9 |
| 11 | 19153 | Polk County, IA | 87.0 | $126,764 | $1,220 | 11.6% | +2.4 |
| 12 | 24510 | Baltimore City, MD | 86.8 | $222,063 | $1,764 | 9.5% | -5.8 |
| 13 | 24031 | Montgomery County, MD | 86.6 | $187,878 | $2,283 | 14.6% | -8.7 |
| 14 | 20091 | Johnson County, KS | 86.5 | $135,062 | $1,760 | 15.6% | -1.7 |
| 15 | 24005 | Baltimore County, MD | 86.5 | $138,390 | $1,731 | 15.0% | -3.4 |
| 16 | 51059 | Fairfax County, VA | 86.4 | $187,393 | $2,507 | 16.1% | -7.2 |
| 17 | 51760 | Richmond City, VA | 86.4 | $166,222 | $1,604 | 11.6% | +1.5 |
| 18 | 12086 | Miami-Dade County, FL | 86.0 | $213,240 | $2,789 | 15.7% | -24.0 |
| 19 | 46083 | Lincoln County, SD | 85.9 | $111,458 | $1,351 | 14.5% | +24.6 |
| 20 | 42003 | Allegheny County, PA | 85.9 | $130,007 | $1,504 | 13.9% | -4.2 |

## Known limitations
- **Overlap.** The four finance factors carry 80% of the weight, and pay counts twice:
  alone and inside rent share.
- **High pay can hide high rent.** Manhattan's rent share looks low because average pay
  there includes very high earners. Always show the dollar rent beside it.
- **Domestic migration has a small effect at 5%.** 12 of the top 20 lost residents to the
  rest of the country.
- **Small score gaps mean little.** 20th place scores 85.9 and 30th scores 85.3.
- **Dates differ,** from 2023 unemployment to September 2026 rent.
- **Rent** is typical asking rent, not the price of a one-bedroom.
