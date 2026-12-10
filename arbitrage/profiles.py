"""Investor types: preset weights visitors can start from.

These are editorial starting points, not research findings.
"""
from dataclasses import dataclass

from arbitrage.scoring import DEFAULT_WEIGHTS


@dataclass(frozen=True)
class InvestorType:
    name: str
    summary: str
    reasoning: str
    icon: str
    weights: dict


def _weights(pay, rent, jobs, concentration, unemployment, migration, disasters):
    return dict(zip(DEFAULT_WEIGHTS, (pay, rent, jobs, concentration,
                                      unemployment, migration, disasters)))


INVESTOR_TYPES = (
    InvestorType(
        "Deal Maker", "Get close to the biggest finance markets.",
        "Pay, job count and finance concentration make up 85% of the score. "
        "Rent barely counts.",
        "towers",
        _weights(30, 5, 35, 20, 5, 5, 0)),
    InvestorType(
        "Wealth Builder", "Keep more of what finance pays.",
        "Rent share is 45% and pay is 25%, which favors counties where rent "
        "takes little of finance pay.",
        "coins",
        _weights(25, 45, 10, 5, 10, 0, 5)),
    InvestorType(
        "Explorer", "Go where people are moving within the country.",
        "Domestic migration is 35%. Rent, jobs and unemployment still count, "
        "so the move has to work.",
        "compass",
        _weights(10, 20, 15, 0, 15, 35, 5)),
    InvestorType(
        "Strategist", "Favor stability over the highest pay.",
        "Unemployment is 20% and past disasters are 15%, three times the "
        "default for disasters.",
        "shield",
        _weights(15, 20, 15, 10, 20, 5, 15)),
)


def matching_type(weights: dict) -> str | None:
    """Name of the preset the weights exactly match, if any."""
    for kind in INVESTOR_TYPES:
        if kind.weights == weights:
            return kind.name
    return "ARBITRAGE default" if weights == DEFAULT_WEIGHTS else None
