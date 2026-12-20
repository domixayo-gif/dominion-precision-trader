"""Paper-only orchestration from candle data through risk approval to simulated order."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from .broker import BrokerOrder, PaperBroker
from .config import Settings
from .models import AccountSnapshot
from .risk import check_account_limits, validate_trade_plan
from .sizing import SizingResult, SymbolSpecification, calculate_position_size
from .strategy import Candle, StrategySignal, TrendPullbackStrategy


@dataclass(frozen=True, slots=True)
class DecisionResult:
    accepted: bool
    reason: str
    signal: StrategySignal
    sizing: SizingResult | None = None
    order: BrokerOrder | None = None


class PaperTradingEngine:
    """A safe end-to-end paper path. It has no live/demo order capability."""

    def __init__(
        self,
        strategy: TrendPullbackStrategy | None = None,
        settings: Settings | None = None,
        broker: PaperBroker | None = None,
    ) -> None:
        self.strategy = strategy or TrendPullbackStrategy()
        self.settings = settings or Settings()
        self.broker = broker or PaperBroker()
        if self.settings.trading_mode != "paper" or self.settings.live_trading_enabled:
            raise PermissionError("PaperTradingEngine requires PAPER mode with live disabled")
        self.settings.validate()

    def process(
        self,
        symbol: str,
        entry: Decimal,
        candles: Sequence[Candle],
        higher_timeframe_closes: Sequence[Decimal],
        account: AccountSnapshot,
        specification: SymbolSpecification,
        decision_id: str,
    ) -> DecisionResult:
        if not decision_id.strip():
            raise ValueError("Decision ID is required for idempotent paper execution")
        signal = self.strategy.evaluate(symbol, entry, candles, higher_timeframe_closes)
        if signal.plan is None:
            return DecisionResult(False, signal.explanation, signal)
        plan_check = validate_trade_plan(signal.plan, self.settings)
        if not plan_check.approved:
            return DecisionResult(False, plan_check.reason, signal)
        account_check = check_account_limits(account, self.settings)
        if not account_check.approved:
            return DecisionResult(False, account_check.reason, signal)
        sizing = calculate_position_size(
            account.equity,
            Decimal(str(self.settings.risk_per_trade_pct)),
            signal.plan.entry,
            signal.plan.stop_loss,
            specification,
        )
        if not sizing.accepted:
            return DecisionResult(False, sizing.reason, signal, sizing)
        order = self.broker.submit(signal.plan, sizing.volume, decision_id)
        return DecisionResult(True, "Paper order accepted after all risk checks",
                              signal, sizing, order)
