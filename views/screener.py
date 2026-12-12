"""Market Screener: ranked counties, map, filters and download."""
from html import escape

import pandas as pd
import streamlit as st

from arbitrage import charts, describe, scoring as s, state, ui

COLUMNS = {
    "rank": "National rank", "name": "County", "fit_score": "Fit score",
    "finance_pay": "Avg. finance pay", "monthly_rent": "Monthly rent",
    "rent_share": "Rent share", "finance_jobs": "Finance jobs",
    "unemployment": "Unemployment", "domestic_migration": "Migration / 1,000",
    "history": "Rent history",
}
FORMATS = {
    "National rank": "{:,}",
    "Avg. finance pay": "${:,.0f}", "Monthly rent": "${:,.0f}",
    "Rent share": "{:.1%}", "Finance jobs": "{:,.0f}",
    "Unemployment": "{:.1f}%", "Migration / 1,000": "{:+.1f}",
}


def apply_filters(ranked: pd.DataFrame, search="", states=(), min_pay=0,
                  max_rent=0, max_share=100, hide_short=False) -> pd.DataFrame:
    """Narrow a ranked table. Ranks and scores are left untouched.

    A min_pay of 0, a max_rent of 0 and a max_share of 100 mean no limit.
    A pay or rent-share limit hides counties whose finance pay is unavailable,
    because they can't be checked against it.
    """
    keep = pd.Series(True, index=ranked.index)
    if search.strip():
        keep &= ranked["name"].str.contains(search.strip(), case=False,
                                            regex=False)
    if states:
        keep &= ranked["state"].isin(states)
    if min_pay:
        keep &= ranked["finance_pay"] >= min_pay
    if max_rent:
        keep &= ranked["monthly_rent"] <= max_rent
    if max_share < 100:
        keep &= ranked["rent_share"] <= max_share / 100
    if hide_short:
        keep &= ~ranked["short_rent_history"]
    return ranked[keep].reset_index(drop=True)


def _reset() -> None:
    names = ("search", "states", "min_jobs", "min_pay", "max_rent",
             "max_share", "hide_short")
    state.put(**{n: state.DEFAULTS[n] for n in names})


def _filters(table: pd.DataFrame) -> dict:
    a, b, c = st.columns([1.2, 1.5, 1])
    a.text_input("Search counties", placeholder="County name",
                 **state.bind("search"))
    b.multiselect("States", sorted(table["state"].unique()),
                  placeholder="All states", **state.bind("states"))
    c.number_input("Minimum finance jobs", min_value=0, step=50,
                   help="Small job counts make average pay unreliable. "
                        "Default: 250.", **state.bind("min_jobs"))
    with st.expander("Pay and housing filters"):
        d, e, f = st.columns(3)
        d.number_input("Minimum average finance pay ($)", min_value=0,
                       step=5000, help="Average pay is not a starting salary. "
                       "0 means no limit.",
                       **state.bind("min_pay"))
        e.number_input("Maximum monthly rent ($)", min_value=0, step=100,
                       help="0 means no limit.", **state.bind("max_rent"))
        f.number_input("Maximum rent share of average finance pay (%)",
                       min_value=1, max_value=100, step=1,
                       help="For context only; rent share is not part of the "
                       "fit score. 100 means no limit.",
                       **state.bind("max_share"))
        g, h = st.columns([2, 1], vertical_alignment="center")
        g.checkbox("Hide counties with under 12 months of rent history",
                   **state.bind("hide_short"))
        h.button("Reset filters", on_click=_reset, width="stretch")
    get = st.session_state
    return {k: get[k] for k in ("search", "states", "min_pay", "max_rent",
                                "max_share", "hide_short")}


def _map(scored: pd.DataFrame, shown: pd.DataFrame) -> None:
    others = scored[~scored["fips"].isin(shown["fips"])].copy()
    others["note"] = [
        "Not ranked: data for a weighted measure is unavailable"
        if pd.isna(score) else
        "Hidden: its finance job count is unavailable, so your job minimum "
        "can't be checked" if pd.isna(jobs) and st.session_state["min_jobs"]
        else "Outside your filters"
        for score, jobs in zip(others["fit_score"], others["finance_jobs"])]
    with st.container(key="map_area"):
        ui.map_notice()
        ui.chart(charts.score_map(shown, others), "map",
                 describe.score_map(shown), scrollZoom=False)
    ui.small("Brighter green means a higher fit score, always on the same 0 "
             "to 100 scale. Gray counties are outside your filters, including "
             "your state choice, or not ranked. The darkest areas are not in "
             "Zillow's rent data. " + ui.RENT_CREDIT)


def _ranking(shown: pd.DataFrame) -> None:
    view = shown.assign(history=shown["short_rent_history"].map(
        {True: "Limited", False: "Full"}))
    view = view[list(COLUMNS)].rename(columns=COLUMNS)
    # Drawn above the table, filled in once we know what is selected.
    with st.container(border=True, key="actions"):
        message, research, compare = st.columns(
            [2, 1, 1], vertical_alignment="center")
    event = st.dataframe(
        view.style.format(FORMATS, na_rep="–"), hide_index=True, width="stretch",
        height=458, row_height=38, on_select="rerun",
        selection_mode="multi-row", key="ranking", column_config={
            "National rank": st.column_config.Column("Rank", width=70),
            "County": st.column_config.TextColumn(width="medium"),
            "Fit score": st.column_config.ProgressColumn(
                help="From 0 to 100, using your weights.", format="%.1f",
                min_value=0, max_value=100, width=150),
            "Avg. finance pay": st.column_config.Column(
                help=s.FACTORS["finance_pay"].description),
            "Monthly rent": st.column_config.Column(
                help=s.FACTORS["monthly_rent"].description),
            "Rent share": st.column_config.Column(
                help=s.RENT_SHARE.description),
            "Migration / 1,000": st.column_config.Column(
                help=s.FACTORS["domestic_migration"].description),
            "Rent history": st.column_config.Column(
                help="Limited means under 12 months of rent data.")})
    rows = [i for i in event.selection.rows if i < len(shown)]
    picked = shown.iloc[rows]

    with message:
        ui.html(f"<p style='margin:0'>{escape(selection_text(picked))}</p>")
    if research.button("Research county", key="research", width="stretch",
                       type="primary", disabled=len(picked) != 1):
        state.put(profile=picked["fips"].iloc[0])
        state.go("intelligence")
    if compare.button("Compare counties", key="compare", width="stretch",
                      type="primary", disabled=len(picked) != 2):
        state.put(county_a=picked["fips"].iloc[0],
                  county_b=picked["fips"].iloc[1])
        state.go("compare")
    st.download_button("Download this list (CSV)", download_csv(shown),
                       file_name="arbitrage_rankings.csv", mime="text/csv")
    ui.small(f"{ui.RENT_CREDIT} The download leaves rents out, because "
             "Zillow's terms for sharing them are unclear.")


def selection_text(picked: pd.DataFrame) -> str:
    names = picked["name"].tolist()
    if not names:
        return ("Check the box beside one county to research it, or two to "
                "compare them.")
    if len(names) == 1:
        return f"{names[0]} selected. Research it, or check one more."
    if len(names) == 2:
        return f"{names[0]} and {names[1]} selected."
    return f"{len(names)} counties selected. Choose two at most."


def download_csv(shown: pd.DataFrame) -> bytes:
    """The ranking without rent, or rent share, which would reveal it."""
    columns = ["rank", "fips", "county", "state", "fit_score",
               *(k for k in s.FACTORS if k != "monthly_rent")]
    return shown[columns].assign(
        rent_credit="Fit score uses rent: Data Provided by Zillow Group"
    ).to_csv(index=False).encode()


def _eligibility(scored: pd.DataFrame) -> None:
    minimum, weights = st.session_state["min_jobs"], state.weights()
    unscored = scored["fit_score"].isna()
    passes = s.meets_job_minimum(scored, minimum)
    small = ~unscored & ~passes & scored["finance_jobs"].notna()
    unknown = ~unscored & ~passes & scored["finance_jobs"].isna()
    gaps = scored[scored["missing_data_reason"] != ""].sort_values("name")
    lines = [f"- **{unscored.sum():,} counties are not scored** because data "
             "for a measure you weight is withheld or cannot be matched. We "
             "never estimate it. Set that measure's weight to 0 to score "
             "them.",
             f"- **{small.sum():,} counties are hidden** because they have "
             f"fewer than {minimum:,} finance jobs."]
    if unknown.sum():
        lines.append(f"- **{unknown.sum():,} scored counties are hidden** "
                     "because BLS withholds or can't match their finance job "
                     f"count, so the {minimum:,}-job minimum can't be "
                     "checked. Set the minimum to 0 to include them.")
    sizes = s.reference_sizes(scored)
    lines.append("- Filters never change a score. Each measure compares a "
                 "county with every covered county that reports it: "
                 f"{min(sizes.values()):,} to {max(sizes.values()):,} "
                 "counties, the same whatever you filter or weight.")
    with st.expander("Which counties are missing, and why"):
        st.markdown("\n".join(lines))
        ui.table(["County", "Missing data", "With your settings"],
                 [[c["name"], c["missing_data_reason"],
                   s.ranking_status(c, minimum, weights)]
                  for _, c in gaps.iterrows()])


def render() -> None:
    ui.title("Market Screener",
             "Every eligible county, ranked by how well it fits your "
             "priorities.")
    scored = state.scored()
    chosen = _filters(scored)
    ranked = s.rank_counties(scored, st.session_state["min_jobs"])
    shown = apply_filters(ranked, **chosen)
    if shown.empty:
        st.info("No county matches these filters. Try loosening one.")
        st.button("Reset all filters", on_click=_reset)
        _eligibility(scored)
        return
    ui.cards([
        ("Counties shown", f"{len(shown):,}", f"of {len(ranked):,} ranked"),
        ("Best match", shown["name"].iloc[0],
         f"Fit score {shown['fit_score'].iloc[0]:.1f}"),
        ("Median of average finance pay",
         f"${shown['finance_pay'].median():,.0f}", "Not a starting salary"),
        ("Median monthly rent", f"${shown['monthly_rent'].median():,.0f}",
         "September 2026"),
    ])
    st.header("County rankings", anchor=False)
    _ranking(shown)
    st.header("Where they are", anchor=False)
    _map(scored, shown)
    _eligibility(scored)
