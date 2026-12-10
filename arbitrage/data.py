"""Load the processed data the website will use."""
from pathlib import Path

import pandas as pd

PROCESSED = Path(__file__).resolve().parent.parent / "data_processed"
COUNTIES_FILE = PROCESSED / "county_scoring_inputs_2026-12-09.csv"
RENT_FILE = PROCESSED / "county_rent_monthly_long_2026-12-09.csv"
POPULATION_COVERED = "91.9%"   # share of 2024 U.S. residents; see data_notes.md


def load_counties() -> pd.DataFrame:
    """All 1,366 counties, including those that cannot be ranked."""
    table = pd.read_csv(COUNTIES_FILE, dtype={"fips": str})
    table["not_ranked_reason"] = table["not_ranked_reason"].fillna("")
    return table


def load_rent_history() -> pd.DataFrame:
    return pd.read_csv(RENT_FILE, dtype={"fips": str},
                       parse_dates=["month_end"])


def rent_series(history: pd.DataFrame, fips: str) -> pd.Series:
    """One county's rent on the FULL monthly calendar.

    Missing months are NaN, so a chart shows a gap. Draw it with
    connectgaps=False. Never fill or interpolate.
    """
    calendar = pd.date_range(history["month_end"].min(),
                             history["month_end"].max(), freq="ME")
    rows = history[history["fips"] == fips]
    return rows.set_index("month_end")["rent_zori"].reindex(calendar)


def load_profiles() -> pd.DataFrame:
    """Scoring inputs plus the descriptive fields county pages show."""
    extra = pd.read_csv(
        PROCESSED / "county_base_2026-12-09.csv", dtype={"fips": str},
        usecols=["fips", "zillow_metro", "cbsa_title", "popestimate2024",
                 "fin_status"])
    table = load_counties().merge(extra, on="fips", validate="1:1")
    table["metro"] = table["cbsa_title"].fillna(table["zillow_metro"])
    table["name"] = table["county"] + ", " + table["state"]
    table.loc[table["fips"] == "11001", "name"] = (
        "Washington, DC (District of Columbia)")
    return table
