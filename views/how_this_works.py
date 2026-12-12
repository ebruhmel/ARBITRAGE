"""How This Works: methodology, sources and limits."""
import pandas as pd
import streamlit as st

from arbitrage import data, scoring as s, state, ui
from arbitrage.insights import value_text

SOURCES = [
    ["Pay, jobs and location quotient",
     "BLS Quarterly Census of Employment and Wages, private finance and "
     "insurance (NAICS 52)", "2025 annual average", "Dec 9, 2026"],
    ["Rent", "Zillow Observed Rent Index. Data Provided by Zillow Group",
     "Jan 2015 to Sept 2026", "Loaded at startup"],
    ["Domestic migration", "Census Bureau population estimates, Vintage 2024",
     "July 2023 to June 2024", "Nov 3, 2026"],
    ["Unemployment", "BLS Local Area Unemployment Statistics, via USDA ERS",
     "2023", "Nov 3, 2026"],
    ["Disasters", "FEMA disaster declarations",
     "Jan 7, 2015 to Oct 7, 2026", "Nov 3, 2026"],
    ["Map outlines", "Plotly's public U.S. county boundary file",
     "County boundaries", "Loaded live"],
    ["Metro areas", "Census Bureau CBSA list", "July 2023", "Nov 3, 2026"],
]


def _overview(table: pd.DataFrame) -> None:
    scored = s.score_counties(table)
    st.header("The short version", anchor=False)
    st.markdown(
        "We score each county on seven measures. On each one, a county is "
        "compared with **every covered county that reports that measure, "
        "including itself**, and gets a score from 0 to 100: the closer to "
        "100, the better it ranks. We combine the measures you weight above "
        "zero to get a **fit score**.")
    ui.cards([
        ("Counties covered", f"{len(table):,}",
         "Every county with Zillow rent data"),
        ("Scored by default", f"{scored['fit_score'].notna().sum():,}",
         "Data for every weighted measure"),
        ("Ranked by default", f"{len(s.rank_counties(scored)):,}",
         "At least 250 finance jobs"),
        ("U.S. population covered", data.POPULATION_COVERED,
         f"All {len(table):,} counties, 2024"),
    ])
    st.header("What to keep in mind", anchor=False)
    ui.notes([
        "Average pay is not a starting salary. It covers everyone in private "
        "finance and insurance, including executives and bonuses.",
        "Pay is counted where people work, not where they live.",
        "Migration is net movement of all residents within the United States. "
        "It excludes international moves.",
        "Past disasters show historical exposure. They don't predict future "
        "risk.",
        "Small score differences mean little."])


def _scoring(table: pd.DataFrame) -> None:
    st.header("The seven measures", anchor=False)
    sizes = s.reference_sizes(table)
    ui.table(["Measure", "Default weight", "Better when", "What it means",
              "Counties (N)"],
             [[f.label, f"{f.weight}%",
               "Higher" if f.higher_is_better else "Lower", f.description,
               f"{sizes[k]:,}"] for k, f in s.FACTORS.items()],
             numeric={1, 4})
    ui.small("Rent is scored in dollars, on its own. Rent as a share of "
             "average finance pay appears on some pages for context, but it "
             "is not part of the fit score, so pay is counted only once.")
    st.header("The formulas", anchor=False)
    st.markdown("**Step 1.** Turn each measure into a percentile score:")
    st.latex(r"\text{score} = \frac{B + T/2}{N - 1} \times 100")
    st.markdown(
        "- **N** is the measure's reference population: every covered county "
        "that reports it, including the county itself. It is listed in the "
        "table above.\n"
        "- **B** is how many of those counties have a worse value.\n"
        "- **T** is how many *other* counties have the same value.\n\n"
        "For monthly rent, unemployment and disasters, a higher number is "
        "worse.\n\n**Step 2.** Combine the scores of the measures you weight "
        "above zero:")
    st.latex(r"\text{fit score} = \frac{\sum \text{weight} \times "
             r"\text{score}}{\sum \text{weight}}")
    st.header("The rules", anchor=False)
    st.markdown(
        "- **The comparison groups never change.** Each measure's group is "
        "fixed by the data alone. Filters decide which counties you see, and "
        "weights decide how much each measure counts. Neither changes a "
        "county's 0 to 100 score on a measure.\n"
        "- **A county needs data only for the measures you weight.** If a "
        "measure you weight above zero is missing, the county gets no fit "
        "score. We never estimate it. Measures weighted zero are ignored, "
        "even when they are missing.\n"
        "- **Small finance markets are hidden by default.** Counties under "
        "250 finance jobs are left out of rankings because a few earners can "
        "swing their average pay. You can change that number. While it is "
        "above 0, counties whose job count is withheld or unmatched are "
        "hidden too, because the minimum can't be checked.\n"
        "- **Ties share a score.** Equal fit scores also share a rank.\n"
        "- **A weight of zero** removes a measure from your score. If all "
        "seven are zero, we show no score.")


    st.header("How we calculate insights", anchor=False)
    st.markdown(
        "The short findings in Head-to-Head and County Intelligence come "
        "straight from the data.\n"
        "- **Strengths and weaknesses:** Scores of 75 or higher, and 25 or "
        "lower. If a county has none, we show its two highest or lowest "
        "scores and call them relative.\n"
        "- **What would change the result:** The smallest change to one "
        "slider that puts the other county ahead.\n"
        "- **Rent trend:** September 2021 to September 2026, only where "
        "Zillow reported both months.")


def _example() -> None:
    full = s.score_counties(state.counties())
    ranked = s.rank_counties(full)
    benton = ranked[ranked["fips"] == "05007"].iloc[0]
    st.header("Worked example: Benton County, Arkansas", anchor=False)
    ui.small("Using the default weights and the 250-job minimum. "
             + ui.RENT_CREDIT)
    weights = s.normalize_weights(s.DEFAULT_WEIGHTS)
    rows = [[f.label, value_text(benton, k), f"{benton[f'pct_{k}']:.1f}",
             f"{weights[k]:.0%}", f"{benton[f'pct_{k}'] * weights[k]:.2f}"]
            for k, f in s.FACTORS.items()]
    rows.append(["Fit score", "", "", "100%", f"{benton['fit_score']:.1f}"])
    ui.table(["Measure", "Value", "Score", "Weight", "Points"], rows,
             numeric={2, 3, 4}, total=True)
    st.markdown(
        f"Benton ranks **{benton['rank']} of {len(ranked):,}**. "
        + " ".join(_counted(full, benton, key, weights[key])
                   for key in ("finance_pay", "monthly_rent")))


def _counted(full: pd.DataFrame, county: pd.Series, key: str,
             weight: float) -> str:
    """One measure's score, recounted from B, T and N in words."""
    values = full[key].dropna()
    mine, better_high = county[key], s.FACTORS[key].higher_is_better
    worse = int((values < mine).sum() if better_high
                else (values > mine).sum())
    ties = int((values == mine).sum()) - 1
    score = (worse + ties / 2) / (len(values) - 1) * 100
    noun = {"finance_pay": "lower average pay",
            "monthly_rent": "higher monthly rent"}[key]
    tied = f"{ties:,} tie{'s' if ties != 1 else ''} with Benton"
    return (f"Take {s.FACTORS[key].label.lower()}: of the {len(values):,} "
            f"counties that report it, {worse:,} have {noun} and {tied}, so "
            f"its score is ({worse:,} + {ties:,} ÷ 2) ÷ {len(values) - 1:,} × "
            f"100 = **{score:.1f}**. At a {weight:.0%} weight, that adds "
            f"**{score * weight:.2f}** points.")


def _sources() -> None:
    st.header("Where the data comes from", anchor=False)
    ui.table(["Data", "Source", "Covers", "Downloaded"], SOURCES)
    ui.small("Downloaded in 2026. Dates differ, so a county's numbers are not "
             "all from the same moment.")
    st.header("How we handle rent data", anchor=False)
    st.markdown(
        "Zillow asks anyone showing its data to credit it, and we do on every "
        "page. Its terms don't clearly say whether others may share the data "
        "itself. So we don't store rents in this project or put them in "
        "downloads. When the site starts, it reads one fixed version from the "
        "course's public data repository, and stops if that file has changed. "
        "That repository having a copy doesn't settle what Zillow allows.")
    st.header("How the sources connect", anchor=False)
    st.markdown(
        "Every U.S. county has a five-digit **FIPS code**. Benton County, "
        "Arkansas is 05007. We store it as text to keep the leading zero, and "
        "use it to match all sources.\n\n"
        "The main outside source we added is the **BLS finance pay and jobs "
        "file**. It matched 1,358 of our 1,366 counties. BLS withholds the "
        "figures for 38 of those, leaving 1,320 with finance pay, jobs and "
        "location quotient. The 8 without a match are in Connecticut.")


def _limits() -> None:
    st.header("Missing and withheld data", anchor=False)
    st.markdown(
        "- **We never estimate missing data.** A county needs data for every "
        "measure you weight above zero. With the default weights, 46 "
        "counties lack finance data and can't be scored. Set the finance "
        "measures to zero and they can be.\n"
        "- **38 counties, including Washington, DC,** have finance data BLS "
        "withholds to protect confidentiality. That doesn't mean they scored "
        "badly.\n"
        "- **Connecticut's 8 counties** can't be matched. BLS and Census use "
        "its new planning regions, while Zillow uses the old counties.\n"
        "- You can still look up all 46 in County Intelligence.")
    st.header("What the numbers can't tell you", anchor=False)
    st.markdown(
        "- **Finance measures overlap.** Pay, jobs and location quotient are "
        "all about finance and carry 55% of the default weight. Larger "
        "finance markets tend to do well on all three.\n"
        "- **Rent share is context, not a score.** Manhattan's rent share "
        "looks low because very high earners raise its average pay. The fit "
        "score uses the dollar rent instead.\n"
        "- **Some finance jobs aren't counted locally.** BLS doesn't assign "
        "about 11.6% of U.S. private finance jobs to any county.\n"
        "- **Rent is a typical asking rent,** not the price of a one-bedroom. "
        "Some counties have under 12 months of history.\n"
        "- **Rural areas are underrepresented.** Zillow covers 1,366 of about "
        "3,100 counties.\n"
        "- **Disaster counts are rough.** We count major disaster declarations "
        "that name the county, excluding COVID-19. They measure neither "
        "damage nor future risk. Another 61 were recorded only under "
        "statewide or tribal codes, so we can't assign them to a county.")


def render() -> None:
    ui.title("How This Works",
             "How we score counties, where the numbers come from, and what "
             "they can't tell you.")
    names = ["Overview", "Scoring", "Example", "Sources", "Limits"]
    parts = (lambda: _overview(state.counties()),
             lambda: _scoring(state.counties()), _example,
             _sources, _limits)
    for tab, part in zip(st.tabs(names), parts):
        with tab:
            part()
