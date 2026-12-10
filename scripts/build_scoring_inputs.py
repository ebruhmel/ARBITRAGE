"""Build the seven scoring factors, one row per Zillow county (1,366 rows).

Reads data_raw/ and the existing joined table; changes neither. Missing and
suppressed values stay blank. Nothing is estimated.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data_raw"
PROCESSED = ROOT / "data_processed"
OUT = PROCESSED / "county_scoring_inputs_2026-12-09.csv"

# Every FEMA incident type found among county-level major disasters must be
# listed here, so a new type stops the build until someone classifies it.
NATURAL_TYPES = {
    "Coastal Storm", "Earthquake", "Fire", "Flood", "Hurricane",
    "Mud/Landslide", "Severe Ice Storm", "Severe Storm", "Snowstorm",
    "Straight-Line Winds", "Tornado", "Tropical Depression", "Tropical Storm",
    "Typhoon", "Volcanic Eruption", "Winter Storm",
    # One declaration each. FEMA's titles describe natural weather:
    "Dam/Levee Break",  # 4547, "SEVERE STORMS AND FLOODING"
    "Other",            # 4608, "STRAIGHT-LINE WINDS"
}
EXCLUDED_TYPES = {"Biological"}  # COVID-19


def natural_disaster_counts(fema: pd.DataFrame) -> pd.Series:
    """Distinct natural major-disaster declarations naming each county."""
    rows = fema[(fema["declarationType"] == "DR")
                & (fema["fipsCountyCode"] != "000")]
    unknown = set(rows["incidentType"]) - NATURAL_TYPES - EXCLUDED_TYPES
    if unknown:
        raise ValueError(f"Unclassified FEMA incident types: {sorted(unknown)}")
    rows = rows[rows["incidentType"].isin(NATURAL_TYPES)]
    fips = rows["fipsStateCode"] + rows["fipsCountyCode"]
    return rows.groupby(fips)["disasterNumber"].nunique()


def not_ranked_reason(row: pd.Series) -> str:
    if row["fips"].startswith("09"):
        return ("Connecticut's sources use two different sets of county "
                "boundaries, so its finance and migration data cannot be "
                "matched.")
    if row["fin_status"] == "suppressed":
        return ("The Bureau of Labor Statistics withholds this county's "
                "private finance jobs and pay to protect confidentiality.")
    return ""


def build() -> pd.DataFrame:
    base = pd.read_csv(PROCESSED / "county_base_2026-12-09.csv",
                       dtype={"fips": str})
    pop = pd.read_csv(RAW / "co-est2024-alldata_2026-11-03.csv",
                      dtype={"STATE": str, "COUNTY": str}, encoding="latin-1")
    pop = pop[pop["SUMLEV"] == 50]
    domestic = pop.set_index(pop["STATE"] + pop["COUNTY"])["RDOMESTICMIG2024"]
    fema = pd.read_csv(RAW / "fema_disaster_declarations_2026-11-03.csv",
                       dtype=str)

    out = base[["fips", "county", "state"]].copy()
    out["finance_pay"] = base["fin_avg_annual_pay"]
    out["monthly_rent"] = base["rent_2026_09"]
    out["rent_share"] = out["monthly_rent"] * 12 / out["finance_pay"]
    out["finance_jobs"] = base["fin_emp"]
    out["finance_concentration"] = base["fin_emp_location_quotient"]
    # Published to one decimal; rounding removes Excel noise such as
    # 2.4000000000000004, which would otherwise break ties.
    out["unemployment"] = base["unemployment_rate_2023"].round(1)
    out["domestic_migration"] = base["fips"].map(domestic)
    out["disasters"] = (base["fips"].map(natural_disaster_counts(fema))
                        .fillna(0).astype(int))
    out["rent_months_available"] = base["rent_months_available"]
    out["short_rent_history"] = base["rent_months_available"] < 12
    out["not_ranked_reason"] = base.apply(not_ranked_reason, axis=1)

    assert out["fips"].is_unique and out["fips"].str.fullmatch(r"\d{5}").all()
    return out


if __name__ == "__main__":
    table = build()
    table.to_csv(OUT, index=False)
    print(OUT.name, table.shape)
