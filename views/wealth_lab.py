"""Wealth Lab: a hypothetical five-year comparison."""
from dataclasses import replace
from html import escape

import pandas as pd
import streamlit as st

from arbitrage import charts, describe, scoring as s, state, ui, wealth
from views.head_to_head import county_row, pick_two


NO_BORROWING_COSTS = (
    "**Negative balances don't incur borrowing costs here.** The model charges "
    "no interest or fees on a shortfall, so real debt would leave you worse "
    "off than shown.")


def _sync(side: str, county: pd.Series) -> None:
    """When the county changes, load its rent and clear the old salary."""
    marker = f"_lab_county_{side}"
    if st.session_state.get(marker) != county["fips"]:
        st.session_state[marker] = county["fips"]
        state.put(**{f"rent_{side}": int(round(county["monthly_rent"])),
                     f"salary_{side}": None})


def _inputs(side: str, county: pd.Series) -> wealth.Plan:
    """One county's numbers. Salary is 0 until the visitor enters one."""
    # Both counties have these fields. The emphasized part is read aloud but
    # hidden from view (see ui.CSS), where the heading already says it.
    where = f" _{county['name']}_"
    with st.container(border=True):
        ui.html(f'<h3><span class="key {side}"></span>'
                f"{escape(county['name'])}</h3>")
        left, right = st.columns(2)
        salary = left.number_input(
            "Salary ($/year)" + where, min_value=1, step=1000, value=None,
            placeholder="Enter yours",
            help="Use an offer or your own research. We don't fill this in, "
                 "because average industry pay is not a starting salary.",
            **state.bind(f"salary_{side}"))
        rent = right.number_input(
            "Rent ($/month)" + where, min_value=0, step=50,
            help=f"Starts at Zillow's typical asking rent for September 2026, "
                 f"${county['monthly_rent']:,.0f}.",
            **state.bind(f"rent_{side}"))
        tax = left.number_input(
            "Tax rate (%)" + where, min_value=0.0, max_value=99.0, step=0.5,
            help="All taxes as a share of salary. 25% is only a placeholder; "
                 "state and local taxes vary.", **state.bind(f"tax_{side}"))
        other = right.number_input(
            "Other ($/month)" + where, min_value=0, step=50,
            help="Food, transport, loans and so on. $1,500 is only a "
                 "placeholder.", **state.bind(f"other_{side}"))
        if salary:
            share = s.rent_share_of_salary(rent, salary)
            ui.small(f"Rent would take {share:.1%} of this salary "
                     f"(${rent:,.0f} a month).")
    return wealth.Plan(salary or 0, rent, tax / 100, other)


def _outlook() -> wealth.Outlook:
    with st.container(border=True):
        st.subheader("Both counties", anchor=False)
        left, right = st.columns(2)
        salary = left.number_input("Salary growth (%)", -10.0, 30.0, step=0.5,
                                   help="A year.", **state.bind("salary_growth"))
        rent = right.number_input("Rent growth (%)", -10.0, 30.0, step=0.5,
                                  help="A year.", **state.bind("rent_growth"))
        other = left.number_input("Other growth (%)", -10.0, 30.0, step=0.5,
                                  help="Other expenses, a year.",
                                  **state.bind("expense_growth"))
        back = right.number_input(
            "Return (%)", -30.0, 30.0, step=0.5,
            help="Investment return a year. Hypothetical: real returns vary "
                 "and can be negative.", **state.bind("annual_return"))
    return wealth.Outlook(salary / 100, rent / 100, other / 100, back / 100)


def _show_example(on: bool) -> None:
    st.session_state["example"] = on


def rent_gap_text(a, b, plan_a: wealth.Plan, plan_b: wealth.Plan) -> str:
    """What the rent difference alone means. Needs no salary."""
    if plan_a.rent == plan_b.rent:
        return "Rent is the same in both, so salary and taxes decide the gap."
    (high, plan), (low, other) = sorted(
        ((a, plan_a), (b, plan_b)), key=lambda pair: -pair[1].rent)
    yearly = (plan.rent - other.rent) * 12
    return (f"Rent in {high['name']} runs {money(yearly)} a year more than in "
            f"{low['name']}. Covering that takes about "
            f"{money(round(yearly / (1 - plan.tax_rate), -2))} of extra "
            f"salary before tax.")


def _empty(a, b, plan_a, plan_b) -> None:
    """What the results area says before both salaries are in."""
    ui.html('<h2 style="padding-top:0!important">The rent gap</h2>')
    ui.say(rent_gap_text(a, b, plan_a, plan_b))
    with st.container(border=True):
        st.subheader("See the full five years", anchor=False)
        st.write("Enter the salary you expect in each county to project your "
                 "savings over five years.")
        ui.small("No salary in mind yet? See how it works with a made-up one.")
        st.button("Show an illustrative example", key="show_example",
                  type="primary", on_click=_show_example, args=(True,))


def _example_notice(salary: int) -> None:
    with st.container(border=True, key="example_notice"):
        ui.html('<span class="tag">Illustrative example</span>'
                f'<p style="margin:.6rem 0 0;line-height:1.55">Both counties '
                f"use a made-up salary of ${salary:,}, so the gap comes from "
                "living costs alone. It's the lowest multiple of $10,000 that "
                "covers the costs you see here every year in both places. "
                "It's not what a job there pays.</p>")
        st.button("Hide example", key="hide_example", on_click=_show_example,
                  args=(False,))


def money(value: float) -> str:
    return f"-${-value:,.0f}" if round(value) < 0 else f"${value:,.0f}"


def _annual(annual: pd.DataFrame) -> None:
    rows = [[f"Year {int(r.year)}", money(r.salary), money(r.tax),
             money(r.rent), money(r.other_expenses), money(r.savings),
             money(r.contributions), money(r.growth), money(r.balance)]
            for r in annual.itertuples()]
    ui.table(["", "Salary", "Tax", "Rent", "Other expenses", "Saved this year",
              "Total contributed", "Investment growth", "Balance"], rows,
             numeric=set(range(1, 9)))


def _saved_share(annual: pd.DataFrame) -> float:
    return annual["savings"].sum() / annual["salary"].sum()


def _results(a, b, plan_a, plan_b, outlook, example: bool) -> None:
    annual_a, path_a = wealth.simulate(plan_a, outlook)
    annual_b, path_b = wealth.simulate(plan_b, outlook)
    end_a, end_b = path_a.iloc[-1], path_b.iloc[-1]
    level = abs(end_a - end_b) < 1
    ahead, behind = (a, b) if end_a >= end_b else (b, a)

    ui.html('<h2 style="padding-top:0!important">After five years</h2>')
    ui.duo(*((c["name"], money(end),
              f"{money(t['contributions'].iloc[-1])} saved, "
              f"{money(t['growth'].iloc[-1])} assumed growth")
             for c, end, t in ((a, end_a, annual_a), (b, end_b, annual_b))),
           gap=("The difference", money(abs(end_a - end_b)),
                "No gap" if level else f"{ahead['name']} ends ahead"))
    if not level:
        lower, target = ((plan_b, end_a) if end_a > end_b else (plan_a, end_b))
        text = (f"{ahead['name']} ends {money(abs(end_a - end_b))} ahead "
                "under these assumptions.")
        needed = wealth.matching_salary(lower, target, outlook)
        if needed:
            text += (f" To match it, you would need a starting salary of "
                     f"about {money(round(needed, -2))} in {behind['name']}, "
                     f"instead of {money(lower.salary)}.")
        ui.say(text)
    notes = []
    for county, annual in ((a, annual_a), (b, annual_b)):
        short = annual[annual["savings"] < 0]
        if len(short):
            notes.append(f"In {county['name']}, spending exceeds take-home "
                         f"pay in {len(short)} of 5 years.")
    if min(path_a.min(), path_b.min()) < 0:
        notes.append(NO_BORROWING_COSTS)
    if notes:
        st.warning(" ".join(notes))
    ui.chart(charts.wealth_paths((a["name"], path_a), (b["name"], path_b),
                                 example), "balances",
             describe.wealth_paths((a["name"], path_a), (b["name"], path_b),
                                   example))

    st.header("Where five years of salary goes", anchor=False)
    shares = []
    for county, annual in ((a, annual_a), (b, annual_b)):
        kept = _saved_share(annual)
        shares.append(f"{kept:.0%} of salary saved in {county['name']}"
                      if kept > 0 else
                      f"nothing saved overall in {county['name']}")
    ui.small(f"That is {shares[0]}, and {shares[1]}.")
    ui.chart(charts.salary_split((a["name"], annual_a), (b["name"], annual_b),
                                 example), "split",
             describe.salary_split((a["name"], annual_a),
                                   (b["name"], annual_b), example))
    with st.expander("Year-by-year numbers"):
        for county, annual in ((a, annual_a), (b, annual_b)):
            st.subheader(county["name"], anchor=False)
            _annual(annual)


def _outcome(a, b, plan_a, plan_b, outlook) -> None:
    """Results, the labeled example, or a prompt for the missing salaries."""
    if plan_a.salary and plan_b.salary:
        _results(a, b, plan_a, plan_b, outlook, example=False)
        return
    if plan_a.salary or plan_b.salary:
        waiting = b if plan_a.salary else a
        st.info(f"Enter your expected salary in {waiting['name']} to see "
                "results.")
        return
    if not st.session_state["example"]:
        _empty(a, b, plan_a, plan_b)
        return
    salary = wealth.example_salary([plan_a, plan_b], outlook)
    if salary is None:
        st.info("These costs are too high for an example. Lower them, or "
                "enter your own salaries.")
        return
    _example_notice(salary)
    _results(a, b, replace(plan_a, salary=salary),
             replace(plan_b, salary=salary), outlook, example=True)


def render() -> None:
    ui.title("Wealth Lab",
             "See what the same career could leave you with in two places, "
             "five years from now. Everything here is hypothetical.")
    table = state.counties()
    fips_a, fips_b = pick_two(table)
    if fips_a == fips_b:
        st.info("Choose two different counties to compare them.")
        return
    a, b = county_row(table, fips_a), county_row(table, fips_b)
    _sync("a", a)
    _sync("b", b)
    left, right = st.columns([1, 2], gap="large")
    with left:
        plan_a, plan_b = _inputs("a", a), _inputs("b", b)
        outlook = _outlook()
        ui.small(f"Starting {ui.RENT_CREDIT[0].lower()}{ui.RENT_CREDIT[1:]}")
    with right:
        _outcome(a, b, plan_a, plan_b, outlook)
    with st.expander("How this simulation works"):
        st.markdown(
            "- **Timing:** Each month, your balance earns one month of the "
            "assumed return, then that month's savings are added. You start "
            "at \\$0.\n"
            "- **Savings:** Salary minus tax, rent and other expenses.\n"
            "- **Yearly changes:** Salary, rent and expenses rise at the start "
            "of years 2 to 5.\n"
            "- **Shortfalls:** If you spend more than you earn, the balance "
            f"falls and can go below zero. {NO_BORROWING_COSTS}\n"
            "- **Not included:** Moving costs, bonuses, employer retirement "
            "matches, taxes on investment gains, existing savings or debt, "
            "and inflation. Balances are in future dollars.\n"
            "- **Illustrative example:** Uses one made-up salary for both "
            "counties: the lowest multiple of \\$10,000 that covers costs "
            "every year in both. It is never presented as local pay.\n"
            "- **Not a forecast:** Returns are assumptions, never guaranteed. "
            "This is not financial advice.")
