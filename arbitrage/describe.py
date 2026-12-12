"""Chart descriptions for people using a screen reader."""
import pandas as pd

from arbitrage.insights import SHORT_LABELS, value_text
from arbitrage.scoring import FACTORS


def _money(value: float) -> str:
    return f"-${-value:,.0f}" if round(value) < 0 else f"${value:,.0f}"


def _score(county: pd.Series, key: str) -> str:
    score = county[f"pct_{key}"]
    return "not scored" if pd.isna(score) else f"{score:.0f}"


def pay_against_rent(shown: pd.DataFrame, top: pd.DataFrame,
                     share: float) -> str:
    text = (f"Scatter chart of average finance pay against monthly rent for "
            f"{len(shown):,} counties. The median rent share is {share:.1%}.")
    if len(top):
        best = top.iloc[0]
        pay = ("no reported average finance pay" if pd.isna(best["finance_pay"])
               else f"average finance pay of {_money(best['finance_pay'])}")
        text += (f" Your top match is {best['name']}, with {pay} and rent of "
                 f"{_money(best['monthly_rent'])} a month.")
    return text


def score_map(shown: pd.DataFrame) -> str:
    best = ", ".join(f"{c.name} at {c.fit_score:.1f}" for c in
                     shown.head(3)[["name", "fit_score"]]
                     .itertuples(index=False))
    return (f"Map of U.S. counties shaded by fit score, showing {len(shown):,} "
            f"counties. Highest: {best}. The County rankings table lists "
            "the same counties.")


def factor_bars(county: pd.Series) -> str:
    return (f"Bar chart of {county['name']}'s scores out of 100. " + ". ".join(
        f"{SHORT_LABELS[k]}: {_score(county, k)}, from {value_text(county, k)}"
        for k in FACTORS) + ".")


def dumbbell(a: pd.Series, b: pd.Series) -> str:
    return (f"Chart of scores out of 100 for {a['name']} and {b['name']}, in "
            "that order. " + ". ".join(
                f"{SHORT_LABELS[k]}: {_score(a, k)} and {_score(b, k)}"
                for k in FACTORS) + ".")


def rent_lines(series: list[tuple[str, pd.Series]]) -> str:
    parts = []
    for name, rent in series:
        known = rent.dropna()
        if known.empty:
            parts.append(f"{name}: no rent reported")
            continue
        parts.append(
            f"{name}: {_money(known.iloc[0])} in {known.index[0]:%B %Y}, "
            f"{_money(known.iloc[-1])} in {known.index[-1]:%B %Y}")
    return "Line chart of monthly rent. " + ". ".join(parts) + "."


def wealth_paths(a: tuple[str, pd.Series], b: tuple[str, pd.Series],
                 example: bool) -> str:
    start = "Illustrative example. " if example else ""
    return (start + "Line chart of projected balances over five years, "
            "starting at $0. " + ". ".join(
                f"{name} ends at {_money(path.iloc[-1])}"
                for name, path in (a, b)) + ".")


def salary_split(a: tuple[str, pd.DataFrame], b: tuple[str, pd.DataFrame],
                 example: bool) -> str:
    start = "Illustrative example. " if example else ""
    return (start + "Stacked bar chart of where five years of salary goes. "
            + ". ".join(
                f"{name}: saved {_money(t['savings'].sum())}, rent "
                f"{_money(t['rent'].sum())}, tax {_money(t['tax'].sum())}, "
                f"other expenses {_money(t['other_expenses'].sum())}"
                for name, t in (a, b)) + ".")
