"""Single-position OHLC backtester with conservative intrabar fill assumptions."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Callable, Sequence

from .models import Side, TradePlan
from .strategy import Candle


@dataclass(frozen=True, slots=True)
class BacktestCosts:
    spread_price: Decimal = Decimal("0")
    slippage_price: Decimal = Decimal("0")
    commission_per_unit: Decimal = Decimal("0")
    swap_per_bar_per_unit: Decimal = Decimal("0")

    def validate(self) -> None:
        if min(self.spread_price, self.slippage_price,
               self.commission_per_unit, self.swap_per_bar_per_unit) < 0:
            raise ValueError("Backtest costs cannot be negative")


@dataclass(frozen=True, slots=True)
class SimulatedTrade:
    symbol: str
    side: Side
    entry_time: int
    exit_time: int
    entry: Decimal
    exit: Decimal
    initial_risk: Decimal
    gross_r: Decimal
    net_r: Decimal
    exit_reason: str


@dataclass(frozen=True, slots=True)
class BacktestResult:
    trades: tuple[SimulatedTrade, ...]
    skipped_signals: int

    @property
    def net_returns_r(self) -> tuple[Decimal, ...]:
        return tuple(trade.net_r for trade in self.trades)


SignalFunction = Callable[[int, Sequence[Candle]], TradePlan | None]


def run_backtest(
    symbol: str,
    candles: Sequence[Candle],
    signal: SignalFunction,
    costs: BacktestCosts | None = None,
) -> BacktestResult:
    """Evaluate closed-bar signals; enter at next open; stop wins if SL/TP both touched."""
    config = costs or BacktestCosts()
    config.validate()
    if len(candles) < 3:
        return BacktestResult((), 0)
    for candle in candles:
        candle.validate()
    completed: list[SimulatedTrade] = []
    skipped = 0
    index = 0
    while index < len(candles) - 1:
        plan = signal(index, candles[:index + 1])
        if plan is None:
            index += 1
            continue
        if plan.symbol != symbol or plan.entry <= 0:
            skipped += 1
            index += 1
            continue
        risk = abs(plan.entry - plan.stop_loss)
        if risk <= 0:
            skipped += 1
            index += 1
            continue
        next_bar = candles[index + 1]
        half_spread = config.spread_price / Decimal("2")
        if plan.side is Side.BUY:
            fill = next_bar.open + half_spread + config.slippage_price
            if fill <= plan.stop_loss or fill >= plan.take_profit:
                skipped += 1
                index += 1
                continue
            stop = plan.stop_loss + (fill - plan.entry)
            target = plan.take_profit + (fill - plan.entry)
            valid = stop < fill < target
        else:
            fill = next_bar.open - half_spread - config.slippage_price
            if fill >= plan.stop_loss or fill <= plan.take_profit:
                skipped += 1
                index += 1
                continue
            stop = plan.stop_loss + (fill - plan.entry)
            target = plan.take_profit + (fill - plan.entry)
            valid = target < fill < stop
        if not valid:
            skipped += 1
            index += 1
            continue
        actual_risk = abs(fill - stop)
        exit_price: Decimal | None = None
        exit_time = next_bar.timestamp
        reason = "end_of_data"
        bars_held = 0
        for future in candles[index + 1:]:
            bars_held += 1
            if plan.side is Side.BUY:
                stop_hit = future.low <= stop
                target_hit = future.high >= target
            else:
                stop_hit = future.high >= stop
                target_hit = future.low <= target
            if stop_hit:
                exit_price = stop
                exit_time = future.timestamp
                reason = "stop_loss" if not target_hit else "stop_and_target_same_bar_stop_assumed"
                break
            if target_hit:
                exit_price = target
                exit_time = future.timestamp
                reason = "take_profit"
                break
        if exit_price is None:
            last = candles[-1]
            exit_price = last.close
            exit_time = last.timestamp
        if plan.side is Side.BUY:
            gross = (exit_price - fill) / actual_risk
        else:
            gross = (fill - exit_price) / actual_risk
        cost_cash = (config.spread_price + Decimal("2") * config.slippage_price
                     + config.commission_per_unit * Decimal("2")
                     + config.swap_per_bar_per_unit * Decimal(bars_held))
        net = gross - cost_cash / actual_risk
        completed.append(SimulatedTrade(symbol, plan.side, next_bar.timestamp, exit_time,
                                        fill, exit_price, actual_risk, gross, net, reason))
        index = max(index + 1, next(i for i, c in enumerate(candles)
                                    if c.timestamp == exit_time) + 1)
    return BacktestResult(tuple(completed), skipped)
