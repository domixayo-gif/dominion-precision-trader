"""Optional MetaTrader 5 adapter; connects only to a verified demo account."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from .sizing import SymbolSpecification


@dataclass(frozen=True, slots=True)
class MT5Account:
    login: int
    server: str
    balance: Decimal
    equity: Decimal
    currency: str
    is_demo: bool


class MT5DemoAdapter:
    """Read-only MT5 connection and broker metadata adapter.

    Order submission is intentionally not exposed until the full protection-verification
    and uncertain-order reconciliation path is implemented and tested.
    """

    def __init__(self, terminal_path: str | None = None, mt5_module: Any | None = None) -> None:
        if mt5_module is None:
            try:
                import MetaTrader5 as mt5_module  # type: ignore[import-not-found,no-redef]
            except ImportError as exc:
                raise RuntimeError(
                    "MetaTrader5 is optional and must be installed on the Windows MT5 host"
                ) from exc
        self._mt5 = mt5_module
        self._terminal_path = terminal_path
        self._connected = False

    def connect_demo(self) -> MT5Account:
        initialized = (self._mt5.initialize(self._terminal_path)
                       if self._terminal_path else self._mt5.initialize())
        if not initialized:
            raise ConnectionError(f"MT5 initialize failed: {self._mt5.last_error()}")
        self._connected = True
        account = self._mt5.account_info()
        if account is None:
            self.disconnect()
            raise ConnectionError(f"MT5 account_info failed: {self._mt5.last_error()}")
        demo_mode = getattr(self._mt5, "ACCOUNT_TRADE_MODE_DEMO", 0)
        if account.trade_mode != demo_mode:
            self.disconnect()
            raise PermissionError("Refusing MT5 connection: account is not DEMO")
        return MT5Account(
            login=int(account.login),
            server=str(account.server),
            balance=Decimal(str(account.balance)),
            equity=Decimal(str(account.equity)),
            currency=str(account.currency),
            is_demo=True,
        )

    def symbol_specification(self, symbol: str) -> SymbolSpecification:
        self._require_connection()
        info = self._mt5.symbol_info(symbol)
        if info is None:
            raise ValueError(f"Unknown broker symbol: {symbol}")
        if not info.visible and not self._mt5.symbol_select(symbol, True):
            raise RuntimeError(f"Could not select symbol {symbol}: {self._mt5.last_error()}")
        return SymbolSpecification(
            symbol=symbol,
            tick_size=Decimal(str(info.trade_tick_size)),
            tick_value_loss=Decimal(str(getattr(info, "trade_tick_value_loss",
                                                 info.trade_tick_value))),
            volume_min=Decimal(str(info.volume_min)),
            volume_max=Decimal(str(info.volume_max)),
            volume_step=Decimal(str(info.volume_step)),
            trade_allowed=bool(info.trade_mode != getattr(self._mt5, "SYMBOL_TRADE_MODE_DISABLED", 0)),
        )

    def rates(self, symbol: str, timeframe: int, count: int) -> tuple[dict[str, Any], ...]:
        self._require_connection()
        if count < 2 or count > 100_000:
            raise ValueError("Candle count outside safe bounds")
        if not self._mt5.symbol_select(symbol, True):
            raise RuntimeError(f"Could not select symbol {symbol}: {self._mt5.last_error()}")
        values = self._mt5.copy_rates_from_pos(symbol, timeframe, 1, count)
        if values is None:
            raise RuntimeError(f"MT5 rates request failed: {self._mt5.last_error()}")
        names = values.dtype.names or ()
        rows = []
        for row in values:
            rows.append({name: (row[name].item() if hasattr(row[name], "item") else row[name])
                         for name in names})
        return tuple(rows)

    def disconnect(self) -> None:
        if self._connected:
            self._mt5.shutdown()
            self._connected = False

    def _require_connection(self) -> None:
        if not self._connected:
            raise RuntimeError("MT5 adapter is not connected")
