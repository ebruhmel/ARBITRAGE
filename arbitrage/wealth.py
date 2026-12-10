"""Wealth Lab: a hypothetical five-year savings model.

Timing: each month, the balance earns one month of the assumed return, then
that month's savings are added. Salary, rent and other expenses step up once
a year, starting in year 2. A negative balance earns and owes no interest.
"""
from dataclasses import dataclass, replace
import math

import pandas as pd

YEARS = 5


@dataclass(frozen=True)
class Plan:
    """One county's assumptions, all supplied by the visitor."""
    salary: float           # dollars a year, before tax
    rent: float             # dollars a month
    tax_rate: float         # share of salary, 0 to 1
    other_expenses: float   # dollars a month


@dataclass(frozen=True)
class Outlook:
    """Yearly rates shared by both counties, as decimals."""
    salary_growth: float = 0.03
    rent_growth: float = 0.03
    expense_growth: float = 0.02
    annual_return: float = 0.05


def _check(plan: Plan, outlook: Outlook) -> None:
    values = (plan.salary, plan.rent, plan.tax_rate, plan.other_expenses,
              outlook.salary_growth, outlook.rent_growth,
              outlook.expense_growth, outlook.annual_return)
    if any(v is None or not math.isfinite(v) for v in values):
        raise ValueError("Every assumption must be a number.")
    if plan.salary <= 0:
        raise ValueError("Salary must be above zero.")
    if plan.rent < 0 or plan.other_expenses < 0:
        raise ValueError("Rent and expenses cannot be negative.")
    if not 0 <= plan.tax_rate < 1:
        raise ValueError("The tax rate must be from 0% to under 100%.")
    if min(values[4:]) <= -1:
        raise ValueError("Growth and return must be above -100%.")


def simulate(plan: Plan, outlook: Outlook, years: int = YEARS):
    """Return (annual table, monthly balances starting at month 0)."""
    _check(plan, outlook)
    monthly_return = (1 + outlook.annual_return) ** (1 / 12) - 1
    balance = contributed = 0.0
    balances, rows = [0.0], []
    for year in range(1, years + 1):
        step = year - 1
        salary = plan.salary * (1 + outlook.salary_growth) ** step
        rent = plan.rent * (1 + outlook.rent_growth) ** step
        other = plan.other_expenses * (1 + outlook.expense_growth) ** step
        tax = salary * plan.tax_rate
        saved = (salary - tax) / 12 - rent - other
        for _ in range(12):
            if balance > 0:
                balance *= 1 + monthly_return
            balance += saved
            balances.append(balance)
        contributed += saved * 12
        rows.append({"year": year, "salary": salary, "tax": tax,
                     "rent": rent * 12, "other_expenses": other * 12,
                     "savings": saved * 12, "contributions": contributed,
                     "growth": balance - contributed, "balance": balance})
    return pd.DataFrame(rows), pd.Series(balances, name="balance")


def example_salary(plans: list[Plan], outlook: Outlook,
                   step: int = 10_000) -> int | None:
    """Lowest round salary that covers every plan's costs in all five years.

    Used only for the labeled example. It ignores any salary in `plans`.
    """
    for salary in range(step, 1_000_001, step):
        tables = [simulate(replace(p, salary=salary), outlook)[0]
                  for p in plans]
        if all((table["savings"] > 0).all() for table in tables):
            return salary
    return None


def matching_salary(plan: Plan, target: float, outlook: Outlook) -> float | None:
    """Starting salary at which `plan` ends with the `target` balance."""
    def ending(salary):
        return simulate(replace(plan, salary=salary), outlook)[1].iloc[-1]

    low, high = 1.0, 10_000_000.0
    if ending(low) > target or ending(high) < target:
        return None
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (middle, high) if ending(middle) < target else (low, middle)
    return high
