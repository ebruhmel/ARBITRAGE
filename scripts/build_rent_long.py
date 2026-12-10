"""Reshape the Zillow ZORI county file to one row per county per month.

Reads data_raw/ only. Months where Zillow has no value are left out, not
filled in. FIPS is text.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
z = pd.read_csv(ROOT / "data_raw" / "zillow_zori_county_2026-11-03.csv",
                dtype={"StateCodeFIPS": str, "MunicipalCodeFIPS": str})
z["fips"] = z["StateCodeFIPS"] + z["MunicipalCodeFIPS"]
months = [c for c in z.columns if c[:2] == "20"]
long = z.melt(id_vars=["fips", "RegionName", "State"], value_vars=months,
              var_name="month_end", value_name="rent_zori")
long = long.dropna(subset=["rent_zori"]).rename(
    columns={"RegionName": "county", "State": "state"})
long = long.sort_values(["fips", "month_end"]).reset_index(drop=True)
assert long["fips"].str.len().eq(5).all()
long.to_csv(ROOT / "data_processed" / "county_rent_monthly_long_2026-12-09.csv",
            index=False)
print(long.shape)
