"""ARBITRAGE. Run with: streamlit run streamlit_app.py"""
from pathlib import Path

import streamlit as st

from arbitrage import data, state, ui
from views import (head_to_head, how_this_works, intelligence, profile,
                   screener, wealth_lab)

ASSETS = Path(__file__).resolve().parent / "assets"
st.set_page_config(page_title="ARBITRAGE", layout="wide",
                   page_icon=str(ASSETS / "icon.svg"))
st.logo(str(ASSETS / "logo.svg"), size="large")
st.html(ui.CSS)
state.init()

PAGES = {
    "profile": st.Page(profile.render, title="Investor Profile",
                       url_path="investor-profile", default=True),
    "screener": st.Page(screener.render, title="Market Screener",
                        url_path="market-screener"),
    "compare": st.Page(head_to_head.render, title="Head-to-Head",
                       url_path="head-to-head"),
    "wealth": st.Page(wealth_lab.render, title="Wealth Lab",
                      url_path="wealth-lab"),
    "intelligence": st.Page(intelligence.render, title="County Intelligence",
                            url_path="county-intelligence"),
    "method": st.Page(how_this_works.render, title="How This Works",
                      url_path="how-this-works"),
}
st.session_state["_pages"] = PAGES
page = st.navigation(list(PAGES.values()), position="top")
try:
    state.counties()             # the first visit loads the data
    page.run()
except state.EndPage:
    pass
except data.RentDataError as error:
    ui.data_unavailable(str(error))
ui.footer()                     # credits the sources on every page
