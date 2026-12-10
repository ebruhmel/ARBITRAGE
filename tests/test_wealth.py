"""Wealth Lab arithmetic."""
import unittest

from arbitrage.wealth import Outlook, Plan, matching_salary, simulate

FLAT = Outlook(0, 0, 0, 0)
PLAN = Plan(salary=80000, rent=1500, tax_rate=0.25, other_expenses=1500)


class Simulation(unittest.TestCase):
    def test_hand_calculation_without_growth(self):
        # 80,000 - 20,000 tax - 18,000 rent - 18,000 other = 24,000 a year
        annual, path = simulate(PLAN, FLAT)
        self.assertEqual(annual["balance"].tolist(),
                         [24000, 48000, 72000, 96000, 120000])
        self.assertEqual(len(path), 61)
        self.assertEqual(path.iloc[0], 0)

    def test_return_matches_the_annuity_formula(self):
        annual, _ = simulate(PLAN, Outlook(0, 0, 0, 0.06))
        r = 1.06 ** (1 / 12) - 1
        self.assertAlmostEqual(annual["balance"].iloc[-1],
                               2000 * ((1 + r) ** 60 - 1) / r, 4)

    def test_growth_starts_in_year_two(self):
        annual, _ = simulate(PLAN, Outlook(0.10, 0.05, 0.02, 0))
        self.assertEqual(annual["salary"].iloc[0], 80000)
        self.assertAlmostEqual(annual["salary"].iloc[1], 88000)
        self.assertAlmostEqual(annual["rent"].iloc[2], 18000 * 1.05 ** 2)
        self.assertAlmostEqual(annual["other_expenses"].iloc[1], 18360)

    def test_balance_is_contributions_plus_growth(self):
        annual, _ = simulate(PLAN, Outlook())
        for row in annual.itertuples():
            self.assertAlmostEqual(row.contributions + row.growth, row.balance)

    def test_shortfall_goes_negative_without_interest(self):
        annual, _ = simulate(Plan(30000, 2500, 0.2, 1500), Outlook(0, 0, 0, .1))
        self.assertAlmostEqual(annual["balance"].iloc[-1], -120000)
        self.assertAlmostEqual(annual["growth"].iloc[-1], 0)

    def test_negative_return_loses_money(self):
        annual, _ = simulate(PLAN, Outlook(0, 0, 0, -0.10))
        self.assertLess(annual["growth"].iloc[-1], 0)

    def test_bad_inputs_are_rejected(self):
        for bad in (dict(salary=0), dict(salary=None), dict(rent=-1),
                    dict(tax_rate=1), dict(tax_rate=-0.1),
                    dict(other_expenses=float("nan"))):
            with self.assertRaises(ValueError, msg=bad):
                simulate(Plan(**{**PLAN.__dict__, **bad}), FLAT)

    def test_matching_salary_recovers_the_original(self):
        target = simulate(PLAN, Outlook())[1].iloc[-1]
        self.assertAlmostEqual(
            matching_salary(PLAN, target, Outlook()), 80000, 2)

    def test_impossible_target_gives_no_answer(self):
        self.assertIsNone(matching_salary(PLAN, 1e12, FLAT))


if __name__ == "__main__":
    unittest.main()
