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
    table["not_ranked_reason"] = ["", "", ""]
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
        self.assertEqual(low, {"rent_share", "unemployment", "disasters"})

    def test_ties_share_the_average_percentile(self):
        p = s.percentiles(toy(unemployment=[3.0, 3.0, 9.0]))
        self.assertEqual(p["unemployment"].tolist(), [75, 75, 0])

    def test_all_tied_is_50(self):
        p = s.percentiles(toy(disasters=[2, 2, 2]))
        self.assertEqual(p["disasters"].tolist(), [50, 50, 50])

    def test_too_few_counties_is_an_error(self):
        with self.assertRaises(ValueError):
            s.percentiles(toy().head(1))

    def test_real_data_matches_the_written_formula(self):
        """Recount every factor from B, T and N, without pandas ranking."""
        table = data.load_counties()
        p = s.percentiles(table)
        ref = table[s.has_complete_data(table)]
        for fips in ("05007", "36061", "27053"):
            i = ref.index[ref["fips"] == fips][0]
            for key, factor in s.FACTORS.items():
                mine, values = ref.at[i, key], ref[key].tolist()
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

    def test_one_missing_factor_means_no_score(self):
        for key in KEYS:
            table = toy()
            table[key] = table[key].astype(float)
            table.loc[0, key] = float("nan")
            scored = s.score_counties(table)
            self.assertTrue(pd.isna(scored.at[0, "fit_score"]), key)
            self.assertTrue(scored.loc[1:, "fit_score"].notna().all(), key)

    def test_zero_weight_does_not_make_a_county_eligible(self):
        only = {k: 0 for k in KEYS} | {"unemployment": 1}
        scored = s.score_counties(self.table, only)
        dc = scored[scored["fips"] == "11001"].iloc[0]
        self.assertTrue(pd.isna(dc["fit_score"]))

    def test_dc_is_unranked_explained_and_still_researchable(self):
        dc = self.county("11001")
        self.assertTrue(pd.isna(dc["finance_pay"]))
        self.assertTrue(pd.isna(dc["fit_score"]))
        self.assertGreater(dc["monthly_rent"], 0)
        self.assertIn("withholds", s.ranking_status(dc))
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
                         == (self.scored["not_ranked_reason"] != "")).all())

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
        self.assertEqual(f["rent_share"].label,
                         "Rent as a share of average finance pay")
        self.assertIn("Not a starting salary", f["finance_pay"].description)
        self.assertIn("whatever their citizenship",
                      f["domestic_migration"].description)
        self.assertIn("not a prediction", f["disasters"].description)


if __name__ == "__main__":
    unittest.main()
