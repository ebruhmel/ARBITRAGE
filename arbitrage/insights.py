"""Plain-language readings of a county's numbers."""
import pandas as pd

from arbitrage.scoring import (DEFAULT_MIN_JOBS, FACTORS, normalize_weights,
                               weighted_factors)

SHORT_LABELS = {
    "finance_pay": "Finance pay",
    "monthly_rent": "Monthly rent",
    "rent_share": "Rent share of pay",
    "finance_jobs": "Finance jobs",
    "finance_concentration": "Location quotient",
    "unemployment": "Unemployment",
    "domestic_migration": "Domestic migration",
    "disasters": "Past disasters",
}
NOUNS = {
    "finance_pay": "average finance pay",
    "monthly_rent": "monthly rent",
    "rent_share": "rent as a share of pay",
    "finance_jobs": "the number of finance jobs",
    "finance_concentration": "finance concentration",
    "unemployment": "unemployment",
    "domestic_migration": "domestic migration",
    "disasters": "past disasters",
}
FINANCE_KEYS = ("finance_pay", "rent_share", "finance_jobs",
                "finance_concentration")


def missing_text(county: pd.Series, key: str) -> str:
    """Why a value is blank. Never shown as zero."""
    if county["state"] == "CT" and key in FINANCE_KEYS + ("domestic_migration",):
        return "Not matched"
    if county["fin_status"] == "suppressed" and key in FINANCE_KEYS:
        return "Withheld by BLS"
    return "Not available"


def value_text(county: pd.Series, key: str) -> str:
    """Formatted value. Rent share always carries the dollar rent."""
    value = county[key]
    if pd.isna(value):
        text = missing_text(county, key)
        if key == "rent_share" and pd.notna(county["monthly_rent"]):
            text += f" (${county['monthly_rent']:,.0f} a month)"
        return text
    if key == "finance_pay":
        return f"${value:,.0f}"
    if key == "monthly_rent":
        return f"${value:,.0f} a month"
    if key == "rent_share":
        return f"{value:.1%} (${county['monthly_rent']:,.0f} a month)"
    if key == "finance_jobs":
        return f"{value:,.0f}"
    if key == "finance_concentration":
        return f"{value:.2f}"
    if key == "unemployment":
        return f"{value:.1f}%"
    if key == "domestic_migration":
        return f"{value:+.1f} per 1,000"
    return f"{value:,.0f}"


def strengths_and_weaknesses(county: pd.Series, high=75, low=25):
    """Factor keys scoring at or above `high`, and at or below `low`."""
    scores = {k: county[f"pct_{k}"] for k in FACTORS
              if pd.notna(county[f"pct_{k}"])}
    strong = sorted((k for k in scores if scores[k] >= high),
                    key=lambda k: -scores[k])
    weak = sorted((k for k in scores if scores[k] <= low),
                  key=lambda k: scores[k])
    return strong, weak


def relative_extremes(county: pd.Series, count: int = 2):
    """A county's highest and lowest scored factors, with no overlap."""
    known = [k for k in FACTORS if pd.notna(county[f"pct_{k}"])]
    order = sorted(known, key=lambda k: -county[f"pct_{k}"])
    count = min(count, len(order) // 2)
    return order[:count], order[::-1][:count]


def _versus(value: float, base: float) -> str:
    """For example '42% higher'."""
    change = value / base - 1
    if abs(change) < 0.005:
        return "about the same"
    return f"{abs(change):.0%} {'higher' if change > 0 else 'lower'}"


def _moved(change: float) -> str:
    """For example 'rose 12.0%'."""
    if abs(change) < 0.0005:
        return "stayed flat"
    return f"{'rose' if change > 0 else 'fell'} {abs(change):.1%}"


def county_insights(county: pd.Series, scored: pd.DataFrame,
                    ranked: pd.DataFrame, weights: dict,
                    growth: pd.Series) -> list[tuple[str, str]]:
    """Short findings for one county, calculated from its own numbers."""
    found = []
    if pd.notna(county["fit_score"]):
        normal = normalize_weights(weights)
        used = weighted_factors(weights)
        gained = {k: normal[k] * county[f"pct_{k}"] for k in used}
        lost = {k: normal[k] * (100 - county[f"pct_{k}"]) for k in used}
        best, worst = max(gained, key=gained.get), max(lost, key=lost.get)
        found.append((
            "What drives the score",
            f"The biggest gain comes from {NOUNS[best]}: {gained[best]:.1f} of "
            f"its {county['fit_score']:.1f} points. The biggest loss comes "
            f"from {NOUNS[worst]}, which costs it {lost[worst]:.1f} points."))
    if pd.notna(county["fit_score"]) and pd.notna(county["finance_pay"]):
        usual = scored[scored["fit_score"].notna()
                       & scored["finance_pay"].notna()]
        found.append((
            "Pay against rent",
            "Compared with the median scored county, average finance pay is "
            f"{_versus(county['finance_pay'], usual['finance_pay'].median())}"
            " and rent is "
            f"{_versus(county['monthly_rent'], usual['monthly_rent'].median())}"
            f". Rent takes {county['rent_share']:.1%} of that pay; the median "
            f"is {usual['rent_share'].median():.1%}."))
    change = growth.get(county["fips"])
    if pd.notna(change):
        found.append((
            "Rent trend",
            f"Rent {_moved(change)} over the past five years. The median "
            f"change is {growth.median():+.1%} across the "
            f"{growth.notna().sum():,} counties with five years of data."))
    local = ranked[ranked["state"] == county["state"]]
    here = local[local["fips"] == county["fips"]]
    if len(here):
        if len(local) == 1:
            text = f"It is the only ranked county in {county['state']}."
        else:
            place = int((local["fit_score"] > here["fit_score"].iloc[0]).sum())
            text = (f"It ranks {place + 1} of {len(local)} ranked counties in "
                    f"{county['state']}.")
            if place:
                text += f" {local['county'].iloc[0]} ranks first."
        found.append(("In its state", text))
    return found


def lead_change(a: pd.Series, b: pd.Series, weights: dict):
    """Smallest single slider move that changes which county scores higher.

    Returns (factor key, new weight), or None. Moves are in steps of 5, the
    same as the sliders, and must leave a lead of at least 0.1 point.
    """
    # Only factors both counties report: weighting any other would leave one
    # of them without a score.
    gaps = {k: a[f"pct_{k}"] - b[f"pct_{k}"] for k in FACTORS
            if pd.notna(a[f"pct_{k}"]) and pd.notna(b[f"pct_{k}"])}

    def lead(trial):
        total = sum(trial.values())
        return sum(trial[k] * gaps[k] for k in gaps) / total if total else 0

    now, best = lead(weights), None
    for key in gaps:
        for value in range(0, 101, 5):
            then = lead({**weights, key: value})
            move = abs(value - weights[key])
            if now * then < 0 and abs(then) >= 0.1 \
                    and (best is None or move < best[0]):
                best = (move, key, value)
    return best and best[1:]


def comparison_insights(a: pd.Series, b: pd.Series, weights: dict,
                        growth: pd.Series,
                        by_type: dict[str, str | None]) -> list[tuple[str, str]]:
    """Short findings for two counties, calculated from their numbers.

    `by_type` names the county that scores higher for each investor type.
    """
    found = []
    if pd.notna(a["finance_pay"]) and pd.notna(b["finance_pay"]):
        more, less = (a, b) if a["finance_pay"] >= b["finance_pay"] else (b, a)
        shares = more["rent_share"], less["rent_share"]
        size = ("about the same" if abs(shares[0] - shares[1]) < 0.005 else
                "a larger" if shares[0] > shares[1] else "a smaller")
        found.append((
            "Pay against rent",
            f"Compared with {less['name']}, average finance pay in "
            f"{more['name']} is "
            f"{_versus(more['finance_pay'], less['finance_pay'])} and rent is "
            f"{_versus(more['monthly_rent'], less['monthly_rent'])}. Rent takes "
            f"{size} share of that pay: {shares[0]:.1%} versus "
            f"{shares[1]:.1%}."))
    if pd.notna(a["fit_score"]) and pd.notna(b["fit_score"]):
        gap = a["fit_score"] - b["fit_score"]
        if abs(gap) >= 0.05:
            behind = b if gap > 0 else a
            change = lead_change(a, b, weights)
            if change:
                key, value = change
                verb = "raise" if value > weights[key] else "lower"
                text = (f"{behind['name']} takes the lead if you {verb} the "
                        f"weight on {NOUNS[key]} from {weights[key]} to "
                        f"{value}.")
            else:
                text = (f"No single weight change would put {behind['name']} "
                        "ahead.")
            found.append(("What would change the result", text))
        wins = {c["name"]: [t for t, w in by_type.items() if w == c["name"]]
                for c in (a, b)}
        parts = [f"{name} scores higher for {_list(types)}"
                 for name, types in wins.items() if types]
        if len(parts) == 1 and len(by_type) in map(len, wins.values()):
            text = f"{max(wins, key=lambda n: len(wins[n]))} scores higher " \
                   f"for all {len(by_type)} investor types."
        else:
            text = ". ".join(parts) + "." if parts else ""
        if text:
            found.append(("Across investor types", text))
    changes = [(c["name"], growth.get(c["fips"])) for c in (a, b)]
    known = [f"{_moved(v)} in {name}" for name, v in changes if pd.notna(v)]
    if known:
        text = "Over the past five years, rent " + " and ".join(known) + "."
        for name, v in changes:
            if pd.isna(v):
                text += f" {name} lacks five years of data."
        found.append(("Rent trend", text))
    return found


def _list(words: list[str]) -> str:
    return words[0] if len(words) == 1 else \
        ", ".join(words[:-1]) + " and " + words[-1]


def data_warnings(county: pd.Series, rent: pd.Series) -> list[str]:
    """Data quality notes for one county. `rent` is its full calendar."""
    notes = []
    if county["missing_data_reason"]:
        notes.append(county["missing_data_reason"] + " Measures it lacks "
                     "can't be scored, and nothing is estimated. It gets a "
                     "fit score only if those measures are weighted 0.")
    if pd.notna(county["finance_jobs"]) \
            and county["finance_jobs"] < DEFAULT_MIN_JOBS:
        notes.append(f"Only {county['finance_jobs']:,.0f} finance jobs, so "
                     "a few high or low earners can swing average pay.")
    if county["short_rent_history"]:
        months = county["rent_months_available"]
        notes.append(f"Only {months} month{'s' if months != 1 else ''} of "
                     "rent data, too few to judge a trend.")
    observed = rent.dropna()
    if len(observed):
        gaps = int(rent.loc[observed.index[0]:].isna().sum())
        if gaps:
            notes.append(f"Zillow has no rent for {gaps} "
                         f"month{'s' if gaps != 1 else ''} since the series "
                         "began. The chart leaves those months blank.")
    if pd.notna(county["finance_pay"]):
        notes.append("Average pay covers everyone in private finance and "
                     "insurance, including executives. It is not a starting "
                     "salary, and it is counted where people work.")
    return notes
