"""The website itself: pages, preferences, filters and missing data."""
from html import unescape
from pathlib import Path
import unittest

import pandas as pd
from streamlit.testing.v1 import AppTest

from arbitrage import charts, data, insights, profiles, scoring as s
from views import head_to_head, screener

ROOT = Path(__file__).resolve().parent.parent
PAGES = ("profile", "screener", "head_to_head", "wealth_lab",
         "intelligence", "how_this_works")
ZERO = {f"weight_{k}": 0 for k in s.FACTORS}


def page(name: str, **preferences) -> AppTest:
    app = AppTest.from_string(
        f"from arbitrage import state\nfrom views import {name}\n"
        f"state.init()\ntry:\n    {name}.render()\n"
        "except state.EndPage:\n    pass", default_timeout=60)
    for key, value in preferences.items():
        app.session_state[key] = value
    return app.run()


def text(app: AppTest) -> str:
    parts = [e.proto.body for e in app.get("html")]
    for kind in (app.markdown, app.info, app.warning, app.header,
                 app.subheader, app.title):
        parts += [e.value for e in kind]
    return unescape("\n".join(parts))


class Pages(unittest.TestCase):
    def ok(self, app):
        self.assertEqual([e.value for e in app.exception], [])
        return app

    def test_the_app_starts_on_investor_profile(self):
        app = self.ok(AppTest.from_file(str(ROOT / "streamlit_app.py"),
                                        default_timeout=60).run())
        self.assertIn("Where you live is an investment decision.", text(app))
        self.assertIn("Data Provided by Zillow Group", text(app))

    def test_every_page_loads(self):
        for name in PAGES:
            with self.subTest(name):
                self.ok(page(name))

    def test_every_page_survives_all_zero_weights(self):
        for name in PAGES:
            with self.subTest(name):
                self.ok(page(name, **ZERO))

    def test_zero_weights_are_explained(self):
        for name in ("profile", "screener", "head_to_head", "intelligence"):
            with self.subTest(name):
                self.assertIn("nothing to score", text(page(name, **ZERO)))


class MovingBetweenPages(unittest.TestCase):
    """Uses the real app, so shared widgets behave as they do for visitors."""

    def setUp(self):
        self.app = AppTest.from_file(str(ROOT / "streamlit_app.py"),
                                     default_timeout=60).run()

    def open(self, name):
        pages = self.app.session_state["_pages"]
        self.app._page_hash = pages[name]._script_hash
        self.app.run()
        self.assertEqual([e.value for e in self.app.exception], [])
        return self.app

    def test_every_page_opens(self):
        for name, heading in (("screener", "Market Screener"),
                              ("compare", "Head-to-Head"),
                              ("wealth", "Wealth Lab"),
                              ("intelligence", "County Intelligence"),
                              ("method", "How This Works")):
            self.assertEqual(self.open(name).title[0].value, heading)

    def test_counties_carry_from_head_to_head_to_wealth_lab(self):
        self.open("compare")
        self.app.selectbox(key="_w_county_a").set_value("46083").run()
        self.app.selectbox(key="_w_county_b").set_value("05007").run()
        self.open("wealth")
        self.assertEqual(self.app.selectbox(key="_w_county_a").value, "46083")
        self.assertEqual(self.app.selectbox(key="_w_county_b").value, "05007")
        self.open("compare")
        self.assertEqual(self.app.selectbox(key="_w_county_a").value, "46083")

    def counties(self):
        return [self.app.selectbox(key=f"_w_county_{side}").value
                for side in "ab"]

    def press(self, label):
        next(b for b in self.app.button if b.label == label).click().run()
        self.assertEqual([e.value for e in self.app.exception], [])

    # Regression: the menu once reset both Wealth Lab selectors to Ada County.
    def test_default_counties_reach_wealth_lab_by_menu(self):
        self.open("compare")
        self.assertEqual(self.counties(), ["37119", "36061"])
        self.open("wealth")
        self.assertEqual(self.app.title[0].value, "Wealth Lab")
        self.assertEqual(self.counties(), ["37119", "36061"])

    def test_default_counties_reach_wealth_lab_by_button(self):
        self.open("compare")
        self.press("Run these two in Wealth Lab")
        self.assertEqual(self.app.title[0].value, "Wealth Lab")
        self.assertEqual(self.counties(), ["37119", "36061"])

    def test_changed_counties_reach_wealth_lab_by_button(self):
        self.open("compare")
        self.app.selectbox(key="_w_county_b").set_value("05007").run()
        self.press("Run these two in Wealth Lab")
        self.assertEqual(self.counties(), ["37119", "05007"])

    def test_opening_wealth_lab_first(self):
        self.open("wealth")
        self.assertEqual(self.counties(), ["37119", "36061"])

    def test_wealth_lab_changes_reach_head_to_head(self):
        self.open("wealth")
        self.app.selectbox(key="_w_county_a").set_value("05007").run()
        self.open("compare")
        self.assertEqual(self.counties(), ["05007", "36061"])

    def test_counties_survive_visiting_every_section(self):
        self.open("compare")
        self.app.selectbox(key="_w_county_a").set_value("46083").run()
        for name in ("method", "profile", "intelligence", "screener",
                     "wealth", "compare", "wealth"):
            self.open(name)
        self.assertEqual(self.counties(), ["46083", "36061"])

    def test_preferences_survive_a_round_trip(self):
        self.app.slider(key="_w_weight_finance_jobs").set_value(70).run()
        self.open("screener")
        self.app.number_input(key="_w_min_jobs").set_value(1000).run()
        self.app.text_input(key="_w_search").set_value("lake").run()
        self.open("wealth")
        self.app.number_input(key="_w_salary_a").set_value(77000).run()
        self.open("profile")
        self.assertEqual(
            self.app.slider(key="_w_weight_finance_jobs").value, 70)
        self.open("screener")
        self.assertEqual(self.app.number_input(key="_w_min_jobs").value, 1000)
        self.assertEqual(self.app.text_input(key="_w_search").value, "lake")
        self.open("wealth")
        self.assertEqual(self.app.number_input(key="_w_salary_a").value, 77000)


class InvestorProfile(unittest.TestCase):
    def test_types_add_to_100_and_name_every_factor(self):
        for kind in profiles.INVESTOR_TYPES:
            self.assertEqual(sum(kind.weights.values()), 100, kind.name)
            self.assertEqual(set(kind.weights), set(s.FACTORS), kind.name)

    def test_the_four_types_exist(self):
        self.assertEqual([k.name for k in profiles.INVESTOR_TYPES],
                         ["Deal Maker", "Wealth Builder", "Explorer",
                          "Strategist"])

    def test_choosing_a_type_then_resetting(self):
        app = page("profile")
        kind = profiles.INVESTOR_TYPES[2]
        app.button(key=f"type_{kind.name}").click().run()
        for key, value in kind.weights.items():
            self.assertEqual(app.session_state[f"weight_{key}"], value)
            self.assertEqual(app.slider(key=f"_w_weight_{key}").value, value)
        next(b for b in app.button
             if b.label == "Reset to default weights").click().run()
        for key, value in s.DEFAULT_WEIGHTS.items():
            self.assertEqual(app.session_state[f"weight_{key}"], value)

    def test_moving_a_slider_saves_the_weight(self):
        app = page("profile")
        app.slider(key="_w_weight_disasters").set_value(60).run()
        self.assertEqual(app.session_state["weight_disasters"], 60)
        self.assertIn("Custom weights", text(app))

    def test_saved_weights_reach_the_widgets_on_return(self):
        app = page("profile", weight_unemployment=80)
        self.assertEqual(app.slider(key="_w_weight_unemployment").value, 80)


class Screener(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scored = s.score_counties(data.load_profiles())
        cls.ranked = s.rank_counties(cls.scored)

    def test_table_matches_the_engine(self):
        shown = page("screener").dataframe[0].value
        self.assertEqual(shown["National rank"].tolist(),
                         self.ranked["rank"].tolist())
        self.assertEqual(shown["County"].tolist(),
                         self.ranked["name"].tolist())
        self.assertTrue((shown["Fit score"].to_numpy()
                         == self.ranked["fit_score"].to_numpy()).all())

    def test_every_type_matches_the_engine(self):
        for kind in profiles.INVESTOR_TYPES:
            expected = s.rank_counties(
                s.score_counties(data.load_profiles(), kind.weights))
            app = page("screener", **{f"weight_{k}": v
                                      for k, v in kind.weights.items()})
            self.assertEqual(app.dataframe[0].value["County"].tolist(),
                             expected["name"].tolist(), kind.name)

    def test_filters_keep_national_rank_and_score(self):
        out = screener.apply_filters(self.ranked, search="benton",
                                     states=["AR"])
        self.assertEqual(out["name"].tolist(), ["Benton County, AR"])
        self.assertEqual(out["rank"].iloc[0], 197)

    def test_state_filter_applies_to_the_table_and_the_map(self):
        import json
        expected = self.ranked[self.ranked["state"].isin(["AR", "TX"])]
        app = page("screener", states=["AR", "TX"])
        table = app.dataframe[0].value
        self.assertEqual(table["County"].tolist(), expected["name"].tolist())
        self.assertEqual(table["National rank"].tolist(),
                         expected["rank"].tolist())
        figure = json.loads(app.get("plotly_chart")[0].proto.spec)
        gray, shaded = figure["data"]
        self.assertEqual(sorted(shaded["locations"]),
                         sorted(expected["fips"]))
        self.assertEqual(len(gray["locations"]) + len(shaded["locations"]),
                         1366)
        self.assertIn("Outside your filters",
                      {note for _, note in gray["customdata"]})

    def test_state_filter_sits_in_the_first_row(self):
        app = page("screener")
        self.assertEqual(app.multiselect[0].label, "States")
        self.assertEqual(app.multiselect[0].key, "_w_states")

    def test_pay_filter_at_zero_keeps_counties_without_pay(self):
        no_pay = s.score_counties(data.load_profiles(), {
            **s.DEFAULT_WEIGHTS, "finance_pay": 0, "finance_jobs": 0,
            "finance_concentration": 0})
        ranked = s.rank_counties(no_pay, 0)
        self.assertEqual(len(screener.apply_filters(ranked)), 1358)
        self.assertEqual(len(screener.apply_filters(ranked, min_pay=1)), 1320)

    def test_each_filter(self):
        f = screener.apply_filters
        self.assertTrue((f(self.ranked, min_pay=150000)["finance_pay"]
                         >= 150000).all())
        self.assertTrue((f(self.ranked, max_rent=1200)["monthly_rent"]
                         <= 1200).all())
        self.assertTrue((f(self.ranked, max_share=15)["rent_share"]
                         <= 0.15).all())
        self.assertEqual(len(f(self.ranked)) - len(f(self.ranked,
                                                     hide_short=True)), 148)
        self.assertEqual(len(f(self.ranked)), 1088)

    def test_search_treats_symbols_as_text(self):
        self.assertEqual(len(screener.apply_filters(self.ranked,
                                                    search="(.*[")), 0)

    def test_no_matches_is_explained(self):
        for preferences in ({"search": "zzzz"}, {"min_jobs": 10**7}):
            app = page("screener", **preferences)
            self.assertEqual([e.value for e in app.exception], [])
            self.assertIn("No county matches", text(app))

    def test_download_matches_the_table_and_keeps_fips_text(self):
        shown = screener.apply_filters(self.ranked, states=["AL"])
        lines = screener.download_csv(shown).decode().splitlines()
        self.assertEqual(len(lines) - 1, len(shown))
        self.assertTrue(lines[1].split(",")[1].startswith("01"))


class MissingValues(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scored = s.score_counties(data.load_profiles())

    def test_dc_scores_when_finance_is_weighted_zero(self):
        no_finance = {**ZERO, "weight_monthly_rent": 25,
                      "weight_unemployment": 10, "weight_disasters": 5}
        app = page("intelligence", profile="11001", **no_finance)
        self.assertEqual([e.value for e in app.exception], [])
        body = text(app)
        self.assertIn("finance job count is unavailable", body)
        self.assertIn("How it scores", body)
        app = page("screener", min_jobs=0, **no_finance)
        self.assertIn("Washington, DC (District of Columbia)",
                      app.dataframe[0].value["County"].tolist())
        app = page("screener", **no_finance)
        self.assertNotIn("Washington, DC (District of Columbia)",
                         app.dataframe[0].value["County"].tolist())
        self.assertIn("can't be checked", text(app))
        app = page("head_to_head", county_a="11001", county_b="05007",
                   **no_finance)
        self.assertEqual([e.value for e in app.exception], [])

    def test_dc_profile_explains_itself(self):
        app = page("intelligence", profile="11001")
        self.assertEqual([e.value for e in app.exception], [])
        body = text(app)
        self.assertIn("District of Columbia", body)
        self.assertIn("Withheld by BLS", body)
        self.assertIn("Not scored", body)

    def test_every_unranked_county_has_a_working_profile(self):
        for fips in self.scored.loc[self.scored["fit_score"].isna(), "fips"]:
            with self.subTest(fips):
                app = page("intelligence", profile=fips)
                self.assertEqual([e.value for e in app.exception], [])

    def test_comparisons_with_missing_data(self):
        for a, b in (("11001", "05007"), ("05007", "11001"),
                     ("11001", "09001"), ("09001", "36061")):
            with self.subTest((a, b)):
                app = page("head_to_head", county_a=a, county_b=b)
                self.assertEqual([e.value for e in app.exception], [])
                self.assertRegex(text(app), "Withheld by BLS|Not matched")

    def test_same_county_twice_is_explained(self):
        for name in ("head_to_head", "wealth_lab"):
            app = page(name, county_a="05007", county_b="05007")
            self.assertIn("two different counties", text(app))

    def test_blank_values_never_look_like_numbers(self):
        for _, county in self.scored.iterrows():
            for key in s.FACTORS:
                if pd.isna(county[key]):
                    shown = insights.value_text(county, key).split(" (")[0]
                    self.assertIn(shown, ("Withheld by BLS", "Not matched"))

    def test_rent_share_always_shows_the_dollar_rent(self):
        for _, county in self.scored.iterrows():
            self.assertRegex(insights.value_text(county, "rent_share"),
                             r"\(\$[\d,]+ a month\)")

    def test_advantage_respects_direction_and_blanks(self):
        rows = self.scored.set_index("fips", drop=False)
        ny, charlotte, dc = rows.loc["36061"], rows.loc["37119"], \
            rows.loc["11001"]
        check = head_to_head.advantage
        self.assertEqual(check(ny, charlotte, "finance_pay"), ny["name"])
        self.assertEqual(check(ny, charlotte, "unemployment"),
                         charlotte["name"])
        self.assertEqual(check(ny, dc, "finance_pay"), "Can't compare")


class WealthLab(unittest.TestCase):
    def test_salary_starts_blank_and_rent_starts_at_zillow(self):
        app = page("wealth_lab", county_a="05007", county_b="36061")
        self.assertIsNone(app.number_input(key="_w_salary_a").value)
        self.assertEqual(app.number_input(key="_w_rent_a").value, 1607)
        self.assertIn("Enter the salary you expect", text(app))

    def test_results_appear_after_both_salaries(self):
        app = page("wealth_lab")
        app.number_input(key="_w_salary_a").set_value(85000)
        app.number_input(key="_w_salary_b").set_value(110000).run()
        self.assertEqual([e.value for e in app.exception], [])
        self.assertIn("After five years", text(app))
        self.assertIn("under these assumptions", text(app))

    def example(self, **preferences):
        app = page("wealth_lab", **preferences)
        app.button(key="show_example").click().run()
        self.assertEqual([e.value for e in app.exception], [])
        return app

    def test_no_numbers_appear_until_asked(self):
        body = text(page("wealth_lab"))
        self.assertNotIn("After five years", body)
        self.assertNotIn("made-up salary of", body)

    def test_example_is_labeled_and_never_becomes_your_salary(self):
        app = self.example()
        body = text(app)
        self.assertIn("Illustrative example", body)
        self.assertIn("made-up salary of $110,000", body)
        self.assertIn("not what a job there pays", body)
        self.assertIn("After five years", body)
        for side in "ab":
            self.assertIsNone(app.number_input(key=f"_w_salary_{side}").value)
            self.assertIsNone(app.session_state[f"salary_{side}"])
        for chart in app.get("plotly_chart"):
            self.assertIn("Illustrative example", chart.proto.figure.spec
                          if hasattr(chart.proto, "figure")
                          and chart.proto.figure.spec else chart.proto.spec)

    def test_rent_gap_before_any_salary(self):
        # (4,779 - 1,732) x 12 = 36,564; divided by 75% = 48,752
        body = text(page("wealth_lab"))
        self.assertIn("New York County, NY runs $36,564 a year more", body)
        self.assertIn("about $48,800 of extra salary", body)

    def test_example_can_be_hidden(self):
        app = self.example()
        app.button(key="hide_example").click().run()
        self.assertNotIn("After five years", text(app))

    def test_your_salaries_replace_the_example(self):
        app = self.example()
        app.number_input(key="_w_salary_a").set_value(90000)
        app.number_input(key="_w_salary_b").set_value(120000).run()
        body = text(app)
        self.assertIn("After five years", body)
        self.assertNotIn("made-up salary of", body)

    def test_one_salary_never_mixes_with_the_example(self):
        app = self.example()
        app.number_input(key="_w_salary_a").set_value(90000).run()
        body = text(app)
        self.assertNotIn("After five years", body)
        self.assertIn("New York County, NY to see results", body)

    def test_example_ignores_average_pay_and_covers_costs(self):
        from arbitrage.wealth import Outlook, Plan, example_salary, simulate
        plans = [Plan(0, 1732, .25, 1500), Plan(0, 4779, .25, 1500)]
        salary = example_salary(plans, Outlook())
        self.assertEqual(salary % 10_000, 0)
        for amount, covered in ((salary, True), (salary - 10_000, False)):
            saved = [simulate(Plan(amount, p.rent, p.tax_rate,
                                   p.other_expenses), Outlook())[0]["savings"]
                     for p in plans]
            self.assertEqual(all((x > 0).all() for x in saved), covered)
        self.assertIsNone(example_salary([Plan(0, 10**7, .25, 0)], Outlook()))

    def test_example_survives_every_kind_of_county(self):
        for a, b in (("11001", "09001"), ("46083", "05007"),
                     ("06075", "25019")):
            with self.subTest((a, b)):
                self.example(county_a=a, county_b=b)

    def test_changing_county_clears_its_salary(self):
        app = page("wealth_lab")
        app.number_input(key="_w_salary_a").set_value(85000).run()
        app.selectbox(key="_w_county_a").set_value("05007").run()
        self.assertIsNone(app.number_input(key="_w_salary_a").value)
        self.assertEqual(app.number_input(key="_w_rent_a").value, 1607)

    def test_swap_takes_the_numbers_along(self):
        app = page("wealth_lab")
        app.number_input(key="_w_salary_a").set_value(85000)
        app.number_input(key="_w_rent_a").set_value(1234).run()
        next(b for b in app.button if b.label == "Swap").click().run()
        self.assertEqual(app.selectbox(key="_w_county_b").value, "37119")
        self.assertEqual(app.number_input(key="_w_salary_b").value, 85000)
        self.assertEqual(app.number_input(key="_w_rent_b").value, 1234)

    def test_shortfall_is_flagged(self):
        app = page("wealth_lab")
        app.number_input(key="_w_salary_a").set_value(40000)
        app.number_input(key="_w_salary_b").set_value(40000).run()
        warning = "\n".join(w.value for w in app.warning)
        self.assertIn("spending exceeds take-home pay", warning)
        self.assertIn("Negative balances don't incur borrowing costs", warning)

    def test_no_shortfall_warning_when_savings_cover_costs(self):
        app = page("wealth_lab")
        app.number_input(key="_w_salary_a").set_value(150000)
        app.number_input(key="_w_salary_b").set_value(150000).run()
        self.assertEqual(len(app.warning), 0)

    def test_borrowing_costs_are_always_explained(self):
        self.assertIn("Negative balances don't incur borrowing costs",
                      text(page("wealth_lab")))

    def test_unranked_counties_work(self):
        app = page("wealth_lab", county_a="11001", county_b="09001")
        self.assertEqual([e.value for e in app.exception], [])


class Insights(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scored = s.score_counties(data.load_profiles())
        cls.ranked = s.rank_counties(cls.scored)
        cls.row = cls.scored.set_index("fips", drop=False)
        history = data.load_rent_history().pivot(
            index="month_end", columns="fips", values="rent_zori")
        cls.growth = history.iloc[-1] / history.iloc[-61] - 1

    def find(self, fips):
        return dict(insights.county_insights(
            self.row.loc[fips], self.scored, self.ranked, s.DEFAULT_WEIGHTS,
            self.growth))

    def test_every_county_gives_clean_sentences(self):
        for fips in self.row.index:
            for heading, sentence in self.find(fips).items():
                self.assertNotIn("nan", sentence.lower().split())
                self.assertTrue(sentence.endswith("."), sentence)

    def test_missing_finance_data_gives_no_finance_findings(self):
        for fips in ("11001", "09001"):
            self.assertLessEqual(set(self.find(fips)), {"Rent trend"})

    def test_rent_trend_needs_both_months(self):
        for fips in self.row.index:
            self.assertEqual("Rent trend" in self.find(fips),
                             pd.notna(self.growth[fips]))

    def test_numbers_match_the_data(self):
        found, benton = self.find("05007"), self.row.loc["05007"]
        self.assertIn(f"{benton['rent_share']:.1%}", found["Pay against rent"])
        arkansas = self.ranked[self.ranked["state"] == "AR"]
        place = arkansas["fips"].tolist().index("05007") + 1
        self.assertIn(f"ranks {place} of {len(arkansas)} ", found["In its state"])

    def test_suggested_weight_change_really_flips_the_result(self):
        pairs = [("37119", "36061"), ("05007", "05143"), ("46083", "19049"),
                 ("06075", "48113"), ("27053", "17031")]
        flips = 0
        for kind in profiles.INVESTOR_TYPES:
            for a, b in pairs:
                change = insights.lead_change(self.row.loc[a], self.row.loc[b],
                                              kind.weights)
                if not change:
                    continue
                flips += 1
                before = s.score_counties(data.load_profiles(), kind.weights)
                after = s.score_counties(
                    data.load_profiles(), {**kind.weights,
                                           change[0]: change[1]})
                gaps = [t.set_index("fips")["fit_score"] for t in (before, after)]
                self.assertLess((gaps[0][a] - gaps[0][b])
                                * (gaps[1][a] - gaps[1][b]), 0)
        self.assertGreater(flips, 0)

    def test_a_county_better_at_everything_cannot_be_overtaken(self):
        best = pd.Series({f"pct_{k}": 90 for k in s.FACTORS})
        worst = pd.Series({f"pct_{k}": 10 for k in s.FACTORS})
        self.assertIsNone(insights.lead_change(best, worst, s.DEFAULT_WEIGHTS))

    def test_comparisons_with_missing_data_stay_silent(self):
        found = dict(insights.comparison_insights(
            self.row.loc["11001"], self.row.loc["05007"], s.DEFAULT_WEIGHTS,
            self.growth, head_to_head.type_winners("11001", "05007")))
        self.assertLessEqual(set(found), {"Rent trend"})

    def test_relative_weaknesses_always_exist(self):
        """Even where no score is 25 or lower."""
        complete = self.scored[self.scored["fit_score"].notna()]
        without = 0
        for _, county in complete.iterrows():
            _, weak = insights.strengths_and_weaknesses(county)
            high, low = insights.relative_extremes(county)
            self.assertEqual(len(low), 2)
            self.assertFalse(set(high) & set(low))
            scores = sorted(county[f"pct_{k}"] for k in s.FACTORS)
            self.assertEqual([county[f"pct_{k}"] for k in low], scores[:2])
            without += not weak
        self.assertEqual(without, 229)

    def test_relative_weaknesses_are_shown_and_labeled(self):
        complete = self.scored[self.scored["fit_score"].notna()]
        fips = next(c["fips"] for _, c in complete.iterrows()
                    if not insights.strengths_and_weaknesses(c)[1])
        body = text(page("intelligence", profile=fips))
        self.assertIn("Relative weaknesses", body)
        self.assertIn("No measure scores 25 or lower", body)


class Charts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scored = s.score_counties(data.load_profiles())
        cls.ranked = s.rank_counties(cls.scored)

    def test_map_scale_is_always_0_to_100(self):
        for shown in (self.ranked, self.ranked.head(3), self.ranked.tail(1)):
            trace = charts.score_map(shown, self.scored.head(0)
                                     .assign(note="")).data[-1]
            self.assertEqual((trace.zmin, trace.zmax), (0, 100))
            self.assertEqual(list(trace.colorbar.tickvals),
                             [0, 25, 50, 75, 100])

    def test_weight_bars_are_drawn_out_of_100(self):
        app = page("profile", **{f"weight_{k}": 100 if k == "finance_pay"
                                 else 0 for k in s.FACTORS})
        self.assertIn("width:100.0%", text(app))
        app = page("profile")
        self.assertIn("width:25.0%", text(app))     # 25% weight, 25% of track
        self.assertNotIn("width:100.0%", text(app))

    def test_rent_gaps_stay_blank(self):
        rent = data.rent_series(data.load_rent_history(), "36061")
        figure = charts.rent_lines([("New York", rent)])
        self.assertEqual(pd.isna(figure.data[0].y).sum(), rent.isna().sum())
        self.assertFalse(figure.data[0].connectgaps)


class Methodology(unittest.TestCase):
    def test_required_disclosures(self):
        body = text(page("how_this_works"))
        for phrase in ("including itself", "not a starting salary",
                       "where people work", "Washington, DC", "Connecticut",
                       "don't predict future", "11.6%", "FIPS",
                       "197 of 1,088", "not part of the fit score",
                       "(940 + 1 ÷ 2) ÷ 1,319 × 100 = **71.3**",
                       "(568 + 0 ÷ 2) ÷ 1,365 × 100 = **41.6**"):
            self.assertIn(phrase, body)

    def test_outdated_claims_are_gone(self):
        body = text(page("how_this_works"))
        for phrase in ("Pay counts twice", "needs all seven",
                       "reference population of **1,320", "N** is 1,320"):
            self.assertNotIn(phrase, body)

    def test_quoted_counts_are_true(self):
        full = data.load_profiles()
        pay, rent = full["finance_pay"].dropna(), full["monthly_rent"]
        self.assertEqual((pay < 96387).sum(), 940)
        self.assertEqual((pay == 96387).sum() - 1, 1)
        self.assertEqual(len(pay), 1320)
        benton = rent[full["fips"] == "05007"].iloc[0]
        self.assertEqual((rent > benton).sum(), 568)
        self.assertEqual((rent == benton).sum() - 1, 0)
        self.assertEqual(len(rent), 1366)


if __name__ == "__main__":
    unittest.main()
