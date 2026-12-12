# ARBITRAGE

**Where you live is an investment decision.**

A county-by-county relocation guide for young finance professionals.
Capstone project, Financial Data Analytics I.

**Live site:** https://arbitrage-finance.streamlit.app

Deployment notes are in [DEPLOY.md](DEPLOY.md).

Rent: Data Provided by Zillow Group. Rents are not stored here. The site reads them when
it starts, so it needs an internet connection. [DATA.md](DATA.md) explains why, including
what is unresolved about Zillow's terms.

## Run the website
Built and tested with Python 3.14.

```bash
pip install -r requirements.txt
```
```bash
streamlit run streamlit_app.py
```

## Sections
- **Investor Profile:** set priorities or start from an investor type, with a live pay-and-rent chart
- **Market Screener:** rankings, map, filters and download (without rents)
- **Head-to-Head:** compare two counties, with calculated findings
- **Wealth Lab:** hypothetical five-year savings simulation, with an optional labeled example
- **County Intelligence:** research any covered county
- **How This Works:** methodology, sources and limits

## Layout
| Path | Purpose |
|---|---|
| `streamlit_app.py` | Starts the site and its navigation |
| `views/` | One file per section |
| `arbitrage/ui.py`, `charts.py` | Visual style and charts |
| `arbitrage/state.py` | Saves preferences across sections |
| `arbitrage/insights.py` | Calculated findings, strengths and weaknesses |
| `arbitrage/wealth.py` | Wealth Lab calculations |
| `arbitrage/scoring.py` | Percentiles, weights, scores, rankings |
| `arbitrage/data.py` | Loads government data and rents |
| `arbitrage/describe.py` | Chart descriptions for screen readers |
| `DATA.md` | Where data comes from, and licensing |
| `DEPLOY.md` | Streamlit settings and checks |
| `data/` | Government data the website reads |
| `data_processed/` | Older processed files with rents. Not included |
| `data_raw/` | Original downloads. Not included, except `manifest.csv` |
| `scripts/` | Rebuild the data files |
| `tests/` | Automated tests |
| `methodology.md` | Formulas, rules, example and rankings |
| `data_notes.md` | Sources, dates and limitations |

## Run the tests
```bash
python -m unittest
```

## Rules for changing the website
| Rubric item | Build with |
|---|---|
| Customizable priorities and weights | `score_counties(counties, weights)`; show a message on `NoWeightsError` |
| Ranked county results | `rank_counties(scored, min_jobs)` |
| Two-county comparison | `pct_*` columns and `contributions()` |
| Visualizations | `rent_series()` with `connectgaps=False` |
| Methodology section | `methodology.md` and `FACTORS` descriptions |

- Score the full county table first, then filter. Never score a filtered table.
- Show `monthly_rent` wherever `rent_share` appears, and never add `rent_share` to
  `FACTORS`: it is context only (`RENT_SHARE`).
- Use the labels and descriptions in `FACTORS`.
- Show `ranking_status(county, min_jobs, weights)`, with the visitor's weights, on every
  county page.
- Cite "Data Provided by Zillow Group" on pages that show rent.
