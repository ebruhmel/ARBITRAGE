"""Source data, joins, Benton County and rent-chart gaps."""
import csv
import hashlib
from pathlib import Path
import unittest

import pandas as pd
import plotly.graph_objects as go

from arbitrage import data, scoring as s
from scripts import build_government_data
from scripts.build_scoring_inputs import natural_disaster_counts

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data_raw"

# Raw downloads stay out of the public repository, so these tests skip there.
needs_raw = unittest.skipUnless(
    (RAW / "qcew_2025_annual_naics52_2026-12-09.csv").exists(),
    "raw data is not in this copy")
# The files the site used before it loaded rents at startup. Local only.
ORIGINAL = ROOT / "data_processed"
needs_original = unittest.skipUnless(
    (ORIGINAL / "county_scoring_inputs_2026-12-09.csv").exists(),
    "the original processed files are not in this copy")


class SourceData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = data.load_counties()

    @needs_raw
    def test_raw_files_match_the_manifest(self):
        with open(RAW / "manifest.csv", newline="") as f:
            for row in csv.DictReader(f):
                content = (RAW / row["file_name"]).read_bytes()
                self.assertEqual(hashlib.sha256(content).hexdigest(),
                                 row["sha256"], row["file_name"])

    def test_fips_is_unique_five_digit_text(self):
        self.assertEqual(len(self.table), 1366)
        self.assertTrue(self.table["fips"].is_unique)
        self.assertTrue(self.table["fips"].str.fullmatch(r"\d{5}").all())
        self.assertEqual(self.table["fips"].str.startswith("0").sum(), 152)

    @needs_raw
    def test_saved_file_matches_a_fresh_build(self):
        saved = pd.read_csv(data.GOVERNMENT_FILE, dtype={"fips": str})
        pd.testing.assert_frame_equal(saved, build_government_data.build())

    @needs_original
    def test_counties_match_the_original_files(self):
        saved = pd.read_csv(ORIGINAL / "county_scoring_inputs_2026-12-09.csv",
                            dtype={"fips": str})
        saved = saved.rename(columns={"not_ranked_reason":
                                      "missing_data_reason"})
        saved["missing_data_reason"] = saved["missing_data_reason"].fillna("")
        # Saving rent share as text rounded its 17th digit.
        pd.testing.assert_frame_equal(self.table, saved, rtol=0, atol=1e-15)
        now, then = s.score_counties(self.table), s.score_counties(saved)
        pd.testing.assert_series_equal(now["fit_score"], then["fit_score"],
                                       check_exact=True)

    @needs_original
    def test_rents_match_the_original_files(self):
        saved = pd.read_csv(
            ORIGINAL / "county_rent_monthly_long_2026-12-09.csv",
            dtype={"fips": str}, parse_dates=["month_end"])
        pd.testing.assert_frame_equal(data.load_rent_history(), saved,
                                      check_exact=True)

    @needs_raw
    def test_finance_data_matches_the_bls_file(self):
        q = pd.read_csv(RAW / "qcew_2025_annual_naics52_2026-12-09.csv",
                        dtype={"area_fips": str, "own_code": str,
                               "agglvl_code": str})
        q = q[(q["own_code"] == "5") & (q["agglvl_code"] == "74")
              & (q["disclosure_code"] != "N")]
        j = self.table.dropna(subset=["finance_pay"]).merge(
            q, left_on="fips", right_on="area_fips", validate="1:1")
        self.assertEqual(len(j), 1320)
        self.assertTrue((j["finance_pay"] == j["avg_annual_pay"]).all())
        self.assertTrue((j["finance_jobs"] == j["annual_avg_emplvl"]).all())
        self.assertTrue((j["finance_concentration"]
                         == j["lq_annual_avg_emplvl"]).all())

    @needs_raw
    def test_migration_is_the_domestic_rate(self):
        pop = pd.read_csv(RAW / "co-est2024-alldata_2026-11-03.csv",
                          dtype={"STATE": str, "COUNTY": str},
                          encoding="latin-1")
        pop = pop[pop["SUMLEV"] == 50].assign(
            fips=lambda d: d["STATE"] + d["COUNTY"])
        j = self.table.dropna(subset=["domestic_migration"]).merge(
            pop, on="fips", validate="1:1")
        rate = j["DOMESTICMIG2024"] / (
            (j["POPESTIMATE2023"] + j["POPESTIMATE2024"]) / 2) * 1000
        self.assertEqual(len(j), 1358)
        self.assertLess((rate - j["domestic_migration"]).abs().max(), 1e-6)


class Disasters(unittest.TestCase):
    def fema(self, rows):
        return pd.DataFrame(rows, columns=[
            "disasterNumber", "declarationType", "incidentType",
            "fipsStateCode", "fipsCountyCode"])

    def test_only_natural_county_level_major_disasters_count(self):
        counts = natural_disaster_counts(self.fema([
            ("1", "DR", "Flood", "05", "007"),
            ("1", "DR", "Flood", "05", "007"),       # duplicate row
            ("2", "DR", "Tornado", "05", "007"),
            ("3", "DR", "Biological", "05", "007"),  # COVID-19
            ("4", "EM", "Hurricane", "05", "007"),   # not a major disaster
            ("5", "FM", "Fire", "05", "007"),        # not a major disaster
            ("6", "DR", "Flood", "05", "000"),       # statewide
        ]))
        self.assertEqual(counts.to_dict(), {"05007": 2})

    def test_a_new_incident_type_stops_the_build(self):
        with self.assertRaises(ValueError):
            natural_disaster_counts(self.fema([
                ("1", "DR", "Chemical", "05", "007")]))

    @needs_original
    def test_each_county_drops_exactly_one_covid_declaration(self):
        base = pd.read_csv(ORIGINAL / "county_base_2026-12-09.csv",
                           dtype={"fips": str})
        j = base.merge(data.load_counties(), on="fips")
        self.assertTrue((j["fema_dr_declarations_2015_2026"]
                         - j["disasters"] == 1).all())


class BentonCounty(unittest.TestCase):
    def test_worked_example(self):
        ranked = s.rank_counties(s.score_counties(data.load_counties()))
        b = ranked[ranked["fips"] == "05007"].iloc[0]
        self.assertEqual((b["county"], b["state"]), ("Benton County", "AR"))
        self.assertEqual(b["finance_pay"], 96387)
        self.assertEqual(b["finance_jobs"], 3056)
        self.assertEqual(b["disasters"], 3)
        self.assertAlmostEqual(b["monthly_rent"], 1607.48, 2)
        self.assertAlmostEqual(b["domestic_migration"], 18.05, 2)
        self.assertAlmostEqual(b["fit_score"], 64.45, 2)
        self.assertEqual(b["rank"], 197)


class RentHistory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.history = data.load_rent_history()

    def test_san_francisco_gap_is_kept(self):
        series = data.rent_series(self.history, "06075")
        self.assertEqual(len(series), 141)
        missing = series[series.isna()].index.strftime("%Y-%m").tolist()
        self.assertEqual(missing, ["2020-08", "2020-09"])

    def test_chart_shows_a_gap(self):
        series = data.rent_series(self.history, "06075")
        line = go.Figure(go.Scatter(x=series.index, y=series.values,
                                    connectgaps=False)).data[0]
        self.assertEqual(pd.isna(pd.Series(line.y)).sum(), 2)
        self.assertFalse(line.connectgaps)

    @needs_raw
    def test_every_county_matches_the_zillow_file(self):
        z = pd.read_csv(RAW / "zillow_zori_county_2026-11-03.csv",
                        dtype={"StateCodeFIPS": str, "MunicipalCodeFIPS": str})
        z.index = z["StateCodeFIPS"] + z["MunicipalCodeFIPS"]
        z = z[[c for c in z.columns if c.startswith("20")]]
        for fips, raw in z.iterrows():
            series = data.rent_series(self.history, fips)
            self.assertEqual(series.index.strftime("%Y-%m-%d").tolist(),
                             list(raw.index))
            pd.testing.assert_series_equal(
                series.reset_index(drop=True),
                raw.astype(float).reset_index(drop=True), check_names=False)

    def test_short_history_flag(self):
        t = data.load_counties()
        self.assertTrue((t["short_rent_history"]
                         == (t["rent_months_available"] < 12)).all())
        ranked = s.rank_counties(s.score_counties(t))
        self.assertEqual(ranked["short_rent_history"].sum(), 148)

    def test_no_zero_rents(self):
        self.assertTrue((self.history["rent_zori"] > 0).all())


if __name__ == "__main__":
    unittest.main()
