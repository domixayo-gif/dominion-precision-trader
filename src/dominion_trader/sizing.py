"""Broker-metadata-aware position sizing with volume rounded down."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_DOWN


@dataclass(frozen=True, slots=True)
class SymbolSpecification:
    symbol: str
    tick_size: Decimal
    tick_value_loss: Decimal
    volume_min: Decimal
    volume_max: Decimal
    volume_step: Decimal
    trade_allowed: bool = True

    def validate(self) -> None:
        if not self.symbol.strip():
            raise ValueError("Symbol is required")
        if min(self.tick_size, self.tick_value_loss, self.volume_min,
               self.volume_max, self.volume_step) <= 0:
            raise ValueError("Broker symbol specification contains nonpositive values")
        if self.volume_min > self.volume_max:
            raise ValueError("Broker minimum volume exceeds maximum volume")


@dataclass(frozen=True, slots=True)
class SizingResult:
    accepted: bool
    volume: Decimal
    estimated_loss: Decimal
    risk_budget: Decimal
    reason: str


def calculate_position_size(
    equity: Decimal,
    risk_percent: Decimal,
    entry: Decimal,
    stop_loss: Decimal,
    spec: SymbolSpecification,
) -> SizingResult:
    spec.validate()
    if not spec.trade_allowed:
        return SizingResult(False, Decimal("0"), Decimal("0"), Decimal("0"),
                             "Broker reports trading disabled for this symbol")
    if equity <= 0 or not Decimal("0") < risk_percent <= Decimal("1"):
        raise ValueError("Invalid equity or risk percentage")
    if entry <= 0 or stop_loss <= 0 or entry == stop_loss:
        raise ValueError("Entry and stop-loss must be positive and different")
    budget = equity * risk_percent / Decimal("100")
    ticks_to_stop = abs(entry - stop_loss) / spec.tick_size
    loss_per_lot = ticks_to_stop * spec.tick_value_loss
    if loss_per_lot <= 0:
        raise ValueError("Invalid broker loss-per-tick metadata")
    raw_volume = budget / loss_per_lot
    steps = (raw_volume / spec.volume_step).to_integral_value(rounding=ROUND_DOWN)
    volume = steps * spec.volume_step
    if volume < spec.volume_min:
        return SizingResult(False, Decimal("0"), Decimal("0"), budget,
                             "Minimum broker volume would exceed the risk budget")
    volume = min(volume, spec.volume_max)
    estimated_loss = volume * loss_per_lot
    if estimated_loss > budget:
        return SizingResult(False, Decimal("0"), Decimal("0"), budget,
                             "Calculated volume exceeds the risk budget")
    return SizingResult(True, volume, estimated_loss, budget,
                        "Volume rounded down to broker step within risk budget")
