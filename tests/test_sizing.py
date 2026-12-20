from decimal import Decimal

from dominion_trader.sizing import SymbolSpecification, calculate_position_size


def spec(**overrides):
    values = dict(symbol="EURUSD", tick_size=Decimal("0.0001"),
                  tick_value_loss=Decimal("1"), volume_min=Decimal("0.01"),
                  volume_max=Decimal("100"), volume_step=Decimal("0.01"))
    values.update(overrides)
    return SymbolSpecification(**values)


def test_volume_rounds_down_and_stays_within_risk_budget():
    result = calculate_position_size(Decimal("1000"), Decimal("0.25"),
                                     Decimal("1.1000"), Decimal("1.0950"), spec())
    assert result.accepted
    assert result.volume == Decimal("0.05")
    assert result.estimated_loss <= result.risk_budget


def test_rejects_when_minimum_lot_exceeds_risk_budget():
    result = calculate_position_size(Decimal("100"), Decimal("0.25"),
                                     Decimal("1.1000"), Decimal("1.0950"),
                                     spec(volume_min=Decimal("0.1")))
    assert not result.accepted


def test_rejects_trading_disabled_symbol():
    result = calculate_position_size(Decimal("1000"), Decimal("0.25"),
                                     Decimal("1.1"), Decimal("1.095"),
                                     spec(trade_allowed=False))
    assert not result.accepted


def test_rejects_invalid_tick_metadata():
    import pytest
    with pytest.raises(ValueError):
        spec(tick_size=Decimal("0")).validate()
