from decimal import Decimal

import pytest

from dominion_trader.adaptive import (
    AdaptiveStrategyService,
    CandidateReturns,
    generate_candidates,
)
from dominion_trader.learning import LearningEngine
from dominion_trader.strategy import StrategyConfig


def test_candidates_change_one_parameter_and_keep_reward_risk():
    base = StrategyConfig()
    candidates = generate_candidates(base)
    assert len(candidates) == 8
    for candidate in candidates:
        changed = sum(
            getattr(base, field) != getattr(candidate, field)
            for field in base.__dataclass_fields__
        )
        assert changed == 1
        assert candidate.reward_risk == base.reward_risk


def test_passing_candidate_is_promoted_and_used_for_next_cycle():
    service = AdaptiveStrategyService(learner=LearningEngine(min_trades=30))
    baseline = [Decimal("0.1"), Decimal("-0.1")] * 20
    candidate = [Decimal("0.2"), Decimal("0.05")] * 20

    def evaluate(config):
        return CandidateReturns(tuple(candidate), tuple(candidate))

    result = service.run_cycle("paper", baseline, baseline, evaluate)
    assert result.promoted
    assert service.active_version == "1.0.1"
    assert service.active_config != StrategyConfig()


def test_failed_candidate_keeps_champion_unchanged():
    service = AdaptiveStrategyService(learner=LearningEngine(min_trades=30))
    baseline = [Decimal("0.1"), Decimal("-0.1")] * 20
    bad = [Decimal("-0.2"), Decimal("0.01")] * 20

    result = service.run_cycle(
        "demo", baseline, baseline,
        lambda config: CandidateReturns(tuple(bad), tuple(bad)),
    )
    assert not result.promoted
    assert service.active_version == "1.0.0"


def test_adaptation_is_blocked_outside_paper_and_demo():
    service = AdaptiveStrategyService(learner=LearningEngine(min_trades=30))
    with pytest.raises(PermissionError):
        service.run_cycle("live", [], [], lambda config: CandidateReturns((), ()))


def test_rollback_restores_previous_active_strategy():
    service = AdaptiveStrategyService(learner=LearningEngine(min_trades=30))
    baseline = [Decimal("0.1"), Decimal("-0.1")] * 20
    better = [Decimal("0.2"), Decimal("0.05")] * 20
    service.run_cycle(
        "paper", baseline, baseline,
        lambda config: CandidateReturns(tuple(better), tuple(better)),
    )
    assert service.rollback() == "1.0.0"
    assert service.active_config == StrategyConfig()
