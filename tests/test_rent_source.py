"""Where rents come from, and keeping them out of this project's files."""
import io
from pathlib import Path
import tomllib
import unittest
from unittest import mock
from urllib.error import URLError

import pandas as pd
import streamlit as st
from streamlit.testing.v1 import AppTest

from arbitrage import data, scoring as s
from tests.test_app import PAGES, ROOT, ZERO, page, text
from views import screener

CREDIT = "Data Provided by Zillow Group"


class Loading(unittest.TestCase):
    """Starts and ends with an empty cache, so failures can't leak."""

    def setUp(self):
        self.clear()
        self.addCleanup(self.clear)

    @staticmethod
    def clear():
        data._rent_file.cache_clear()
        st.cache_data.clear()

    def test_the_source_is_pinned_to_one_version(self):
        self.assertRegex(data.RENT_URL, r"/fda-data/[0-9a-f]{40}/")
        self.assertRegex(data.RENT_SHA256, r"^[0-9a-f]{64}$")

    def test_the_file_is_downloaded_once(self):
        with mock.patch.object(data, "_download",
                               wraps=data._download) as download:
            data.load_counties()
            data.load_profiles()
            data.load_rent_history()
        self.assertEqual(download.call_count, 1)

    def test_a_changed_file_is_refused(self):
        with mock.patch.object(data, "_download", return_value=b"changed"):
            with self.assertRaisesRegex(data.RentDataError, "verified"):
                data.load_counties()

    def test_every_connection_problem_is_retried_then_explained(self):
        for error in (URLError("offline"), TimeoutError(),
                      ConnectionResetError(), data.HTTPException()):
            with self.subTest(error), mock.patch.object(
                    data, "urlopen", side_effect=error) as opened:
                with self.assertRaisesRegex(data.RentDataError, "reach"):
                    data._download(wait=0)
                self.assertEqual(opened.call_count, 3)

    def test_a_brief_outage_is_survived(self):
        good = io.BytesIO(b"rents")
        with mock.patch.object(data, "urlopen",
                               side_effect=[URLError("offline"), good]):
            self.assertEqual(data._download(wait=0), b"rents")

    def test_failures_are_not_remembered(self):
        with mock.patch.object(data, "_download", return_value=b"changed"):
            self.assertRaises(data.RentDataError, data.load_counties)
        self.assertEqual(len(data.load_counties()), 1366)

    def test_visitors_see_a_clear_message_and_can_retry(self):
        app = AppTest.from_file(str(ROOT / "streamlit_app.py"),
                                default_timeout=60)
        with mock.patch.object(data, "_download", side_effect=(
                data.RentDataError("We couldn't reach the source."))):
            app.run()
        self.assertEqual([e.value for e in app.exception], [])
        self.assertEqual(app.title[0].value, "Rent data is unavailable")
        self.assertIn("we never estimate it", app.error[0].value)
        self.assertEqual(len(app.slider), 0)
        next(b for b in app.button if b.label == "Try again").click().run()
        self.assertEqual(len(app.error), 0)
        self.assertEqual(len(app.slider), 7)


class KeepingRentsOut(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ranked = s.rank_counties(s.score_counties(data.load_profiles()))
        cls.csv = pd.read_csv(io.BytesIO(screener.download_csv(cls.ranked)),
                              dtype={"fips": str})

    def test_the_download_has_only_these_columns(self):
        self.assertEqual(list(self.csv), [
            "rank", "fips", "county", "state", "fit_score", "finance_pay",
            "finance_jobs", "finance_concentration", "unemployment",
            "domestic_migration", "disasters", "rent_credit"])
        self.assertEqual(len(self.csv), len(self.ranked))
        self.assertTrue(self.csv["rent_credit"].str.contains(CREDIT).all())

    def test_no_download_column_follows_rent(self):
        for rent in ("monthly_rent", "rent_share"):
            for column in self.csv.select_dtypes("number"):
                self.assertFalse(
                    (self.csv[column] == self.ranked[rent]).any(),
                    (column, rent))

    def test_tables_cannot_be_exported(self):
        settings = tomllib.loads(
            (ROOT / ".streamlit" / "config.toml").read_text())
        self.assertTrue(settings["client"]["disableDataExport"])

    def test_the_saved_data_has_only_government_columns(self):
        table = pd.read_csv(data.GOVERNMENT_FILE, dtype={"fips": str})
        self.assertEqual(list(table), [
            "fips", "finance_pay", "finance_jobs", "finance_concentration",
            "fin_status", "unemployment", "domestic_migration", "disasters",
            "popestimate2024", "cbsa_title"])
        # Every county, so it doesn't reveal which ones Zillow covers.
        self.assertEqual(len(table), 3152)

    def test_no_zillow_file_is_stored_where_the_site_could_publish_it(self):
        allowed = {data.GOVERNMENT_FILE.name}
        self.assertEqual(
            {f.name for f in (ROOT / "data").iterdir()
             if not f.name.startswith(".")}, allowed)


class Credit(unittest.TestCase):
    def open(self, name, **preferences):
        app = AppTest.from_file(str(ROOT / "streamlit_app.py"),
                                default_timeout=60)
        for key, value in preferences.items():
            app.session_state[key] = value
        app.run()
        pages = app.session_state["_pages"]
        app._page_hash = pages[name]._script_hash
        return app.run()

    # Regression: pages that stop early once lost the footer.
    def test_every_page_credits_zillow_even_when_it_stops_early(self):
        for name in ("profile", "screener", "compare", "wealth",
                     "intelligence", "method"):
            for preferences in ({}, ZERO):
                with self.subTest((name, bool(preferences))):
                    body = text(self.open(name, **preferences))
                    self.assertEqual(body.count("For education only"), 1)
                    self.assertIn(CREDIT, body)

    def test_pages_credit_zillow_beside_the_rents(self):
        for name in PAGES:        # tested alone, without the footer
            with self.subTest(name):
                self.assertIn(CREDIT, text(page(name)))

    def test_documents_that_quote_rents_credit_zillow(self):
        for name in ("methodology.md", "README.md", "DATA.md"):
            self.assertIn(CREDIT, (ROOT / name).read_text(), name)


class Accessibility(unittest.TestCase):
    def test_every_chart_has_a_description(self):
        for name in PAGES:
            app = page(name)
            if name == "wealth_lab":
                app.button(key="show_example").click().run()
            with self.subTest(name):
                self.assertEqual(text(app).count('<p class="sr">'),
                                 len(app.get("plotly_chart")))

    def test_descriptions_never_show_blank_values(self):
        for a, b in (("11001", "09001"), ("05007", "11001")):
            body = text(page("head_to_head", county_a=a, county_b=b))
            body += text(page("intelligence", profile=a))
            for bad in ("$nan", " nan", "NaT"):
                self.assertNotIn(bad, body)

    def test_wealth_lab_fields_have_different_labels(self):
        labels = [n.label for n in page("wealth_lab").number_input]
        self.assertEqual(len(labels), 12)
        self.assertEqual(len(set(labels)), 12, labels)

    def test_the_map_has_a_failure_message(self):
        self.assertIn("map hasn't loaded", text(page("screener")))


if __name__ == "__main__":
    unittest.main()
