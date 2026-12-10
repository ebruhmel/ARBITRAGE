"""Join the raw county files into one table keyed by 5-digit FIPS text.

Reads only data_raw/. Never edits a raw file. Writes data_processed/.
Suppressed or zero QCEW values are left blank, never filled in.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data_raw"
OUT = ROOT / "data_processed"
OUT.mkdir(exist_ok=True)

# --- Zillow rent (backbone: 1,366 counties) ---
z = pd.read_csv(RAW / "zillow_zori_county_2026-11-03.csv",
                dtype={"StateCodeFIPS": str, "MunicipalCodeFIPS": str})
z["fips"] = z["StateCodeFIPS"] + z["MunicipalCodeFIPS"]
months = [c for c in z.columns if c[:2] == "20"]
base = pd.DataFrame({
    "fips": z["fips"], "county": z["RegionName"], "state": z["State"],
    "zillow_metro": z["Metro"], "size_rank": z["SizeRank"],
    "rent_2026_09": z["2026-09-30"], "rent_2025_09": z["2025-09-30"],
    "rent_2021_09": z["2021-09-30"],
    "rent_first_month": z[months].apply(
        lambda r: r.first_valid_index(), axis=1),
    "rent_months_available": z[months].notna().sum(axis=1),
})

# --- BLS QCEW 2025 annual, NAICS 52, private ownership only (own_code 5) ---
q = pd.read_csv(RAW / "qcew_2025_annual_naics52_2026-12-09.csv",
                dtype=str, keep_default_na=False)
q = q[(q["agglvl_code"] == "74") & (q["own_code"] == "5")].copy()
num = ["annual_avg_estabs", "annual_avg_emplvl", "total_annual_wages",
       "annual_avg_wkly_wage", "avg_annual_pay", "lq_annual_avg_emplvl",
       "lq_avg_annual_pay", "oty_avg_annual_pay_pct_chg"]
for c in num:
    q[c] = pd.to_numeric(q[c], errors="coerce")
bad = (q["disclosure_code"] == "N") | (q["avg_annual_pay"] <= 0) | (
    q["annual_avg_emplvl"] <= 0)
q["fin_status"] = "ok"
q.loc[q["disclosure_code"] == "N", "fin_status"] = "suppressed"
q.loc[(q["disclosure_code"] != "N") & bad, "fin_status"] = "zero_value"
q.loc[bad, num] = float("nan")          # blank, not zero
qc = q.rename(columns={
    "area_fips": "fips", "annual_avg_estabs": "fin_estabs",
    "annual_avg_emplvl": "fin_emp", "total_annual_wages": "fin_total_wages",
    "annual_avg_wkly_wage": "fin_avg_wkly_wage",
    "avg_annual_pay": "fin_avg_annual_pay",
    "lq_annual_avg_emplvl": "fin_emp_location_quotient",
    "lq_avg_annual_pay": "fin_pay_location_quotient",
    "oty_avg_annual_pay_pct_chg": "fin_pay_change_pct_vs_2024"})
qc = qc[["fips", "fin_status", "fin_estabs", "fin_emp", "fin_total_wages",
         "fin_avg_wkly_wage", "fin_avg_annual_pay",
         "fin_emp_location_quotient", "fin_pay_location_quotient",
         "fin_pay_change_pct_vs_2024"]]
base = base.merge(qc, on="fips", how="left")
base["fin_status"] = base["fin_status"].fillna("no_qcew_row")

# --- Census population ---
p = pd.read_csv(RAW / "co-est2024-alldata_2026-11-03.csv",
                dtype={"STATE": str, "COUNTY": str}, encoding="latin-1")
p = p[p["SUMLEV"] == 50].copy()
p["fips"] = p["STATE"] + p["COUNTY"]
p = p[["fips", "POPESTIMATE2020", "POPESTIMATE2024", "NETMIG2024",
       "RNETMIG2024"]].rename(columns=str.lower).rename(
    columns={"fips": "fips"})
base = base.merge(p, on="fips", how="left")

# --- USDA unemployment, income, rural-urban ---
u = pd.read_excel(RAW / "Unemployment2023_2026-11-03.xlsx", header=4,
                  dtype={"FIPS_Code": str})
u = u[["FIPS_Code", "Unemployment_rate_2023", "Civilian_labor_force_2023",
       "Median_Household_Income_2022", "Rural_Urban_Continuum_Code_2023",
       "Metro_2023"]].rename(columns={"FIPS_Code": "fips"})
u.columns = [c.lower() for c in u.columns]
base = base.merge(u, on="fips", how="left")

# --- Census metro list (CBSA) ---
c = pd.read_excel(RAW / "list1_2023_2026-11-03.xlsx", header=2, dtype=str)
c = c[c["FIPS State Code"].notna() & c["FIPS County Code"].notna()].copy()
c["fips"] = c["FIPS State Code"] + c["FIPS County Code"]
c = c[["fips", "CBSA Title", "Metropolitan/Micropolitan Statistical Area",
       "Central/Outlying County"]]
c.columns = ["fips", "cbsa_title", "cbsa_type", "cbsa_central_outlying"]
base = base.merge(c, on="fips", how="left")

# --- FEMA: distinct major-disaster (DR) declarations per county ---
f = pd.read_csv(RAW / "fema_disaster_declarations_2026-11-03.csv",
                dtype={"fipsStateCode": str, "fipsCountyCode": str})
f["fips"] = f["fipsStateCode"] + f["fipsCountyCode"]
f = f[(f["fipsCountyCode"] != "000") & (f["declarationType"] == "DR")]
fc = f.groupby("fips")["disasterNumber"].nunique().rename(
    "fema_dr_declarations_2015_2026").reset_index()
base = base.merge(fc, on="fips", how="left")
base["fema_dr_declarations_2015_2026"] = base[
    "fema_dr_declarations_2015_2026"].fillna(0).astype(int)

# Connecticut: old counties (Zillow, FEMA, USDA) vs planning regions
# (QCEW, Census population). Left blank on purpose, flagged here.
base["data_flag"] = ""
base.loc[base["fips"].str.startswith("09"), "data_flag"] = (
    "CT_planning_region_mismatch: QCEW, population and income blank")

assert base["fips"].is_unique and base["fips"].str.len().eq(5).all()
base.to_csv(OUT / "county_base_2026-12-09.csv", index=False)
print(base.shape)
