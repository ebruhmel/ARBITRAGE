"""Head-to-Head: compare any two counties."""
from html import escape

import pandas as pd
import streamlit as st

from arbitrage import charts, describe, scoring as s, state, ui
from arbitrage.insights import (NOUNS, SHORT_LABELS, comparison_insights,
                                value_text)
from arbitrage.profiles import INVESTOR_TYPES


def county_row(scored: pd.DataFrame, fips: str) -> pd.Series:
    return scored[scored["fips"] == fips].iloc[0]


def rank_text(county: pd.Series, ranked: pd.DataFrame) -> str:
    match = ranked.loc[ranked["fips"] == county["fips"], "rank"]
    if len(match):
        return f"Ranked {match.iloc[0]:,} of {len(ranked):,}"
    return s.ranking_status(county, st.session_state["min_jobs"],
                            state.weights())


def _swap() -> None:
    """Trade places, taking each county's Wealth Lab numbers along."""
    get = st.session_state
    for name in ("county", "salary", "rent", "tax", "other"):
        state.put(**{f"{name}_a": get[f"{name}_b"],
                     f"{name}_b": get[f"{name}_a"]})
    get["_lab_county_a"], get["_lab_county_b"] = (
        get.get("_lab_county_b"), get.get("_lab_county_a"))


def pick_two(table: pd.DataFrame) -> tuple[str, str]:
    """County pickers shared by Head-to-Head and Wealth Lab."""
    left, right, swap = st.columns([3, 3, 1], vertical_alignment="bottom")
    with left:
        a = state.county_picker("First county", "county_a", table)
    with right:
        b = state.county_picker("Second county", "county_b", table)
    swap.button("Swap", on_click=_swap, width="stretch")
    return a, b


def advantage(a: pd.Series, b: pd.Series, key: str) -> str:
    x, y = a[key], b[key]
    if pd.isna(x) or pd.isna(y):
        return "Can't compare"
    if x == y:
        return "Tie"
    return a["name"] if (x > y) == s.MEASURES[key].higher_is_better \
        else b["name"]


def _advantage_cell(a: pd.Series, b: pd.Series, key: str) -> str:
    """The winner's name beside its colored marker."""
    winner = advantage(a, b, key)
    for side, county in (("a", a), ("b", b)):
        if winner == county["name"]:
            return ui.Markup(f'<span class="key {side}"></span>'
                             f"{escape(winner)}")
    return winner


def type_winners(fips_a: str, fips_b: str) -> dict[str, str | None]:
    """Which county scores higher for each investor type, if either."""
    winners = {}
    for kind in INVESTOR_TYPES:
        table = state.scored_with(kind.weights)
        a, b = county_row(table, fips_a), county_row(table, fips_b)
        gap = a["fit_score"] - b["fit_score"]
        winners[kind.name] = None if pd.isna(gap) or abs(gap) < 0.05 else (
            a["name"] if gap > 0 else b["name"])
    return winners


def summary(a: pd.Series, b: pd.Series) -> str:
    wins = [advantage(a, b, k) for k in s.FACTORS]
    text = (f"{a['name']} leads on {wins.count(a['name'])} of 7 measures and "
            f"{b['name']} leads on {wins.count(b['name'])}.")
    if pd.isna(a["fit_score"]) or pd.isna(b["fit_score"]):
        return text + " Missing data means there is no overall winner."
    weights = s.normalize_weights(state.weights())
    gaps = {k: weights[k] * (a[f"pct_{k}"] - b[f"pct_{k}"])
            for k in s.weighted_factors(weights)}
    if abs(a["fit_score"] - b["fit_score"]) < 0.05:
        return text + " Their overall scores are level."
    winner = a if a["fit_score"] > b["fit_score"] else b
    sign = 1 if winner is a else -1
    key = max(gaps, key=lambda k: sign * gaps[k])
    return (text + f" With your weights, {winner['name']} scores higher, "
            f"helped most by {NOUNS[key]}.")


def _points(a: pd.Series, b: pd.Series) -> None:
    weights = s.normalize_weights(state.weights())

    def cell(county, key):
        if not weights[key]:
            return "0.00"
        points = county[f"pct_{key}"] * weights[key]
        return "–" if pd.isna(points) else f"{points:.2f}"

    def pct(county, key):
        value = county[f"pct_{key}"]
        return "–" if pd.isna(value) else f"{value:.1f}"

    rows = [[SHORT_LABELS[k], f"{weights[k]:.1%}", pct(a, k), pct(b, k),
             cell(a, k), cell(b, k)] for k in s.FACTORS]
    rows.append(["Fit score", "100%", "", "", ui.score_text(a["fit_score"]),
                 ui.score_text(b["fit_score"])])
    ui.table(["Measure", "Your weight", f"{a['name']} score",
              f"{b['name']} score", f"{a['name']} points",
              f"{b['name']} points"], rows, numeric={1, 2, 3, 4, 5},
             total=True)


def render() -> None:
    ui.title("Head-to-Head",
             "Put two counties side by side and see where each one wins.")
    scored = state.scored()
    fips_a, fips_b = pick_two(scored)
    if fips_a == fips_b:
        st.info("Choose two different counties to compare them.")
        return
    a, b = county_row(scored, fips_a), county_row(scored, fips_b)
    ranked = s.rank_counties(scored, st.session_state["min_jobs"])
    ui.duo(*((c["name"], ui.score_text(c["fit_score"]), rank_text(c, ranked))
             for c in (a, b)))
    ui.say(summary(a, b))
    ui.insights(comparison_insights(a, b, state.weights(),
                                    state.rent_growth(),
                                    type_winners(fips_a, fips_b)))

    st.header("Key numbers", anchor=False)
    ui.table(["Measure", a["name"], b["name"], "Advantage"],
             [[f.label, value_text(a, k), value_text(b, k),
               _advantage_cell(a, b, k)] for k, f in s.FACTORS.items()]
             + [[s.RENT_SHARE.label + " (context, not scored)",
                 value_text(a, "rent_share"), value_text(b, "rent_share"),
                 _advantage_cell(a, b, "rent_share")]])
    ui.small("Average finance pay covers everyone in the industry, including "
             "executives. It is not a starting salary. Rent share is shown "
             "for context and is not part of the fit score. "
             + ui.RENT_CREDIT)

    st.header("Strengths and weaknesses", anchor=False)
    if pd.isna(a["fit_score"]) and pd.isna(b["fit_score"]):
        st.info("Neither county has data for every measure you weight, so "
                "neither can be scored.")
    else:
        ui.small("Scores from 0 to 100. Further right is better on every "
                 "measure, including rent and unemployment.")
        ui.chart(charts.dumbbell(a, b), "dumbbell",
                 describe.dumbbell(a, b))
        st.header("How the scores add up", anchor=False)
        ui.small("Score times weight gives the points each measure adds.")
        _points(a, b)

    st.header("Monthly rent", anchor=False)
    ui.small("Typical asking rent. Months Zillow did not report are left "
             f"blank. {ui.RENT_CREDIT}")
    rents = [(c["name"], state.rent_for(c["fips"])) for c in (a, b)]
    ui.chart(charts.rent_lines(rents), "rent", describe.rent_lines(rents))
    if st.button("Run these two in Wealth Lab", type="primary"):
        state.go("wealth")
