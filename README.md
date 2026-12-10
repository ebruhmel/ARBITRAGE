# ARBITRAGE

**Where you live is an investment decision.**

A county-by-county relocation guide for young finance professionals.
Capstone project, Financial Data Analytics I.

Status: the website runs locally. It has not been published.

**The datasets are not in this repository, and the website needs them to run.** See
[DATA.md](DATA.md) to restore them.

## Run the website
Built and tested with Python 3.14. Restore the data first ([DATA.md](DATA.md)).

```bash
pip install -r requirements.txt
```
```bash
streamlit run streamlit_app.py
```

## Sections
- **Investor Profile:** set priorities or start from an investor type, with a live pay-and-rent chart
- **Market Screener:** rankings, map, filters and download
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
| `arbitrage/data.py` | Loads counties and rent history |
| `DATA.md` | Which datasets are excluded, why, and how to restore them |
| `data_processed/` | Files the website reads. Not included |
| `data_raw/` | Original downloads. Not included, except `manifest.csv` |
| `scripts/` | Rebuild the processed files |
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
- Show `monthly_rent` wherever `rent_share` appears.
- Use the labels and descriptions in `FACTORS`.
- Show `ranking_status()` on every county page.
- Cite "Data Provided by Zillow Group" on pages that show rent.
