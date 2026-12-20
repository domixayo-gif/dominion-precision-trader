from decimal import Decimal

import pytest

from dominion_trader.broker import OrderStatus, PaperBroker
from dominion_trader.models import Side, TradePlan


def plan() -> TradePlan:
    return TradePlan("EURUSD", Side.BUY, Decimal("1.1000"),
                     Decimal("1.0950"), Decimal("1.1100"))


def test_paper_broker_opens_order_without_real_execution():
    broker = PaperBroker()
    order = broker.submit(plan(), Decimal("0.01"), "decision-1")
    assert order.status is OrderStatus.OPEN
    assert order.order_id.startswith("PAPER-")


def test_idempotency_key_prevents_duplicate_order():
    broker = PaperBroker()
    first = broker.submit(plan(), Decimal("0.01"), "same-decision")
    second = broker.submit(plan(), Decimal("0.01"), "same-decision")
    assert first == second
    assert len(broker.list_open_orders()) == 1


def test_missing_stop_is_rejected():
    broker = PaperBroker()
    invalid = TradePlan("EURUSD", Side.BUY, Decimal("1.1"),
                        Decimal("0"), Decimal("1.2"))
    with pytest.raises(ValueError):
        broker.submit(invalid, Decimal("0.01"), "unsafe")


def test_nonpositive_volume_is_rejected():
    with pytest.raises(ValueError):
        PaperBroker().submit(plan(), Decimal("0"), "zero-volume")
