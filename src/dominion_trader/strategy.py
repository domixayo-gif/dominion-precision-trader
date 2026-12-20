"""Deterministic multi-timeframe trend/pullback strategy.

The strategy proposes trades only; risk approval and execution are separate.
It uses closed candles only. Inputs must be ordered oldest to newest.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Sequence

from .models import Side, TradePlan


@dataclass(frozen=True, slots=True)
class Candle:
    timestamp: int
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal = Decimal("0")

    def validate(self) -> None:
        if min(self.open, self.high, self.low, self.close) <= 0:
            raise ValueError("Candle prices must be positive")
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("Candle high is inconsistent")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("Candle low is inconsistent")


class Regime(str, Enum):
    TRENDING_UP = "trending_up"
    TRENDING_DOWN = "trending_down"
    RANGE = "range"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class StrategyConfig:
    fast_ema: int = 20
    slow_ema: int = 50
    trend_ema: int = 200
    rsi_period: int = 14
    atr_period: int = 14
    stop_atr_multiple: Decimal = Decimal("1.5")
    reward_risk: Decimal = Decimal("2.0")
    pullback_rsi_long_min: Decimal = Decimal("40")
    pullback_rsi_long_max: Decimal = Decimal("55")
    pullback_rsi_short_min: Decimal = Decimal("45")
    pullback_rsi_short_max: Decimal = Decimal("60")
    min_atr_percent: Decimal = Decimal("0.03")
    max_atr_percent: Decimal = Decimal("2.5")

    def validate(self) -> None:
        if not (2 <= self.fast_ema < self.slow_ema < self.trend_ema <= 500):
            raise ValueError("EMA periods must satisfy 2 <= fast < slow < trend <= 500")
        if not (2 <= self.rsi_period <= 100 and 2 <= self.atr_period <= 100):
            raise ValueError("RSI/ATR periods outside supported bounds")
        if self.stop_atr_multiple <= 0 or self.reward_risk < 2:
            raise ValueError("Stops must be positive and reward:risk at least 2")
        if not (Decimal("0") < self.min_atr_percent < self.max_atr_percent):
            raise ValueError("Invalid ATR volatility bounds")


@dataclass(frozen=True, slots=True)
class StrategySignal:
    plan: TradePlan | None
    regime: Regime
    confidence: Decimal
    explanation: str
    strategy_name: str = "trend_pullback"
    strategy_version: str = "1.0.0"


def ema(values: Sequence[Decimal], period: int) -> Decimal:
    if period < 1 or len(values) < period:
        raise ValueError("Not enough values for EMA")
    alpha = Decimal("2") / Decimal(period + 1)
    current = sum(values[:period]) / Decimal(period)
    for value in values[period:]:
        current = (value * alpha) + (current * (Decimal("1") - alpha))
    return current


def rsi(values: Sequence[Decimal], period: int = 14) -> Decimal:
    if len(values) < period + 1:
        raise ValueError("Not enough values for RSI")
    gains: list[Decimal] = []
    losses: list[Decimal] = []
    for previous, current in zip(values[-period-1:-1], values[-period:]):
        change = current - previous
        gains.append(max(change, Decimal("0")))
        losses.append(max(-change, Decimal("0")))
    avg_gain = sum(gains) / Decimal(period)
    avg_loss = sum(losses) / Decimal(period)
    if avg_loss == 0:
        return Decimal("100") if avg_gain > 0 else Decimal("50")
    relative_strength = avg_gain / avg_loss
    return Decimal("100") - Decimal("100") / (Decimal("1") + relative_strength)


def atr(candles: Sequence[Candle], period: int = 14) -> Decimal:
    if len(candles) < period + 1:
        raise ValueError("Not enough candles for ATR")
    true_ranges: list[Decimal] = []
    for previous, current in zip(candles[-period-1:-1], candles[-period:]):
        true_ranges.append(max(
            current.high - current.low,
            abs(current.high - previous.close),
            abs(current.low - previous.close),
        ))
    return sum(true_ranges) / Decimal(period)


def detect_regime(closes: Sequence[Decimal], config: StrategyConfig) -> Regime:
    fast = ema(closes, config.fast_ema)
    slow = ema(closes, config.slow_ema)
    trend = ema(closes, config.trend_ema)
    last = closes[-1]
    if fast > slow > trend and last > trend:
        return Regime.TRENDING_UP
    if fast < slow < trend and last < trend:
        return Regime.TRENDING_DOWN
    return Regime.RANGE


class TrendPullbackStrategy:
    """Trend alignment + RSI pullback/recovery + ATR-based protected trade."""

    def __init__(self, config: StrategyConfig | None = None) -> None:
        self.config = config or StrategyConfig()
        self.config.validate()

    def evaluate(
        self,
        symbol: str,
        entry: Decimal,
        candles: Sequence[Candle],
        higher_timeframe_closes: Sequence[Decimal],
    ) -> StrategySignal:
        cfg = self.config
        required = cfg.trend_ema + 2
        if len(candles) < max(required, cfg.atr_period + 2, cfg.rsi_period + 2):
            return StrategySignal(None, Regime.UNKNOWN, Decimal("0"),
                                  "Insufficient closed-candle history")
        if len(higher_timeframe_closes) < cfg.slow_ema + 2:
            return StrategySignal(None, Regime.UNKNOWN, Decimal("0"),
                                  "Insufficient higher-timeframe history")
        for candle in candles:
            candle.validate()
        closes = [c.close for c in candles]
        if entry <= 0 or entry != closes[-1]:
            return StrategySignal(None, Regime.UNKNOWN, Decimal("0"),
                                  "Entry must match the latest closed candle")
        regime = detect_regime(closes, cfg)
        higher_fast = ema(higher_timeframe_closes, cfg.fast_ema)
        higher_slow = ema(higher_timeframe_closes, cfg.slow_ema)
        current_rsi = rsi(closes, cfg.rsi_period)
        current_atr = atr(candles, cfg.atr_period)
        atr_pct = current_atr / entry * Decimal("100")
        if not cfg.min_atr_percent <= atr_pct <= cfg.max_atr_percent:
            return StrategySignal(None, regime, Decimal("0"),
                                  "Volatility outside configured ATR% band")
        prior_rsi = rsi(closes[:-1], cfg.rsi_period)
        long_setup = (
            regime is Regime.TRENDING_UP
            and higher_fast > higher_slow
            and cfg.pullback_rsi_long_min <= prior_rsi <= cfg.pullback_rsi_long_max
            and current_rsi > prior_rsi
            and current_rsi < Decimal("65")
        )
        short_setup = (
            regime is Regime.TRENDING_DOWN
            and higher_fast < higher_slow
            and cfg.pullback_rsi_short_min <= prior_rsi <= cfg.pullback_rsi_short_max
            and current_rsi < prior_rsi
            and current_rsi > Decimal("35")
        )
        stop_distance = current_atr * cfg.stop_atr_multiple
        reward_distance = stop_distance * cfg.reward_risk
        if long_setup:
            plan = TradePlan(symbol, Side.BUY, entry, entry - stop_distance,
                             entry + reward_distance,
                             "Aligned higher-timeframe uptrend; RSI pullback recovery; ATR protection")
            return StrategySignal(plan, regime, Decimal("0.70"), "Long trend-pullback setup")
        if short_setup:
            plan = TradePlan(symbol, Side.SELL, entry, entry + stop_distance,
                             entry - reward_distance,
                             "Aligned higher-timeframe downtrend; RSI pullback rollover; ATR protection")
            return StrategySignal(plan, regime, Decimal("0.70"), "Short trend-pullback setup")
        return StrategySignal(None, regime, Decimal("0"),
                              "No complete trend-pullback confirmation")
