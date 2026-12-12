"""County Intelligence: a research profile for any county."""
import pandas as pd
import streamlit as st

from arbitrage import charts, describe, scoring as s, state, ui
from arbitrage.insights import (county_insights, data_warnings,
                                relative_extremes, strengths_and_weaknesses,
                                value_text)
from views.head_to_head import county_row, rank_text


def _card(county: pd.Series, key: str) -> tuple[str, str, str]:
    score = county[f"pct_{key}"]
    detail = "Not scored" if pd.isna(score) else f"Score {score:.0f} of 100"
    label, value = s.FACTORS[key].label, value_text(county, key)
    if key == "monthly_rent":
        value = value.removesuffix(" a month")
        share = county["rent_share"]
        detail = ("A month. " if pd.isna(share) else
                  f"{share:.1%} of average finance pay. ") + detail
    elif key == "domestic_migration" and value.endswith(" per 1,000"):
        value = value.removesuffix(" per 1,000")
        detail = f"Per 1,000 residents. {detail}"
    return label, value, detail


def _bullets(county: pd.Series, keys: list[str]) -> None:
    ui.notes([f"{s.FACTORS[k].label}: {value_text(county, k)}. "
              f"Score {county[f'pct_{k}']:.0f} of 100." for k in keys])


def _strengths_and_weaknesses(county: pd.Series) -> None:
    """Clear strengths and weaknesses, or the relative ones if there are none."""
    strong, weak = strengths_and_weaknesses(county)
    highest, lowest = relative_extremes(county)
    sides = (("Strengths", strong, highest, "75 or higher", "highest"),
             ("Weaknesses", weak, lowest, "25 or lower", "lowest"))
    for column, (name, clear, relative, cutoff, end) in zip(st.columns(2),
                                                            sides):
        with column:
            st.subheader(name if clear else f"Relative {name.lower()}",
                         anchor=False)
            if not clear:
                ui.small(f"No measure scores {cutoff}, so these are its "
                         f"two {end}.")
            _bullets(county, clear or relative)


def _rent_fact(rent: pd.Series) -> str:
    now, before = rent.iloc[-1], rent.iloc[-13]
    text = f"${now:,.0f} a month in {rent.index[-1]:%B %Y}."
    if pd.notna(before):
        change = now / before - 1
        text += (f" That is {'up' if change >= 0 else 'down'} "
                 f"{abs(change):.1%} from a year earlier.")
    return text + " Months Zillow did not report are left blank."


def _open(fips: str, page: str) -> None:
    """Make this the first county, keeping the second one different."""
    others = (st.session_state["county_b"], st.session_state["county_a"],
              "37119", "36061")
    state.put(county_a=fips, county_b=next(o for o in others if o != fips))
    state.go(page)


def render() -> None:
    ui.title("County Intelligence",
             "A research profile for any of the 1,366 counties we cover, "
             "including those we can't rank.")
    scored = state.scored()
    fips = state.county_picker("County", "profile", scored)
    c = county_row(scored, fips)
    rent = state.rent_for(fips)
    ranked = s.rank_counties(scored, st.session_state["min_jobs"])
    has_score = pd.notna(c["fit_score"])

    st.header(c["name"], anchor=False)
    facts = []
    if pd.notna(c["metro"]):
        facts.append(f"Part of the {c['metro']} area.")
    if pd.notna(c["popestimate2024"]):
        facts.append(f"{c['popestimate2024']:,.0f} residents in 2024.")
    ui.small(" ".join(facts + [rank_text(c, ranked) + "."]).replace("..", "."))

    ui.cards([
        ("Fit score", ui.score_text(c["fit_score"]), "With your weights"),
        *(_card(c, k) for k in s.FACTORS)], lead=has_score)

    found = county_insights(c, scored, ranked, state.weights(),
                            state.rent_growth())
    if found:
        st.header("What stands out", anchor=False)
        ui.insights(found)

    if has_score:
        st.header("How it scores", anchor=False)
        ui.small("Scores from 0 to 100, where higher is always better. The "
                 "line marks 50.")
        ui.chart(charts.factor_bars(c), "factors", describe.factor_bars(c))
        _strengths_and_weaknesses(c)

    st.header("Rent over time", anchor=False)
    ui.small(f"{_rent_fact(rent)} {ui.RENT_CREDIT}")
    rents = [(c["name"], rent)]
    ui.chart(charts.rent_lines(rents), "rent", describe.rent_lines(rents))

    st.header("Before you rely on this", anchor=False)
    ui.notes(data_warnings(c, rent) + [
        s.FACTORS["disasters"].description
        + " It covers January 2015 to October 2026 and excludes COVID-19."])

    left, right = st.columns(2)
    if left.button("Compare in Head-to-Head", type="primary", width="stretch"):
        _open(fips, "compare")
    if right.button("Use in Wealth Lab", width="stretch"):
        _open(fips, "wealth")
