"""Visitor preferences that survive moving between sections.

Streamlit forgets a widget's value once its page is left, so each preference
lives under its own name and the widget uses a separate "_w_" key.
"""
import pandas as pd
import streamlit as st

from arbitrage import data, scoring as s

DEFAULTS = {
    **{f"weight_{k}": int(v) for k, v in s.DEFAULT_WEIGHTS.items()},
    "search": "", "states": [], "min_jobs": s.DEFAULT_MIN_JOBS,
    "min_pay": 0, "max_rent": 0, "max_share": 100, "hide_short": False,
    "county_a": "37119", "county_b": "36061", "profile": "05007",
    "salary_a": None, "salary_b": None, "rent_a": 0, "rent_b": 0,
    "tax_a": 25.0, "tax_b": 25.0, "other_a": 1500, "other_b": 1500,
    "salary_growth": 3.0, "rent_growth": 3.0, "expense_growth": 2.0,
    "annual_return": 5.0, "example": False,
}


class EndPage(Exception):
    """Nothing more to show. Unlike st.stop, it leaves room for the footer."""


def init() -> None:
    for name, value in DEFAULTS.items():
        st.session_state.setdefault(name, value)


def _save(name: str) -> None:
    st.session_state[name] = st.session_state["_w_" + name]


def bind(name: str) -> dict:
    """Arguments that connect a widget to a saved preference."""
    key = "_w_" + name
    # Set on every run: a widget shared by two pages starts over on the second.
    # Callbacks run first, so the saved preference is always current here.
    st.session_state[key] = st.session_state[name]
    return {"key": key, "on_change": _save, "args": (name,)}


def put(**values) -> None:
    """Set preferences from a callback, or right before changing page."""
    for name, value in values.items():
        st.session_state[name] = value
        st.session_state["_w_" + name] = value


def weights() -> dict:
    return {k: st.session_state[f"weight_{k}"] for k in s.FACTORS}


def set_weights(new: dict) -> None:
    put(**{f"weight_{k}": int(v) for k, v in new.items()})


@st.cache_data
def _scored(weight_items: tuple) -> pd.DataFrame:
    return s.score_counties(data.load_profiles(), dict(weight_items))


@st.cache_data(show_spinner="Loading county data…")
def counties() -> pd.DataFrame:
    return data.load_profiles()


@st.cache_data
def rent_history() -> pd.DataFrame:
    return data.load_rent_history()


@st.cache_data
def rent_for(fips: str) -> pd.Series:
    return data.rent_series(rent_history(), fips)


@st.cache_data
def rent_growth() -> pd.Series:
    """Five-year rent change by FIPS. Blank unless both months were reported."""
    table = rent_history().pivot(index="month_end", columns="fips",
                                 values="rent_zori").sort_index()
    return table.iloc[-1] / table.iloc[-61] - 1


def scored_with(new: dict) -> pd.DataFrame:
    """Every county scored with a given set of weights."""
    return _scored(tuple(new.items()))


def scored() -> pd.DataFrame:
    """Every county scored with the visitor's weights, or a clear end."""
    try:
        return _scored(tuple(weights().items()))
    except s.NoWeightsError:
        st.warning("All seven weights are zero, so there is nothing to score. "
                   "Raise at least one in Investor Profile.")
        st.button("Restore default weights", on_click=set_weights,
                  args=(s.DEFAULT_WEIGHTS,))
        raise EndPage from None


def go(page: str) -> None:
    """Open another section. Does nothing when a page is tested alone."""
    pages = st.session_state.get("_pages")
    if pages:
        st.switch_page(pages[page])


def county_picker(label: str, name: str, table: pd.DataFrame) -> str:
    names = table.set_index("fips")["name"].sort_values()
    return st.selectbox(label, names.index.tolist(),
                        format_func=names.get, **bind(name))
