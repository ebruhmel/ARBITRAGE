"""Scoring, weights, filters and missing data."""
import unittest

import pandas as pd

from arbitrage import data, scoring as s

KEYS = list(s.FACTORS)


def toy(**overrides):
    """Three counties, A worst to C best on every factor."""
    table = {"fips": ["00001", "00002", "00003"]}
    for key, factor in s.FACTORS.items():
        values = [1.0, 2.0, 3.0]
        table[key] = values if factor.higher_is_better else values[::-1]
    table["finance_jobs"] = [249.0, 250.0, 251.0]
    table["missing_data_reason"] = ["", "", ""]
    table.update(overrides)
    return pd.DataFrame(table)


def weights(**changes):
    return {**s.DEFAULT_WEIGHTS, **changes}


class Percentiles(unittest.TestCase):
    def test_best_is_100_worst_is_0_on_every_factor(self):
        p = s.percentiles(toy())
        for key in KEYS:
            self.assertEqual(p[key].tolist(), [0, 50, 100], key)

    def test_directions_are_the_approved_ones(self):
        low = {k for k, f in s.FACTORS.items() if not f.higher_is_better}
        self.assertEqual(low, {"monthly_rent", "unemployment", "disasters"})

    def test_rent_is_scored_in_dollars_not_against_pay(self):
        """Pay counts once: rent's score ignores pay entirely."""
        self.assertNotIn("rent_share", s.FACTORS)
        table = toy()
        moved = table.assign(finance_pay=[30.0, 20.0, 10.0])
        self.assertEqual(s.percentiles(table)["monthly_rent"].tolist(),
                         s.percentiles(moved)["monthly_rent"].tolist())

    def test_ties_share_the_average_percentile(self):
        p = s.percentiles(toy(unemployment=[3.0, 3.0, 9.0]))
        self.assertEqual(p["unemployment"].tolist(), [75, 75, 0])

    def test_all_tied_is_50(self):
        p = s.percentiles(toy(disasters=[2, 2, 2]))
        self.assertEqual(p["disasters"].tolist(), [50, 50, 50])

    def test_too_few_counties_is_an_error(self):
        with self.assertRaises(ValueError):
            s.percentiles(toy().head(1))

    def test_each_factor_has_its_own_fixed_reference_population(self):
        """Every covered county that reports the factor."""
        table = data.load_counties()
        self.assertEqual(s.reference_sizes(table), {
            "finance_pay": 1320, "monthly_rent": 1366, "finance_jobs": 1320,
            "finance_concentration": 1320, "unemployment": 1366,
            "domestic_migration": 1358, "disasters": 1366})
        p = s.percentiles(table)
        for key in s.FACTORS:
            self.assertEqual(p[key].notna().sum(), table[key].notna().sum())
            self.assertTrue(p[key].dropna().between(0, 100).all(), key)

    def test_weights_never_change_a_percentile(self):
        table = data.load_profiles()
        base = s.score_counties(table).filter(like="pct_")
        only = {k: 0 for k in KEYS} | {"monthly_rent": 1}
        pd.testing.assert_frame_equal(
            base, s.score_counties(table, only).filter(like="pct_"))

    def test_real_data_matches_the_written_formula(self):
        """Recount every factor from B, T and N, without pandas ranking."""
        table = data.load_counties()
        p = s.percentiles(table)
        for fips in ("05007", "36061", "27053", "11001", "09001"):
            i = table.index[table["fips"] == fips][0]
            for key, factor in s.FACTORS.items():
                mine, values = table.at[i, key], table[key].dropna().tolist()
                if pd.isna(mine):
                    self.assertTrue(pd.isna(p.at[i, key]), (fips, key))
                    continue
                worse = sum(v < mine if factor.higher_is_better else v > mine
                            for v in values)
                tied = sum(v == mine for v in values) - 1
                expected = (worse + tied / 2) / (len(values) - 1) * 100
                self.assertAlmostEqual(p.at[i, key], expected, 9)


class Weights(unittest.TestCase):
    def test_approved_defaults(self):
        self.assertEqual(list(s.DEFAULT_WEIGHTS.values()),
                         [25, 25, 20, 10, 10, 5, 5])

    def test_normalized_weights_add_to_one(self):
        self.assertAlmostEqual(
            sum(s.normalize_weights(weights(finance_pay=90)).values()), 1)

    def test_only_relative_size_matters(self):
        p = s.percentiles(data.load_counties())
        doubled = {k: v * 2 for k, v in s.DEFAULT_WEIGHTS.items()}
        pd.testing.assert_series_equal(s.fit_scores(p, s.DEFAULT_WEIGHTS),
                                       s.fit_scores(p, doubled))

    def test_zero_weight_removes_a_factor(self):
        p = s.percentiles(toy())
        w = weights(disasters=0)
        changed = p.assign(disasters=[100, 0, 0])
        self.assertEqual(s.fit_scores(p, w).tolist(),
                         s.fit_scores(changed, w).tolist())

    def test_one_factor_alone_equals_its_percentile(self):
        p = s.percentiles(data.load_counties())
        only = {k: 0 for k in KEYS} | {"unemployment": 7}
        pd.testing.assert_series_equal(
            s.fit_scores(p, only), p["unemployment"].round(s.SCORE_DECIMALS),
            check_names=False)

    def test_all_zero_is_an_error_not_a_score(self):
        with self.assertRaises(s.NoWeightsError):
            s.normalize_weights({k: 0 for k in KEYS})

    def test_empty_weights_do_not_silently_become_defaults(self):
        with self.assertRaises(ValueError):
            s.score_counties(toy(), {})

    def test_bad_weights_are_rejected(self):
        for bad in (-1, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError, msg=bad):
                s.normalize_weights(weights(finance_pay=bad))

    def test_missing_or_unknown_factor_is_rejected(self):
        with self.assertRaises(ValueError):
            s.normalize_weights({"finance_pay": 1})
        with self.assertRaises(ValueError):
            s.normalize_weights(weights(weather=1))

    def test_a_zero_weight_adds_zero_even_when_missing(self):
        p = s.percentiles(toy()).assign(disasters=[float("nan"), 0, 100])
        points = s.contributions(p, weights(disasters=0))
        self.assertEqual(points["disasters"].tolist(), [0, 0, 0])
        self.assertTrue(s.fit_scores(p, weights(disasters=0)).notna().all())
        self.assertTrue(pd.isna(s.fit_scores(p, weights()).iloc[0]))

    def test_weighted_factors(self):
        self.assertEqual(s.weighted_factors(weights()), KEYS)
        self.assertEqual(s.weighted_factors(weights(finance_pay=0,
                                                    disasters=0)),
                         KEYS[1:-1])

    def test_contributions_add_up_to_the_score(self):
        p = s.percentiles(data.load_counties())
        points = s.contributions(p, s.DEFAULT_WEIGHTS).sum(axis=1, skipna=False)
        pd.testing.assert_series_equal(
            points, s.fit_scores(p, s.DEFAULT_WEIGHTS), check_names=False)


class Filtering(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scored = s.score_counties(data.load_counties())

    def test_default_minimum_is_250_and_inclusive(self):
        ranked = s.rank_counties(s.score_counties(toy()))
        self.assertEqual(s.DEFAULT_MIN_JOBS, 250)
        self.assertEqual(set(ranked["fips"]), {"00002", "00003"})

    def test_filter_never_changes_a_score(self):
        full = self.scored.set_index("fips")["fit_score"]
        for minimum in (0, 250, 1000):
            ranked = s.rank_counties(self.scored, minimum).set_index("fips")
            self.assertTrue((ranked["fit_score"]
                             == full.reindex(ranked.index)).all())

    def test_expected_counts(self):
        self.assertEqual(len(s.rank_counties(self.scored, 0)), 1320)
        self.assertEqual(len(s.rank_counties(self.scored)), 1088)

    def test_small_counties_stay_in_the_table(self):
        self.assertEqual(len(self.scored), 1366)
        small = self.scored[self.scored["finance_jobs"] < 250]
        self.assertEqual(len(small), 232)
        self.assertTrue(small["fit_score"].notna().all())
        self.assertIn("hidden from rankings",
                      s.ranking_status(small.iloc[0]))

    def test_missing_job_counts_and_the_minimum(self):
        """Above 0 the minimum can't be checked, so the county is hidden."""
        table = toy(finance_jobs=[float("nan"), 250.0, 251.0])
        no_jobs = weights(finance_jobs=0)
        scored = s.score_counties(table, no_jobs)
        self.assertTrue(scored["fit_score"].notna().all())
        self.assertEqual(len(s.rank_counties(scored, 0)), 3)
        self.assertEqual(set(s.rank_counties(scored, 1)["fips"]),
                         {"00002", "00003"})
        status = s.ranking_status(scored.iloc[0], 250, no_jobs)
        self.assertIn("can't be checked", status)
        self.assertEqual(s.ranking_status(scored.iloc[0], 0, no_jobs),
                         "Ranked")

    def test_filter_above_every_county_is_empty_not_an_error(self):
        self.assertEqual(len(s.rank_counties(self.scored, 10**9)), 0)

    def test_negative_minimum_is_rejected(self):
        with self.assertRaises(ValueError):
            s.rank_counties(self.scored, -1)

    def test_equal_scores_share_a_rank(self):
        same = toy(**{k: [2.0, 2.0, 2.0] for k in KEYS})
        ranked = s.rank_counties(s.score_counties(same), 0)
        self.assertEqual(ranked["rank"].tolist(), [1, 1, 1])

    def test_ranks_run_from_best_to_worst(self):
        ranked = s.rank_counties(self.scored)
        self.assertEqual(ranked["rank"].iloc[0], 1)
        self.assertTrue(ranked["fit_score"].is_monotonic_decreasing)
        self.assertTrue(ranked["fit_score"].between(0, 100).all())


class MissingData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = data.load_counties()
        cls.scored = s.score_counties(cls.table)

    def county(self, fips):
        return self.scored[self.scored["fips"] == fips].iloc[0]

    def test_one_missing_weighted_factor_means_no_score(self):
        for key in KEYS:
            table = toy()
            table[key] = table[key].astype(float)
            table.loc[0, key] = float("nan")
            scored = s.score_counties(table)
            self.assertTrue(pd.isna(scored.at[0, "fit_score"]), key)
            self.assertTrue(scored.loc[1:, "fit_score"].notna().all(), key)

    def test_a_missing_factor_weighted_zero_does_not_block_a_score(self):
        for key in KEYS:
            table = toy()
            table[key] = table[key].astype(float)
            table.loc[0, key] = float("nan")
            scored = s.score_counties(table, weights(**{key: 0}))
            self.assertTrue(scored["fit_score"].notna().all(), key)

    def test_dc_and_connecticut_score_when_finance_is_weighted_zero(self):
        no_finance = weights(finance_pay=0, finance_jobs=0,
                             finance_concentration=0, domestic_migration=0)
        scored = s.score_counties(self.table, no_finance)
        self.assertTrue(scored["fit_score"].notna().all())
        dc = scored[scored["fips"] == "11001"].iloc[0]
        self.assertAlmostEqual(dc["fit_score"], (
            25 * dc["pct_monthly_rent"] + 10 * dc["pct_unemployment"]
            + 5 * dc["pct_disasters"]) / 40, 9)
        self.assertEqual(len(s.rank_counties(scored, 0)), 1366)
        # The job minimum still can't be checked for them.
        self.assertEqual(len(s.rank_counties(scored)), 1088)
        # Connecticut has no migration rate, so weighting it blocks them.
        with_migration = s.score_counties(
            self.table, {**no_finance, "domestic_migration": 5})
        ct = with_migration[with_migration["state"] == "CT"]
        self.assertTrue(ct["fit_score"].isna().all())
        self.assertEqual(with_migration["fit_score"].notna().sum(), 1358)

    def test_dc_is_unranked_explained_and_still_researchable(self):
        dc = self.county("11001")
        self.assertTrue(pd.isna(dc["finance_pay"]))
        self.assertTrue(pd.isna(dc["fit_score"]))
        self.assertGreater(dc["monthly_rent"], 0)
        self.assertIn("withholds", s.ranking_status(dc))
        self.assertIn("set the weight on average finance industry pay, "
                      "finance employment and finance employment location "
                      "quotient to 0", s.ranking_status(dc))
        self.assertNotIn("11001", set(s.rank_counties(self.scored, 0)["fips"]))

    def test_connecticut_is_unranked_and_explained(self):
        ct = self.scored[self.scored["state"] == "CT"]
        self.assertEqual(len(ct), 8)
        self.assertTrue(ct["fit_score"].isna().all())
        self.assertIn("boundaries", s.ranking_status(ct.iloc[0]))

    def test_every_unranked_county_has_a_reason(self):
        unranked = self.scored["fit_score"].isna()
        self.assertEqual(unranked.sum(), 46)
        self.assertTrue((unranked
                         == (self.scored["missing_data_reason"] != "")).all())

    def test_suppressed_values_are_blank_not_zero(self):
        for key in ("finance_pay", "finance_jobs", "finance_concentration"):
            self.assertFalse((self.table[key] == 0).any(), key)


class OwnSalary(unittest.TestCase):
    def test_rent_share_of_own_salary(self):
        self.assertAlmostEqual(s.rent_share_of_salary(2000, 80000), 0.30)

    def test_bad_salary_is_rejected(self):
        for bad in (0, -5, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                s.rent_share_of_salary(2000, bad)


class ApprovedWording(unittest.TestCase):
    def test_labels(self):
        f = s.FACTORS
        self.assertEqual(f["monthly_rent"].label, "Monthly asking rent")
        self.assertEqual(f["monthly_rent"].weight, 25)
        self.assertEqual(s.RENT_SHARE.label,
                         "Rent as a share of average finance pay")
        self.assertIn("not part of the fit score", s.RENT_SHARE.description)
        self.assertIn("Not a starting salary", f["finance_pay"].description)
        self.assertIn("whatever their citizenship",
                      f["domestic_migration"].description)
        self.assertIn("not a prediction", f["disasters"].description)


if __name__ == "__main__":
    unittest.main()
