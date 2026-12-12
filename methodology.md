# ARBITRAGE methodology

**Where you live is an investment decision.**

Approved 2026-12-09; revised 2026-12-11 after instructor review (see
"Changes after review" at the end). Code: `arbitrage/scoring.py`. Data limits: `data_notes.md`.

## In plain language

> We score each county on seven measures. On each one, a county is compared with
> every covered county that reports that measure, including itself, and gets a score
> from 0 to 100: the closer to 100, the better it ranks. We combine the measures you
> weight above zero to get a fit score.
>
> Pay is the average for everyone in private finance and insurance, including
> executives. **It is not a starting salary.** It is counted where people work, not
> where they live. About 11.6% of U.S. private finance jobs are not assigned to any
> county, so local job counts may be low.
>
> Migration is net movement within the United States. Disaster counts show
> historical exposure and do not predict future risk. Some places, including
> Washington, DC, lack finance data. They get no fit score while a finance measure is
> weighted above zero, and nothing is estimated. You can still look them up.

## The seven factors

| Factor | Default weight | Better | Meaning | Source and date | Counties with data (N) |
|---|---|---|---|---|---|
| Average finance industry pay | 25 | Higher | Average annual pay across all private finance and insurance jobs, including senior staff and bonuses. Not a starting salary. | BLS QCEW, 2025 annual | 1,320 |
| Monthly asking rent | 25 | Lower | Zillow's typical asking rent for the county, in dollars a month. Scored on its own, not against pay. | Zillow ZORI, September 2026 | 1,366 |
| Finance employment | 20 | Higher | Average private finance and insurance jobs, counted where people work rather than where they live. | BLS QCEW, 2025 annual | 1,320 |
| Finance employment location quotient | 10 | Higher | Finance's share of local jobs divided by its share of U.S. jobs. Above 1.0 means finance is more concentrated here. | BLS QCEW, 2025 annual | 1,320 |
| Unemployment rate | 10 | Lower | Unemployed people as a percentage of the labor force. | BLS LAUS via USDA ERS, 2023 | 1,366 |
| Domestic net migration rate | 5 | Higher | Net movement of residents to and from other places in the United States, per 1,000 residents. It covers all residents, whatever their citizenship, and excludes international moves. | Census Vintage 2024, July 2023 to June 2024 | 1,358 |
| Historical natural disaster declarations | 5 | Lower | Federal major disaster declarations naming the county. This is historical exposure, not a prediction of future risk. | FEMA, January 7, 2015 to October 7, 2026 | 1,366 |

## Formulas

**Percentile** = (B + T / 2) / (N - 1) x 100
- N = the factor's reference population: every one of the 1,366 covered counties that
  reports the factor, including the county itself. N is in the table above: 1,320 for
  the three finance factors, 1,358 for migration and 1,366 for the rest.
- B = reference counties with a strictly worse value.
- T = other reference counties with the same value.

"Worse" is lower for pay, jobs, location quotient and migration, and higher for
monthly rent, unemployment and disasters.

**Fit score** = sum of (weight x percentile) / sum of weights, over the factors
weighted above zero.

**Rent share** = monthly rent x 12 / average annual finance pay. Shown for context on
some pages and filterable in the Market Screener. **It is not part of the fit score,**
so finance pay is counted once.

## Rules
- **Fixed reference populations.** Each factor's N depends only on the data, never on
  weights or filters. Filters change which counties are listed, never a percentile or
  a score. Changing weights changes fit scores, but not percentiles.
- **Minimum finance jobs.** 250 by default, adjustable, and inclusive. It leaves
  1,088 counties. Smaller ones stay in the data. While the minimum is above 0, a county
  whose finance job count is withheld or unmatched is hidden too, with that reason,
  because it can't be checked. At 0 it is listed if it has a score.
- **Missing or withheld data.** A county needs data for every factor weighted above
  zero, and only those. Nothing is estimated. With the default weights, 1,320 counties
  are scored and 46 are not: 38 where BLS withholds finance data (including DC) and
  Connecticut's 8 (no finance or migration match). Set pay, jobs and location quotient
  to 0 and the 38 can be scored; set migration to 0 as well and so can Connecticut.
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
| Monthly asking rent | $1,607 (rent share 20.0%, not scored) | 41.6 | 25% | 10.40 |
| Finance employment | 3,056 | 80.4 | 20% | 16.07 |
| Finance employment location quotient | 0.50 | 43.4 | 10% | 4.34 |
| Unemployment rate | 2.4% | 91.6 | 10% | 9.16 |
| Domestic net migration rate | +18.0 per 1,000 | 91.3 | 5% | 4.57 |
| Historical natural disaster declarations | 3 | 41.7 | 5% | 2.09 |
| **Fit score** | | | | **67.9** |

Rank: 197 of 1,088.

Pay: 940 of the 1,320 counties with pay data have lower pay and 1 ties, so
(940 + 0.5) / 1,319 x 100 = 71.3. Rent: 568 of the 1,366 counties with rent data have
higher rent and none tie, so 568 / 1,365 x 100 = 41.6.

## Top 20 (default weights, 250-job minimum)

Rent: Data Provided by Zillow Group.

| Rank | FIPS | County | Score | Avg. finance pay | Monthly rent | Rent share | Domestic migration per 1,000 |
|---|---|---|---|---|---|---|---|
| 1 | 19153 | Polk County, IA | 81.6 | $126,764 | $1,220 | 11.6% | +2.4 |
| 2 | 01073 | Jefferson County, AL | 80.6 | $129,360 | $1,339 | 12.4% | -2.9 |
| 3 | 38017 | Cass County, ND | 79.8 | $98,908 | $1,107 | 13.4% | -2.8 |
| 4 | 46083 | Lincoln County, SD | 79.7 | $111,458 | $1,351 | 14.5% | +24.6 |
| 5 | 46099 | Minnehaha County, SD | 79.4 | $101,927 | $1,229 | 14.5% | +1.5 |
| 6 | 55009 | Brown County, WI | 79.4 | $95,454 | $1,125 | 14.1% | +0.9 |
| 7 | 20177 | Shawnee County, KS | 78.5 | $102,715 | $1,251 | 14.6% | +0.3 |
| 8 | 19049 | Dallas County, IA | 78.2 | $129,124 | $1,563 | 14.5% | +18.3 |
| 9 | 55073 | Marathon County, WI | 77.4 | $89,393 | $975 | 13.1% | -1.1 |
| 10 | 55117 | Sheboygan County, WI | 77.3 | $112,013 | $1,344 | 14.4% | -0.7 |
| 11 | 55087 | Outagamie County, WI | 76.6 | $99,648 | $1,224 | 14.7% | +2.5 |
| 12 | 27145 | Stearns County, MN | 76.0 | $104,666 | $1,259 | 14.4% | -3.0 |
| 13 | 19061 | Dubuque County, IA | 76.0 | $92,404 | $1,063 | 13.8% | -0.7 |
| 14 | 39153 | Summit County, OH | 75.8 | $115,139 | $1,270 | 13.2% | -0.0 |
| 15 | 17113 | McLean County, IL | 75.8 | $116,974 | $1,292 | 13.3% | -6.1 |
| 16 | 31055 | Douglas County, NE | 75.7 | $116,206 | $1,381 | 14.3% | -1.8 |
| 17 | 55139 | Winnebago County, WI | 75.5 | $97,858 | $1,278 | 15.7% | +4.6 |
| 18 | 42003 | Allegheny County, PA | 75.3 | $130,007 | $1,504 | 13.9% | -4.2 |
| 19 | 18003 | Allen County, IN | 75.3 | $97,092 | $1,265 | 15.6% | +1.5 |
| 20 | 05119 | Pulaski County, AR | 75.2 | $102,310 | $1,185 | 13.9% | -3.5 |

## Known limitations
- **Overlap.** The three finance factors carry 55% of the default weight, and larger
  finance markets tend to do well on all three.
- **Rent is in dollars, not adjusted for pay.** A high-rent county with very high pay
  scores low on rent and high on pay. Rent share is shown for context only; Manhattan's
  looks low because average pay there includes very high earners.
- **Domestic migration has a small effect at 5%.** 11 of the top 20 lost residents to the
  rest of the country.
- **Small score gaps mean little.** 20th place scores 75.2 and 30th scores 74.7.
- **Dates differ,** from 2023 unemployment to September 2026 rent.
- **Rent** is typical asking rent, not the price of a one-bedroom.

## Changes after review (2026-12-11)
Made on the instructor's suggestions. The version before them is tagged
`v1.0-deployed` in the repository.
1. **Monthly asking rent replaced rent share as a factor** (same 25% default weight,
   lower is better). Rent share divided rent by average finance pay, so pay counted
   twice. Rent share is still shown for context.
2. **Only weighted factors are required.** Before, a county needed all seven even at
   weight 0, and every factor used the same 1,320 counties as N. Now each factor has
   its own fixed N, and a county missing a factor weighted 0 can still be scored. A
   missing finance job count is handled explicitly under the job minimum.
3. **State filter.** The Market Screener already had one, in its first row of filters.
   Tests now check that it narrows both the ranked table and the map.

Effect with the default weights: still 1,320 scored and 1,088 ranked, but the order
changed. Benton went from 67.9 (rank 255) to 64.5 (rank 197). Hennepin County, MN, the
old first place, is now 35th; Polk County, IA is first.
