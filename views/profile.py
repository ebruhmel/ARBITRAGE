"""Investor Profile: choose priorities and see them change the ranking."""
import pandas as pd
import streamlit as st

from arbitrage import charts, data, describe, scoring as s, state, ui
from arbitrage.insights import SHORT_LABELS
from arbitrage.profiles import INVESTOR_TYPES, matching_type

JOURNEY = (
    ("Set priorities", "Choose what matters most to you, below.", None),
    ("Screen counties", "See every county ranked your way.", "screener"),
    ("Compare two", "Find out where each one wins.", "compare"),
    ("Project savings", "Model five years in both places.", "wealth"),
)


def _hero(ranked: pd.DataFrame | None) -> None:
    everyone = state.counties()
    # With every weight at zero there is no ranking, but the data still shows.
    shown = ranked if ranked is not None else everyone[
        everyone["finance_pay"].notna()
        & (everyone["finance_jobs"] >= st.session_state["min_jobs"])]
    top = ranked.head(5) if ranked is not None else shown.head(0)

    left, right = st.columns([1, 1.15], gap="large",
                             vertical_alignment="center")
    with left:
        st.html('<h1 class="hero">Where you live is an investment '
                "decision.</h1>")
        st.html('<p class="lede">ARBITRAGE ranks U.S. counties for young '
                "finance professionals, weighing finance pay against rent, "
                "jobs and risk. You decide what counts most.</p>")
        if st.button("See my ranking", type="primary", key="hero_ranking"):
            state.go("screener")
    with right:
        if len(shown):
            share = shown["rent_share"].median()
            ui.html('<h3 style="margin:0">Finance pay against rent, by county'
                    "</h3>")
            ui.chart(charts.pay_against_rent(shown, top, share), "hero",
                     describe.pay_against_rent(shown, top, share))
            guide = ("Brighter dots are better fits, and the ringed ones are "
                     "your top five. " if len(top) else "")
            ui.small(f"{guide}The dashed line is the median rent share, "
                     f"{share:.1%}. Average pay is not a starting salary. "
                     f"{ui.RENT_CREDIT}")
    ui.stats([
        (f"{len(everyone):,}", "counties covered"),
        (data.POPULATION_COVERED, "of the U.S. population"),
        (f"{len(shown):,}", "counties ranked at your job minimum"),
        (f"{state.rent_history()['rent_zori'].notna().sum():,}",
         "monthly rent records since 2015"),
    ])


def _journey() -> None:
    pages = st.session_state.get("_pages", {})
    for number, (column, (name, detail, page)) in enumerate(
            zip(st.columns(4), JOURNEY), start=1):
        with column:
            ui.html(f'<div class="step"><i>{number}</i><div><b>{name}</b>'
                    f"<p>{detail}</p></div></div>")
            if page in pages:
                st.page_link(pages[page], label=pages[page].title,
                             icon=":material/arrow_forward:")


def _types(current: str | None) -> None:
    st.header("Start from an investor type", anchor=False)
    ui.small("Each type is a set of weights we chose to reflect a goal. "
             "Pick one, then adjust it below.")
    for column, kind in zip(st.columns(4), INVESTOR_TYPES):
        active = current == kind.name
        key = f"arch-{'on' if active else 'off'}-{kind.icon}"
        with column.container(border=True, height="stretch", key=key):
            ui.html(f'<div class="arch"><div class="ico {kind.icon}"></div>'
                    + ('<span class="tag">Selected</span>' if active else "")
                    + f'</div><div class="arch-name">{kind.name}</div>'
                    f'<p class="arch-sum">{kind.summary}</p>'
                    f'<p class="small">{kind.reasoning}</p>'
                    + _top_match(kind.weights))
            st.button("Selected" if active else f"Use {kind.name}",
                      key=f"type_{kind.name}", width="stretch",
                      type="primary" if active else "secondary",
                      icon=":material/check:" if active else None,
                      on_click=state.set_weights, args=(kind.weights,))


def _top_match(weights: dict) -> str:
    best = s.rank_counties(state.scored_with(weights),
                           st.session_state["min_jobs"]).head(1)
    if best.empty:
        return ""
    return ('<div class="arch-top"><span>Top match</span>'
            f"{best['name'].iloc[0]}</div>")


def _sliders() -> None:
    st.header("Set your priorities", anchor=False)
    ui.small("Only the balance between sliders matters. Set one to 0 to "
             "leave it out of your score.")
    for key, factor in s.FACTORS.items():
        st.slider(factor.label, 0, 100, step=5, help=factor.description,
                  **state.bind(f"weight_{key}"))
    st.button("Reset to default weights", on_click=state.set_weights,
              args=(s.DEFAULT_WEIGHTS,))


def _results(current: str | None) -> None:
    st.header("What your score is made of", anchor=False)
    state.scored()                   # stops here if every weight is zero
    ui.small(f"Based on: {current or 'Custom weights'}. Each bar is that "
             "measure's share of your score, and all seven add up to 100%.")
    normal = s.normalize_weights(state.weights())
    ui.weight_bars([(SHORT_LABELS[k], v) for k, v in normal.items()])


def _top_five(ranked: pd.DataFrame) -> None:
    st.header("Your top five counties", anchor=False)
    if ranked.empty:
        st.info("No county meets your minimum finance jobs. Lower it in "
                "Market Screener.")
        return
    ui.table(["Rank", "County", "Fit score", "Rent a month"],
             [[c.rank, c.name, f"{c.fit_score:.1f}", f"${c.monthly_rent:,.0f}"]
              for c in ranked.head(5).itertuples(index=False)],
             numeric={0, 2, 3})
    ui.small(ui.RENT_CREDIT)
    if st.button("See the full ranking", type="primary"):
        state.go("screener")


def render() -> None:
    weights = state.weights()
    ranked = None
    if any(weights.values()):
        ranked = s.rank_counties(state.scored(), st.session_state["min_jobs"])
    current = matching_type(weights)
    _hero(ranked)
    _journey()
    _types(current)
    left, right = st.columns([1.1, 1], gap="large")
    with left:
        _sliders()
    with right:
        _results(current)
        _top_five(ranked)
