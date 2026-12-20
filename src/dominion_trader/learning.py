"""Conservative closed-loop strategy evaluation and promotion primitives.

This module evaluates supplied out-of-sample trade returns; it never executes orders,
changes risk limits, or runs generated code.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Sequence


class CandidateStatus(str, Enum):
    REJECTED = "rejected"
    PROMOTED = "promoted"
    INSUFFICIENT_DATA = "insufficient_data"


@dataclass(frozen=True, slots=True)
class Performance:
    trade_count: int
    net_return_units: Decimal
    expectancy_units: Decimal
    profit_factor: Decimal
    max_drawdown_units: Decimal
    win_rate: Decimal


@dataclass(frozen=True, slots=True)
class Evaluation:
    status: CandidateStatus
    reasons: tuple[str, ...]
    baseline: Performance
    candidate: Performance


@dataclass(frozen=True, slots=True)
class StrategyVersion:
    version: str
    parameters: tuple[tuple[str, str], ...]
    created_from: str


def measure(returns: Sequence[Decimal]) -> Performance:
    if not returns:
        return Performance(0, Decimal("0"), Decimal("0"), Decimal("0"),
                           Decimal("0"), Decimal("0"))
    wins = sum((x for x in returns if x > 0), Decimal("0"))
    losses = -sum((x for x in returns if x < 0), Decimal("0"))
    equity = Decimal("0")
    peak = Decimal("0")
    max_dd = Decimal("0")
    for result in returns:
        equity += result
        peak = max(peak, equity)
        max_dd = max(max_dd, peak - equity)
    pf = wins / losses if losses else (Decimal("999") if wins else Decimal("0"))
    return Performance(
        trade_count=len(returns),
        net_return_units=sum(returns, Decimal("0")),
        expectancy_units=sum(returns, Decimal("0")) / Decimal(len(returns)),
        profit_factor=pf,
        max_drawdown_units=max_dd,
        win_rate=Decimal(sum(1 for x in returns if x > 0)) / Decimal(len(returns)),
    )


class LearningEngine:
    """Promotes only candidates passing strict independent holdout gates."""

    def __init__(
        self,
        min_trades: int = 100,
        min_profit_factor: Decimal = Decimal("1.20"),
        max_drawdown_units: Decimal = Decimal("20"),
        min_expectancy: Decimal = Decimal("0"),
    ) -> None:
        if min_trades < 30 or min_profit_factor <= 1 or max_drawdown_units <= 0:
            raise ValueError("Learning gates are too permissive or invalid")
        self.min_trades = min_trades
        self.min_profit_factor = min_profit_factor
        self.max_drawdown_units = max_drawdown_units
        self.min_expectancy = min_expectancy
        self._champion: StrategyVersion | None = None
        self._previous: StrategyVersion | None = None

    @property
    def champion(self) -> StrategyVersion | None:
        return self._champion

    def initialize_champion(self, version: StrategyVersion) -> None:
        """Pin the baseline version before any challenger is evaluated."""
        if self._champion is not None:
            raise RuntimeError("Initial champion has already been set")
        self._champion = version

    def evaluate(
        self,
        baseline_holdout: Sequence[Decimal],
        candidate_holdout: Sequence[Decimal],
    ) -> Evaluation:
        baseline = measure(baseline_holdout)
        candidate = measure(candidate_holdout)
        reasons: list[str] = []
        if candidate.trade_count < self.min_trades:
            return Evaluation(CandidateStatus.INSUFFICIENT_DATA,
                              ("Candidate holdout has too few trades",), baseline, candidate)
        if baseline.trade_count < self.min_trades:
            return Evaluation(CandidateStatus.INSUFFICIENT_DATA,
                              ("Baseline holdout has too few trades",), baseline, candidate)
        if candidate.expectancy_units <= self.min_expectancy:
            reasons.append("Candidate expectancy is not sufficiently positive")
        if candidate.profit_factor < self.min_profit_factor:
            reasons.append("Candidate profit factor is below promotion threshold")
        if candidate.max_drawdown_units > self.max_drawdown_units:
            reasons.append("Candidate drawdown exceeds promotion threshold")
        if candidate.expectancy_units <= baseline.expectancy_units:
            reasons.append("Candidate does not outperform the baseline on holdout")
        status = CandidateStatus.REJECTED if reasons else CandidateStatus.PROMOTED
        return Evaluation(status, tuple(reasons) if reasons else
                          ("All configured holdout gates passed",), baseline, candidate)

    def promote(self, version: StrategyVersion, evaluation: Evaluation) -> None:
        if evaluation.status is not CandidateStatus.PROMOTED:
            raise ValueError("Only a passing candidate can be promoted")
        self._previous = self._champion
        self._champion = version

    def rollback(self) -> StrategyVersion:
        if self._previous is None:
            raise RuntimeError("No previous champion is available")
        failed = self._champion
        self._champion = self._previous
        self._previous = None
        if failed is None:
            raise RuntimeError("No champion to roll back from")
        return self._champion
