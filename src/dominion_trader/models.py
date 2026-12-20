"""Broker-independent trading domain models."""
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"

@dataclass(frozen=True, slots=True)
class TradePlan:
    symbol: str
    side: Side
    entry: Decimal
    stop_loss: Decimal
    take_profit: Decimal
    rationale: str = ''

@dataclass(frozen=True, slots=True)
class RiskDecision:
    approved: bool
    reason: str
    risk_cash: Decimal = Decimal('0')
    reward_cash: Decimal = Decimal('0')

@dataclass(frozen=True, slots=True)
class AccountSnapshot:
    equity: Decimal
    start_of_day_equity: Decimal
    daily_net_pnl: Decimal
    open_positions: int
    trades_today: int
    consecutive_losses: int