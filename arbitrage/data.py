"""Load the website's data.

Two sources, joined by FIPS code:
- Government data, saved in this project.
- Zillow rents, read when the site starts and never saved here. DATA.md
  explains why.
"""
from functools import lru_cache
import hashlib
from http.client import HTTPException
import io
from pathlib import Path
import time
from urllib.request import urlopen

import pandas as pd

GOVERNMENT_FILE = (Path(__file__).resolve().parent.parent / "data"
                   / "county_government_2026-12-09.csv")
# One exact version of the course's copy of the Zillow Observed Rent Index.
RENT_URL = ("https://raw.githubusercontent.com/canpacheco/fda-data/"
            "042a07d8382e2f983f55f885f8f46ca0f8f1442c/"
            "snapshots/2026-10-26/zillow_zori_county.csv")
RENT_SHA256 = "442af9aed410fd1edc0aed268c753facdd6e9a1af48ddaae45dde396fd315127"
RENT_MAX_BYTES = 10_000_000      # the real file is about 2 million
LATEST_MONTH = "2026-09-30"
POPULATION_COVERED = "91.9%"   # share of 2024 U.S. residents; see data_notes.md


class RentDataError(Exception):
    """The rent file could not be loaded. The message is safe to show."""


def _download(attempts: int = 3, wait: float = 1.0) -> bytes:
    for attempt in range(1, attempts + 1):
        try:
            with urlopen(RENT_URL, timeout=15) as response:
                return response.read(RENT_MAX_BYTES + 1)
        except (OSError, HTTPException) as error:    # offline, slow or refused
            if attempt == attempts:
                raise RentDataError(
                    "We couldn't reach the source of our rent data.") from error
            time.sleep(wait)


def _verify(content: bytes) -> bytes:
    """Refuse anything but the exact file this site was tested with."""
    if hashlib.sha256(content).hexdigest() != RENT_SHA256:
        raise RentDataError(
            "The rent file isn't the version we verified, so we didn't use it.")
    return content


@lru_cache(maxsize=1)
def _rent_file() -> pd.DataFrame:
    """One row per county, one column per month. Errors are not cached."""
    table = pd.read_csv(io.BytesIO(_verify(_download())),
                        dtype={"StateCodeFIPS": str, "MunicipalCodeFIPS": str})
    return table.assign(
        fips=table["StateCodeFIPS"] + table["MunicipalCodeFIPS"])


def _months(rents: pd.DataFrame) -> list[str]:
    return [c for c in rents.columns if c.startswith("20")]


def _government() -> pd.DataFrame:
    return pd.read_csv(GOVERNMENT_FILE, dtype={"fips": str})


def missing_data_reason(fips: str, fin_status: str) -> str:
    """Why a county's finance (or Connecticut's migration) data is blank."""
    if fips.startswith("09"):
        return ("Connecticut's sources use two different sets of county "
                "boundaries, so its finance and migration data cannot be "
                "matched.")
    if fin_status == "suppressed":
        return ("The Bureau of Labor Statistics withholds this county's "
                "private finance jobs and pay to protect confidentiality.")
    return ""


def load_counties() -> pd.DataFrame:
    """All 1,366 counties, including those with missing data."""
    rents = _rent_file()
    table = pd.DataFrame({
        "fips": rents["fips"], "county": rents["RegionName"],
        "state": rents["State"], "monthly_rent": rents[LATEST_MONTH],
        "rent_months_available": rents[_months(rents)].notna().sum(axis=1),
    }).merge(_government(), on="fips", how="left", validate="1:1")
    table["rent_share"] = table["monthly_rent"] * 12 / table["finance_pay"]
    table["short_rent_history"] = table["rent_months_available"] < 12
    table["missing_data_reason"] = [
        missing_data_reason(*row) for row in zip(table["fips"],
                                               table["fin_status"])]
    return table[["fips", "county", "state", "finance_pay", "monthly_rent",
                  "rent_share", "finance_jobs", "finance_concentration",
                  "unemployment", "domestic_migration", "disasters",
                  "rent_months_available", "short_rent_history",
                  "missing_data_reason"]]


def load_rent_history() -> pd.DataFrame:
    """One row per county per month. Months Zillow left blank are left out."""
    rents = _rent_file()
    history = rents.melt(
        id_vars=["fips", "RegionName", "State"], value_vars=_months(rents),
        var_name="month_end", value_name="rent_zori").dropna(
            subset=["rent_zori"]).rename(
                columns={"RegionName": "county", "State": "state"})
    history["month_end"] = pd.to_datetime(history["month_end"])
    return history.sort_values(["fips", "month_end"], ignore_index=True)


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
    metro = _rent_file()[["fips", "Metro"]].rename(
        columns={"Metro": "zillow_metro"})
    extra = _government()[["fips", "fin_status", "popestimate2024",
                           "cbsa_title"]]
    table = load_counties().merge(metro, on="fips", validate="1:1").merge(
        extra, on="fips", how="left", validate="1:1")
    table["metro"] = table["cbsa_title"].fillna(table["zillow_metro"])
    table["name"] = table["county"] + ", " + table["state"]
    table.loc[table["fips"] == "11001", "name"] = (
        "Washington, DC (District of Columbia)")
    return table
