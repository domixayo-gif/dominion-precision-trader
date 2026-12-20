from decimal import Decimal

from dominion_trader.config import Settings
from dominion_trader.engine import PaperTradingEngine
from dominion_trader.models import AccountSnapshot
from dominion_trader.sizing import SymbolSpecification
from dominion_trader.strategy import Candle


def test_paper_engine_rejects_when_strategy_has_no_signal():
    engine = PaperTradingEngine()
    candles = [
        Candle(i, Decimal("1.1"), Decimal("1.101"), Decimal("1.099"), Decimal("1.1"))
        for i in range(205)
    ]
    account = AccountSnapshot(Decimal("1000"), Decimal("1000"), Decimal("0"), 0, 0, 0)
    spec = SymbolSpecification("EURUSD", Decimal("0.0001"), Decimal("1"),
                               Decimal("0.01"), Decimal("100"), Decimal("0.01"))
    result = engine.process("EURUSD", Decimal("1.1"), candles,
                             [Decimal("1.1")] * 60, account, spec, "decision-1")
    assert not result.accepted
    assert result.order is None


def test_paper_engine_refuses_non_paper_mode():
    import pytest
    with pytest.raises(PermissionError):
        PaperTradingEngine(settings=Settings(trading_mode="demo"))
