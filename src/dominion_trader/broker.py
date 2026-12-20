"""Broker abstractions and deterministic paper execution.

The paper broker is intentionally simple and offline. Real adapters must implement the
same protocol and independently enforce demo-account and protection checks.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Protocol, runtime_checkable

from .models import Side, TradePlan


class OrderStatus(str, Enum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    OPEN = "open"
    CLOSED = "closed"


@dataclass(frozen=True, slots=True)
class Quote:
    symbol: str
    bid: Decimal
    ask: Decimal
    timestamp: int

    def validate(self, max_spread: Decimal) -> None:
        if self.bid <= 0 or self.ask < self.bid:
            raise ValueError("Invalid quote")
        if self.ask - self.bid > max_spread:
            raise ValueError("Spread exceeds configured maximum")


@dataclass(frozen=True, slots=True)
class BrokerOrder:
    order_id: str
    idempotency_key: str
    symbol: str
    side: Side
    volume: Decimal
    entry: Decimal
    stop_loss: Decimal
    take_profit: Decimal
    status: OrderStatus
    message: str


@runtime_checkable
class Broker(Protocol):
    def submit(self, plan: TradePlan, volume: Decimal, idempotency_key: str) -> BrokerOrder:
        ...

    def get_order(self, order_id: str) -> BrokerOrder | None:
        ...

    def list_open_orders(self) -> tuple[BrokerOrder, ...]:
        ...


class PaperBroker:
    """In-memory paper adapter; duplicate idempotency keys return the original order."""

    def __init__(self) -> None:
        self._orders: dict[str, BrokerOrder] = {}
        self._keys: dict[str, str] = {}
        self._counter = 0

    def submit(self, plan: TradePlan, volume: Decimal, idempotency_key: str) -> BrokerOrder:
        if not idempotency_key.strip():
            raise ValueError("An idempotency key is required")
        if idempotency_key in self._keys:
            return self._orders[self._keys[idempotency_key]]
        if not plan.symbol.strip() or min(plan.entry, plan.stop_loss, plan.take_profit) <= 0:
            raise ValueError("Invalid trade plan")
        if volume <= 0:
            raise ValueError("Volume must be positive")
        if plan.side is Side.BUY and not plan.stop_loss < plan.entry < plan.take_profit:
            raise ValueError("BUY order requires valid stop-loss and take-profit")
        if plan.side is Side.SELL and not plan.take_profit < plan.entry < plan.stop_loss:
            raise ValueError("SELL order requires valid stop-loss and take-profit")
        self._counter += 1
        order_id = f"PAPER-{self._counter:08d}"
        order = BrokerOrder(order_id, idempotency_key, plan.symbol, plan.side, volume,
                            plan.entry, plan.stop_loss, plan.take_profit,
                            OrderStatus.OPEN, "Paper order accepted; no real broker order sent")
        self._orders[order_id] = order
        self._keys[idempotency_key] = order_id
        return order

    def get_order(self, order_id: str) -> BrokerOrder | None:
        return self._orders.get(order_id)

    def list_open_orders(self) -> tuple[BrokerOrder, ...]:
        return tuple(order for order in self._orders.values()
                     if order.status is OrderStatus.OPEN)
