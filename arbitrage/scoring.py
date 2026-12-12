"""ARBITRAGE scoring engine. No website code lives here.

Each factor's percentile is measured against a FIXED reference population:
every covered county that reports that factor. Weights and filters never
change a percentile; filters only decide which counties are listed.

Percentile = (B + T / 2) / (N - 1) * 100
  N = covered counties that report the factor (including the county itself)
  B = those with a strictly worse value
  T = OTHER counties with the same value
The best untied county gets 100 and the worst gets 0.

Fit score = sum(weight * percentile) / sum(weights), over the factors with a
weight above zero. A county needs data for every one of those factors, and
only those. Missing values are never estimated.
"""
from dataclasses import dataclass
import math

import pandas as pd

DEFAULT_MIN_JOBS = 250
SCORE_DECIMALS = 9  # removes floating-point noise before ranking


@dataclass(frozen=True)
class Factor:
    label: str
    weight: float
    higher_is_better: bool
    description: str
    source: str


FACTORS = {
    "finance_pay": Factor(
        "Average finance industry pay", 25, True,
        "Average annual pay across all private finance and insurance jobs, "
        "including senior staff and bonuses. Not a starting salary.",
        "BLS QCEW, 2025 annual"),
    "monthly_rent": Factor(
        "Monthly asking rent", 25, False,
        "Zillow's typical asking rent for the county, in dollars a month. "
        "Scored on its own, not against pay.",
        "Zillow ZORI, September 2026"),
    "finance_jobs": Factor(
        "Finance employment", 20, True,
        "Average private finance and insurance jobs, counted where people "
        "work rather than where they live.",
        "BLS QCEW, 2025 annual"),
    "finance_concentration": Factor(
        "Finance employment location quotient", 10, True,
        "Finance's share of local jobs divided by its share of U.S. jobs. "
        "Above 1.0 means finance is more concentrated here.",
        "BLS QCEW, 2025 annual"),
    "unemployment": Factor(
        "Unemployment rate", 10, False,
        "Unemployed people as a percentage of the labor force.",
        "BLS LAUS via USDA ERS, 2023"),
    "domestic_migration": Factor(
        "Domestic net migration rate", 5, True,
        "Net movement of residents to and from other places in the United "
        "States, per 1,000 residents. It covers all residents, whatever "
        "their citizenship, and excludes international moves.",
        "Census Vintage 2024, July 2023 to June 2024"),
    "disasters": Factor(
        "Historical natural disaster declarations", 5, False,
        "Federal major disaster declarations naming the county. This is "
        "historical exposure, not a prediction of future risk.",
        "FEMA, January 7, 2015 to October 7, 2026"),
}
DEFAULT_WEIGHTS = {key: f.weight for key, f in FACTORS.items()}

# Shown beside the factors for context. Never part of the fit score.
RENT_SHARE = Factor(
    "Rent as a share of average finance pay", 0, False,
    "A year of typical asking rent divided by average finance pay. Shown "
    "for context only; it is not part of the fit score.",
    "Zillow ZORI, September 2026; BLS QCEW, 2025 annual")
MEASURES = {**FACTORS, "rent_share": RENT_SHARE}   # everything a page compares


class NoWeightsError(ValueError):
    """Every weight is zero, so there is nothing to score."""


def weighted_factors(weights: dict) -> list[str]:
    """The factors a score depends on: those weighted above zero."""
    normal = normalize_weights(weights)
    return [key for key in FACTORS if normal[key] > 0]


def reference_sizes(counties: pd.DataFrame) -> dict[str, int]:
    """N for each factor: the covered counties that report it."""
    return {key: int(counties[key].notna().sum()) for key in FACTORS}


def percentiles(counties: pd.DataFrame) -> pd.DataFrame:
    """0-100 percentiles, indexed like `counties`. Missing values stay blank.

    Always pass the FULL county table, never a filtered one.
    """
    result = pd.DataFrame(index=counties.index, columns=list(FACTORS),
                          dtype=float)
    for key, factor in FACTORS.items():
        reference = counties[key].dropna()
        n = len(reference)
        if n < 2:
            raise ValueError(f"The reference population for {key} needs at "
                             "least 2 counties.")
        # Average rank - 1 equals B + T / 2 in the formula above.
        rank = reference.rank(method="average",
                              ascending=factor.higher_is_better)
        result.loc[reference.index, key] = (rank - 1) / (n - 1) * 100
    return result


def normalize_weights(weights: dict) -> dict:
    """Check the weights and scale them to add up to 1."""
    if set(weights) != set(FACTORS):
        raise ValueError("Weights must name exactly the seven factors.")
    clean = {}
    for key, value in weights.items():
        if isinstance(value, bool):
            raise ValueError(f"Weight for {key} must be a number.")
        value = float(value)
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"Weight for {key} must be zero or more.")
        clean[key] = value
    total = sum(clean.values())
    if total == 0:
        raise NoWeightsError("Give at least one factor a weight above zero.")
    return {key: value / total for key, value in clean.items()}


def contributions(pcts: pd.DataFrame, weights: dict) -> pd.DataFrame:
    """Points each factor adds to the fit score. Each row sums to the score.

    A factor weighted zero adds 0 points, even where its value is missing.
    A missing value for a weighted factor stays blank.
    """
    w = normalize_weights(weights)
    return pd.DataFrame({key: pcts[key] * w[key] if w[key] > 0 else 0.0
                         for key in FACTORS}, index=pcts.index)


def fit_scores(pcts: pd.DataFrame, weights: dict) -> pd.Series:
    """0-100 fit scores. Blank where a weighted factor is missing."""
    total = contributions(pcts, weights).sum(axis=1, skipna=False)
    return total.round(SCORE_DECIMALS)


def score_counties(counties: pd.DataFrame, weights: dict = None) -> pd.DataFrame:
    """Full county table plus pct_* columns and fit_score."""
    pcts = percentiles(counties)
    result = counties.join(pcts.add_prefix("pct_"))
    result["fit_score"] = fit_scores(
        pcts, DEFAULT_WEIGHTS if weights is None else weights)
    return result


def meets_job_minimum(scored: pd.DataFrame, min_jobs: float) -> pd.Series:
    """True where a county has at least `min_jobs` finance jobs.

    A minimum of 0 lets every county through. Above 0, a county whose job
    count is withheld or unmatched fails, because the minimum can't be checked.
    """
    if min_jobs < 0:
        raise ValueError("Minimum finance jobs cannot be negative.")
    if min_jobs == 0:
        return pd.Series(True, index=scored.index)
    return scored["finance_jobs"].ge(min_jobs)


def rank_counties(scored: pd.DataFrame,
                  min_jobs: float = DEFAULT_MIN_JOBS) -> pd.DataFrame:
    """Eligible counties, best first. Equal scores share a rank."""
    ranked = scored[scored["fit_score"].notna()
                    & meets_job_minimum(scored, min_jobs)].copy()
    ranked.insert(0, "rank", ranked["fit_score"]
                  .rank(method="min", ascending=False).astype(int))
    return ranked.sort_values(["rank", "fips"]).reset_index(drop=True)


def _join(words: list[str]) -> str:
    return words[0] if len(words) == 1 else \
        ", ".join(words[:-1]) + " and " + words[-1]


def ranking_status(county: pd.Series, min_jobs: float = DEFAULT_MIN_JOBS,
                   weights: dict = None) -> str:
    """Plain-language status for a county's research page."""
    weights = DEFAULT_WEIGHTS if weights is None else weights
    if pd.isna(county["fit_score"]):
        missing = [k for k in weighted_factors(weights) if pd.isna(county[k])]
        names = [FACTORS[k].label.lower() for k in missing]
        reason = county.get("missing_data_reason")
        if not isinstance(reason, str) or not reason:
            reason = f"Data for {_join(names)} is unavailable."
        return (f"Not ranked. {reason} To score it, set the weight on "
                f"{_join(names)} to 0.")
    if min_jobs > 0 and pd.isna(county["finance_jobs"]):
        return (f"Scored, but hidden from rankings: its finance job count is "
                f"unavailable, so the {min_jobs:,.0f}-job minimum can't be "
                "checked. Set the minimum to 0 to include it.")
    if county["finance_jobs"] < min_jobs:
        return (f"Scored, but hidden from rankings: fewer than "
                f"{min_jobs:,.0f} finance jobs.")
    return "Ranked"


def rent_share_of_salary(monthly_rent: float, salary: float) -> float:
    """Annual rent / the visitor's OWN salary, for the Wealth Lab.

    Never used in the fit score.
    """
    if pd.isna(salary) or not math.isfinite(salary) or salary <= 0:
        raise ValueError("Expected salary must be above zero.")
    return monthly_rent * 12 / salary
