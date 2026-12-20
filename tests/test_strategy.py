from decimal import Decimal

import pytest

from dominion_trader.strategy import Candle, StrategyConfig, TrendPullbackStrategy, atr, ema, rsi


def test_ema_requires_sufficient_history():
    with pytest.raises(ValueError):
        ema([Decimal("1"), Decimal("2")], 3)


def test_rsi_is_bounded():
    values = [Decimal("100") + Decimal(i) for i in range(20)]
    assert rsi(values, 14) == Decimal("100")


def test_atr_is_positive():
    candles = [
        Candle(i, Decimal("10"), Decimal("11"), Decimal("9"), Decimal("10"))
        for i in range(20)
    ]
    assert atr(candles, 14) == Decimal("2")


def test_strategy_config_rejects_reward_risk_below_two():
    with pytest.raises(ValueError):
        StrategyConfig(reward_risk=Decimal("1.5")).validate()


def test_strategy_waits_for_enough_history():
    strategy = TrendPullbackStrategy()
    result = strategy.evaluate("EURUSD", Decimal("1.1"), [], [])
    assert result.plan is None
