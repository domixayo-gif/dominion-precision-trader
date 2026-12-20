from decimal import Decimal

import pytest

from dominion_trader.learning import CandidateStatus, LearningEngine, StrategyVersion


def test_insufficient_sample_is_not_promoted():
    engine = LearningEngine(min_trades=30)
    result = engine.evaluate([Decimal("1")] * 20, [Decimal("2")] * 20)
    assert result.status is CandidateStatus.INSUFFICIENT_DATA


def test_candidate_must_outperform_and_pass_quality_gates():
    engine = LearningEngine(min_trades=30)
    baseline = [Decimal("0.1"), Decimal("-0.1")] * 20
    candidate = [Decimal("0.2"), Decimal("0.05")] * 20
    result = engine.evaluate(baseline, candidate)
    assert result.status is CandidateStatus.PROMOTED


def test_poor_candidate_is_rejected():
    engine = LearningEngine(min_trades=30)
    baseline = [Decimal("0.1"), Decimal("-0.1")] * 20
    candidate = [Decimal("-0.2"), Decimal("0.01")] * 20
    result = engine.evaluate(baseline, candidate)
    assert result.status is CandidateStatus.REJECTED


def test_promotion_requires_passed_evaluation_and_rollback_restores_champion():
    engine = LearningEngine(min_trades=30)
    good = [Decimal("0.2"), Decimal("0.05")] * 20
    base = [Decimal("0.1"), Decimal("-0.1")] * 20
    result = engine.evaluate(base, good)
    first = StrategyVersion("1.0", (), "initial")
    second = StrategyVersion("1.1", (("fast_ema", "18"),), "1.0")
    engine.promote(first, result)
    engine.promote(second, result)
    assert engine.rollback() == first


def test_rejected_candidate_cannot_be_promoted():
    engine = LearningEngine(min_trades=30)
    bad = [Decimal("-0.2"), Decimal("0.01")] * 20
    base = [Decimal("0.1"), Decimal("-0.1")] * 20
    result = engine.evaluate(base, bad)
    with pytest.raises(ValueError):
        engine.promote(StrategyVersion("2.0", (), "1.0"), result)
