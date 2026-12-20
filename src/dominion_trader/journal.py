"""Append-only SQLite journal for strategy decisions and trade outcomes."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True, slots=True)
class JournalTrade:
    trade_key: str
    symbol: str
    side: str
    strategy_version: str
    entry_time: int
    entry_price: Decimal
    stop_loss: Decimal
    take_profit: Decimal
    volume: Decimal
    status: str
    exit_time: int | None = None
    exit_price: Decimal | None = None
    net_pnl: Decimal | None = None


class TradeJournal:
    """Persistent journal; existing records are never silently overwritten."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = str(database_path)
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def _session(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._session() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS trades (
                    trade_key TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL CHECK(side IN ('buy','sell')),
                    strategy_version TEXT NOT NULL,
                    entry_time INTEGER NOT NULL,
                    entry_price TEXT NOT NULL,
                    stop_loss TEXT NOT NULL,
                    take_profit TEXT NOT NULL,
                    volume TEXT NOT NULL,
                    status TEXT NOT NULL,
                    exit_time INTEGER,
                    exit_price TEXT,
                    net_pnl TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS decision_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_key TEXT NOT NULL UNIQUE,
                    occurred_at INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    symbol TEXT,
                    strategy_version TEXT,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_trades_symbol_entry
                    ON trades(symbol, entry_time);
                CREATE INDEX IF NOT EXISTS idx_events_type_time
                    ON decision_events(event_type, occurred_at);
            """)

    def record_trade(self, trade: JournalTrade) -> None:
        if not trade.trade_key.strip() or not trade.symbol.strip():
            raise ValueError("Trade key and symbol are required")
        if trade.side not in {"buy", "sell"}:
            raise ValueError("Trade side must be buy or sell")
        with self._session() as db:
            db.execute(
                """INSERT INTO trades
                (trade_key,symbol,side,strategy_version,entry_time,entry_price,stop_loss,
                 take_profit,volume,status,exit_time,exit_price,net_pnl)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (trade.trade_key, trade.symbol, trade.side, trade.strategy_version,
                 trade.entry_time, str(trade.entry_price), str(trade.stop_loss),
                 str(trade.take_profit), str(trade.volume), trade.status,
                 trade.exit_time, str(trade.exit_price) if trade.exit_price is not None else None,
                 str(trade.net_pnl) if trade.net_pnl is not None else None),
            )

    def append_event(
        self,
        event_key: str,
        occurred_at: int,
        event_type: str,
        payload: dict[str, object],
        symbol: str | None = None,
        strategy_version: str | None = None,
    ) -> None:
        if not event_key.strip() or not event_type.strip():
            raise ValueError("Event key and type are required")
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        with self._connect() as db:
            db.execute(
                """INSERT INTO decision_events
                (event_key,occurred_at,event_type,symbol,strategy_version,payload_json)
                VALUES (?,?,?,?,?,?)""",
                (event_key, occurred_at, event_type, symbol, strategy_version, encoded),
            )

    def list_trades(self, limit: int = 100) -> tuple[dict[str, object], ...]:
        if not 1 <= limit <= 1000:
            raise ValueError("Limit must be between 1 and 1000")
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM trades ORDER BY entry_time DESC LIMIT ?", (limit,)
            ).fetchall()
        return tuple(dict(row) for row in rows)

    def list_events(self, limit: int = 100) -> tuple[dict[str, object], ...]:
        if not 1 <= limit <= 1000:
            raise ValueError("Limit must be between 1 and 1000")
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM decision_events ORDER BY occurred_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return tuple(dict(row) for row in rows)
