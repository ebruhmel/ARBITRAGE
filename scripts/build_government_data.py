"""Build data/county_government_2026-12-09.csv, the only dataset the site ships.

Every value comes from a U.S. government file in data_raw/. No Zillow file is
read, so this covers every county rather than only those with Zillow rent.
Withheld and unmatched values stay blank. Nothing is estimated.
"""
from pathlib import Path

import pandas as pd

from scripts.build_scoring_inputs import natural_disaster_counts

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data_raw"
OUT = ROOT / "data" / "county_government_2026-12-09.csv"


def finance() -> pd.DataFrame:
    """BLS QCEW 2025: private finance and insurance, by county."""
    q = pd.read_csv(RAW / "qcew_2025_annual_naics52_2026-12-09.csv",
                    dtype={"area_fips": str, "own_code": str,
                           "agglvl_code": str}, keep_default_na=False)
    q = q[(q["own_code"] == "5") & (q["agglvl_code"] == "74")]
    q = q.set_index("area_fips")
    withheld = q["disclosure_code"] == "N"    # BLS shows these as zero
    out = q[["avg_annual_pay", "annual_avg_emplvl", "lq_annual_avg_emplvl"]]
    out = out.apply(pd.to_numeric).astype(float).mask(withheld)
    out.columns = ["finance_pay", "finance_jobs", "finance_concentration"]
    assert (out.dropna() > 0).all().all()
    out["fin_status"] = withheld.map({True: "suppressed", False: "ok"})
    return out


def build() -> pd.DataFrame:
    census = pd.read_csv(RAW / "co-est2024-alldata_2026-11-03.csv",
                         dtype={"STATE": str, "COUNTY": str},
                         encoding="latin-1")
    census = census[census["SUMLEV"] == 50]
    census.index = census["STATE"] + census["COUNTY"]
    jobless = pd.read_excel(RAW / "Unemployment2023_2026-11-03.xlsx", header=4,
                            dtype={"FIPS_Code": str}).set_index("FIPS_Code")
    metros = pd.read_excel(RAW / "list1_2023_2026-11-03.xlsx", header=2,
                           dtype=str)
    metros.index = metros["FIPS State Code"] + metros["FIPS County Code"]
    metros = metros[metros.index.notna()]
    fema = pd.read_csv(RAW / "fema_disaster_declarations_2026-11-03.csv",
                       dtype=str)

    # Census lists Connecticut's new planning regions. Add its old counties,
    # which some sources still use.
    old_ct = [f"09{n:03d}" for n in range(1, 16, 2)]
    fips = pd.Index(sorted({*census.index, *old_ct}), name="fips")
    out = pd.DataFrame(index=fips)
    out = out.join(finance())
    out["fin_status"] = out["fin_status"].fillna("no_qcew_row")
    # Published to one decimal; rounding removes Excel noise such as
    # 2.4000000000000004, which would otherwise break ties.
    out["unemployment"] = jobless["Unemployment_rate_2023"].round(1)
    out["domestic_migration"] = census["RDOMESTICMIG2024"]
    out["disasters"] = natural_disaster_counts(fema)
    out["disasters"] = out["disasters"].fillna(0).astype(int)
    out["popestimate2024"] = census["POPESTIMATE2024"]
    out["cbsa_title"] = metros["CBSA Title"]
    return out.reset_index()


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    table = build()
    table.to_csv(OUT, index=False)
    print(OUT.name, table.shape)
