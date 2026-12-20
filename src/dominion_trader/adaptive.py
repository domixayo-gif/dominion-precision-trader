"""Bounded, one-variable-at-a-time strategy experiments and paper/demo promotion."""
from __future__ import annotations

from dataclasses import dataclass, fields, replace
from decimal import Decimal
from typing import Callable, Sequence

from .learning import CandidateStatus, Evaluation, LearningEngine, StrategyVersion, measure
from .strategy import StrategyConfig


@dataclass(frozen=True, slots=True)
class CandidateReturns:
    validation: tuple[Decimal, ...]
    holdout: tuple[Decimal, ...]


@dataclass(frozen=True, slots=True)
class LearningCycleResult:
    promoted: bool
    active_version: str
    tested_candidates: int
    selected_candidate: str | None
    evaluation: Evaluation | None
    message: str


CandidateEvaluator = Callable[[StrategyConfig], CandidateReturns]


def generate_candidates(current: StrategyConfig) -> tuple[StrategyConfig, ...]:
    """Generate bounded alternatives; never changes risk or execution settings."""
    current.validate()
    options = (
        replace(current, fast_ema=current.fast_ema - 2),
        replace(current, fast_ema=current.fast_ema + 2),
        replace(current, slow_ema=current.slow_ema - 5),
        replace(current, slow_ema=current.slow_ema + 5),
        replace(current, rsi_period=current.rsi_period - 2),
        replace(current, rsi_period=current.rsi_period + 2),
        replace(current, stop_atr_multiple=current.stop_atr_multiple - Decimal("0.25")),
        replace(current, stop_atr_multiple=current.stop_atr_multiple + Decimal("0.25")),
    )
    valid: list[StrategyConfig] = []
    seen: set[StrategyConfig] = set()
    for candidate in options:
        try:
            candidate.validate()
        except ValueError:
            continue
        if candidate != current and candidate not in seen:
            valid.append(candidate)
            seen.add(candidate)
    return tuple(valid)


def _version_parameters(config: StrategyConfig) -> tuple[tuple[str, str], ...]:
    return tuple(sorted((item.name, str(getattr(config, item.name))) for item in fields(config)))


def _next_version(version: str) -> str:
    parts = version.split(".")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        raise ValueError("Strategy version must use semantic major.minor.patch format")
    return f"{parts[0]}.{parts[1]}.{int(parts[2]) + 1}"


class AdaptiveStrategyService:
    """Promotes a single validation-selected candidate after one untouched holdout test.

    The caller must supply chronological, disjoint validation and holdout returns from
    a realistic-cost backtester. This service never touches risk policy or broker orders.
    """

    def __init__(
        self,
        initial_config: StrategyConfig | None = None,
        learner: LearningEngine | None = None,
        initial_version: str = "1.0.0",
    ) -> None:
        self.active_config = initial_config or StrategyConfig()
        self.active_config.validate()
        self.learner = learner or LearningEngine()
        initial = StrategyVersion(initial_version, _version_parameters(self.active_config), "baseline")
        self.learner.initialize_champion(initial)
        self._configs: dict[str, StrategyConfig] = {initial_version: self.active_config}

    @property
    def active_version(self) -> str:
        assert self.learner.champion is not None
        return self.learner.champion.version

    def run_cycle(
        self,
        mode: str,
        baseline_validation: Sequence[Decimal],
        baseline_holdout: Sequence[Decimal],
        evaluate_candidate: CandidateEvaluator,
    ) -> LearningCycleResult:
        if mode not in {"paper", "demo"}:
            raise PermissionError("Automatic strategy adaptation is restricted to PAPER/DEMO")
        if len(baseline_validation) < self.learner.min_trades:
            return LearningCycleResult(False, self.active_version, 0, None, None,
                                       "Insufficient baseline validation sample")
        candidates = generate_candidates(self.active_config)
        evaluated: list[tuple[Decimal, StrategyConfig, CandidateReturns]] = []
        for candidate in candidates:
            result = evaluate_candidate(candidate)
            if len(result.validation) < self.learner.min_trades:
                continue
            score = measure(result.validation).expectancy_units
            evaluated.append((score, candidate, result))
        if not evaluated:
            return LearningCycleResult(False, self.active_version, len(candidates),
                                       None, None, "No candidate had enough validation trades")
        _, selected, returns = max(evaluated, key=lambda item: item[0])
        evaluation = self.learner.evaluate(baseline_holdout, returns.holdout)
        if evaluation.status is not CandidateStatus.PROMOTED:
            return LearningCycleResult(False, self.active_version, len(candidates),
                                       None, evaluation, "Candidate rejected; champion unchanged")
        new_version = _next_version(self.active_version)
        version = StrategyVersion(new_version, _version_parameters(selected), self.active_version)
        self.learner.promote(version, evaluation)
        self._configs[new_version] = selected
        self.active_config = selected
        return LearningCycleResult(True, new_version, len(candidates), new_version,
                                    evaluation, "Validated candidate promoted to PAPER/DEMO")

    def rollback(self) -> str:
        previous = self.learner.rollback()
        if previous.version not in self._configs:
            raise RuntimeError("Rollback configuration is missing")
        self.active_config = self._configs[previous.version]
        return previous.version
